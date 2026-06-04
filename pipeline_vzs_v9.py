#!/usr/bin/env python3
"""
pipeline_vzs_v9.py — Vários Zero-Shot (VZS) · v9-1.0

Pipeline multi-prompt especializado. Prompts baseados em IVAN/prompts_v9.json.

Arquitetura:
  1. PROMPT_FILTRO   — eh_artigo_cientifico (idêntico ao V8, pequeno e focado)
  2. PROMPT_FACTUAL  — area_estudo, objetivo, metodologia, abordagem_teorica,
                       abordagem_teorica_feminista, resultados, conclusao
  3. PROMPT_ESPACIAL — espacialidade_escala, espacialidade_recorte, temporalidade
  4. PROMPT_CONCEITOS— objeto_de_estudo_fenomenos, objeto_de_estudo_conceitos,
                       objeto_de_estudo_grupos_sociais, palavras_chave_centrais
  5. PROMPT_RESUMO   — resumo_textual (grounded nos outputs de 2+3+4)

Fluxo por artigo:
  Etapa 1: FILTRO
  Etapa 2A: FACTUAL + ESPACIAL + CONCEITOS rodam em paralelo
  Etapa 2B: RESUMO usa outputs de 2A como grounding (reduz alucinação)
  Etapa 3: merge + normalização determinística (CAIXA ALTA, SEM ACENTO, SEM UNDERSCORE)

Princípios v9 (IVAN/prompts_v9.json):
  - Nível de Inferência 2: sinonímia e conceitos implícitos óbvios são permitidos
  - Critério de Centralidade: palavras-chave por importância ao argumento, não frequência
  - Grounding no resumo: D usa A+B+C como fonte primária; texto = verificação de coerência

Schema de saída: compatível com V8 (mesmos campos, mesma estrutura JSON).
Pós-processamento: pos_processamento_v8.py reaproveitado sem alteração.
"""

import argparse
import asyncio
import configparser
import gc
import json
import logging
import os
import random
import re
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import httpx

from openai import APIConnectionError, AsyncOpenAI, BadRequestError
from tqdm import tqdm
from transformers import AutoTokenizer


# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

@dataclass
class Config:
    # Diretórios
    dir_entrada: str = "/home/nv/DATA_RGEO/dataset_download"
    dir_saida_filtro: str = "/home/nv/DATA_RGEO/resumos_vzs_v9_total_filtro"
    dir_saida_final: str = "/home/nv/DATA_RGEO/resumos_vzs_v9_total_final"

    # Modelo
    model_name: str = "/home/nv/DATA/Qwen/Qwen3-14B-FP8"
    # Vazio = usar model_name (safetensors embute tokenizer no diretório).
    # Para GGUF: apontar para diretório BF16 com tokenizer separado.
    tokenizer_name: str = ""
    max_model_len: int = 32768
    dtype: str = "bfloat16"
    quantization: str = "fp8"
    gpu_memory_utilization: float = 0.98
    tensor_parallel_size: int = 1

    # API OpenAI-compatible (vLLM server)
    api_base_url: str = "http://localhost:8000/v1"
    api_key: str = "token"
    max_concurrent: int = 16

    # Processamento
    batch_size: int = 1
    limpeza_cache_a_cada: int = 100
    log_file: str = "pipeline_vzs_v9_total.log"
    log_level: str = "INFO"
    health_check_timeout: int = 1800  # segundos p/ aguardar vLLM reiniciar (~21 min medidos)

    # Geração — filtro
    filtro_temperature: float = 0.1
    filtro_top_p: float = 0.95
    filtro_max_tokens: int = 80

    # Limite de artigos (para teste; None = processar todos)
    max_artigos: Optional[int] = None

    # Reprocessar artigos com erros parciais de parse (erros_prompts no _meta).
    # Artigos com _erro_pipeline (contexto excedido etc.) são sempre reprocessados.
    reprocessar_erros: bool = False

    # Geração — prompts de extração (temperatura compartilhada; max_tokens por prompt)
    extracao_temperature: float = 0.1
    extracao_top_p: float = 0.90
    extracao_repetition_penalty: float = 1.2
    # Orçamentos de saída por prompt — calibrados para v9-1.0 (IVAN/prompts_v9.json)
    prompt_a_max_tokens: int = 750   # 7 campos factuais
    prompt_b_max_tokens: int = 220   # 3 campos espacial/temporal (curtos)
    prompt_c_max_tokens: int = 750   # 3 listas + 12-15 keywords (aumentado: inferência nível 2)
    prompt_d_max_tokens: int = 400   # resumo: ~200 palavras ≈ 300 tokens + margem


# ---------------------------------------------------------------------------
# Loader de configuração externa
# ---------------------------------------------------------------------------

CONFIG_FILE = Path(__file__).parent / "pipeline_vzs_v9_total.config"


def carregar_config(path: Path = CONFIG_FILE) -> Config:
    cfg = Config()
    if not path.exists():
        return cfg

    p = configparser.ConfigParser(inline_comment_prefixes=("#",))
    p.read(path, encoding="utf-8")

    sec = p["directories"] if "directories" in p else {}
    cfg.dir_entrada      = sec.get("dir_entrada",      cfg.dir_entrada)
    cfg.dir_saida_filtro = sec.get("dir_saida_filtro", cfg.dir_saida_filtro)
    cfg.dir_saida_final  = sec.get("dir_saida_final",  cfg.dir_saida_final)

    sec = p["model"] if "model" in p else {}
    cfg.model_name             = sec.get("model_name",             cfg.model_name)
    cfg.tokenizer_name         = sec.get("tokenizer_name",         cfg.tokenizer_name)
    cfg.max_model_len          = int(sec.get("max_model_len",      cfg.max_model_len))
    cfg.dtype                  = sec.get("dtype",                  cfg.dtype)
    cfg.quantization           = sec.get("quantization",           cfg.quantization)
    cfg.gpu_memory_utilization = float(sec.get("gpu_memory_utilization", cfg.gpu_memory_utilization))
    cfg.tensor_parallel_size   = int(sec.get("tensor_parallel_size", cfg.tensor_parallel_size))

    sec = p["api"] if "api" in p else {}
    cfg.api_base_url   = sec.get("api_base_url",   cfg.api_base_url)
    cfg.api_key        = sec.get("api_key",         cfg.api_key)
    cfg.max_concurrent = int(sec.get("max_concurrent", cfg.max_concurrent))

    sec = p["processing"] if "processing" in p else {}
    cfg.batch_size            = int(sec.get("batch_size",            cfg.batch_size))
    cfg.limpeza_cache_a_cada  = int(sec.get("limpeza_cache_a_cada",  cfg.limpeza_cache_a_cada))
    cfg.log_file              = sec.get("log_file",                  cfg.log_file)
    cfg.log_level             = sec.get("log_level",                 cfg.log_level).upper()
    cfg.health_check_timeout  = int(sec.get("health_check_timeout",  cfg.health_check_timeout))

    sec = p["generation_filter"] if "generation_filter" in p else {}
    cfg.filtro_temperature = float(sec.get("filtro_temperature", cfg.filtro_temperature))
    cfg.filtro_top_p       = float(sec.get("filtro_top_p",       cfg.filtro_top_p))
    cfg.filtro_max_tokens  = int(sec.get("filtro_max_tokens",    cfg.filtro_max_tokens))

    sec = p["generation_extraction"] if "generation_extraction" in p else {}
    cfg.extracao_temperature        = float(sec.get("extracao_temperature",        cfg.extracao_temperature))
    cfg.extracao_top_p              = float(sec.get("extracao_top_p",              cfg.extracao_top_p))
    cfg.extracao_repetition_penalty = float(sec.get("extracao_repetition_penalty", cfg.extracao_repetition_penalty))
    cfg.prompt_a_max_tokens         = int(sec.get("prompt_a_max_tokens",           cfg.prompt_a_max_tokens))
    cfg.prompt_b_max_tokens         = int(sec.get("prompt_b_max_tokens",           cfg.prompt_b_max_tokens))
    cfg.prompt_c_max_tokens         = int(sec.get("prompt_c_max_tokens",           cfg.prompt_c_max_tokens))
    cfg.prompt_d_max_tokens         = int(sec.get("prompt_d_max_tokens",           cfg.prompt_d_max_tokens))

    return cfg


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def setup_logging(config: Config) -> logging.Logger:
    logger = logging.getLogger("pipeline_vzs_v9")
    logger.setLevel(getattr(logging, config.log_level))
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    Path(config.log_file).parent.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(config.log_file, encoding="utf-8")
    fh.setFormatter(fmt)
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


# ---------------------------------------------------------------------------
# Normalização determinística (movida do LLM para Python)
# ---------------------------------------------------------------------------

