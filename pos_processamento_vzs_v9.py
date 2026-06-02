#!/usr/bin/env python3
"""
pos_processamento_vzs_v9.py
===========================
Pós-processamento para saídas do pipeline VZS v9-1.0.

Lê os caminhos de entrada/saída diretamente do pipeline_vzs_v9.config
(ou de qualquer config VZS passado via --config), sem precisar
repetir caminhos manualmente.

Correções aplicadas:
  - Normalização: CAIXA ALTA, sem acento, sem underscore
  - Correção de escala GLOBAL incorreta (baseada no recorte)
  - Correção de temporalidade (formatos inválidos → padrão V8/V9)
  - Correção de area_estudo (variantes → HUMANA / FISICA / HUMANA E FISICA)
  - Validação de palavras-chave (12-15 termos; trunca se > 15)
  - Validação de resumo_textual (alerta se < 120 ou > 230 palavras)

Caminhos padrão (lidos do config):
  input_dir  = dir_saida_final      (ex: resumos_vzs_v9_final)
  output_dir = dir_saida_final_pos  (sufixo _pos adicionado automaticamente)

Uso:
  # Usa pipeline_vzs_v9.config (produção — Qwen3-14B-FP8)
  python pos_processamento_vzs_v9.py

  # Usa config de outro modelo
  python pos_processamento_vzs_v9.py --config pipeline_vzs_v9_32b_awq.config
  python pos_processamento_vzs_v9.py --config pipeline_vzs_v9_27b_nvfp4.config

  # Sobrescreve output_dir manualmente
  python pos_processamento_vzs_v9.py --output_dir /caminho/customizado

  # Arquivo único
  python pos_processamento_vzs_v9.py --input_file /caminho/resumo.json --output_dir /saida
"""

import argparse
import configparser
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

# Config próprio (pos_processamento_vzs_v9.config) — lido como padrão
_SELF_CONFIG = Path(__file__).parent / "pos_processamento_vzs_v9.config"
# Config de pipeline VZS — usado quando --pipeline-config é passado
_DEFAULT_PIPELINE_CONFIG = Path(__file__).parent / "pipeline_vzs_v9.config"

_VERSAO_POS = "9.0"


# ============================================================
# 1. NORMALIZAÇÃO
# ============================================================

MARCADOR_AUSENCIA = "INFORMACAO NAO DISPONIVEL NO TEXTO"


def remover_acentos(texto: str) -> str:
    if not isinstance(texto, str):
        return texto
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def eh_marcador_ausencia(valor: str) -> bool:
    return isinstance(valor, str) and valor.strip().upper() == MARCADOR_AUSENCIA


def normalizar_valor(valor):
    if isinstance(valor, str):
        if eh_marcador_ausencia(valor):
            return MARCADOR_AUSENCIA
        v = valor.replace("_", " ").upper()
        v = remover_acentos(v)
        v = re.sub(r"\s+", " ", v).strip()
        return v
    if isinstance(valor, list):
        return [normalizar_valor(item) for item in valor]
    return valor


# ============================================================
# 2. CORREÇÃO DE ESCALA GLOBAL
# ============================================================

PAISES = {
    "BRASIL", "ARGENTINA", "CHILE", "COLOMBIA", "MEXICO", "PERU", "URUGUAI",
    "PARAGUAI", "BOLIVIA", "EQUADOR", "VENEZUELA", "GUIANA", "SURINAME",
    "ESPANHA", "PORTUGAL", "FRANCA", "FRANCIA", "ALEMANHA", "ITALIA",
    "REINO UNIDO", "GRAN BRETANHA", "GRA BRETANHA", "IRLANDA",
    "ESTADOS UNIDOS", "EUA", "CANADA",
    "CHINA", "JAPAO", "INDIA", "RUSSIA", "RUSIA",
    "AUSTRALIA", "NOVA ZELANDIA",
    "CUBA", "REPUBLICA DOMINICANA", "HAITI", "COSTA RICA", "PANAMA",
    "GUATEMALA", "HONDURAS", "EL SALVADOR", "NICARAGUA",
    "CATAR", "QATAR", "TURQUIA", "MARROCOS", "EGITO",
    "MOCAMBIQUE", "ANGOLA", "AFRICA DO SUL",
    "FILIPINAS", "COREIA DO SUL", "COREIA DO NORTE",
    "HUNGRIA", "POLONIA", "REPUBLICA TCHECA", "ROMENIA",
    "SUECIA", "NORUEGA", "FINLANDIA", "DINAMARCA",
    "SUICA", "AUSTRIA", "BELGICA", "HOLANDA", "PAISES BAIXOS",
    "UCRANIA", "ISRAEL", "IRA", "IRAQUE",
}

