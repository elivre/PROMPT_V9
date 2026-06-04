# Segfault no Tokenizador — Textos Gigantes no Dataset

**Data:** 2026-06-02  
**Pipeline:** `pipeline_vzs_v9.py` · v9-1.0  
**Status:** Corrigido em `truncar_para_prompt()`

---

## 1. Sintoma Observado

```
Etapa 1 · filtro: 20%|█████▉ | 8300/41602 [2:22:24<11:46:41]  válidos=7045
Segmentation fault (core dumped)
```

O processo Python termina abruptamente após 2h22 de execução, no meio da etapa de filtro, sem lançar nenhuma exceção capturável. O progresso até então (8.300 artigos) é preservado nos checkpoints do filtro (`arquivos_validos.txt` e `rejeicoes.jsonl`), mas a execução precisa ser reiniciada.

---

## 2. Causa Raiz

### 2.1 Textos com centenas de milhares de tokens no dataset

O dataset contém arquivos que não são artigos individuais, mas **volumes inteiros de periódicos** digitalizados como um único JSON. Os maiores casos identificados:

| Arquivo | Tamanho em disco | Tokens estimados |
|---|---:|---:|
| `Brasil/Ciência Geográfica/cienciageografica_4203_grobid.json` | 2,2 MB | ~340.000 |
| `Brasil/Ciência Geográfica/cienciageografica_4231_grobid.json` | 995 KB | ~170.000 |
| `Brasil/Revista Continentes/continentes_293_grobid.json` | 923 KB | ~155.000 |
| `Chile/Revista_Tomo_Lxvi_Lxvii_N_70_71/MC0067823_grobid.json` | 1,3 MB | ~340.000 |
| + 61 outros volumes do Chile | > 150 KB | > 150.000 cada |

Esses arquivos existem porque o processo de download/extração não separou artigos individuais — empacotou edições inteiras da revista num único arquivo.

### 2.2 Por que o segfault acontece

A função `truncar_para_prompt()` chama `tokenizer.encode(texto)` **sem limitar o tamanho do texto de entrada**:

```python
# Código ANTES da correção
tokens = tokenizer.encode(texto)   # ← ponto do crash
if len(tokens) <= budget:
    return texto
```

O tokenizador HuggingFace usa um backend em **Rust** (`tokenizers` library). Ao receber um texto de 1,3 milhão de caracteres (~340.000 tokens), o backend Rust tenta alocar o buffer interno proporcional ao texto. Esse comportamento causa:

1. **Alocação de memória massiva** — tokenizar 340.000 tokens requer vários GB de RAM intermediária para pré-tokenização, alinhamento e encoding BPE.
2. **Segmentation fault** — quando a alocação falha ou quando o processo estoura os limites de memória virtual, o processo é terminado com `SIGSEGV`. O Rust não propaga isso como exceção Python — o processo inteiro morre.

**Por que Python não captura:** `SIGSEGV` é um sinal do sistema operacional, não uma exceção Python. Não é possível capturá-lo com `try/except`. O processo simplesmente termina.

### 2.3 Por que o crash ocorreu no artigo ~8.300

O filtro processa arquivos em **ordem alfabética**. O dataset começa por `Argentina/` e depois `Brasil/`. Dentro de `Brasil/`, a pasta `Ciência Geográfica/` aparece cedo na ordenação e contém os dois maiores arquivos do Brasil. Com 30.884 artigos do Brasil no total, e o crash ocorrendo em ~8.300 do total de 41.602, o ponto do crash cai exatamente no intervalo esperado para esse subdiretório.

### 2.4 Agravante: `tokenizer.model_max_length` desabilitado

O pipeline desabilita o limite interno do tokenizador para suprimir avisos em artigos longos normais:

```python
tokenizer.model_max_length = int(1e30)  # desativa warning
```

Esse ajuste remove a única proteção embutida do HuggingFace que poderia truncar o texto antes do encoding.

---

## 3. Solução Implementada

### 3.1 Pré-truncação por caracteres antes de `tokenizer.encode()`

Adicionado em `truncar_para_prompt()` em `pipeline_vzs_v9.py`:

```python
# Pré-truncação por caracteres (60/40) antes de chamar tokenizer.encode().
# Evita segfault do tokenizador Rust em textos com centenas de milhares de tokens
# (ex: volumes inteiros de revistas do Chile com >300.000 tokens / 1,3 MB).
# Fator conservador de 5 chars/token garante que o budget de tokens não é excedido.
MAX_CHARS = budget * 5
if len(texto) > MAX_CHARS:
    n_chars_inicio = int(MAX_CHARS * 0.6)
    n_chars_fim    = MAX_CHARS - n_chars_inicio
    texto = texto[:n_chars_inicio] + texto[-n_chars_fim:]
tokens = tokenizer.encode(texto)
```