MARCADOR_AUSENCIA = "INFORMACAO NAO DISPONIVEL NO TEXTO"


def _normalizar_str(valor: str) -> str:
    """CAIXA ALTA + SEM ACENTO + SEM UNDERSCORE + espaços normalizados."""
    if valor.strip().upper() == MARCADOR_AUSENCIA:
        return MARCADOR_AUSENCIA
    v = valor.replace("_", " ")
    v = v.upper()
    v = unicodedata.normalize("NFKD", v)
    v = "".join(c for c in v if not unicodedata.combining(c))
    v = re.sub(r"\s+", " ", v).strip()
    return v


def normalizar(valor):
    """Normaliza recursivamente strings e listas."""
    if isinstance(valor, str):
        return _normalizar_str(valor)
    if isinstance(valor, list):
        return [normalizar(item) for item in valor]
    return valor


def normalizar_dados(dados: dict) -> dict:
    """Aplica normalização determinística a todos os campos do JSON extraído."""
    se = dados.get("sintese_estruturada", {})

    campos_texto = [
        "classificacao_do_texto", "area_estudo", "espacialidade_escala",
        "espacialidade_recorte", "temporalidade", "objetivo", "metodologia",
        "abordagem_teorica", "abordagem_teorica_feminista", "resultados", "conclusao",
    ]
    campos_lista = [
        "objeto_de_estudo_fenomenos", "objeto_de_estudo_conceitos",
        "objeto_de_estudo_grupos_sociais",
    ]

    for campo in campos_texto:
        if campo in se and isinstance(se[campo], str):
            se[campo] = _normalizar_str(se[campo])

    for campo in campos_lista:
        if campo in se:
            se[campo] = normalizar(se[campo])

    dados["sintese_estruturada"] = se

    if "palavras_chave_centrais" in dados:
        dados["palavras_chave_centrais"] = normalizar(dados["palavras_chave_centrais"])

    if "resumo_textual" in dados and isinstance(dados["resumo_textual"], str):
        dados["resumo_textual"] = _normalizar_str(dados["resumo_textual"])

    return dados


# ---------------------------------------------------------------------------
# Utilitários de texto
# ---------------------------------------------------------------------------

def limpar_texto_grobid(texto_data) -> str:
    if isinstance(texto_data, dict):
        if "texto" in texto_data:
            val = texto_data["texto"]
            if isinstance(val, list):
                return "\n\n".join(str(s) for s in val)
            return str(val)
        if "body" in texto_data:
            return texto_data["body"]
        if "texto_completo" in texto_data:
            texto = texto_data["texto_completo"]
            tamanho = len(texto)
            return texto[int(tamanho * 0.1): int(tamanho * 0.9)]
    return str(texto_data)


def carregar_arquivo(caminho: Path) -> Optional[str]:
    try:
        with open(caminho, encoding="utf-8") as f:
            conteudo = f.read().strip()
        try:
            dados = json.loads(conteudo)
            return limpar_texto_grobid(dados)
        except json.JSONDecodeError:
            return conteudo
    except Exception:
        return None


_overhead_cache: dict[tuple, int] = {}


def _build_chat_messages(system: str, user: str) -> list[dict]:
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def truncar_para_prompt(
    tokenizer: AutoTokenizer,
    system: str,
    template_sem_texto: str,
    texto: str,
    max_model_len: int,
    max_tokens_saida: int,
    reserva_extra: int = 0,
) -> str:
    key = (system, template_sem_texto)
    if key not in _overhead_cache:
        msgs = _build_chat_messages(system, template_sem_texto)
        prompt_vazio = tokenizer.apply_chat_template(
            msgs, tokenize=False, add_generation_prompt=True,
            enable_thinking=False,
        )
        _overhead_cache[key] = len(tokenizer.encode(prompt_vazio))
    # 200 tokens de margem: tokenizador local subconta em relação ao vLLM
    budget = max_model_len - max_tokens_saida - _overhead_cache[key] - reserva_extra - 200
    if budget <= 0:
        return ""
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
    if len(tokens) <= budget:
        return texto
    # Estratégia 60/40 no nível de tokens: preserva introdução/metodologia (início)
    # e resultados/conclusão (fim), sacrificando a argumentação intermediária.
    n_inicio = int(budget * 0.6)
    n_fim = budget - n_inicio
    return tokenizer.decode(tokens[:n_inicio] + tokens[-n_fim:])


# ---------------------------------------------------------------------------
# Prompts especializados
# (Regras de formatação removidas — aplicadas deterministicamente em Python)
# ---------------------------------------------------------------------------

# --- Etapa 1: Filtro (idêntico ao V8) ---

SYSTEM_FILTRO = (
    "Voce e um classificador academico. Determine se o texto e um ARTIGO CIENTIFICO.\n\n"
    "SAO artigos cientificos: textos com estrutura de pesquisa (introducao, desenvolvimento, "
    "conclusao), com objetivo, metodologia e resultados.\n\n"
    "NAO sao artigos: ensaios academicos reflexivos/opinativos, editoriais, resenhas, "
    "entrevistas, comentarios, homenagens, noticias, indices, apresentacoes de dossie.\n\n"
    "ATENCAO: e artigo mesmo que nao tenha secoes rotuladas, seja curto, esteja em qualquer "
    "idioma ou trate de temas teoricos estruturados.\n\n"
    "IDIOMA DE SAIDA: responda SEMPRE em portugues brasileiro, independente do idioma do texto.\n\n"
    "Responda APENAS com JSON valido."
)

TEMPLATE_FILTRO = (
    "Analise o texto e determine se e artigo cientifico.\n\n"
    "TEXTO:\n{texto}\n\n"
    'Responda: {{"eh_artigo_cientifico": true/false, "motivo": "JUSTIFICATIVA CURTA"}}'
)


# --- Prompt A: Extração factual ---
# Campos: area_estudo, objetivo, metodologia, abordagem_teorica,
#         abordagem_teorica_feminista, resultados, conclusao

SYSTEM_FACTUAL = (
    "Voce e um pesquisador especialista em Geografia. Extraia campos factuais especificos "
    "de um artigo cientifico.\n\n"
    "IDIOMA DE SAIDA: responda SEMPRE em portugues brasileiro, independente do idioma do texto.\n\n"
    "NIVEL DE INFERENCIA 2: E permitido usar sinonimos e agrupar ideias semelhantes. "
    "A fidelidade semantica e mais importante que a copia literal de trechos.\n\n"
    "ATENCAO — O TEXTO PODE ESTAR TRUNCADO: se iniciar ou terminar abruptamente, "
    "NAO complete por inferencia. Use 'INFORMACAO NAO DISPONIVEL NO TEXTO' quando nao "
    "encontrar o dado no texto.\n\n"
    "Retorne APENAS um objeto JSON valido. Sem texto adicional fora do JSON."
)

TEMPLATE_FACTUAL = """\
Extraia APENAS estes campos do artigo abaixo.

TEXTO:
{texto}

Retorne JSON com exatamente estes campos:
{{
  "area_estudo": "HUMANA | FISICA | HUMANA E FISICA — HUMANA=ciencias humanas e sociais (geografia humana, urbanismo, planejamento, economia, educacao, sociologia, politica); FISICA=ciencias naturais e exatas (geomorfologia, climatologia, hidrologia, biogeografia, engenharia ambiental, geologia, quimica aplicada); HUMANA E FISICA=interdisciplinar explicito entre as duas areas",
  "objetivo": "objetivo declarado pelos PROPRIOS AUTORES DO ARTIGO. Comece com verbo no infinitivo (-R: ANALISAR, INVESTIGAR, COMPREENDER). Sinais textuais: 'este artigo busca', 'o objetivo e', 'propomos'. NAO confunda com objetivo de literatura citada. Multiplos objetivos: separados por ponto e virgula",
  "metodologia": "metodologia EFETIVAMENTE USADA pelos autores neste artigo — NAO a da literatura citada. Distinga: ESTUDO EMPIRICO qualitativo/quantitativo/misto vs REVISAO BIBLIOGRAFICA vs combinacao. NAO classifique como revisao bibliografica so por citar referencias",
  "abordagem_teorica": "base teorica ADOTADA AO LONGO DO ARTIGO. Autores citados so uma vez na introducao NAO sao base teorica",
  "abordagem_teorica_feminista": "SIM se o artigo cita explicitamente teoria feminista, geografia feminista ou estudos de genero como BASE TEORICA; NAO caso contrario",
  "resultados": "principais resultados e conclusoes DO ESTUDO conforme o texto. Dados numericos quando disponiveis.",
  "conclusao": "conclusao principal DO ESTUDO conforme declarada pelos autores"
}}
"""


