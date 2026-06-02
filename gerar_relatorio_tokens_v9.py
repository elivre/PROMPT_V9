#!/usr/bin/env python3
"""
gerar_relatorio_tokens_v9.py
Relatório de tokens por país/revista · Pipeline V9 · Tokenizador Qwen3-14B-FP8

Mede o overhead real de cada prompt (sistema + template sem o texto do artigo)
via apply_chat_template e analisa a cobertura do dataset para diferentes MAX_MODEL_LEN.

Uso:
    python gerar_relatorio_tokens_v9.py
    python gerar_relatorio_tokens_v9.py --saida relatorio_tokens_v9.md
"""

import argparse
import json
import os
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from tqdm import tqdm
from transformers import AutoTokenizer

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
DATASET_DIR = Path("/home/nv/DATA/dataset_download/txt_limpos")
MODEL_PATH   = "/home/nv/DATA/Qwen/Qwen3-14B-FP8"
MARGEM       = 200          # mesma margem de segurança do pipeline (sub-contagem local vs vLLM)
GROUNDING_TIPICO = 350      # tokens estimados do grounding de A+B+C para o Prompt D

MAX_MODEL_LENS = [8_192, 16_384, 32_768, 65_536]

SAIDAS = {
    "FILTRO":      80,
    "A_FACTUAL":   750,
    "B_ESPACIAL":  220,
    "C_CONCEITOS": 750,
    "D_RESUMO":    400,
}

# ---------------------------------------------------------------------------
# Import dos prompts do pipeline
# ---------------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).parent))
try:
    from pipeline_vzs_v9 import (  # noqa: E402
        SYSTEM_FILTRO,    TEMPLATE_FILTRO,
        SYSTEM_FACTUAL,   TEMPLATE_FACTUAL,
        SYSTEM_ESPACIAL,  TEMPLATE_ESPACIAL,
        SYSTEM_CONCEITOS, TEMPLATE_CONCEITOS,
        SYSTEM_RESUMO,    TEMPLATE_RESUMO,
    )
    PROMPTS_OK = True
except Exception as exc:
    print(f"[AVISO] Não foi possível importar prompts do pipeline: {exc}")
    PROMPTS_OK = False

# ---------------------------------------------------------------------------
# Extração de texto (idêntica ao pipeline)
# ---------------------------------------------------------------------------

def _limpar_texto(dado) -> str:
    if isinstance(dado, dict):
        if "texto" in dado:
            val = dado["texto"]
            return "\n\n".join(str(s) for s in val) if isinstance(val, list) else str(val)
        if "body" in dado:
            return dado["body"]
        if "texto_completo" in dado:
            t = dado["texto_completo"]
            n = len(t)
            return t[int(n * 0.1): int(n * 0.9)]
    return str(dado)


def _carregar_texto(path: Path) -> str | None:
    try:
        raw = path.read_text(encoding="utf-8").strip()
        try:
            return _limpar_texto(json.loads(raw))
        except json.JSONDecodeError:
            return raw
    except Exception:
        return None

# ---------------------------------------------------------------------------
# Overhead dos prompts
# ---------------------------------------------------------------------------

def _overhead(tokenizer: AutoTokenizer, system: str, template_sem_vars: str) -> int:
    msgs = [
        {"role": "system", "content": system},
        {"role": "user",   "content": template_sem_vars},
    ]
    prompt = tokenizer.apply_chat_template(
        msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False,
    )
    return len(tokenizer.encode(prompt))


def calcular_overheads(tokenizer: AutoTokenizer) -> dict[str, int]:
    if not PROMPTS_OK:
        return {k: 0 for k in SAIDAS}
    return {
        "FILTRO":      _overhead(tokenizer, SYSTEM_FILTRO,
                                 TEMPLATE_FILTRO.replace("{texto}", "")),
        "A_FACTUAL":   _overhead(tokenizer, SYSTEM_FACTUAL,
                                 TEMPLATE_FACTUAL.replace("{texto}", "")),
        "B_ESPACIAL":  _overhead(tokenizer, SYSTEM_ESPACIAL,
                                 TEMPLATE_ESPACIAL.replace("{texto}", "")),
        "C_CONCEITOS": _overhead(tokenizer, SYSTEM_CONCEITOS,
                                 TEMPLATE_CONCEITOS.replace("{texto}", "")),
        "D_RESUMO":    _overhead(tokenizer, SYSTEM_RESUMO,
                                 TEMPLATE_RESUMO.replace("{texto}", "").replace("{grounding}", "")),
    }

