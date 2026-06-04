# Relatório de Previsão de Tempos — Pipeline V9

**Gerado em:** 2026-06-02 10:34  
**Fonte de medição:** `relatorio_final_vzs_v9.json` (amostra real)  
**Fonte de tokens:** `relatorio_tokens_v9.md` (Qwen3-14B-FP8 tokenizer)  

---

## Medição Real (Amostra de Referência)

| Métrica | Valor |
|---|---|
| Artigos processados (filtro) | 517 |
| Artigos válidos extraídos | 428 (82.8%) |
| Artigos rejeitados pelo filtro | 89 (17.2%) |
| Tempo total medido | 3731.7 s (1.04 h) |
| Throughput real | **499 artigos/h** (pipeline completo) |
| Tempo médio por artigo | 7.2 s |
| max_concurrent configurado | 16 |

> A medida inclui filtro + extração (4 prompts paralelos A+B+C → D) + normalização.
> Mediana de tokens na amostra estimada em ~8,830 tok (mediana global do dataset).

---

## Projeção para o Dataset Completo

**Dataset total:** 41,602 artigos · **Já processados:** 428 · **Restantes:** 41,174

### Projeção linear (taxa medida, max_concurrent=16)

| Escopo | Artigos | Tempo estimado | Término estimado |
|---|---:|---:|---|
| Restantes a processar | 41,174 | **82.6 h** (3.4 dias) | 2026-06-05 21:07 |
| Dataset completo (referência) | 41,602 | 83.4 h (3.5 dias) | — |
| Artigos válidos estimados | ~34,086 | — | — |

---

## Previsão por País

Tempo ajustado pela mediana de tokens de cada país em relação à mediana global (8,830 tok).  
Artigos com tokens muito acima do budget (@32.768) serão truncados via estratégia 60/40.

| País | Artigos | Válidos est. | Fator tokens | Tempo est. (h) | Tempo est. (dias) |
|---|---:|---:|---:|---:|---:|
| Argentina | 2,293 | 1,898 | ×1.04 | 4.8 | 0.2 |
| Brasil | 30,884 | 25,567 | ×0.96 | 59.4 | 2.5 |
| Chile ⚠️ | 1,932 | 1,599 | ×1.26 | 4.9 | 0.2 |
| Espanha | 4,138 | 3,426 | ×1.47 | 12.2 | 0.5 |
| México | 1,052 | 871 | ×0.72 | 1.5 | 0.1 |
| Portugal | 1,303 | 1,079 | ×0.96 | 2.5 | 0.1 |
| **Total** | **41,602** | **34,440** | — | **85.3** | **3.6** |

> ⚠️ **Chile** tem 63 arquivos que são volumes inteiros de revistas (>150.000 tokens cada).  
> Esses serão truncados para o budget do prompt — qualidade reduzida, mas sem crash.

---

## Cenários por max_concurrent

A relação entre concorrência e throughput é **sub-linear** (limitada por memória de ativação  
e scheduling do vLLM). Fatores estimados baseados em comportamento típico de LLMs servidos.

| max_concurrent | Fator de escala | Throughput est. (art/h) | Tempo restante (h) | Tempo restante (dias) |
|---:|---:|---:|---:|---:|
| 8 | ×0.50 | 249 | 165.1 | 6.9 |
| 16 | ×1.00 | 499 | 82.6 | 3.4 |
| 24 | ×1.39 | 693 | 59.4 | 2.5 |
| 32 | ×1.72 | 860 | 47.9 | 2.0 |

> **Recomendação:** `max_concurrent=16` é o ponto atual calibrado para o Qwen3-14B-FP8 na GPU disponível.
> Aumentar para 24 pode ganhar ~28% de throughput, mas requer testes de estabilidade de memória.

---

## Estimativa de Custo por Etapa

Baseado na proporção medida na amostra (filtro ≈ 15% do tempo total, extração ≈ 85%).

| Etapa | Prompts | Tempo est. total (h) | % do tempo |
|---|---|---:|---:|
| Filtro | 1 (FILTRO) | 12.4 | 15% |
| Extração paralela | A + B + C (paralelo) | 45.4 | 55% |
| Resumo grounded | D (sequencial) | 24.8 | 30% |
| **Total** | **5 prompts/artigo** | **82.6** | **100%** |

---

## Notas e Limitações

1. **Amostra de calibração:** 517 artigos — representatividade depende da composição da amostra.
2. **Variação de tempo por artigo** é alta: artigos curtos (<2.000 tok) processam em ~2s; artigos longos (>20.000 tok) podem levar >30s.
3. **Chile:** mediana de tokens alta (11.135) e outliers extremos (até 340.000 tok) elevam o tempo médio real acima da projeção linear.
4. **Reinicializações do vLLM** não estão contabilizadas. O `health_check_timeout=1800s` protege contra crashes, mas cada restart adiciona ~21 min de downtime.
5. **Taxa de rejeição** (17.2%) pode variar por país/revista — artigos editoriais, resenhas e índices são mais frequentes em alguns periódicos.