# --- Prompt B: Espacialidade e temporalidade ---
# Campos: espacialidade_escala, espacialidade_recorte, temporalidade

SYSTEM_ESPACIAL = (
    "Voce e um especialista em analise espacial e temporal de pesquisas geograficas. "
    "Identifique exclusivamente o recorte espacial e temporal de um artigo cientifico.\n\n"
    "IDIOMA DE SAIDA: responda SEMPRE em portugues brasileiro, independente do idioma do texto.\n\n"
    "REGRA CRITICA DE ESPACIALIDADE: priorize SEMPRE o local onde o ESTUDO EMPIRICO "
    "foi realizado — NAO o contexto teorico discutido. Se ha estudo de caso em local "
    "especifico, use a escala desse local, nao do contexto amplo.\n"
    "Exemplos: artigo discute 'cidades globais' mas estuda Houston → LOCAL/MUNICIPAL "
    "(nao GLOBAL); artigo discute 'America do Sul' mas estuda distritos chilenos → LOCAL.\n\n"
    "ATENCAO — O TEXTO PODE ESTAR TRUNCADO. Use 'INFORMACAO NAO DISPONIVEL NO TEXTO' "
    "quando o dado nao estiver no texto.\n\n"
    "Retorne APENAS um objeto JSON valido. Sem texto adicional fora do JSON."
)

TEMPLATE_ESPACIAL = """\
Identifique o recorte espacial e temporal do artigo abaixo.

TEXTO:
{texto}

Retorne JSON com exatamente estes campos:
{{
  "espacialidade_escala": "Use EXATAMENTE UM dos valores: LOCAL (bairro, comunidade, instituicao especifica) | MUNICIPAL (uma cidade/municipio) | ESTADUAL (um estado/provincia) | REGIONAL (regiao subnacional) | NACIONAL (um pais) | MULTINACIONAL (2+ paises comparados diretamente) | CONTINENTAL (um continente inteiro) | GLOBAL (genuinamente planetario ou multi-continental) | TEORICO (sem estudo empirico aplicado). PRIORIZE a escala do estudo de caso sobre o contexto teorico.",
  "espacialidade_recorte": "Descricao HIERARQUICA do local empirico: MENOR PARA MAIOR (bairro, cidade, estado, pais). Ex: BAIRRO LAPA, RIO DE JANEIRO, BRASIL. Se TEORICO sem empiria: NAO SE APLICA. Se ausente no texto: INFORMACAO NAO DISPONIVEL NO TEXTO",
  "temporalidade": "Use EXATAMENTE UM dos formatos: ANO XXXX (ex: ANO 2015) | ANOS XXXX (ex: ANOS 1990) | ANOS XXXX, XXXX E XXXX (ex: ANOS 1980, 1990 E 2000) | SECULO XX (ex: SECULO XIX, SECULO XX, SECULO XXI) | SECULOS XX E XX | ANTROPOCENO | HOLOCENO | PLEISTOCENO | QUATERNARIO | ESTUDO TEORICO (sem nenhuma data) | SEM RECORTE TEMPORAL ESPECIFICO. REGRA CRITICA: se ha QUALQUER data, decada ou periodo no texto, use o formato correspondente — NAO use SEM RECORTE TEMPORAL ESPECIFICO."
}}

LEMBRE-SE: responda SOMENTE com o objeto JSON acima preenchido. Nenhum outro texto.\
"""


# --- Prompt C: Conceitos, fenômenos, grupos sociais, palavras-chave ---
# Campos: objeto_de_estudo_fenomenos, objeto_de_estudo_conceitos,
#         objeto_de_estudo_grupos_sociais, palavras_chave_centrais

SYSTEM_CONCEITOS = (
    "Voce e um especialista em indexacao semantica de artigos geograficos. "
    "Identifique fenomenos, conceitos teoricos, grupos sociais e palavras-chave de um artigo.\n\n"
    "IDIOMA DE SAIDA: responda SEMPRE em portugues brasileiro, independente do idioma do texto.\n\n"
    "NIVEL DE INFERENCIA 2: E permitido extrair conceitos implicitos obvios. "
    "Ex: se o texto estuda detalhadamente 'favelas', e correto inferir e incluir o conceito "
    "de 'SEGREGACAO ESPACIAL', mesmo que a palavra exata nao apareca.\n\n"
    "CRITERIO DE CENTRALIDADE: selecione termos que definem o argumento principal do artigo.\n\n"
    "NAO USE FREQUENCIA COMO CRITERIO: um termo pode aparecer 50x e ser secundario "
    "(ex: 'negociacao' em um texto sobre 'Segregacao Urbana'). Inclua conceitos fundamentais "
    "que estruturam o artigo, mesmo que aparecam poucas vezes.\n\n"
    "Use o SINGULAR para todos os termos de lista (MULHER nao MULHERES; "
    "POLITICA PUBLICA nao POLITICAS PUBLICAS).\n\n"
    "Retorne APENAS um objeto JSON valido."
)

TEMPLATE_CONCEITOS = """\
Extraia fenomenos, conceitos, grupos sociais e palavras-chave do artigo abaixo.

TEXTO:
{texto}

Retorne JSON com exatamente estes campos:
{{
  "objeto_de_estudo_fenomenos": ["lista de FENOMENOS GEOGRAFICOS estudados: processos, dinamicas, transformacoes. Ex: URBANIZACAO, MIGRACAO, DESIGUALDADE SOCIAL. Inclua apenas os efetivamente abordados no texto."],
  "objeto_de_estudo_conceitos": ["lista de CONCEITOS TEORICOS centrais do artigo. NAO incluir: termos descritivos que nao sao conceitos (ex: AREA DE INFLUENCIA); nome da revista; substancias quimicas; conceitos esperaveis mas ausentes do texto. Ex: TERRITORIO, LUGAR, PAISAGEM"],
  "objeto_de_estudo_grupos_sociais": ["lista de GRUPOS SOCIAIS objeto do estudo — demarcados por raca, genero, classe, ocupacao, faixa etaria, etnia, condicao social. Ex: MULHER, QUILOMBOLA, INDIGENA, TRABALHADOR RURAL. NAO incluir: instituicoes (ESTADO, IBGE), agentes economicos (EMPRESA), genericos (POPULACAO, SOCIEDADE). Se nenhum grupo social: ['NAO SE APLICA']"],
  "palavras_chave_centrais": ["ENTRE 12 E 15 termos CENTRAIS para o argumento do artigo. CRITERIO: centralidade ao argumento, NAO frequencia. Um termo pode aparecer pouco e ser central; outro pode aparecer muito e ser secundario. Cada termo deve ser especifico deste artigo — nao genericos (evite: SOCIEDADE, ESPACO, ESTADO, ANALISE, ESTUDO). SIM incluir: conceitos nucleares, locais do estudo, autores-base, fenomenos especificos, grupos sociais estudados. Maximo 15 termos."]
}}
"""


# --- Prompt D: Resumo textual (grounded em A+B+C) ---
# Campo: resumo_textual

SYSTEM_RESUMO = (
    "Voce e um especialista em escrita de resumos academicos de geografia. "
    "Com base em informacoes estruturadas extraidas de um artigo, escreva um resumo fiel.\n\n"
    "IDIOMA DE SAIDA: escreva o resumo SEMPRE em portugues brasileiro, independente do idioma do texto.\n\n"
    "USE as informacoes estruturadas como base primaria. Consulte o texto-fonte para "
    "verificar coerencia e capturar detalhes complementares.\n\n"
    "NIVEL DE INFERENCIA 2: o resumo deve capturar a essencia semantica do artigo. "
    "Pode usar sinonimos e conectar ideias implicitas que reforcem a coerencia do texto.\n\n"
    "COERENCIA ESPACIAL E TEMPORAL: recorte espacial deve coincidir com espacialidade_recorte; "
    "recorte temporal deve coincidir com temporalidade.\n\n"
    "Retorne APENAS um objeto JSON valido com o campo 'resumo_textual'."
)

TEMPLATE_RESUMO = """\
Escreva um resumo do artigo usando as informacoes estruturadas abaixo como guia.

INFORMACOES EXTRAIDAS:
{grounding}

TEXTO DO ARTIGO (para verificacao de coerencia):
{texto}

Escreva um PARAGRAFO UNICO de 160 a 210 palavras que responda:
- O QUE: objeto do estudo
- ONDE: recorte geografico/espacial
- QUANDO: recorte temporal
- COMO: metodologia utilizada
- RESULTADOS: principais achados e conclusao

Se o estudo for teorico sem recorte espacial/temporal: substitua ONDE e QUANDO por CONTEXTO TEORICO.

Sem citacoes bibliograficas. Sem formulas. Sem listas.

JSON: {{"resumo_textual": "PARAGRAFO UNICO AQUI"}}
"""


