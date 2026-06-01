#!/usr/bin/env bash
# Baixa Qwen3-14B-FP8 (NeuralMagic) para uso com vLLM.
#
# Modelo pré-quantizado em FP8 usando compressed-tensors.
#   ~14 GB em disco (vs ~28 GB do BF16)
#   Serve com: --quantization compressed-tensors
#
# Uso: bash baixar_qwen3_14b_fp8.sh

set -euo pipefail

REPO="Qwen/Qwen3-14B-FP8"
DEST_DIR="/home/nv/DATA/Qwen/Qwen3-14B-FP8"

echo "======================================================="
echo " Qwen3-14B-FP8 (NeuralMagic) — Download"
echo "======================================================="
echo " Repo    : $REPO"
echo " Destino : $DEST_DIR"
echo " Tamanho : ~14 GB"
echo ""

mkdir -p "$DEST_DIR"

echo "[INFO] Iniciando download..."
hf download "$REPO" \
    --local-dir "$DEST_DIR"

echo ""
echo "======================================================="
echo " Download concluído!"
echo "======================================================="
du -sh "$DEST_DIR"
echo ""
echo " Para servir:"
echo "   bash extrator_resumo_artigo_v8/vllm_serve_loop_14b.sh"
