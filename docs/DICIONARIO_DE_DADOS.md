# Dicionário de Dados

## Base tratada — `dados/tratado/violencia_mulher_sp.csv`

Granularidade: **uma linha = uma natureza criminal em um mês**.

| Coluna | Tipo | Descrição | Exemplo |
|---|---|---|---|
| `data` | data | Primeiro dia do mês de referência | `2025-03-01` |
| `ano` | inteiro | Ano de referência | `2025` |
| `mes` | inteiro | Mês de referência (1 a 12) | `3` |
| `regime_metodologico` | texto | Regime de contagem da SSP (R0 a R3) — ver decisão D5 | `R3` |
| `ano_completo` | booleano | `True` se o ano tem os 12 meses publicados — ver decisão D4 | `True` |
| `categoria` | texto | Agrupamento didático da natureza (definido em `src/config.py`) | `Contra a vida` |
| `natureza` | texto | Nome da natureza criminal exatamente como publicado pela SSP | `FEMINICÍDIO` |
| `codigo_natureza` | texto | Código sem acentos, útil para programação | `feminicidio` |
| `eh_agregado` | booleano | `True` se a natureza é soma de outras (não somar de novo) — ver D9 | `False` |
| `ordem_ssp` | inteiro | Ordem de exibição da natureza no portal da SSP | `2` |
| `capital` | inteiro | Registros no município de São Paulo | `5` |
| `demacro` | inteiro | Registros nos demais municípios da Região Metropolitana (Grande SP, exceto a Capital) | `3` |
| `interior` | inteiro | Registros nos demais municípios do Estado | `17` |
| `total` | inteiro | Soma das três regiões (conferida pela verificação V06) | `25` |

### Unidade de contagem

Segundo a Nota Técnica da SSP:
- **Homicídio doloso, feminicídio, estupro e estupro de vulnerável:** quantidade de **vítimas** (2018 em diante).
- **Demais naturezas:** quantidade de **ocorrências**; a partir de 2024, somente as vinculadas à violência doméstica.

## Dados brutos — `dados/bruto/`

| Arquivo | Conteúdo |
|---|---|
| `ssp_violencia_mulher_AAAA.json` | Resposta original da API para o ano AAAA, sem nenhuma alteração |
| `metadados_coleta.json` | Manifesto da coleta: fonte, data/hora UTC, URL, status HTTP, bytes, nº de registros e hash SHA-256 de cada arquivo |

Estrutura do JSON bruto (simplificada):

```json
{
  "success": true,
  "data": [
    {
      "mes": 1,
      "dadosMes": [
        {"capital": 5, "demacro": 3, "interior": 17, "total": 25,
         "delito": {"idDelito": 134, "delito": "FEMINICÍDIO", "ordem": 2}}
      ]
    }
  ]
}
```

## Tabelas de resultados — `relatorios/tabelas/`

| Arquivo | Análise | Conteúdo |
|---|---|---|
| `a1_quebras_de_serie.csv` | A1 | Saltos anuais bruscos, com indicação de mudança de regime |
| `a2_feminicidio_por_regiao.csv` | A2 | Feminicídios por ano e região, com % no Interior |
| `a3_proporcao_feminicidio.csv` | A3 | Homicídios dolosos de mulheres (publicado e recalculado) e % de feminicídios |
| `a4_sazonalidade.csv` | A4 | Índice sazonal por mês: média, desvio-padrão, mediana, Q1 e Q3 |
| `a5_comparacao_regime_atual.csv` | A5 | Todas as naturezas nos dois últimos anos completos do regime R3 |
| `a6_pandemia.csv` | A6 | Naturezas selecionadas em 2019, 2020 e 2021 |
| `a7_violencia_sexual.csv` | A7 | Estupro e estupro de vulnerável, razão e percentual |