CONTINENTES_E_REGIOES_GLOBAIS = {
    "AFRICA", "EUROPA", "ASIA", "OCEANIA", "AMERICAS",
    "EURASIA", "AFRIKA",
    "SUL GLOBAL", "SUR GLOBAL", "NORTE GLOBAL",
    "MUNDO", "MUNDIAL", "PLANETA", "PLANETA TERRA",
    "NIVEL MUNDIAL", "ESCALA GLOBAL", "ESCALA MUNDIAL",
    "PAISES EM DESENVOLVIMENTO", "PAISES DESENVOLVIDOS",
}

REGIOES_CONTINENTAIS = {
    "AMERICA LATINA", "AMERICA DO SUL", "AMERICA CENTRAL",
    "AMERICA DO NORTE", "SUDAMERICA", "LATINOAMERICA",
    "CARIBE", "AMERICA LATINA E CARIBE",
    "EUROPA OCIDENTAL", "EUROPA ORIENTAL",
    "ASIA ORIENTAL", "SUDESTE ASIATICO",
    "AFRICA SUBSAARIANA", "NORTE DE AFRICA",
    "ORIENTE MEDIO", "MEDIO ORIENTE",
}


def corrigir_escala_global(escala: str, recorte: str) -> tuple[str, str | None]:
    if escala.upper().strip() != "GLOBAL":
        return escala, None

    recorte_norm = recorte.upper().strip()
    if recorte_norm in ("NAO SE APLICA", "N/A", "", MARCADOR_AUSENCIA):
        return "GLOBAL", None

    continentes   = [t for t in CONTINENTES_E_REGIOES_GLOBAIS  if t in recorte_norm]
    regioes_cont  = [t for t in REGIOES_CONTINENTAIS            if t in recorte_norm]
    paises        = [p for p in PAISES                          if p in recorte_norm]

    if continentes:
        return "GLOBAL", None
    if len(regioes_cont) >= 2:
        return "GLOBAL", None
    if len(paises) == 1 and not regioes_cont:
        return "NACIONAL", f"Recorte contem apenas 1 pais ({paises[0]}). Corrigido de GLOBAL para NACIONAL."
    if 2 <= len(paises) <= 3 and not regioes_cont:
        return "MULTINACIONAL", f"Recorte contem {len(paises)} paises ({', '.join(paises)}). Corrigido de GLOBAL para MULTINACIONAL."
    if len(paises) >= 4:
        return "GLOBAL", None
    if len(regioes_cont) == 1 and not paises:
        return "CONTINENTAL", f"Recorte contem regiao continental ({regioes_cont[0]}). Corrigido de GLOBAL para CONTINENTAL."
    return "GLOBAL", None


# ============================================================
# 3. CORREÇÃO DE TEMPORALIDADE
# ============================================================

_TEMPORALIDADE_VALIDOS = [
    r"^ANOS \d{4}$",
    r"^ANOS \d{4}(,\s*\d{4})* E \d{4}$",
    r"^SECULO [IVXLCDM]+$",
    r"^SECULOS [IVXLCDM]+ E [IVXLCDM]+$",
    r"^SECULOS [IVXLCDM]+(,\s*[IVXLCDM]+)* E [IVXLCDM]+$",
    r"^ESTUDO TEORICO$",
    r"^SEM RECORTE TEMPORAL ESPECIFICO$",
    r"^ANO \d{4}$",
    r"^ANTROPOCENO$",
    r"^HOLOCENO$",
    r"^PLEISTOCENO$",
    r"^QUATERNARIO$",
    r"^INFORMACAO NAO DISPONIVEL NO TEXTO$",
]


def temporalidade_eh_valida(temp: str) -> bool:
    temp_norm = temp.strip().upper()
    return any(re.match(p, temp_norm) for p in _TEMPORALIDADE_VALIDOS)


