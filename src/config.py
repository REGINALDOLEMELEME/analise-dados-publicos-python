"""
config.py — Configurações centrais do projeto.

Concentrar caminhos, endereços e parâmetros em um único arquivo é uma boa
prática: se algo mudar (por exemplo, o endereço da API), alteramos em um só
lugar e todo o projeto continua funcionando.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Caminhos do projeto
# ---------------------------------------------------------------------------
# Path(__file__) é o caminho deste arquivo. Subindo dois níveis (parents[1])
# chegamos à raiz do projeto, independentemente de onde o comando foi executado.
RAIZ = Path(__file__).resolve().parents[1]

PASTA_BRUTO = RAIZ / "dados" / "bruto"          # dados exatamente como vieram da fonte
PASTA_TRATADO = RAIZ / "dados" / "tratado"      # dados limpos e validados
PASTA_IMAGENS = RAIZ / "imagens"                # gráficos gerados
PASTA_RELATORIOS = RAIZ / "relatorios"          # relatórios automáticos
PASTA_TABELAS = PASTA_RELATORIOS / "tabelas"    # tabelas de resultados (CSV)

ARQUIVO_MANIFESTO = PASTA_BRUTO / "metadados_coleta.json"
ARQUIVO_TRATADO = PASTA_TRATADO / "violencia_mulher_sp.csv"
ARQUIVO_LOG = PASTA_RELATORIOS / "execucao.log"

# ---------------------------------------------------------------------------
# Fonte de dados: Secretaria da Segurança Pública do Estado de São Paulo
# ---------------------------------------------------------------------------
URL_PAGINA = "https://www.ssp.sp.gov.br/estatistica/violencia-contra-a-mulher"
URL_BASE = "https://www.ssp.sp.gov.br"
# Lista de anos que o próprio portal disponibiliza
URL_ANOS = f"{URL_BASE}/assets/estatistica/violenciaMulher.json"
# Dados mensais de um ano (o "{ano}" é substituído na hora da coleta)
URL_DADOS_ANO = f"{URL_BASE}/v1/ViolenciaMulher/RecuperaDadosPorAno?ano={{ano}}"
URL_NOTA_TECNICA = (
    f"{URL_BASE}/assets/download/"
    "NOTA%20TECNICA%20VIOLENCIA%20CONTRA%20A%20MULHER%2028FEV24.pdf"
)

# Identificação educada do nosso programa para o servidor
USER_AGENT = "analise-dados-publicos-python/1.0 (projeto educacional)"
TIMEOUT_SEGUNDOS = 60
PAUSA_ENTRE_REQUISICOES = 1.0  # segundos — evita sobrecarregar o servidor público

# ---------------------------------------------------------------------------
# Regiões do Estado, conforme a SSP divulga
# ---------------------------------------------------------------------------
REGIOES = {
    "capital": "Capital",
    "demacro": "Grande SP (exceto Capital)",
    "interior": "Interior",
}

# ---------------------------------------------------------------------------
# Regimes metodológicos
# ---------------------------------------------------------------------------
# A Nota Técnica da SSP (fev/2024) informa que a forma de contar os crimes
# mudou ao longo do tempo. Números de regimes diferentes NÃO devem ser
# comparados diretamente. Cada linha: (ano_inicio, ano_fim, código, descrição)
REGIMES_METODOLOGICOS = [
    (2011, 2017, "R0", "Anterior à nota técnica: critérios de contagem não documentados pela SSP"),
    (2018, 2022, "R1", "Crimes contra a vida e estupros por vítima (fonte R.D.O.); demais naturezas via B.E.E. da Polícia Civil"),
    (2023, 2023, "R2", "Crimes contra a vida e estupros via Sistema Estadual de Estatística e SP VIDA; demais naturezas via B.E.E."),
    (2024, 9999, "R3", "Demais naturezas passam a contar só casos vinculados à violência doméstica (fonte SPJ)"),
]

# ---------------------------------------------------------------------------
# Classificação didática das naturezas criminais
# ---------------------------------------------------------------------------
CATEGORIAS = {
    "HOMICÍDIO DOLOSO (exclui FEMINICÍDIO)": "Contra a vida",
    "FEMINICÍDIO": "Contra a vida",
    "HOMICÍDIO DOLOSO - TOTAL": "Contra a vida",
    "HOMICÍDIO CULPOSO": "Contra a vida",
    "TENTATIVA DE HOMICÍDIO": "Contra a vida",
    "LESÃO CORPORAL DOLOSA": "Integridade física e psicológica",
    "MAUS TRATOS": "Integridade física e psicológica",
    "AMEAÇA": "Integridade física e psicológica",
    "CONSTRANGIMENTO ILEGAL": "Integridade física e psicológica",
    "PERSEGUIR": "Integridade física e psicológica",
    "VIOLÊNCIA PSICOLÓGICA CONTRA A MULHER": "Integridade física e psicológica",
    "ESTUPRO CONSUMADO": "Dignidade sexual",
    "ESTUPRO TENTADO": "Dignidade sexual",
    "ESTUPRO DE VULNERÁVEL CONSUMADO": "Dignidade sexual",
    "ESTUPRO DE VULNERÁVEL TENTADO": "Dignidade sexual",
    "OUTROS C/C/ DIGNIDADE SEXUAL": "Dignidade sexual",
    "DIVULGAÇÃO DE FOTOS/VÍDEOS ÍNTIMOS": "Dignidade sexual",
    "CALÚNIA - DIFAMAÇÃO - INJÚRIA": "Honra e patrimônio",
    "DANO": "Honra e patrimônio",
    "INVASÃO DE DOMICÍLIO": "Honra e patrimônio",
    "DESCUMPRIMENTO DE MEDIDA PROTETIVA DE URGÊNCIA": "Descumprimento de medida protetiva",
}

# Naturezas que são SOMA de outras. Elas ficam na base (para conferência),
# mas são marcadas para não serem somadas novamente e gerar dupla contagem.
NATUREZAS_AGREGADAS = {"HOMICÍDIO DOLOSO - TOTAL"}