# ---------------------------------------------------------------------------
# Validação (compatível com V8)
# ---------------------------------------------------------------------------

CAMPOS_OBRIGATORIOS = [
    "classificacao_do_texto", "area_estudo", "espacialidade_escala",
    "espacialidade_recorte", "temporalidade", "objeto_de_estudo_fenomenos",
    "objeto_de_estudo_conceitos", "objeto_de_estudo_grupos_sociais",
    "objetivo", "metodologia", "abordagem_teorica", "abordagem_teorica_feminista",
    "resultados", "conclusao",
]

ESCALAS_VALIDAS = {
    "LOCAL", "MUNICIPAL", "ESTADUAL", "REGIONAL", "NACIONAL",
    "MULTINACIONAL", "CONTINENTAL", "GLOBAL", "TEORICO",
}
AREAS_VALIDAS = {"HUMANA", "FISICA", "HUMANA E FISICA"}

TEMPORALIDADE_PREFIXOS = (
    "ANO ", "ANOS", "SECULO", "SECULOS",
    "ANTROPOCENO", "HOLOCENO", "PLEISTOCENO", "QUATERNARIO",
    "ESTUDO TEORICO", "SEM RECORTE TEMPORAL ESPECIFICO",
    MARCADOR_AUSENCIA,
)


@dataclass
class ValidationResult:
    valido: bool
    erros: list[str] = field(default_factory=list)


def validar_saida(dados: dict) -> ValidationResult:
    erros: list[str] = []

    if "sintese_estruturada" not in dados:
        return ValidationResult(False, ["Chave 'sintese_estruturada' ausente"])

    se = dados["sintese_estruturada"]

    for campo in CAMPOS_OBRIGATORIOS:
        if campo not in se:
            erros.append(f"Campo obrigatório ausente: {campo}")

    area = se.get("area_estudo", "")
    if area and area not in AREAS_VALIDAS and area != MARCADOR_AUSENCIA:
        erros.append(f"area_estudo invalida: '{area}'")

    escala = se.get("espacialidade_escala", "")
    if escala and escala not in ESCALAS_VALIDAS and escala != MARCADOR_AUSENCIA:
        erros.append(f"espacialidade_escala invalida: '{escala}'")

    temporalidade = se.get("temporalidade", "")
    temp_upper = temporalidade.upper().strip()
    if temporalidade and not any(temp_upper.startswith(p) for p in TEMPORALIDADE_PREFIXOS):
        erros.append(f"temporalidade com formato invalido: '{temporalidade}'")

    feminista = se.get("abordagem_teorica_feminista", "")
    if feminista not in ("SIM", "NAO") and feminista != MARCADOR_AUSENCIA:
        erros.append(f"abordagem_teorica_feminista invalida: '{feminista}'")

    palavras = dados.get("palavras_chave_centrais", [])
    if isinstance(palavras, list):
        n = len(palavras)
        if n < 12:
            erros.append(f"palavras_chave_centrais: {n} termos (esperado 12-15)")
        elif n > 15:
            erros.append(f"palavras_chave_centrais: {n} termos (esperado 12-15)")
    else:
        erros.append("palavras_chave_centrais deve ser lista")

    resumo = dados.get("resumo_textual", "")
    if isinstance(resumo, str):
        n_palavras = len(resumo.split())
        if not (130 <= n_palavras <= 240):
            erros.append(f"resumo_textual: {n_palavras} palavras (intervalo de validacao: 130-240)")
    else:
        erros.append("resumo_textual deve ser string")

    return ValidationResult(len(erros) == 0, erros)


# ---------------------------------------------------------------------------
# Chamada assíncrona à API
# ---------------------------------------------------------------------------

# Coordenador de recuperação vLLM — partilhado entre todas as coroutines.
# Apenas 1 coroutine faz polling; as demais aguardam o asyncio.Event.
# Reduz log de crash de ~10.000 linhas para ~10 linhas por evento.
_vllm_recovery_lock: Optional[asyncio.Lock] = None
_vllm_recovered_event: Optional[asyncio.Event] = None


def _get_recovery_state() -> tuple[asyncio.Lock, asyncio.Event]:
    global _vllm_recovery_lock, _vllm_recovered_event
    if _vllm_recovery_lock is None:
        _vllm_recovery_lock = asyncio.Lock()
        _vllm_recovered_event = asyncio.Event()
        _vllm_recovered_event.set()  # servidor up no início
    return _vllm_recovery_lock, _vllm_recovered_event


async def _verificar_saude_rapida(api_base_url: str) -> bool:
    """Sonda /health com timeout curto. True = servidor ainda responde."""
    health_url = api_base_url.rsplit("/v1", 1)[0] + "/health"
    try:
        async with httpx.AsyncClient() as hc:
            r = await hc.get(health_url, timeout=1.0)
            return r.status_code == 200
    except Exception:
        return False


async def _esperar_servidor_up(api_base_url: str, logger: logging.Logger, timeout: int = 1800) -> bool:
    """Coordena a recuperação: 1 poller, N waiters no asyncio.Event.

    Quando o servidor cai:
      - 1ª coroutine a chegar: adquire o lock, faz polling, sinaliza event ao recuperar.
      - Demais coroutines: aguardam o event (sem polling próprio).
    Timeout padrão 1800s cobre o restart medido de ~21 minutos do Qwen3.6-27B FP8.
    """
    lock, event = _get_recovery_state()

    if lock.locked():
        # Poller já ativo — aguarda sem fazer polling próprio
        logger.debug("Aguardando recuperação do vLLM (coordenada por outro poller)")
        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False

    async with lock:
        event.clear()
        logger.warning(
            "Crash do vLLM confirmado — iniciando recuperação coordenada "
            "(1 poller ativo, demais coroutines aguardam em silêncio)"
        )
        health_url = api_base_url.rsplit("/v1", 1)[0] + "/health"
        deadline = time.monotonic() + timeout
        ultimo_log = 0.0
        async with httpx.AsyncClient() as hc:
            while time.monotonic() < deadline:
                try:
                    r = await hc.get(health_url, timeout=3.0)
                    if r.status_code == 200:
                        logger.info("vLLM recuperado — retomando requisições")
                        event.set()
                        return True
                except Exception:
                    pass
                elapsed = time.monotonic() - (deadline - timeout)
                if elapsed - ultimo_log >= 30:
                    logger.warning(f"Aguardando vLLM reiniciar... {elapsed:.0f}s")
                    ultimo_log = elapsed
                await asyncio.sleep(5)
        logger.error(f"Timeout de {timeout}s aguardando vLLM — desistindo")
        return False


async def extrair_via_api(
    client: AsyncOpenAI,
    semaphore: asyncio.Semaphore,
    system: str,
    user_msg: str,
    config: Config,
    max_tokens: int,
    temperature: float,
    top_p: float,
    stop: Optional[list[str]] = None,
    extra_body: Optional[dict] = None,
    max_retries: int = 5,
) -> str:
    merged_body = {"chat_template_kwargs": {"enable_thinking": False}}
    merged_body.update(extra_body or {})
    logger = logging.getLogger("pipeline_vzs_v9")

    last_exc: Exception = RuntimeError("sem tentativas")
    for attempt in range(max_retries):
        try:
            async with semaphore:
                resp = await client.chat.completions.create(
                    model=config.model_name,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user",   "content": user_msg},
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=top_p,
                    stop=stop,
                    extra_body=merged_body,
                )
                return (resp.choices[0].message.content or "").strip()
        except APIConnectionError as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                if await _verificar_saude_rapida(config.api_base_url):
                    # Erro transiente — servidor ainda responde, backoff simples
                    espera = min(2 ** attempt, 30)
                    logger.warning(
                        f"Conexão instável (tentativa {attempt + 1}/{max_retries}) "
                        f"— retry em {espera}s (servidor está up)"
                    )
                    await asyncio.sleep(espera)
                else:
                    # Crash confirmado — recuperação coordenada
                    # Log gerado 1 vez pelo poller dentro de _esperar_servidor_up()
                    recuperado = await _esperar_servidor_up(
                        config.api_base_url, logger, config.health_check_timeout
                    )
                    if not recuperado:
                        break
                    # Jitter: distribui requisições simultâneas para evitar thundering herd
                    await asyncio.sleep(random.uniform(0, 5))
        except BadRequestError as exc:
            raise exc
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
    raise last_exc


# ---------------------------------------------------------------------------
# Parse JSON com fallback
# ---------------------------------------------------------------------------