def tentar_corrigir_temporalidade(temp: str) -> tuple[str, str | None]:
    temp_norm = remover_acentos(temp.strip().upper())

    if temporalidade_eh_valida(temp_norm):
        return temp_norm, None
    if eh_marcador_ausencia(temp_norm):
        return MARCADOR_AUSENCIA, None

    m = re.match(r"^ANO\s+(\d{4})$", temp_norm)
    if m:
        return f"ANO {m.group(1)}", None

    m = re.match(r"^DECADAS?\s+DE\s+(\d{4})", temp_norm)
    if m:
        anos = re.findall(r"\d{4}", temp_norm)
        if len(anos) == 1:
            return f"ANOS {anos[0]}", f"Corrigido de '{temp_norm}' para 'ANOS {anos[0]}'."
        meio = ", ".join(anos[:-1])
        return f"ANOS {meio} E {anos[-1]}", f"Corrigido de '{temp_norm}'."

    if any(x in temp_norm for x in ["ULTIMOS", "ULTIMAS", "RECENTES", "ATUALIDADE", "CONTEMPORANEO"]):
        return "SEM RECORTE TEMPORAL ESPECIFICO", f"Corrigido de '{temp_norm}' (termo vago)."

    m = re.search(r"SECULOS?\s+([IVXLCDM]+)", temp_norm)
    if m:
        matches = re.findall(r"(?:SECULOS?\s+)([IVXLCDM]+(?:\s+E\s+[IVXLCDM]+)?)", temp_norm)
        if matches:
            partes = matches[0]
            if " E " in partes:
                nums = partes.split(" E ")
                return f"SECULOS {nums[0].strip()} E {nums[1].strip()}", f"Corrigido de '{temp_norm}'."
            return f"SECULO {partes.strip()}", f"Corrigido de '{temp_norm}' para 'SECULO {partes.strip()}'."

    m = re.match(r"^(\d{4})\s*[-–A]\s*(\d{4})$", temp_norm)
    if m:
        inicio = (int(m.group(1)) // 10) * 10
        fim    = (int(m.group(2)) // 10) * 10
        if inicio == fim:
            return f"ANOS {inicio}", f"Corrigido de '{temp_norm}'."
        decadas = list(range(inicio, fim + 1, 10))
        if len(decadas) == 2:
            return f"ANOS {decadas[0]} E {decadas[1]}", f"Corrigido de '{temp_norm}'."
        meio = ", ".join(str(d) for d in decadas[:-1])
        return f"ANOS {meio} E {decadas[-1]}", f"Corrigido de '{temp_norm}'."

    anos = re.findall(r"\b(1[0-9]{3}|20[0-9]{2})\b", temp_norm)
    if anos:
        if len(anos) == 1:
            return f"ANO {anos[0]}", f"Corrigido de '{temp_norm}' para 'ANO {anos[0]}'."
        decadas = sorted(set((int(a) // 10) * 10 for a in anos))
        if len(decadas) == 1:
            return f"ANOS {decadas[0]}", f"Corrigido de '{temp_norm}'."
        meio = ", ".join(str(d) for d in decadas[:-1])
        return f"ANOS {meio} E {decadas[-1]}", f"Corrigido de '{temp_norm}'."

    return temp_norm, f"NAO CORRIGIDO AUTOMATICAMENTE: '{temp_norm}'."


# ============================================================
# 4. PÓS-PROCESSAMENTO DE UM RESUMO
# ============================================================

def _campo_area(se: dict) -> tuple[str, str]:
    if "area_estudo" in se:
        return "area_estudo", se["area_estudo"]
    if "area_geografia" in se:
        return "area_geografia", se["area_geografia"]
    return "area_estudo", ""


def pos_processar_resumo(data: dict) -> tuple[dict, list]:
    correcoes: list[dict] = []
    se = data.get("sintese_estruturada", {})

    nome_area, _ = _campo_area(se)

    campos_texto = [
        "classificacao_do_texto", nome_area, "espacialidade_escala",
        "espacialidade_recorte", "temporalidade", "objetivo", "metodologia",
        "abordagem_teorica", "abordagem_teorica_feminista", "resultados", "conclusao",
    ]
    campos_lista = [
        "objeto_de_estudo_fenomenos", "objeto_de_estudo_conceitos",
        "objeto_de_estudo_grupos_sociais",
    ]

    for campo in campos_texto:
        if campo in se:
            orig = se[campo]
            norm = normalizar_valor(orig)
            if norm != orig:
                correcoes.append({"campo": f"sintese_estruturada.{campo}", "tipo": "normalizacao", "antes": orig, "depois": norm})
                se[campo] = norm

    for campo in campos_lista:
        if campo in se:
            orig = se[campo]
            norm = normalizar_valor(orig)
            if norm != orig:
                correcoes.append({"campo": f"sintese_estruturada.{campo}", "tipo": "normalizacao_lista", "antes": orig, "depois": norm})
                se[campo] = norm

    if "palavras_chave_centrais" in data:
        orig = data["palavras_chave_centrais"]
        norm = normalizar_valor(orig)
        if norm != orig:
            correcoes.append({"campo": "palavras_chave_centrais", "tipo": "normalizacao_lista", "antes": orig, "depois": norm})
            data["palavras_chave_centrais"] = norm

    if "resumo_textual" in data:
        orig = data["resumo_textual"]
        norm = normalizar_valor(orig)
        if norm != orig:
            correcoes.append({"campo": "resumo_textual", "tipo": "normalizacao", "antes": orig[:80] + "...", "depois": norm[:80] + "..."})
            data["resumo_textual"] = norm

    # Correção escala GLOBAL
    escala, recorte = se.get("espacialidade_escala", ""), se.get("espacialidade_recorte", "")
    escala_corr, motivo_e = corrigir_escala_global(escala, recorte)
    if motivo_e:
        correcoes.append({"campo": "sintese_estruturada.espacialidade_escala", "tipo": "correcao_escala", "antes": escala, "depois": escala_corr, "motivo": motivo_e})
        se["espacialidade_escala"] = escala_corr

    # Correção temporalidade
    temp = se.get("temporalidade", "")
    temp_corr, motivo_t = tentar_corrigir_temporalidade(temp)
    if motivo_t:
        correcoes.append({"campo": "sintese_estruturada.temporalidade", "tipo": "correcao_temporalidade", "antes": temp, "depois": temp_corr, "motivo": motivo_t})
        se["temporalidade"] = temp_corr

    # Validação area_estudo
    nome_area, area = _campo_area(se)
    areas_validas = ["HUMANA", "FISICA", "HUMANA E FISICA"]
    if area and not eh_marcador_ausencia(area) and area not in areas_validas:
        if "HUMAN" in area and "FISIC" in area:
            se[nome_area] = "HUMANA E FISICA"
            correcoes.append({"campo": f"sintese_estruturada.{nome_area}", "tipo": "correcao_area", "antes": area, "depois": "HUMANA E FISICA"})
        elif "HUMAN" in area:
            se[nome_area] = "HUMANA"
            correcoes.append({"campo": f"sintese_estruturada.{nome_area}", "tipo": "correcao_area", "antes": area, "depois": "HUMANA"})
        elif "FISIC" in area:
            se[nome_area] = "FISICA"
            correcoes.append({"campo": f"sintese_estruturada.{nome_area}", "tipo": "correcao_area", "antes": area, "depois": "FISICA"})
        else:
            correcoes.append({"campo": f"sintese_estruturada.{nome_area}", "tipo": "valor_invalido", "antes": area, "depois": area, "motivo": f"Valor '{area}' nao reconhecido."})

    # Validação escala final
    escala_final = se.get("espacialidade_escala", "")
    escalas_validas = {"LOCAL", "MUNICIPAL", "ESTADUAL", "REGIONAL", "NACIONAL", "MULTINACIONAL", "CONTINENTAL", "GLOBAL", "TEORICO"}
    if escala_final and not eh_marcador_ausencia(escala_final) and escala_final not in escalas_validas:
        correcoes.append({"campo": "sintese_estruturada.espacialidade_escala", "tipo": "valor_invalido", "antes": escala_final, "depois": escala_final, "motivo": f"'{escala_final}' nao esta na lista de escalas validas."})

    # Validação palavras-chave (12-15)
    pc = data.get("palavras_chave_centrais", [])
    if isinstance(pc, list):
        if len(pc) < 12:
            correcoes.append({"campo": "palavras_chave_centrais", "tipo": "alerta_quantidade", "motivo": f"Apenas {len(pc)} palavras-chave (esperado: 12-15)."})
        elif len(pc) > 15:
            data["palavras_chave_centrais"] = pc[:15]
            correcoes.append({"campo": "palavras_chave_centrais", "tipo": "truncamento", "antes": f"{len(pc)} itens", "depois": "15 itens (truncado ao maximo)"})

    # Validação resumo_textual (160-210 palavras)
    rt = data.get("resumo_textual", "")
    if isinstance(rt, str):
        n = len(rt.split())
        if n < 120:
            correcoes.append({"campo": "resumo_textual", "tipo": "alerta_tamanho", "motivo": f"Resumo com apenas {n} palavras (esperado: 160-210)."})
        elif n > 230:
            correcoes.append({"campo": "resumo_textual", "tipo": "alerta_tamanho", "motivo": f"Resumo com {n} palavras (esperado: 160-210)."})

    data["sintese_estruturada"] = se
    return data, correcoes


# ============================================================
# 5. PROCESSAMENTO EM LOTE E ARQUIVO ÚNICO
# ============================================================

def processar_diretorio(input_dir: str, output_dir: str, sufixo: str = ".json") -> dict:
    """Processa todos os resumos de um diretório (busca recursiva)."""
    input_path  = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    arquivos = sorted(
        p for p in input_path.rglob(f"*{sufixo}")
        if "relatorio" not in p.name.lower() and "pos_processamento" not in p.name.lower()
    )
    print(f"Encontrados {len(arquivos)} resumos para pós-processar.")

    relatorio = {
        "data_execucao": datetime.now().isoformat(),
        "versao_prompt": _VERSAO_POS,
        "total_arquivos": len(arquivos),
        "total_com_correcoes": 0,
        "total_sem_correcoes": 0,
        "contagem_por_tipo": Counter(),
        "correcoes_escala": [],
        "correcoes_temporalidade": [],
        "alertas": [],
        "detalhes": [],
    }

    for i, arq in enumerate(arquivos, 1):
        rel     = arq.relative_to(input_path)
        destino = output_path / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        nome = str(rel)

        try:
            with open(arq, encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            relatorio["alertas"].append({"arquivo": nome, "erro": f"Falha ao ler JSON: {exc}"})
            continue

        data_corr, correcoes = pos_processar_resumo(data)
        data_corr["_pos_processamento"] = {
            "versao": _VERSAO_POS,
            "data": datetime.now().strftime("%Y-%m-%d"),
            "total_correcoes": len(correcoes),
        }

        with open(destino, "w", encoding="utf-8") as f:
            json.dump(data_corr, f, ensure_ascii=False, indent=2)

        if correcoes:
            relatorio["total_com_correcoes"] += 1
            for c in correcoes:
                relatorio["contagem_por_tipo"][c["tipo"]] += 1
                if c["tipo"] == "correcao_escala":
                    relatorio["correcoes_escala"].append({"arquivo": nome, **c})
                elif c["tipo"] == "correcao_temporalidade":
                    relatorio["correcoes_temporalidade"].append({"arquivo": nome, **c})
                elif "alerta" in c["tipo"] or "invalido" in c["tipo"]:
                    relatorio["alertas"].append({"arquivo": nome, **c})
        else:
            relatorio["total_sem_correcoes"] += 1

        relatorio["detalhes"].append({"arquivo": nome, "n_correcoes": len(correcoes), "tipos": [c["tipo"] for c in correcoes]})

        if i % 100 == 0:
            print(f"  Processados {i}/{len(arquivos)}...")

    relatorio["contagem_por_tipo"] = dict(relatorio["contagem_por_tipo"])

    relatorio_path = output_path / "pos_processamento_relatorio.json"
    with open(relatorio_path, "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)

    print(f"\nConcluído!")
    print(f"  Total processados : {relatorio['total_arquivos']}")
    print(f"  Com correções     : {relatorio['total_com_correcoes']}")
    print(f"  Sem correções     : {relatorio['total_sem_correcoes']}")
    print(f"  Correções por tipo: {relatorio['contagem_por_tipo']}")
    print(f"  Relatório salvo   : {relatorio_path}")
    return relatorio


def processar_arquivo_unico(input_file: str, output_dir: str) -> tuple[dict, list]:
    """Processa um único arquivo de resumo."""
    os.makedirs(output_dir, exist_ok=True)

    with open(input_file, encoding="utf-8") as f:
        data = json.load(f)

    data_corr, correcoes = pos_processar_resumo(data)
    data_corr["_pos_processamento"] = {
        "versao": _VERSAO_POS,
        "data": datetime.now().strftime("%Y-%m-%d"),
        "total_correcoes": len(correcoes),
    }

    nome        = os.path.basename(input_file)
    output_path = os.path.join(output_dir, nome)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data_corr, f, ensure_ascii=False, indent=2)

    print(f"Processado: {nome}")
    print(f"  Correções: {len(correcoes)}")
    for c in correcoes:
        print(f"    [{c['tipo']}] {c['campo']}: {c.get('motivo', str(c.get('antes', '')) + ' -> ' + str(c.get('depois', '')))}")

    return data_corr, correcoes


# ============================================================
# 6. LEITURA DE CONFIGURAÇÃO
# ============================================================

def _ler_self_config() -> dict:
    """Lê pos_processamento_vzs_v9.config e retorna valores como dict."""
    defaults: dict = {}
    if not _SELF_CONFIG.exists():
        return defaults
    p = configparser.ConfigParser(inline_comment_prefixes=("#",))
    p.read(_SELF_CONFIG, encoding="utf-8")
    sec = p["directories"] if "directories" in p else {}
    for chave in ("input_dir", "output_dir", "input_file"):
        if sec.get(chave, "").strip():
            defaults[chave] = sec[chave].strip()
    sec = p["processing"] if "processing" in p else {}
    if sec.get("sufixo", "").strip():
        defaults["sufixo"] = sec["sufixo"].strip()
    return defaults


def _ler_dir_saida_final(config_path: Path) -> str:
    """Lê dir_saida_final de um pipeline_vzs_v9*.config."""
    p = configparser.ConfigParser(inline_comment_prefixes=("#",))
    p.read(config_path, encoding="utf-8")
    sec = p["directories"] if "directories" in p else {}
    valor = sec.get("dir_saida_final", "").strip()
    if not valor:
        raise ValueError(
            f"'dir_saida_final' não encontrado em [{config_path.name}].\n"
            f"Verifique a seção [directories] do arquivo de configuração."
        )
    return valor


# ============================================================
# 7. CLI
# ============================================================

def _parse_args(cfg: dict) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Pós-processamento VZS v9 — lê caminhos do pos_processamento_vzs_v9.config",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--input_dir",  type=str, default=cfg.get("input_dir"),  help="Diretório com os JSONs do pipeline VZS v9")
    ap.add_argument("--output_dir", type=str, default=cfg.get("output_dir"), help="Diretório de saída (default: input_dir + '_pos')")
    ap.add_argument("--input_file", type=str, default=cfg.get("input_file"), help="Processa um único arquivo JSON em vez do diretório inteiro")
    ap.add_argument("--sufixo",     type=str, default=cfg.get("sufixo", ".json"), help="Sufixo dos arquivos a processar (default: .json)")
    ap.add_argument(
        "--pipeline-config", type=Path, default=None, metavar="CONFIG",
        help="Lê input_dir de dir_saida_final de um pipeline_vzs_v9*.config. Sobrepõe --input_dir.",
    )
    return ap.parse_args()


def main() -> None:
    cfg  = _ler_self_config()
    args = _parse_args(cfg)

    # Modo arquivo único
    if args.input_file:
        if not args.output_dir:
            print("[ERRO] --output_dir é obrigatório no modo --input_file.")
            sys.exit(1)
        processar_arquivo_unico(args.input_file, args.output_dir)
        return

    # Resolver input_dir
    if args.pipeline_config:
        pipeline_cfg = Path(args.pipeline_config)
        if not pipeline_cfg.exists():
            print(f"[ERRO] Pipeline config não encontrado: {pipeline_cfg}")
            sys.exit(1)
        input_dir = _ler_dir_saida_final(pipeline_cfg)
    elif args.input_dir:
        input_dir = args.input_dir
    else:
        print(
            "[ERRO] Nenhum input_dir definido.\n"
            f"       Configure input_dir em {_SELF_CONFIG.name} ou use --input_dir / --pipeline-config."
        )
        sys.exit(1)

    output_dir   = args.output_dir or (input_dir.rstrip("/\\") + "_pos")
    config_label = args.pipeline_config or _SELF_CONFIG.name

    print(f"Config  : {config_label}")
    print(f"Entrada : {input_dir}")
    print(f"Saída   : {output_dir}")
    print()

    processar_diretorio(input_dir, output_dir, args.sufixo)


if __name__ == "__main__":
    main()
