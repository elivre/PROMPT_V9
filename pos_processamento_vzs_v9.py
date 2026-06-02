#!/usr/bin/env python3
"""
pos_processamento_vzs.py
========================
Pós-processamento para saídas do pipeline VZS (Vários Zero-Shot).

Lê os caminhos de entrada/saída diretamente do pipeline_vzs.config
(ou de qualquer config VZS passado via --config), sem precisar
repetir caminhos manualmente.

Toda a lógica de correção vem de pos_processamento_v8.py sem duplicação:
  - Normalização: CAIXA ALTA, sem acento, sem underscore
  - Correção de escala GLOBAL incorreta (baseada no recorte)
  - Correção de temporalidade (formatos inválidos → padrão V8)
  - Correção de area_estudo (variantes → HUMANA / FISICA / HUMANA E FISICA)
  - Validação de palavras-chave (12-15 termos; trunca se > 15)
  - Validação de resumo_textual (alerta se < 120 ou > 230 palavras)

Caminhos padrão (lidos do config):
  input_dir  = dir_saida_final      (ex: resumos_vzs_final)
  output_dir = dir_saida_final_pos  (sufixo _pos adicionado automaticamente)

Uso:
  # Usa pipeline_vzs.config (produção — Qwen3-14B-FP8)
  python pos_processamento_vzs.py

  # Usa config de outro modelo
  python pos_processamento_vzs.py --config pipeline_vzs_32b_awq.config
  python pos_processamento_vzs.py --config pipeline_vzs_27b_nvfp4.config

  # Sobrescreve output_dir manualmente
  python pos_processamento_vzs.py --output_dir /caminho/customizado

  # Arquivo único
  python pos_processamento_vzs.py --input_file /caminho/resumo.json --output_dir /saida
"""

import argparse
import configparser
import sys
from pathlib import Path

# --- Importa lógica de correção do V8 sem duplicar código ---
_V8_DIR = Path(__file__).parent.parent / "extrator_resumo_artigo_v8"
sys.path.insert(0, str(_V8_DIR))
from pos_processamento_v8 import processar_diretorio, processar_arquivo_unico  # noqa: E402

# Config próprio (pos_processamento_vzs.config) — lido como padrão
_SELF_CONFIG = Path(__file__).parent / "pos_processamento_vzs.config"
# Config de pipeline VZS — usado quando --pipeline-config é passado
_DEFAULT_PIPELINE_CONFIG = Path(__file__).parent / "pipeline_vzs.config"


def _ler_self_config() -> dict:
    """Lê pos_processamento_vzs.config e retorna valores como dict.
    Retorna {} se o arquivo não existe — CLI continua funcionando normalmente."""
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
    """Lê dir_saida_final de um pipeline_vzs*.config."""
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


def _parse_args(cfg: dict) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Pós-processamento VZS — lê caminhos do pos_processamento_vzs.config",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument(
        "--input_dir", type=str, default=cfg.get("input_dir"),
        help="Diretório com os JSONs do pipeline VZS",
    )
    ap.add_argument(
        "--output_dir", type=str, default=cfg.get("output_dir"),
        help="Diretório de saída (default: input_dir + '_pos')",
    )
    ap.add_argument(
        "--input_file", type=str, default=cfg.get("input_file"),
        help="Processa um único arquivo JSON em vez do diretório inteiro",
    )
    ap.add_argument(
        "--sufixo", type=str, default=cfg.get("sufixo", ".json"),
        help="Sufixo dos arquivos a processar (default: .json)",
    )
    ap.add_argument(
        "--pipeline-config", type=Path, default=None,
        metavar="CONFIG",
        help=(
            "Lê input_dir de dir_saida_final de um pipeline_vzs*.config "
            "(ex: pipeline_vzs_32b_awq.config). Sobrepõe --input_dir."
        ),
    )
    return ap.parse_args()


def main() -> None:
    cfg = _ler_self_config()
    args = _parse_args(cfg)

    # --- Modo arquivo único ---
    if args.input_file:
        if not args.output_dir:
            print("[ERRO] --output_dir é obrigatório no modo --input_file.")
            sys.exit(1)
        processar_arquivo_unico(args.input_file, args.output_dir)
        return

    # --- Resolver input_dir ---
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

    # --- Resolver output_dir ---
    output_dir = args.output_dir or (input_dir.rstrip("/").rstrip("\\") + "_pos")

    config_label = args.pipeline_config or _SELF_CONFIG.name
    print(f"Config  : {config_label}")
    print(f"Entrada : {input_dir}")
    print(f"Saída   : {output_dir}")
    print()

    processar_diretorio(input_dir, output_dir, args.sufixo)


if __name__ == "__main__":
    main()