def _reparar_listas_sem_aspas(texto: str) -> str:
    def quotar_itens(m: re.Match) -> str:
        itens = [s.strip() for s in m.group(1).split(",") if s.strip()]
        quoted = [s if s.startswith('"') else f'"{s}"' for s in itens]
        return "[" + ", ".join(quoted) + "]"
    return re.sub(r"\[([^\[\]\{\}]*?)\]", quotar_itens, texto)


def _escapar_aspas_internas(texto: str) -> str:
    """Escapa aspas duplas não escapadas dentro de valores de string JSON.

    Percorre o texto caractere a caractere mantendo estado (dentro/fora de
    string) para não tocar em aspas estruturais do JSON.
    """
    resultado = []
    dentro_string = False
    i = 0
    while i < len(texto):
        c = texto[i]
        if c == "\\" and dentro_string:
            # sequência de escape — copia o par e avança dois
            resultado.append(c)
            if i + 1 < len(texto):
                resultado.append(texto[i + 1])
                i += 2
            else:
                i += 1
            continue
        if c == '"':
            if not dentro_string:
                dentro_string = True
                resultado.append(c)
            else:
                # verifica se é o fechamento legítimo da string:
                # o próximo token não-espaço deve ser , } ] ou :
                j = i + 1
                while j < len(texto) and texto[j] in " \t\r\n":
                    j += 1
                proximo = texto[j] if j < len(texto) else ""
                if proximo in (",", "}", "]", ":"):
                    dentro_string = False
                    resultado.append(c)
                else:
                    # aspas interna não escapada — escapa
                    resultado.append('\\"')
        else:
            resultado.append(c)
        i += 1
    return "".join(resultado)


_CAMPOS_CONCEITOS = [
    "objeto_de_estudo_fenomenos",
    "objeto_de_estudo_conceitos",
    "objeto_de_estudo_grupos_sociais",
    "palavras_chave_centrais",
]

_CAMPOS_FACTUAL = [
    "area_estudo",
    "objetivo",
    "metodologia",
    "abordagem_teorica",
    "abordagem_teorica_feminista",
    "resultados",
    "conclusao",
]

_CAMPOS_ESPACIAL = ["espacialidade_escala", "espacialidade_recorte", "temporalidade"]

# Schema JSON para guided decoding do PROMPT_B via vLLM.
# O enum em espacialidade_escala impede vocabulário fora do controlado na origem.
# temporalidade é string livre porque contém padrões dinâmicos (ANO 2015, ANOS 1990...).
SCHEMA_ESPACIAL = {
    "type": "object",
    "properties": {
        "espacialidade_escala": {
            "type": "string",
            "enum": [
                "LOCAL", "MUNICIPAL", "ESTADUAL", "REGIONAL", "NACIONAL",
                "MULTINACIONAL", "CONTINENTAL", "GLOBAL", "TEORICO",
                "INFORMACAO NAO DISPONIVEL NO TEXTO",
            ],
        },
        "espacialidade_recorte": {"type": "string"},
        "temporalidade": {"type": "string"},
    },
    "required": ["espacialidade_escala", "espacialidade_recorte", "temporalidade"],
    "additionalProperties": False,
}


def _reparar_json_truncado(texto: str) -> Optional[dict]:
    """Extrai arrays completos de um JSON truncado antes do fechamento.

    Útil quando max_tokens é atingido no meio da geração: o modelo fecha
    alguns arrays mas não fecha o objeto raiz. Recupera os campos concluídos.
    """
    resultado = {}
    for campo in _CAMPOS_CONCEITOS:
        m = re.search(rf'"{campo}"\s*:\s*(\[.*?\])', texto, re.DOTALL)
        if m:
            try:
                resultado[campo] = json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    return resultado if resultado else None


def _reparar_factual_truncado(texto: str) -> Optional[dict]:
    """Extrai campos de string completos de um JSON FACTUAL truncado antes do }.

    Quando prompt_a_max_tokens é atingido no meio de um campo longo (objetivo,
    resultados, conclusao), o modelo fecha alguns campos mas não fecha o objeto.
    Recupera todos os campos cujo valor string foi concluído pelo modelo.
    Um campo é considerado concluído se a regex encontra aspas de fechamento
    seguidas de , ou } ou fim da linha — o campo truncado simplesmente não casa.
    """
    resultado = {}
    for campo in _CAMPOS_FACTUAL:
        # (?:[^"\\]|\\.)* casa qualquer conteúdo de string, incluindo \" escapado
        m = re.search(
            rf'"{campo}"\s*:\s*"((?:[^"\\]|\\.)*)"',
            texto,
            re.DOTALL,
        )
        if m:
            try:
                resultado[campo] = json.loads(f'"{m.group(1)}"')
            except (json.JSONDecodeError, ValueError):
                resultado[campo] = m.group(1)
    return resultado if resultado else None


def _reparar_espacial(texto: str) -> Optional[dict]:
    """Extrai os 3 campos do PROMPT_B de uma resposta com texto extra ou JSON truncado.

    Cobre três casos que o guided_json não alcança:
    - Texto introdutório antes do {  (ex: "Com base no texto: {...}")
    - Resposta truncada por max_tokens sem } de fechamento
    - Modelo abandona o JSON no meio de um campo string (gera linguagem natural
      dentro do valor de espacialidade_recorte ou temporalidade)

    Recuperação parcial: se espacialidade_escala for encontrada (campo enum,
    sempre válido pelo guided_json), retorna os campos disponíveis e preenche
    os ausentes com MARCADOR_AUSENCIA em vez de descartar tudo.
    """
    resultado = {}
    for campo in _CAMPOS_ESPACIAL:
        m = re.search(rf'"{campo}"\s*:\s*"((?:[^"\\]|\\.)*)"', texto, re.DOTALL)
        if m:
            try:
                resultado[campo] = json.loads(f'"{m.group(1)}"')
            except (json.JSONDecodeError, ValueError):
                resultado[campo] = m.group(1)
    if len(resultado) == len(_CAMPOS_ESPACIAL):
        return resultado
    # Recuperação parcial: ao menos espacialidade_escala foi extraída com sucesso.
    # Os campos livres (recorte, temporalidade) podem ter sido corrompidos por
    # linguagem natural gerada dentro do valor da string.
    if "espacialidade_escala" in resultado:
        # Detecta linguagem natural corrompendo o valor de espacialidade_recorte.
        # Descrições geográficas legítimas são hierarquias curtas sem prosa.
        # Indicadores de prosa: palavras funcionais do português/espanhol que
        # nunca aparecem em nomes de lugares ou hierarquias geográficas.
        recorte = resultado.get("espacialidade_recorte", "")
        _PROSA = re.compile(
            r'\b(Nos|No\s|Em\s|há\s|que\s|sendo|uma\s|para\s|são|foi|pelo|pela|este|esta|sobre)\b'
            r'|\.\s+[A-Z]'  # período seguido de letra maiúscula (nova frase)
        )
        if len(recorte) > 200 or _PROSA.search(recorte):
            resultado["espacialidade_recorte"] = MARCADOR_AUSENCIA
        for campo in _CAMPOS_ESPACIAL:
            resultado.setdefault(campo, MARCADOR_AUSENCIA)
        return resultado
    return None


def _reparar_resumo_textual(texto: str) -> Optional[dict]:
    """Recupera resumo_textual de resposta truncada antes do fechamento JSON.

    Quando max_tokens é atingido no meio do parágrafo, o JSON fica sem fechar.
    Extrai o texto gerado até onde o modelo chegou.
    """
    m = re.search(r'"resumo_textual"\s*:\s*"(.*)', texto, re.DOTALL)
    if not m:
        return None
    conteudo = m.group(1).rstrip()
    # Remove fechamentos parciais que possam ter sido gerados
    if conteudo.endswith('"}'):
        conteudo = conteudo[:-2]
    elif conteudo.endswith('"'):
        conteudo = conteudo[:-1]
    # Remove sequência de escape incompleta no final
    conteudo = conteudo.rstrip("\\").strip()
    return {"resumo_textual": conteudo} if conteudo else None