**Por que funciona:**

- Com `budget ≈ 31.000 tokens` (Prompt C, o maior), `MAX_CHARS = 155.000 chars`
- Um texto de 1,3 M chars é reduzido para 155.000 chars antes do encoding
- 155.000 chars ÷ 3 chars/token ≈ 52.000 tokens — o tokenizador processa sem problema
- O 60/40 em nível de tokens (já existente) aplica o corte final preciso

**Por que o fator 5 é seguro:**

O tokenizador Qwen3 gera em média 3–4 chars por token para textos em português/espanhol. O fator 5 é o pior caso (textos com muitos caracteres ASCII curtos, números, etc.). Garante que `tokenizer.encode()` nunca recebe mais de `budget × 5 / 3 ≈ budget × 1,67` tokens — muito acima do threshold de crash e ainda dentro de limites seguros de RAM.

**Duplo 60/40 (char → token):**

A pré-truncação por chars já aplica a estratégia 60/40, preservando início e fim do texto. O corte por tokens depois é um refinamento dentro de um texto já razoável. O resultado prático é idêntico ao 60/40 por tokens para todos os artigos que excediam o budget.

### 3.2 O que NÃO foi alterado

- A lógica de extração e os prompts permanecem idênticos
- Artigos dentro do budget normal não são afetados (a pré-truncação só atua se `len(texto) > budget * 5`)
- Os checkpoints do filtro são preservados — a execução pode ser retomada do ponto de interrupção

---

## 4. Impacto nos Artigos Afetados

Os ~65 arquivos gigantes (>150.000 tokens) serão processados com texto truncado via 60/40:

- **Volumes inteiros de revistas (Chile):** serão classificados como artigo científico ou não com base na introdução e parte final do volume. A classificação pode ser incorreta para volumes heterogêneos. **Recomendação:** filtrar manualmente ou remover esses arquivos do dataset antes da extração.
- **Artigos outliers do Brasil:** arquivos como `cienciageografica_4203` provavelmente são artigos muito longos ou PDFs mal extraídos pelo Grobid. O 60/40 preserva início e conclusão, que são as partes mais informativas para o pipeline.

---

## 5. Prevenção Futura

### 5.1 Filtro pré-processamento por tamanho de arquivo

Adicionar ao pré-processamento ou ao início do pipeline um filtro que identifica e isola arquivos gigantes antes da tokenização:

```bash
# Listar arquivos acima de 500 KB (provável volume inteiro ou PDF malformado)
find /caminho/dataset -name "*.json" -size +500k | sort -k5 -rn
```

### 5.2 Separar volumes do Chile

Os 63+ arquivos `Revista_Tomo_*` e `Revista_Ano_*` do Chile são volumes inteiros. Opções:
- **Excluir** do dataset de extração (já passam pelo filtro, que provavelmente os rejeita como "não artigo científico")
- **Pré-processar** com um splitter de artigos antes de incluir no dataset

### 5.3 Log de arquivos gigantes na inicialização

Adicionar ao início do `_main_async()` um scan dos arquivos que excedem o limite de caracteres, emitindo um aviso antes de iniciar o processamento:

```python
LIMITE_CHARS = 500_000
gigantes = [a for a in arquivos if a.stat().st_size > LIMITE_CHARS]
if gigantes:
    logger.warning(f"{len(gigantes)} arquivos gigantes (>{LIMITE_CHARS//1000}KB) serão truncados: "
                   f"{[a.name for a in gigantes[:5]]}...")
```

---

## 6. Resumo

| Item | Detalhe |
|---|---|
| **Sintoma** | `Segmentation fault (core dumped)` após ~2h22 de execução |
| **Artigo** | ~8.300 de 41.602 (20%), durante etapa de filtro |
| **Causa imediata** | `tokenizer.encode()` chamado com texto de 1,3 M chars / ~340.000 tokens |
| **Causa estrutural** | Dataset contém volumes inteiros de revistas como arquivos únicos |
| **Por que não capturável** | `SIGSEGV` do backend Rust — não é exceção Python |
| **Correção** | Pré-truncação por caracteres (60/40, fator 5) antes do `tokenizer.encode()` |
| **Arquivo alterado** | `pipeline_vzs_v9.py` — função `truncar_para_prompt()` |
| **Impacto da correção** | Zero em artigos normais; truncamento 60/40 nos ~65 arquivos gigantes |
| **Dados preservados** | Checkpoints do filtro intactos — execução retomada do artigo 8.301 |
