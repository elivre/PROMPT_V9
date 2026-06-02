#!/usr/bin/env bash
# Serve Qwen3-14B FP8 com vLLM e reinicia automaticamente se crashar.
#
# FP8: quantização on-the-fly pelo vLLM a partir do modelo BF16.
# ~14 GiB de pesos → ~16 GiB livres para KV na RTX 5090 32 GB.
# max_model_len=32768 cobre P99 (22.584 t) — 99,5% dos artigos sem truncamento.
#
# Uso: bash vllm_serve_loop_14b.sh
#      (Rodar em sessão tmux para ficar em background)

MODELO="/home/nv/DATA/Qwen/Qwen3-14B-FP8"
PORTA=8000
ESPERA_REINICIO=30

MAX_MODEL_LEN=32768

crashes=0

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

if [ ! -d "$MODELO" ]; then
    echo "[ERRO] Modelo não encontrado: $MODELO"
    echo "       Baixe o modelo antes de continuar."
    exit 1
fi

while true; do
    VRAM_LIVRE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
    if [ -n "$VRAM_LIVRE" ] && [ "$VRAM_LIVRE" -lt 10000 ]; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] VRAM livre insuficiente: ${VRAM_LIVRE} MiB — aguardando 60s..."
        sleep 60
        continue
    fi

    echo "$(date '+%Y-%m-%d %H:%M:%S') [INFO] Iniciando vLLM 14B FP8 (crash #$crashes, max_model_len=$MAX_MODEL_LEN)..."

    vllm serve "$MODELO" \
        --max-model-len "$MAX_MODEL_LEN" \
        --quantization fp8 \
        --enforce-eager \
        --gpu-memory-utilization 0.95 \
        --language-model-only \
        --attention-backend flashinfer \
        --max-num-seqs 8 \
        --max-num-batched-tokens 512 \
        --generation-config vllm \
        --chat-template-content-format string \
        --port "$PORTA"

    exit_code=$?
    crashes=$((crashes + 1))

    echo ""
    echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] Servidor encerrou (exit=$exit_code, crash total=$crashes)."

    echo "$(date '+%Y-%m-%d %H:%M:%S') [INFO] Limpando processos EngineCore residuais..."
    pkill -TERM -f "VLLM::EngineCor" 2>/dev/null; sleep 8
    pkill -KILL -f "VLLM::EngineCor" 2>/dev/null; sleep 2

    echo "$(date '+%Y-%m-%d %H:%M:%S') [INFO] Reiniciando em ${ESPERA_REINICIO}s..."
    sleep "$ESPERA_REINICIO"
done