def _parsear_json(texto: str) -> Optional[dict]:
    if not texto:
        return None
    # Estratégia 1: parse direto
    try:
        resultado = json.loads(texto)
        # Alguns modelos (ex: Qwen2.5) retornam [{...}] em vez de {...}
        if isinstance(resultado, list) and len(resultado) == 1 and isinstance(resultado[0], dict):
            return resultado[0]
        if isinstance(resultado, dict):
            return resultado
    except json.JSONDecodeError:
        pass
    # Estratégias 2-4: só aplicáveis quando há bloco {...} com fechamento
    match = re.search(r"\{.*\}", texto, re.DOTALL)
    if match:
        bloco = match.group()
        try:
            return json.loads(bloco)
        except json.JSONDecodeError:
            pass
        bloco_reparado = _reparar_listas_sem_aspas(bloco)
        if bloco_reparado != bloco:
            try:
                return json.loads(bloco_reparado)
            except json.JSONDecodeError:
                pass
        bloco_escaped = _escapar_aspas_internas(bloco)
        if bloco_escaped != bloco:
            try:
                return json.loads(bloco_escaped)
            except json.JSONDecodeError:
                pass
    # Estratégias 5-7: JSON truncado sem } final — rodam independente do match
    # Estratégia 5: extrai arrays completos campo a campo (Prompt C)
    parcial = _reparar_json_truncado(texto)
    if parcial:
        return parcial
    # Estratégia 5b: extrai campos de string completos (Prompt A — FACTUAL)
    parcial_factual = _reparar_factual_truncado(texto)
    if parcial_factual:
        return parcial_factual
    # Estratégia 5c: extrai 3 campos do Prompt B — ESPACIAL (texto extra ou truncado)
    parcial_espacial = _reparar_espacial(texto)
    if parcial_espacial:
        return parcial_espacial
    # Estratégia 6: recupera resumo_textual parcial (Prompt D)
    parcial_resumo = _reparar_resumo_textual(texto)
    if parcial_resumo:
        return parcial_resumo
    return None


# ---------------------------------------------------------------------------
# Etapa 1: Filtro preliminar
# ---------------------------------------------------------------------------

def _parsear_resposta_filtro(resposta: str) -> bool:
    dados = _parsear_json(resposta)
    if dados is not None and "eh_artigo_cientifico" in dados:
        return bool(dados["eh_artigo_cientifico"])
    resposta_lower = resposta.lower()
    if '"eh_artigo_cientifico": true' in resposta_lower:
        return True
    if '"eh_artigo_cientifico": false' in resposta_lower:
        return False
    return False


async def executar_filtro(
    client: AsyncOpenAI,
    semaphore: asyncio.Semaphore,
    tokenizer: AutoTokenizer,
    arquivos: list[Path],
    config: Config,
    logger: logging.Logger,
) -> tuple[list[Path], list[Path]]:
    Path(config.dir_saida_filtro).mkdir(parents=True, exist_ok=True)
    rejeicoes_path = Path(config.dir_saida_filtro) / "rejeicoes.jsonl"
    validos_path   = Path(config.dir_saida_filtro) / "arquivos_validos.txt"

    ja_processados, validos = _carregar_checkpoints_filtro(config)
    invalidos: list[Path] = []
    pendentes = [p for p in arquivos if str(p) not in ja_processados]

    total = len(arquivos)
    n_ja  = len(ja_processados)

    if not pendentes:
        logger.info(f"Filtro já concluído: {len(validos)} válidos")
        return validos, invalidos

    if n_ja:
        logger.info(f"Retomando filtro: {n_ja}/{total} classificados, {len(pendentes)} pendentes")

    bar = tqdm(total=total, initial=n_ja, desc="Etapa 1 · filtro", unit="arq",
               bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]  {postfix}")
    bar.set_postfix_str(f"válidos={len(validos)}")

    with open(rejeicoes_path, "a", encoding="utf-8") as f_rej, \
         open(validos_path,   "a", encoding="utf-8") as f_val:

        for i in range(0, len(pendentes), config.limpeza_cache_a_cada):
            chunk = pendentes[i : i + config.limpeza_cache_a_cada]

            tasks: list = []
            arqs_com_task: list[Path] = []

            for arq in chunk:
                texto = carregar_arquivo(arq)
                if texto is None:
                    invalidos.append(arq)
                    f_rej.write(json.dumps({"arquivo": str(arq), "resposta": "[ERRO_CARGA]"}, ensure_ascii=False) + "\n")
                    continue
                texto_trunc = truncar_para_prompt(
                    tokenizer, SYSTEM_FILTRO,
                    TEMPLATE_FILTRO.replace("{texto}", ""),
                    texto, config.max_model_len, config.filtro_max_tokens,
                )
                user_msg = TEMPLATE_FILTRO.format(texto=texto_trunc)
                tasks.append(extrair_via_api(
                    client, semaphore, SYSTEM_FILTRO, user_msg, config,
                    max_tokens=config.filtro_max_tokens,
                    temperature=config.filtro_temperature,
                    top_p=config.filtro_top_p,
                ))
                arqs_com_task.append(arq)

            respostas = await asyncio.gather(*tasks, return_exceptions=True)

            for arq, resposta in zip(arqs_com_task, respostas):
                if isinstance(resposta, Exception):
                    invalidos.append(arq)
                    f_rej.write(json.dumps({"arquivo": str(arq), "resposta": f"[ERRO_API] {resposta}"}, ensure_ascii=False) + "\n")
                elif _parsear_resposta_filtro(resposta):
                    validos.append(arq)
                    f_val.write(str(arq) + "\n")
                else:
                    invalidos.append(arq)
                    f_rej.write(json.dumps({"arquivo": str(arq), "resposta": resposta}, ensure_ascii=False) + "\n")

            bar.update(len(chunk))
            bar.set_postfix_str(f"válidos={len(validos)}")
            gc.collect()

    bar.close()
    logger.info(f"Filtro concluído — válidos: {len(validos)}, rejeitados: {total - len(validos)}")
    return validos, invalidos


# ---------------------------------------------------------------------------
# Etapa 2: Prompts especializados por artigo
# ---------------------------------------------------------------------------

def _build_grounding(dados_a: Optional[dict], dados_b: Optional[dict], dados_c: Optional[dict]) -> str:
    """Formata outputs de A+B+C como contexto estruturado para o prompt D (resumo)."""
    lines: list[str] = []

    def _val(d: Optional[dict], chave: str) -> str:
        if d is None:
            return MARCADOR_AUSENCIA
        v = d.get(chave, MARCADOR_AUSENCIA)
        if not v:
            return MARCADOR_AUSENCIA
        if isinstance(v, list):
            return ", ".join(str(x) for x in v) if v else MARCADOR_AUSENCIA
        return str(v)

    lines.append(f"AREA DO CONHECIMENTO: {_val(dados_a, 'area_estudo')}")
    lines.append(f"OBJETIVO: {_val(dados_a, 'objetivo')}")
    lines.append(f"METODOLOGIA: {_val(dados_a, 'metodologia')}")
    lines.append(f"ABORDAGEM TEORICA: {_val(dados_a, 'abordagem_teorica')}")
    lines.append(f"RESULTADOS: {_val(dados_a, 'resultados')}")
    lines.append(f"CONCLUSAO: {_val(dados_a, 'conclusao')}")
    lines.append(f"ESCALA ESPACIAL: {_val(dados_b, 'espacialidade_escala')}")
    lines.append(f"RECORTE ESPACIAL: {_val(dados_b, 'espacialidade_recorte')}")
    lines.append(f"TEMPORALIDADE: {_val(dados_b, 'temporalidade')}")
    lines.append(f"FENOMENOS: {_val(dados_c, 'objeto_de_estudo_fenomenos')}")
    lines.append(f"CONCEITOS: {_val(dados_c, 'objeto_de_estudo_conceitos')}")

    return "\n".join(lines)


def _merge_resultados(
    dados_a: Optional[dict],
    dados_b: Optional[dict],
    dados_c: Optional[dict],
    dados_d: Optional[dict],
) -> dict:
    """Combina outputs dos 4 prompts especializados no schema V8."""
    na = MARCADOR_AUSENCIA

    se: dict = {"classificacao_do_texto": "ARTIGO CIENTIFICO"}

    if dados_a:
        se["area_estudo"]                  = dados_a.get("area_estudo", na)
        se["objetivo"]                     = dados_a.get("objetivo", na)
        se["metodologia"]                  = dados_a.get("metodologia", na)
        se["abordagem_teorica"]            = dados_a.get("abordagem_teorica", na)
        se["abordagem_teorica_feminista"]  = dados_a.get("abordagem_teorica_feminista", "NAO")
        se["resultados"]                   = dados_a.get("resultados", na)
        se["conclusao"]                    = dados_a.get("conclusao", na)
    else:
        for campo in ("area_estudo", "objetivo", "metodologia", "abordagem_teorica",
                      "resultados", "conclusao"):
            se[campo] = na
        se["abordagem_teorica_feminista"] = "NAO"

    if dados_b:
        se["espacialidade_escala"]  = dados_b.get("espacialidade_escala", na)
        se["espacialidade_recorte"] = dados_b.get("espacialidade_recorte", na)
        se["temporalidade"]         = dados_b.get("temporalidade", na)
    else:
        se["espacialidade_escala"]  = na
        se["espacialidade_recorte"] = na
        se["temporalidade"]         = na

    if dados_c:
        se["objeto_de_estudo_fenomenos"]      = dados_c.get("objeto_de_estudo_fenomenos", [])
        se["objeto_de_estudo_conceitos"]      = dados_c.get("objeto_de_estudo_conceitos", [])
        se["objeto_de_estudo_grupos_sociais"] = dados_c.get("objeto_de_estudo_grupos_sociais", ["NAO SE APLICA"])
        palavras = dados_c.get("palavras_chave_centrais", [])
    else:
        se["objeto_de_estudo_fenomenos"]      = []
        se["objeto_de_estudo_conceitos"]      = []
        se["objeto_de_estudo_grupos_sociais"] = ["NAO SE APLICA"]
        palavras = []

    resumo = na
    if dados_d:
        resumo = dados_d.get("resumo_textual", na)

    return {
        "sintese_estruturada": se,
        "palavras_chave_centrais": palavras,
        "resumo_textual": resumo,
    }


