# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

PROMPT_V9 is a multi-prompt NLP pipeline that extracts structured metadata and summaries from Portuguese-language academic geography articles. It uses the **VZS (Vários Zero-Shot)** architecture: five specialized prompts running in parallel and sequence, defined in `IVAN/prompts_v9.json` (v9-1.0).

## Running the Pipeline

### 1. Start the vLLM server (keep running in tmux)
```bash
bash vllm_serve_loop_14b.sh
# Serves Qwen3-14B-FP8 on http://localhost:8000/v1
# Auto-restarts on crash; waits if GPU VRAM < 10 GB free
```

### 2. Run main extraction pipeline
```bash
python pipeline_vzs_v9.py
# Reads paths, model, and generation params from pipeline_vzs_v9.config
# CLI overrides: --max_artigos 10  --reprocessar_erros  --config other.config
```

### 3. Post-process outputs
```bash
python pos_processamento_vzs_v9.py
# Reads input/output paths from pos_processamento_vzs_v9.config
# Single file: python pos_processamento_vzs_v9.py --input_file article.json --output_dir /out
# From pipeline config: python pos_processamento_vzs_v9.py --pipeline-config pipeline_vzs_v9.config
```

### Token analysis report
```bash
python gerar_relatorio_tokens_v9.py
# Tokenizes the full dataset with Qwen3-14B-FP8, measures per-prompt overhead,
# and outputs relatorio_tokens_v9.md with coverage stats by country/journal.
```

### One-time setup
```bash
bash baixar_qwen3_14b_fp8.sh   # Downloads ~14 GB model to /home/nv/DATA/Qwen/Qwen3-14B-FP8
```

## Architecture

### 5-Stage VZS Pipeline

```
FILTRO          → classifies text as scientific article or not (stops non-articles early)
    ↓
A │ B │ C       → three prompts run in PARALLEL
    ↓
D               → grounded summarization (receives A+B+C outputs as anchors)
    ↓
Python          → deterministic normalization (no LLM)
```

**Prompt responsibilities and output budgets (v9-1.0):**
- **PROMPT_A** — 7 factual fields: `area_estudo`, `objetivo`, `metodologia`, `abordagem_teorica`, `abordagem_teorica_feminista`, `resultados`, `conclusao` (750 tokens)
- **PROMPT_B** — 3 spatial/temporal fields: `espacialidade_escala`, `espacialidade_recorte`, `temporalidade` (220 tokens, guided JSON schema via vLLM)
- **PROMPT_C** — 4 concept fields: `objeto_de_estudo_fenomenos`, `objeto_de_estudo_conceitos`, `objeto_de_estudo_grupos_sociais`, `palavras_chave_centrais` (750 tokens) — **prompt crítico** (highest context demand per token analysis)
- **PROMPT_D** — `resumo_textual`: single paragraph 160–210 words in Portuguese; receives A+B+C outputs as grounding (~350 tokens); uses original text only for coherence (400 tokens)
- **Python normalization** — UPPERCASE + remove accents + remove underscores + collapse whitespace; applied deterministically after LLM output

### Key Design Principles

**Inference Level 2** (v9 vs. v8): synonyms allowed; obvious implicit concepts may be inferred when semantically anchored in the text (e.g., detailed discussion of favela infrastructure → include `SEGREGACAO ESPACIAL`). Invention with no textual anchor is prohibited.

**Centralidade vs. Frequência**: `palavras_chave_centrais` selected by centrality to the article's argument, not statistical frequency. Example in prompt: a term appearing 50× that is incidental ranks below a core concept appearing 5×.

**Grounding in Prompt D**: A+B+C structured outputs are the primary source; original text is used only for coherence verification.

**60/40 truncation**: when article text exceeds the context budget, `truncar_para_prompt` keeps the first 60% of tokens (intro/methodology) + last 40% (results/conclusion), discarding the middle.

**Deterministic normalization in Python**: format rules moved out of prompts, freeing ~100+ tokens per prompt.

### Configuration (INI files)

