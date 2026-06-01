# Documentação do Prompt V9

## 1. Visão Geral
A versão V9 mantém a arquitetura multi-prompt (VZS) introduzida na V8, mas aborda as limitações de **fidelidade semântica** identificadas na análise qualitativa. A V9 foi projetada especificamente para ambientes onde o `max_model_len` é suficientemente grande (ex: 32768) para evitar truncamento severo dos artigos.

## 2. Principais Mudanças (V8 → V9)

### 2.1. Nível 2 de Inferência (Relaxamento do Conservadorismo)
No V8, a regra *"NÃO inferir conceitos esperáveis mas ausentes"* e *"APENAS termos explícitos"* gerou resumos muito literais, resultando em uma fidelidade qualitativa de apenas 40,8%. A V9 introduz o **Nível 2 de Inferência**:
- **Permite sinonímia:** O modelo pode agrupar ideias e usar termos equivalentes (ex: texto fala de "cidades", resumo pode usar "CENTROS URBANOS").
- **Permite conceitos implícitos óbvios:** Se o texto analisa detalhadamente a infraestrutura de favelas, o modelo pode inferir e incluir "SEGREGACAO ESPACIAL" como conceito.
- **Mantém anti-alucinação:** A inferência é permitida apenas para conceitos semanticamente ancorados no texto, proibindo a invenção de dados ou metodologias.

### 2.2. Centralidade vs. Frequência (Prompt C)
Na V8, termos secundários frequentemente repetidos (ex: "negociação") eram incluídos como palavras-chave, enquanto conceitos centrais que apareciam poucas vezes eram omitidos.
- **V9 introduz o Critério de Centralidade:** O modelo é instruído explicitamente a **não usar a frequência estatística** como proxy para importância.
- **Exemplo incluído no prompt:** *"Artigo sobre 'Segregação Urbana' que menciona 'negociação' 50x → Incluir SEGREGACAO URBANA (central), NEGOCIACAO (secundário, mesmo frequente)"*.

### 2.3. Ajustes de Budget (max_tokens)
- `prompt_a_factual`: Aumentado para 750 tokens para garantir que campos longos (como resultados e conclusão) não sejam cortados.
- `prompt_c_conceitos`: Aumentado para 750 tokens para resolver o problema de palavras-chave vazias (PC_VAZIA) que ocorria quando as listas de conceitos consumiam todo o budget antes de chegar ao último campo.
- `prompt_d_resumo`: Aumentado para 400 tokens para garantir margem segura para resumos de até 210 palavras.

### 2.4. Instrução de Idioma Mantida
A instrução *"responda SEMPRE em portugues brasileiro"* foi mantida após testes demonstrarem que o overhead (apenas ~28 tokens por prompt) é negligenciável e não compensa a complexidade de traduzir via API no pós-processamento.
- **Tradução residual:** Casos raros onde o modelo deixa termos em espanhol (ex: 22% na V8.2) devem ser tratados no script de pós-processamento com tradução offline (Google Translate API ou similar).

## 3. Arquitetura de Execução

O fluxo de execução permanece o mesmo do VZS:
1. **Filtro:** Classifica se é artigo científico.
2. **Paralelismo (A, B, C):** Prompts factuais, espaciais e conceituais rodam simultaneamente.
3. **Grounding (D):** Prompt de resumo textual aguarda A+B+C e os utiliza como âncora.
4. **Pós-processamento Python:** Regras determinísticas de formatação (CAIXA ALTA, SEM ACENTO, SEM UNDERSCORE) continuam sendo aplicadas via código, não no prompt.

## 4. Recomendações de Infraestrutura
- **max_model_len:** Recomenda-se a utilização de valores elevados (16384 a 32768) para evitar a perda da conclusão e resultados dos artigos.
- **Pré-processamento 60/40:** Caso o `max_model_len` não seja suficiente para acomodar o texto completo, o truncamento deve utilizar a estratégia 60% início / 40% fim para preservar introdução, metodologia, resultados e conclusão, sacrificando parte da argumentação intermediária.