async def _extrair_um_artigo(
    client: AsyncOpenAI,
    semaphore: asyncio.Semaphore,
    tokenizer: AutoTokenizer,
    arq: Path,
    config: Config,
    logger: logging.Logger,
) -> dict:
    """Roda os 4 prompts de extração para um artigo e retorna o JSON mergeado."""
    texto = carregar_arquivo(arq)
    if texto is None:
        raise ValueError(f"Falha ao carregar: {arq.name}")

    extra = {"repetition_penalty": config.extracao_repetition_penalty}
    gen_kwargs = dict(
        temperature=config.extracao_temperature,
        top_p=config.extracao_top_p,
        extra_body=extra,
    )
    # PROMPT_B usa guided decoding: o sampler do vLLM não consegue gerar nada
    # fora do SCHEMA_ESPACIAL, eliminando texto extra antes/depois do JSON.
    extra_b = {**extra, "guided_json": SCHEMA_ESPACIAL}
    gen_kwargs_b = dict(
        temperature=config.extracao_temperature,
        top_p=config.extracao_top_p,
        extra_body=extra_b,
    )

    # Texto truncado por prompt (prompts menores = budget maior para o texto)
    texto_a = truncar_para_prompt(
        tokenizer, SYSTEM_FACTUAL,
        TEMPLATE_FACTUAL.replace("{texto}", ""),
        texto, config.max_model_len, config.prompt_a_max_tokens,
    )
    texto_b = truncar_para_prompt(
        tokenizer, SYSTEM_ESPACIAL,
        TEMPLATE_ESPACIAL.replace("{texto}", ""),
        texto, config.max_model_len, config.prompt_b_max_tokens,
    )
    texto_c = truncar_para_prompt(
        tokenizer, SYSTEM_CONCEITOS,
        TEMPLATE_CONCEITOS.replace("{texto}", ""),
        texto, config.max_model_len, config.prompt_c_max_tokens,
    )

    # Etapa 2A: A + B + C em paralelo
    respostas_abc = await asyncio.gather(
        extrair_via_api(client, semaphore, SYSTEM_FACTUAL,
                        TEMPLATE_FACTUAL.format(texto=texto_a),
                        config, max_tokens=config.prompt_a_max_tokens, **gen_kwargs),
        extrair_via_api(client, semaphore, SYSTEM_ESPACIAL,
                        TEMPLATE_ESPACIAL.format(texto=texto_b),
                        config, max_tokens=config.prompt_b_max_tokens, **gen_kwargs_b),
        extrair_via_api(client, semaphore, SYSTEM_CONCEITOS,
                        TEMPLATE_CONCEITOS.format(texto=texto_c),
                        config, max_tokens=config.prompt_c_max_tokens, **gen_kwargs),
        return_exceptions=True,
    )

    # Parse de A, B, C
    erros_prompts: dict[str, str] = {}

    def _parse_ou_none(resp, nome: str) -> Optional[dict]:
        if isinstance(resp, Exception):
            erros_prompts[nome] = str(resp)
            logger.warning(f"Erro {nome} em {arq.name}: {resp}")
            return None
        dados = _parsear_json(resp)
        if dados is None:
            erros_prompts[nome] = f"JSON inválido: {str(resp)[:500]}"
            logger.warning(f"JSON inválido {nome} em {arq.name}")
        return dados

    dados_a = _parse_ou_none(respostas_abc[0], "FACTUAL")
    dados_b = _parse_ou_none(respostas_abc[1], "ESPACIAL")
    dados_c = _parse_ou_none(respostas_abc[2], "CONCEITOS")

    # Etapa 2B: Prompt D (resumo) — grounded em A+B+C
    grounding = _build_grounding(dados_a, dados_b, dados_c)
    tokens_grounding = len(tokenizer.encode(grounding))
    texto_d = truncar_para_prompt(
        tokenizer, SYSTEM_RESUMO,
        TEMPLATE_RESUMO.replace("{texto}", "").replace("{grounding}", ""),
        texto, config.max_model_len, config.prompt_d_max_tokens,
        reserva_extra=tokens_grounding,
    )
    resp_d = await extrair_via_api(
        client, semaphore, SYSTEM_RESUMO,
        TEMPLATE_RESUMO.format(grounding=grounding, texto=texto_d),
        config, max_tokens=config.prompt_d_max_tokens, **gen_kwargs,
    )
    dados_d = _parse_ou_none(resp_d if not isinstance(resp_d, Exception) else str(resp_d), "RESUMO")

    # Merge + normalização determinística
    dados_merged = _merge_resultados(dados_a, dados_b, dados_c, dados_d)
    dados_norm   = normalizar_dados(dados_merged)

    vr = validar_saida(dados_norm)

    dados_norm["_meta"] = {
        "arquivo_origem": str(arq),
        "versao_pipeline": "v9-1.0",
        "validacao_ok": vr.valido,
        "erros_validacao": vr.erros,
        "erros_prompts": erros_prompts,
    }

    return dados_norm


# ---------------------------------------------------------------------------
# Etapa 2: Loop de extração em lote
# ---------------------------------------------------------------------------

def _eh_resultado_recuperavel(path: Path, reprocessar_erros: bool = False) -> bool:
    """Retorna True se o arquivo de saída existente deve ser reprocessado.

    Dois casos:
    - _erro_pipeline: falha total (contexto excedido, API irrecuperável) — sempre
      reprocessar, pois o arquivo não contém dados úteis.
    - erros_prompts: extração parcial (JSON inválido em algum prompt) — reprocessar
      apenas quando --reprocessar-erros for passado na CLI.
    """
    try:
        with open(path, encoding="utf-8") as f:
            dados = json.load(f)
        if "_erro_pipeline" in dados:
            return True
        if reprocessar_erros:
            meta = dados.get("_meta", {})
            if meta.get("erros_prompts"):
                return True
    except Exception:
        pass
    return False


async def executar_extracao(
    client: AsyncOpenAI,
    semaphore: asyncio.Semaphore,
    tokenizer: AutoTokenizer,
    arquivos: list[Path],
    config: Config,
    logger: logging.Logger,
) -> dict:
    dir_saida = Path(config.dir_saida_final)
    dir_saida.mkdir(parents=True, exist_ok=True)
    dir_entrada = Path(config.dir_entrada)

    stats = {"total": len(arquivos), "sucesso": 0, "erros": 0, "ignorados": 0}
    total = len(arquivos)
    logger.info(f"VZS — extração multi-prompt: {total} artigos")

    bar = tqdm(total=total, desc="Etapa 2 · VZS", unit="arq",
               bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]  {postfix}")
    bar.set_postfix_str("ok=0 err=0")

    for i in range(0, total, config.limpeza_cache_a_cada):
        chunk = arquivos[i : i + config.limpeza_cache_a_cada]

        arqs_pendentes: list[Path] = []
        for arq in chunk:
            try:
                rel = arq.relative_to(dir_entrada)
            except ValueError:
                rel = Path(arq.name)
            destino = dir_saida / rel.parent / (arq.stem + ".json")
            if destino.exists() and not _eh_resultado_recuperavel(destino, config.reprocessar_erros):
                stats["sucesso"] += 1
            else:
                arqs_pendentes.append(arq)

        if not arqs_pendentes:
            bar.update(len(chunk))
            bar.set_postfix_str(f"ok={stats['sucesso']} err={stats['erros']}")
            continue

        tasks = [
            _extrair_um_artigo(client, semaphore, tokenizer, arq, config, logger)
            for arq in arqs_pendentes
        ]
        resultados = await asyncio.gather(*tasks, return_exceptions=True)

        for arq, resultado in zip(arqs_pendentes, resultados):
            try:
                rel = arq.relative_to(dir_entrada)
            except ValueError:
                rel = Path(arq.name)
            destino = dir_saida / rel.parent / (arq.stem + ".json")
            destino.parent.mkdir(parents=True, exist_ok=True)

            if isinstance(resultado, Exception):
                if isinstance(resultado, BadRequestError) and "context length" in str(resultado).lower():
                    logger.warning(f"Contexto excedido: {arq.name}")
                    _salvar_json_erro(destino, str(arq), "CONTEXTO_EXCEDIDO", str(resultado))
                else:
                    logger.error(f"Erro em {arq.name}: {resultado}")
                    _salvar_bruto(destino.parent / (arq.stem + "_bruto.txt"), str(resultado))
                stats["erros"] += 1
                continue

            with open(destino, "w", encoding="utf-8") as f:
                json.dump(resultado, f, ensure_ascii=False, indent=2)
            stats["sucesso"] += 1

        bar.update(len(chunk))
        bar.set_postfix_str(f"ok={stats['sucesso']} err={stats['erros']}")
        gc.collect()

    bar.close()
    return stats