# ---------------------------------------------------------------------------
# Leitura do dataset
# ---------------------------------------------------------------------------

def ler_dataset(tokenizer: AutoTokenizer) -> dict[str, dict[str, list[int]]]:
    dados: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    arquivos = sorted(DATASET_DIR.rglob("*.json"))
    erros = 0
    for arq in tqdm(arquivos, desc="Tokenizando artigos", unit="arq"):
        partes = arq.relative_to(DATASET_DIR).parts
        if len(partes) < 3:
            continue
        pais, revista = partes[0], partes[1]
        texto = _carregar_texto(arq)
        if not texto:
            erros += 1
            continue
        dados[pais][revista].append(len(tokenizer.encode(texto)))
    if erros:
        print(f"[AVISO] {erros} arquivos não puderam ser lidos")
    return dados

# ---------------------------------------------------------------------------
# Estatísticas
# ---------------------------------------------------------------------------

def _pct(vals: list[int], p: float) -> int:
    s = sorted(vals)
    return s[min(int(p / 100 * len(s)), len(s) - 1)]


def _stats(vals: list[int]) -> dict:
    if not vals:
        return {}
    return {
        "n":       len(vals),
        "media":   int(statistics.mean(vals)),
        "mediana": int(statistics.median(vals)),
        "p75":     _pct(vals, 75),
        "p90":     _pct(vals, 90),
        "p95":     _pct(vals, 95),
        "p99":     _pct(vals, 99),
        "min":     min(vals),
        "max":     max(vals),
    }


def _cobertura(vals: list[int], budget: int) -> float:
    if not vals:
        return 0.0
    return 100 * sum(1 for v in vals if v <= budget) / len(vals)

# ---------------------------------------------------------------------------
# Utilidades de formatação
# ---------------------------------------------------------------------------

def f(n: int | float) -> str:
    return f"{int(n):,}".replace(",", ".")


def pow2_acima(n: int) -> int:
    p = 1
    while p < n:
        p <<= 1
    return p


def budget(mml: int, overhead: int, saida: int, grounding: int = 0) -> int:
    return mml - overhead - saida - MARGEM - grounding

# ---------------------------------------------------------------------------
# Geração do relatório
# ---------------------------------------------------------------------------

