#!/usr/bin/env bash
# Sobe o servidor vLLM e reinicia automaticamente se ele crashar.
#
# Uso:  bash vllm_serve_loop.sh
#       (Rodar em sessão tmux para ficar em background)

MODELO="/home/nv/DATA/Qwen/Qwen3-14B-FP8"
PORTA=8000
ESPERA_REINICIO=30

MAX_MODEL_LEN=32768

crashes=0

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

while true; do
    VRAM_LIVRE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
    if [ -n "$VRAM_LIVRE" ] && [ "$VRAM_LIVRE" -lt 10000 ]; then
        echo "$(date '+%Y-%m-%d %H:%M:%S') [WARN] VRAM livre insuficiente: ${VRAM_LIVRE} MiB — aguardando 60s antes de iniciar..."
        sleep 60
        continue
    fi

    echo "$(date '+%Y-%m-%d %H:%M:%S') [INFO] Iniciando servidor vLLM (crash #$crashes, max_model_len=$MAX_MODEL_LEN)..."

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