# ---------------------------------------------------------------------------
# Utilitários de persistência
# ---------------------------------------------------------------------------

def _salvar_bruto(path: Path, texto: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(texto)


def _salvar_json_erro(path: Path, arquivo_origem: str, tipo_erro: str, detalhe: str) -> None:
    marcador = {
        "_erro_pipeline": {
            "tipo": tipo_erro,
            "detalhe": detalhe[:300],
            "arquivo_origem": arquivo_origem,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "versao_pipeline": "v9-1.0",
        }
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(marcador, f, ensure_ascii=False, indent=2)


def _carregar_checkpoints_filtro(config: Config) -> tuple[set[str], list[Path]]:
    dir_filtro  = Path(config.dir_saida_filtro)
    validos_path    = dir_filtro / "arquivos_validos.txt"
    rejeicoes_path  = dir_filtro / "rejeicoes.jsonl"

    ja_processados: set[str] = set()
    validos: list[Path] = []

    if validos_path.exists():
        with open(validos_path, encoding="utf-8") as f:
            for linha in f:
                p = linha.strip()
                if p:
                    ja_processados.add(p)
                    validos.append(Path(p))

    if rejeicoes_path.exists():
        with open(rejeicoes_path, encoding="utf-8") as f:
            for linha in f:
                try:
                    d = json.loads(linha)
                    ja_processados.add(d.get("arquivo", ""))
                except Exception:
                    pass

    return ja_processados, validos


def _pendentes_extracao(validos: list[Path], config: Config) -> list[Path]:
    dir_saida  = Path(config.dir_saida_final)
    dir_entrada = Path(config.dir_entrada)
    pendentes = []
    for p in validos:
        try:
            rel = p.relative_to(dir_entrada)
        except ValueError:
            rel = Path(p.name)
        if not (dir_saida / rel.parent / (p.stem + ".json")).exists():
            pendentes.append(p)
    return pendentes


# ---------------------------------------------------------------------------
# Relatório final
# ---------------------------------------------------------------------------

def gerar_relatorio(
    stats_filtro: dict,
    stats_extracao: dict,
    tempo_total: float,
    config: Config,
    logger: logging.Logger,
) -> None:
    relatorio = {
        "versao": "v9-1.0",
        "tempo_total_segundos": round(tempo_total, 2),
        "filtro": stats_filtro,
        "extracao": stats_extracao,
    }
    path = Path(config.dir_saida_final) / "relatorio_final_vzs_v9.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)

    logger.info("=" * 60)
    logger.info("RELATÓRIO FINAL VZS")
    logger.info(f"  Tempo total: {tempo_total / 60:.1f} min")
    logger.info(f"  Filtro  — total: {stats_filtro['total']}, válidos: {stats_filtro['validos']}")
    logger.info(f"  Extração — sucesso: {stats_extracao['sucesso']}, erros: {stats_extracao['erros']}")
    logger.info(f"  Relatório: {path}")
    logger.info("=" * 60)


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------

async def _aguardar_servidor(client: AsyncOpenAI, logger: logging.Logger, timeout: int = 180) -> None:
    for i in range(timeout // 5):
        try:
            await client.models.list()
            if i > 0:
                logger.info("Servidor vLLM disponível.")
            return
        except Exception:
            if i == 0:
                logger.info("Aguardando servidor vLLM...")
            await asyncio.sleep(5)
    raise RuntimeError(f"Servidor vLLM não respondeu em {timeout}s")


async def _main_async(config: Config) -> None:
    logger = setup_logging(config)
    logger.info("Pipeline VZS (Vários Zero-Shot) iniciado")

    dir_entrada = Path(config.dir_entrada)
    if not dir_entrada.exists():
        logger.error(f"Diretório de entrada não encontrado: {dir_entrada}")
        raise SystemExit(1)

    arquivos = sorted(dir_entrada.rglob("*.json"))
    logger.info(f"Arquivos encontrados: {len(arquivos)}")
    if config.max_artigos is not None:
        arquivos = arquivos[: config.max_artigos]
        logger.info(f"Limite --max-artigos aplicado: processando {len(arquivos)} artigos")

    if not arquivos:
        logger.warning("Nenhum arquivo encontrado. Encerrando.")
        return

    ja_processados_filtro, validos_salvos = _carregar_checkpoints_filtro(config)
    filtro_concluido = len(ja_processados_filtro) >= len(arquivos)

    if filtro_concluido:
        pendentes_ext = _pendentes_extracao(validos_salvos, config)
        if not pendentes_ext:
            logger.info("Pipeline já concluído. Encerrando.")
            return
        logger.info(
            f"Etapa 1 já concluída ({len(validos_salvos)} válidos). "
            f"Retomando Etapa 2: {len(pendentes_ext)} pendentes."
        )

    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    tokenizer_src = config.tokenizer_name or config.model_name
    logger.info(f"Carregando tokenizer: {tokenizer_src}")
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_src)
    tokenizer.model_max_length = int(1e30)  # desativa warning para textos > model_max_length do tokenizador

    client = AsyncOpenAI(base_url=config.api_base_url, api_key=config.api_key)
    semaphore = asyncio.Semaphore(config.max_concurrent)
    logger.info(f"API: {config.api_base_url} | concorrência: {config.max_concurrent}")
    await _aguardar_servidor(client, logger)

    inicio = time.time()

    if filtro_concluido:
        validos = validos_salvos
        stats_filtro = {
            "total": len(arquivos),
            "validos": len(validos),
            "invalidos": len(arquivos) - len(validos),
        }
    else:
        validos, invalidos = await executar_filtro(
            client, semaphore, tokenizer, arquivos, config, logger
        )
        stats_filtro = {
            "total": len(arquivos),
            "validos": len(validos),
            "invalidos": len(invalidos),
        }

    stats_extracao = await executar_extracao(
        client, semaphore, tokenizer, validos, config, logger
    )

    gerar_relatorio(stats_filtro, stats_extracao, time.time() - inicio, config, logger)


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Pipeline VZS — Vários Zero-Shot",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--filtro-temperature",   type=float, default=None,
                   help="Temperatura do filtro (sobrescreve config). Use 0.0 para determinístico.")
    p.add_argument("--extracao-temperature", type=float, default=None,
                   help="Temperatura dos prompts de extração (sobrescreve config). Use 0.0 para determinístico.")
    p.add_argument("--max-concurrent",       type=int,   default=None,
                   help="Número máximo de requisições simultâneas à API.")
    p.add_argument("--config",               type=str,   default=None,
                   help="Caminho para arquivo .config alternativo.")
    p.add_argument("--max-artigos",          type=int,   default=None,
                   help="Limita o número de artigos processados (útil para testes).")
    p.add_argument("--reprocessar-erros",    action="store_true", default=False,
                   help="Reprocessar artigos com erros parciais de parse (erros_prompts). "
                        "Artigos com _erro_pipeline são sempre reprocessados independente desta flag.")
    return p.parse_args()


def main(config: Optional[Config] = None) -> None:
    if config is None:
        args = _parse_args()
        cfg_path = Path(args.config) if args.config else CONFIG_FILE
        config = carregar_config(cfg_path)
        if args.filtro_temperature is not None:
            config.filtro_temperature = args.filtro_temperature
        if args.extracao_temperature is not None:
            config.extracao_temperature = args.extracao_temperature
        if args.max_concurrent is not None:
            config.max_concurrent = args.max_concurrent
        if args.max_artigos is not None:
            config.max_artigos = args.max_artigos
        if args.reprocessar_erros:
            config.reprocessar_erros = True
    asyncio.run(_main_async(config))


if __name__ == "__main__":
    main()