def gerar_relatorio(dados: dict, overheads: dict) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    todos: list[int] = [t for rev in dados.values() for arts in rev.values() for t in arts]
    st_global = _stats(todos)

    # Contexto necessário por artigo para o prompt crítico
    # (maior overhead + maior saída = Prompt A ou C, ambos com 750 saída)
    contexto_por_prompt: dict[str, list[int]] = {}
    for nome, oh in overheads.items():
        gr = GROUNDING_TIPICO if nome == "D_RESUMO" else 0
        contexto_por_prompt[nome] = [t + oh + SAIDAS[nome] + MARGEM + gr for t in todos]

    prompt_critico = max(overheads, key=lambda k: _pct(contexto_por_prompt[k], 90))
    ctx_critico = contexto_por_prompt[prompt_critico]

    oh_a  = overheads["A_FACTUAL"]
    bud16 = budget(16_384, oh_a, SAIDAS["A_FACTUAL"])
    bud32 = budget(32_768, oh_a, SAIDAS["A_FACTUAL"])

    L: list[str] = []
    _ = L.append

    # ---- Cabeçalho ----
    _(f"# Relatório de Tokens por Revista — Pipeline V9")
    _("")
    _(f"**Gerado em:** {now}  ")
    _(f"**Tokenizador:** `Qwen3-14B-FP8` (Qwen3, BPE)  ")
    _(f"**Dataset:** `{DATASET_DIR}`  ")
    _(f"**Prompts:** `IVAN/prompts_v9.json` (v9-1.0)  ")
    _(f"**Margem de segurança:** {MARGEM} tokens (sub-contagem do tokenizador local vs vLLM)  ")
    _("")
    _("---")
    _("")

    # ---- Overhead dos prompts ----
    _("## Overhead dos Prompts V9")
    _("")
    _("Tokens consumidos por sistema + template sem o texto do artigo, medidos via `apply_chat_template`.")
    _("")
    _("| Prompt | Overhead (sis+template) | Saída máx | Grounding est. | Total fixo | Budget @16 384 | Budget @32 768 |")
    _("|---|---:|---:|---:|---:|---:|---:|")
    for nome in ["FILTRO", "A_FACTUAL", "B_ESPACIAL", "C_CONCEITOS", "D_RESUMO"]:
        oh  = overheads[nome]
        out = SAIDAS[nome]
        gr  = GROUNDING_TIPICO if nome == "D_RESUMO" else 0
        tot = oh + out + MARGEM + gr
        b16 = 16_384 - tot
        b32 = 32_768 - tot
        gr_str = f"{f(gr)}" if gr else "—"
        _(f"| {nome} | {f(oh)} | {f(out)} | {gr_str} | {f(tot)} | {f(b16)} | {f(b32)} |")
    _("")
    _(f"> O **grounding** do Prompt D (~{GROUNDING_TIPICO} tok) representa os outputs estruturados de A+B+C usados como âncora — valor estimado conservador.")
    _(f"> **Prompt crítico:** `{prompt_critico}` — exige o maior contexto total por artigo (P90).")
    _("")
    _("---")
    _("")

    # ---- Resumo global ----
    _("## Resumo Global do Dataset")
    _("")
    _("| Métrica | Valor |")
    _("|---|---|")
    _(f"| Total de artigos | {f(st_global['n'])} |")
    _(f"| Países | {len(dados)} |")
    _(f"| Revistas | {sum(len(r) for r in dados.values())} |")
    _(f"| Média global de tokens | {f(st_global['media'])} |")
    _(f"| Mediana global de tokens | {f(st_global['mediana'])} |")
    _(f"| P75 | {f(st_global['p75'])} |")
    _(f"| P90 | {f(st_global['p90'])} |")
    _(f"| P95 | {f(st_global['p95'])} |")
    _(f"| P99 | {f(st_global['p99'])} |")
    _(f"| Mínimo | {f(st_global['min'])} |")
    _(f"| Máximo | {f(st_global['max'])} |")
    _("")

    # ---- Previsão MAX_MODEL_LEN ----
    _("## Previsão de MAX_MODEL_LEN Necessário")
    _("")
    _(f"Contexto necessário por artigo = tokens_artigo + overhead + saída + margem  ")
    _(f"Cálculo baseado no prompt crítico: **`{prompt_critico}`**  ")
    _(f"(overhead={f(overheads[prompt_critico])} + saída={f(SAIDAS[prompt_critico])} + margem={MARGEM}" +
      (f" + grounding≈{GROUNDING_TIPICO}" if prompt_critico == "D_RESUMO" else "") + ")")
    _("")
    _("| Percentil artigos | Contexto necessário | MAX_MODEL_LEN recomendado |")
    _("|---|---:|---|")
    for p in [50, 75, 90, 95, 99]:
        ctx_p = _pct(ctx_critico, p)
        rec   = pow2_acima(ctx_p)
        _(f"| P{p} | {f(ctx_p)} | **{f(rec)}** |")
    _("")

    # Cobertura por MAX_MODEL_LEN
    _("### Cobertura sem truncamento por MAX_MODEL_LEN")
    _("")
    _(f"Prompt crítico: `{prompt_critico}` · overhead={f(overheads[prompt_critico])} tok · saída={f(SAIDAS[prompt_critico])} tok")
    _("")
    _("| MAX_MODEL_LEN | Budget texto | Artigos sem truncamento | Cobertura |")
    _("|---:|---:|---:|---:|")
    oh_c  = overheads[prompt_critico]
    out_c = SAIDAS[prompt_critico]
    gr_c  = GROUNDING_TIPICO if prompt_critico == "D_RESUMO" else 0
    for mml in MAX_MODEL_LENS:
        bud = budget(mml, oh_c, out_c, gr_c)
        n_ok = sum(1 for t in todos if t <= bud)
        pct  = 100 * n_ok / len(todos) if todos else 0
        _(f"| {f(mml)} | {f(bud)} | {f(n_ok)} | {pct:.1f}% |")
    _("")
    _("---")
    _("")

    # ---- Resumo por país ----
    _("## Resumo por País")
    _("")
    _("| País | Artigos | Revistas | Média | Mediana | P90 | Máx | Cobre @16 384 | Cobre @32 768 |")
    _("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for pais in sorted(dados):
        ap = [t for arts in dados[pais].values() for t in arts]
        st = _stats(ap)
        p16 = _cobertura(ap, bud16)
        p32 = _cobertura(ap, bud32)
        _(f"| {pais} | {f(st['n'])} | {len(dados[pais])} | {f(st['media'])} | {f(st['mediana'])} | {f(st['p90'])} | {f(st['max'])} | {p16:.1f}% | {p32:.1f}% |")
    _("")
    _("---")
    _("")

    # ---- Detalhe por país / revista ----
    for pais in sorted(dados):
        ap = [t for arts in dados[pais].values() for t in arts]
        st = _stats(ap)
        _(f"## {pais}")
        _("")
        _(f"**Artigos:** {f(st['n'])} · **Revistas:** {len(dados[pais])} · "
          f"**Média:** {f(st['media'])} tok · **Mediana:** {f(st['mediana'])} tok · **P90:** {f(st['p90'])} tok")
        _("")
        _("| Revista | Artigos | Média | Mediana | P90 | Máx | @16 384 | @32 768 |")
        _("|---|---:|---:|---:|---:|---:|---:|---:|")
        for revista in sorted(dados[pais], key=lambda r: -statistics.mean(dados[pais][r])):
            arts = dados[pais][revista]
            sr   = _stats(arts)
            p16  = _cobertura(arts, bud16)
            p32  = _cobertura(arts, bud32)
            flag = " ⚠️" if p32 < 90 else ""
            _(f"| {revista}{flag} | {f(sr['n'])} | {f(sr['media'])} | {f(sr['mediana'])} | "
              f"{f(sr['p90'])} | {f(sr['max'])} | {p16:.0f}% | {p32:.0f}% |")
        _("")

    _("---")
    _("")

    # ---- Rankings ----
    _("## Rankings")
    _("")

    todas = []
    for pais, revistas in dados.items():
        for revista, arts in revistas.items():
            if len(arts) >= 10:
                sr  = _stats(arts)
                p32 = _cobertura(arts, bud32)
                todas.append((pais, revista, sr, p32))

    _("### 20 revistas com maior média de tokens (mín. 10 artigos)")
    _("")
    _("| # | País | Revista | Artigos | Média | P90 | Cobre @32 768 |")
    _("|---|---|---|---:|---:|---:|---:|")
    for i, (pais, revista, sr, p32) in enumerate(sorted(todas, key=lambda x: -x[2]["media"])[:20], 1):
        _(f"| {i} | {pais} | {revista} | {f(sr['n'])} | {f(sr['media'])} | {f(sr['p90'])} | {p32:.0f}% |")

    _("")
    _("### 20 revistas com menor média de tokens (mín. 10 artigos)")
    _("")
    _("| # | País | Revista | Artigos | Média | P90 | Cobre @32 768 |")
    _("|---|---|---|---:|---:|---:|---:|")
    for i, (pais, revista, sr, p32) in enumerate(sorted(todas, key=lambda x: x[2]["media"])[:20], 1):
        _(f"| {i} | {pais} | {revista} | {f(sr['n'])} | {f(sr['media'])} | {f(sr['p90'])} | {p32:.0f}% |")

    _("")
    _("---")
    _("")
    _("*⚠️ revistas onde menos de 90% dos artigos cabem no budget do Prompt A com `max_model_len=32 768`.*")

    return "\n".join(L)

# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description="Relatório de tokens V9")
    ap.add_argument("--saida", default="relatorio_tokens_v9.md", help="Arquivo de saída .md")
    args = ap.parse_args()

    print(f"[INFO] Carregando tokenizador: {MODEL_PATH}")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    tok = AutoTokenizer.from_pretrained(MODEL_PATH)
    tok.model_max_length = int(1e30)

    print("[INFO] Calculando overhead dos prompts...")
    overheads = calcular_overheads(tok)
    for nome, oh in overheads.items():
        saida = SAIDAS[nome]
        gr    = GROUNDING_TIPICO if nome == "D_RESUMO" else 0
        print(f"  {nome:15s}  overhead={oh:5d}  saída={saida:4d}  total={oh+saida+MARGEM+gr:5d}")

    print(f"[INFO] Lendo dataset: {DATASET_DIR}")
    dados = ler_dataset(tok)
    total = sum(len(a) for r in dados.values() for a in r.values())
    print(f"[INFO] {f(total)} artigos processados em {len(dados)} países")

    print("[INFO] Gerando relatório...")
    relatorio = gerar_relatorio(dados, overheads)

    saida = Path(args.saida)
    saida.write_text(relatorio, encoding="utf-8")
    print(f"[OK] Relatório salvo: {saida.resolve()}")


if __name__ == "__main__":
    main()