`pipeline_vzs_v9.config` controls all pipeline behavior — input/output paths under `/home/nv/DATA/PROMPT_V9_DATA/`, model name, API endpoint, per-prompt token budgets, `extracao_temperature=0.0` for deterministic output, and `health_check_timeout=1800` (measured Qwen3 restart time).

### Output Schema

Each article produces one JSON file with:
- `classificacao_do_texto`: `"ARTIGO CIENTIFICO"` or rejection label
- `sintese_estruturada`: all A+B+C fields, UPPERCASE, no accents
- `palavras_chave_centrais`: 12–15 terms, UPPERCASE
- `resumo_textual`: 160–210 word paragraph in Portuguese (preserves case/accents)
- `_meta.versao_pipeline`: `"v9-1.0"`
- `_meta.erros_prompts`: per-prompt error list; `_meta._erro_pipeline`: pipeline-level exception

### Post-processing corrections (`pos_processamento_vzs_v9.py`)

Self-contained — no external V8 dependency. Applies:
- Normalization (UPPERCASE, no accents, no underscores)
- `espacialidade_escala` GLOBAL correction based on `espacialidade_recorte`
- Temporality format correction (invalid → standard V8/V9 patterns)
- `area_estudo` variant correction (→ HUMANA / FISICA / HUMANA E FISICA)
- `palavras_chave_centrais` count validation (12–15; truncates if > 15)
- `resumo_textual` length alert (< 120 or > 230 words)
- Outputs `_pos_processamento.versao = "9.0"` in each file + `pos_processamento_relatorio.json`

### Token analysis findings (`relatorio_tokens_v9.md`)

Measured with Qwen3-14B-FP8 tokenizer on 41,602 articles across 6 countries:
- Global median: 8,830 tokens · P90: 15,682 tokens
- Prompt C overhead: 775 tokens (highest among prompts)
- **Recommended `MAX_MODEL_LEN`**: 32,768 covers P90+ without truncation (P50–P75 fit in 16,384)

## Key Files

| File | Role |
|------|------|
| [pipeline_vzs_v9.py](pipeline_vzs_v9.py) | Main async pipeline; orchestrates 5 prompts, 60/40 truncation |
| [pipeline_vzs_v9.config](pipeline_vzs_v9.config) | Runtime configuration (paths under PROMPT_V9_DATA, model, budgets) |
| [pos_processamento_vzs_v9.py](pos_processamento_vzs_v9.py) | Post-processing — self-contained, all correction logic inline |
| [pos_processamento_vzs_v9.config](pos_processamento_vzs_v9.config) | Post-processing paths |
| [IVAN/prompts_v9.json](IVAN/prompts_v9.json) | Prompt specifications v9-1.0 — source of truth |
| [IVAN/Documentação do Prompt V9.md](IVAN/Documentação%20do%20Prompt%20V9.md) | Design rationale and V8→V9 change log |
| [vllm_serve_loop_14b.sh](vllm_serve_loop_14b.sh) | vLLM server with VRAM guard and auto-restart |
| [gerar_relatorio_tokens_v9.py](gerar_relatorio_tokens_v9.py) | Token analysis script — measures prompt overheads + dataset coverage |
| [relatorio_tokens_v9.md](relatorio_tokens_v9.md) | Token analysis report (generated, do not edit manually) |
| [prompts_vzs_v9.json](prompts_vzs_v9.json) | Previous spec (VZS v1.1) — kept as historical reference |

## Infrastructure Requirements

- GPU with ≥ 14 GB VRAM (Qwen3-14B-FP8)
- vLLM serving on `localhost:8000` (OpenAI-compatible API); `MAX_MODEL_LEN=32768` in `vllm_serve_loop_14b.sh` must match `max_model_len` in `pipeline_vzs_v9.config`
- Input dataset: JSON files under `dir_entrada` (default: `/home/nv/DATA/dataset_amostra`)
- Outputs: `/home/nv/DATA/PROMPT_V9_DATA/resumos_vzs_v9_filtro` and `resumos_vzs_v9_final`
