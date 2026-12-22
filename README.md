# Violência contra a Mulher no Estado de São Paulo
### Análise de 14 anos de registros oficiais da SSP-SP com Python (2012–2025)

Estudo de dados públicos que coleta, valida e analisa as estatísticas oficiais de violência contra a mulher
do Estado de São Paulo, com metodologia documentada e rastreável do dado bruto até cada conclusão.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.1-150458?logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.26-013243?logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.10-11557C)
![Testes](https://img.shields.io/badge/testes-pytest-0A9EDC?logo=pytest&logoColor=white)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

---

## Sumário

1. [Resumo](#1-resumo)
2. [Contexto e problema](#2-contexto-e-problema)
3. [Objetivos e perguntas de pesquisa](#3-objetivos-e-perguntas-de-pesquisa)
4. [Fonte de dados](#4-fonte-de-dados)
5. [Metodologia](#5-metodologia)
6. [Resultados](#6-resultados)
7. [Conclusões](#7-conclusões)
8. [Limitações](#8-limitações)
9. [Como executar](#9-como-executar)
10. [Estrutura do projeto](#10-estrutura-do-projeto)
11. [Tecnologias](#11-tecnologias)
12. [Lições aprendidas e próximos passos](#12-lições-aprendidas-e-próximos-passos)
13. [Autor](#13-autor)

---

## 1. Resumo

Foram coletados **2.968 registros mensais** (set/2011 a out/2026, 21 naturezas criminais, 3 regiões) diretamente da
API pública da Secretaria da Segurança Pública de São Paulo. Antes de qualquer conclusão, os dados passaram por
**9 verificações automáticas de qualidade** e foram confrontados com a **Nota Técnica oficial da SSP**, o que revelou
que a forma de contar os crimes mudou três vezes no período. O estudo, por isso, **só compara anos que seguem a mesma
metodologia**.

**Principais achados:**

- 📈 **O feminicídio quase dobrou:** de **136** vítimas em 2018 para **270** em 2025 (**+98,5%**, média de +10,3% ao ano). O **Interior** concentra de 54% a 65% dos casos.
- 🔎 **Parte desse aumento parece ser de classificação:** o total de homicídios dolosos de mulheres ficou **estável** (368 a 461 por ano), enquanto a parcela classificada como feminicídio subiu de **29,5% para 60,4%**.
- ⚠️ **Os números brutos enganam:** **16 saltos bruscos** foram encontrados na série histórica — 11 coincidem com mudanças de metodologia documentadas, e 5 (quatro delas em 2022) não têm explicação oficial.
- 📅 **Há sazonalidade clara:** lesão corporal e ameaça atingem o **pico em janeiro** e o **mínimo em junho**, padrão que se repete há 14 anos.
- 🚨 **Novos crimes crescem rápido:** na comparação 2024 × 2025 (mesma metodologia), **perseguição (*stalking*) +46,8%**, **divulgação de imagens íntimas +45,3%** e **violência psicológica +32,0%**.

---

## 2. Contexto e problema

A Lei Estadual nº 17.431/2021 obriga o Estado de São Paulo a publicar estatísticas periódicas sobre a violência contra a
mulher. A SSP-SP disponibiliza esses números em seu portal, mas **em forma de tabelas interativas, um ano por vez**, o que
dificulta enxergar tendências de longo prazo.

Além disso, **séries históricas de segurança pública frequentemente misturam mudanças reais com mudanças na forma de medir**.
Quem olha os números sem esse cuidado pode concluir, por exemplo, que o estupro de vulnerável cresceu 1.591% de 2017 para
2018 — quando, na verdade, o que mudou foi o critério de contagem.

**Problema:** como transformar os dados públicos dispersos em uma série histórica confiável e extrair dela conclusões que
resistam a uma verificação metodológica?

---

## 3. Objetivos e perguntas de pesquisa

**Objetivo geral:** construir um processo reprodutível de coleta, validação e análise das estatísticas de violência contra a
mulher em SP, e identificar tendências, concentrações regionais e padrões temporais.

**Objetivos específicos e perguntas:**

| # | Pergunta de pesquisa | Análise |
|---|---|---|
| P1 | A série histórica é comparável ao longo de todo o período? | A1 |
| P2 | Como evoluiu o feminicídio e em que região ele se concentra? | A2 |
| P3 | O crescimento do feminicídio acompanha o total de homicídios de mulheres? | A3 |
| P4 | Existe um padrão sazonal nos registros? | A4 |
| P5 | Quais crimes mais cresceram no período comparável mais recente? | A5 |
| P6 | A pandemia de 2020 afetou os registros? | A6 |
| P7 | Qual o peso do estupro de vulnerável na violência sexual registrada? | A7 |

---

## 4. Fonte de dados

| Item | Descrição |
|---|---|
| **Órgão** | Secretaria da Segurança Pública do Estado de São Paulo (SSP-SP) |
| **Página pública** | <https://www.ssp.sp.gov.br/estatistica/violencia-contra-a-mulher> |
| **Acesso** | API JSON pública que alimenta a própria página — sem login, sem chave |
| **Período disponível** | setembro/2011 a outubro/2026 (data da coleta: 22/12/2026) |
| **Granularidade** | Mês × natureza criminal × região (Capital, Grande SP, Interior) |
| **Dados pessoais** | **Nenhum** — apenas contagens agregadas |
| **Documentação oficial** | [Nota Técnica da SSP (fev/2024)](docs/nota_tecnica_ssp_violencia_contra_mulher_2024.pdf) |

O dicionário completo está em [`docs/DICIONARIO_DE_DADOS.md`](docs/DICIONARIO_DE_DADOS.md).

---

## 5. Metodologia

O estudo segue o **CRISP-DM**, modelo de processo padrão em projetos de dados, organizado em seis fases com
entradas, saídas e critérios de conclusão. Detalhamento completo em [`docs/METODOLOGIA.md`](docs/METODOLOGIA.md).

```mermaid
flowchart LR
    A[API SSP-SP] -->|requests| B[Fase 1<br/>Coleta]
    B -->|JSON bruto + SHA-256| C[Fase 2<br/>Preparação]
    C -->|limpeza + 9 verificações| D[(Base tratada<br/>CSV)]
    D --> E[Fase 3<br/>Análise A1–A7]
    E --> F[Fase 4<br/>Avaliação]
    F --> G[Tabelas, gráficos<br/>e relatórios]
```

### 5.1 Fase 1 — Coleta (`src/coletar.py`)
- Consulta, no próprio portal, a lista de anos disponíveis e baixa cada ano pela API.
- Usa nova tentativa automática com espera progressiva (*backoff*) em caso de instabilidade e pausa de 1 s entre requisições, para não sobrecarregar o servidor público.
- Salva cada resposta **exatamente como recebida** e gera um **manifesto** com URL, data/hora, status HTTP e **hash SHA-256** de cada arquivo — a "impressão digital" que prova que os dados não foram alterados.

### 5.2 Fase 2 — Preparação e validação (`src/preparar.py`)
- **Limpeza:** padronização de textos, conversão de tipos, tratamento de nulos (removidos, nunca inventados) e de duplicados.
- **Enriquecimento:** data, categoria do crime, marcação de naturezas agregadas (evita dupla contagem) e **regime metodológico**.
- **Validação:** 9 verificações automáticas. Verificações **bloqueantes** interrompem o estudo se falharem; **alertas** são registrados e tratados por uma decisão documentada. Resultado: [`relatorios/relatorio_validacao.md`](relatorios/relatorio_validacao.md).

| Resultado da validação nesta coleta | |
|---|---|
| Verificações bloqueantes | ✅ 7 de 7 aprovadas |
| Alertas | ⚠️ 1 — em 3 de 106 meses, o "total de homicídios" publicado difere da soma das partes (tratado pela decisão D8) |

### 5.3 O ponto central: regimes metodológicos

A Nota Técnica da SSP informa que a forma de contar os crimes mudou ao longo do tempo. Cada ano recebeu um código de
**regime**, e **só são comparados anos do mesmo regime**:

| Regime | Anos | O que muda |
|---|---|---|
| **R0** | 2011–2017 | Critérios não documentados pela SSP |
| **R1** | 2018–2022 | Homicídios e estupros passam a ser contados **por vítima**, com ou sem violência doméstica |
| **R2** | 2023 | Troca dos sistemas de origem dos dados |
| **R3** | 2024 → | Demais crimes passam a contar **só casos ligados à violência doméstica**, após inconsistências no sistema anterior |

### 5.4 Fases 3 e 4 — Análise e avaliação (`src/analisar.py`)
Sete análises (A1–A7), cada uma ligada a uma pergunta de pesquisa. Cada análise gera uma tabela em `relatorios/tabelas/`,
um gráfico em `imagens/` (quando aplicável) e uma seção em [`relatorios/resultados.md`](relatorios/resultados.md),
sempre com o mesmo código no nome — o que permite rastrear qualquer número deste README.

Todas as decisões tomadas (D1–D11), com justificativa, estão em [`docs/REGISTRO_DE_DECISOES.md`](docs/REGISTRO_DE_DECISOES.md).

---

## 6. Resultados

### A1 — A série histórica tem quebras que não são fenômenos reais

![Quebras de série](imagens/a1_quebras_de_serie.png)

Com um critério objetivo (variação anual ≥ +100% ou ≤ −50%, com base mínima de 50 registros), foram detectados
**16 saltos bruscos**. **11 coincidem exatamente com as mudanças de metodologia** da SSP — por exemplo, o estupro de
vulnerável passa de **470 (2017) para 7.948 (2018)** quando a contagem passa a ser por vítima.

Dos **5 saltos restantes**, **4 ocorrem em 2022** (calúnia/difamação/injúria, constrangimento ilegal, dano e invasão de
domicílio — todos com fonte no Boletim Estatístico Eletrônico) sem mudança documentada, padrão compatível com as
**inconsistências no B.E.E. que a própria SSP reconheceu em 2024**. O quinto ("outros crimes contra a dignidade sexual",
2019) é uma série pequena e volátil.

> **Consequência metodológica:** comparar 2012 com 2025 diretamente produziria conclusões falsas. Por isso, todas as
> análises seguintes respeitam os regimes.

### A2 — O feminicídio quase dobrou e se concentra no Interior

![Feminicídio por região](imagens/a2_feminicidio_por_regiao.png)

| Indicador | Valor |
|---|---|
| Vítimas em 2018 → 2025 | **136 → 270** (**+98,5%**) |
| Crescimento médio anual (CAGR) | **+10,3% ao ano** |
| Participação do Interior | **54,4% a 65,0%** dos casos, conforme o ano |
| Parcial 2026 (jan–out) × mesmo período de 2025 | 210 × 207 (**+1,4%**) — sinal de estabilização |

### A3 — O total de homicídios de mulheres é estável; o que cresce é a parcela classificada como feminicídio

![Proporção de feminicídios](imagens/a3_proporcao_feminicidio.png)

Enquanto o feminicídio dobrou, o **total de homicídios dolosos de mulheres** oscilou entre **368 e 461 vítimas por ano**,
sem tendência de alta (reta de tendência: −1,4 vítima/ano). A proporção de feminicídios saltou de **29,5% (2018) para 60,4% (2025)**.

**Interpretação:** parte relevante do crescimento do feminicídio provavelmente reflete **mais casos sendo corretamente
enquadrados** como feminicídio pelas delegacias (a qualificadora existe desde 2015 e sua aplicação vem se consolidando), e
não apenas mais mortes. As duas leituras não se excluem, mas esta distinção é essencial para avaliar políticas públicas.

### A4 — Sazonalidade: picos no verão, mínimos no inverno

![Sazonalidade](imagens/a4_sazonalidade.png)

Comparando cada mês com a média do próprio ano (o que anula o efeito das mudanças de metodologia):

| Natureza | Pico | Mínimo |
|---|---|---|
| Lesão corporal dolosa | **janeiro** (índice 109,7) | **junho** (86,9) |
| Ameaça | **janeiro** (índice 111,2) | **junho** (89,6) |

A diferença entre pico e vale chega a **cerca de 23 pontos** — informação útil para planejar o reforço de equipes
e campanhas de prevenção nos períodos de festas e férias de verão.

### A5 — No período comparável mais recente, crescem os "novos" crimes

![Comparação 2024 x 2025](imagens/a5_comparacao_regime_atual.png)

Comparação 2024 × 2025, ambos no regime R3:

| Natureza | 2024 | 2025 | Variação |
|---|---:|---:|---:|
| Perseguição (*stalking*) | 34.180 | 50.168 | **+46,8%** |
| Divulgação de fotos/vídeos íntimos | 559 | 812 | **+45,3%** |
| Violência psicológica contra a mulher | 4.614 | 6.089 | **+32,0%** |
| Descumprimento de medida protetiva | 19.667 | 22.820 | **+16,0%** |
| Lesão corporal dolosa | 62.669 | 68.842 | +9,9% |
| Ameaça | 105.666 | 98.820 | −6,5% |
| **Soma de todas as naturezas** | **334.021** | **360.491** | **+7,9%** |

Perseguição (Lei 14.132/2021) e violência psicológica (Lei 14.188/2021) são tipificações recentes; seu crescimento acelerado
pode combinar aumento da violência com **maior conhecimento da lei e maior disposição para denunciar**.

### A6 — Pandemia: menos registros não significa menos violência

Na comparação 2019 → 2020 (mesmo regime R1): ameaça **−15,3%**, estupro **−18,0%**, lesão corporal **−9,2%**,
estupro de vulnerável **−7,4%**, mas feminicídio apenas **−2,7%**. A queda concentrou-se em **abril e maio de 2020**
(início do isolamento social). O fato de o crime mais grave — que depende menos da iniciativa da vítima para ser registrado —
ter variado pouco reforça a hipótese de **subnotificação** dos demais.

### A7 — Três em cada quatro estupros registrados têm vítima vulnerável

Em 2025, o estupro de vulnerável (vítimas menores de 14 anos ou sem capacidade de oferecer resistência) representou
**76,0% dos estupros consumados registrados** — **10.212 vítimas, cerca de 28 por dia**. Entre 2018 e 2025, para cada estupro
de pessoa adulta foram registrados de **2,5 a 3,5 estupros de vulnerável**.

---

## 7. Conclusões

1. **A metodologia vem antes do número.** A série da SSP passou por três mudanças de critério e tem saltos não documentados; qualquer análise que ignore isso chega a conclusões erradas. Identificar e documentar os regimes foi o passo que deu validade a todo o restante.
2. **O feminicídio cresceu de forma consistente desde 2018 (+98,5%) e é majoritariamente um fenômeno do Interior**, mas a estabilidade do total de homicídios de mulheres indica que **a melhora na classificação dos casos** explica parte desse crescimento.
3. **A violência registrada tem um calendário previsível** — picos em janeiro e vales em junho —, o que permite planejar ações preventivas.
4. **As formas de violência tipificadas mais recentemente (perseguição, violência psicológica, divulgação de imagens íntimas) são as que mais crescem**, e o descumprimento de medidas protetivas soma mais de 22 mil casos por ano — sinal de que a proteção judicial precisa de acompanhamento mais efetivo.
5. **A violência sexual registrada atinge majoritariamente vulneráveis (76%)**, o que aponta para a importância de políticas voltadas à infância.

---

## 8. Limitações

- **Registros não são o total da violência.** Os dados mostram o que chegou à polícia; a subnotificação é conhecida e varia com o tipo de crime e com o período (ver A6).
- **Números absolutos.** A fonte não traz população por região; sem taxa por 100 mil mulheres, comparações entre regiões de tamanhos diferentes devem ser feitas com cautela (decisão D10).
- **Regime R0 (2011–2017) sem documentação oficial** dos critérios de contagem — usado apenas para leitura de tendência interna e sazonalidade.
- **Dados sujeitos a retificação** pela SSP. Os resultados correspondem à coleta de 22/12/2026, cujos arquivos e hashes estão versionados neste repositório.
- **Estudo descritivo.** As análises identificam padrões e associações, não estabelecem causas.

---

## 9. Como executar

**Pré-requisitos:** Python 3.11 ou superior e Git.

```bash
# 1. Clonar o repositório
git clone https://github.com/REGINALDOLEMELEME/analise-dados-publicos-python.git
cd analise-dados-publicos-python

# 2. Criar e ativar um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Executar o estudo completo
python main.py --offline   # reproduz exatamente os resultados deste README (usa os dados versionados)
python main.py             # coleta dados atualizados da SSP-SP e refaz o estudo
```

**Outros comandos:**

```bash
python -m pytest -v                 # executa os testes automatizados
jupyter notebook notebooks/         # abre o caderno de análise exploratória
```

Ao final da execução, os resultados estão em `relatorios/resultados.md`, a validação em
`relatorios/relatorio_validacao.md`, os gráficos em `imagens/` e o log em `relatorios/execucao.log`.

---

## 10. Estrutura do projeto

```text
analise-dados-publicos-python/
├── main.py                          # ponto de entrada: executa todas as fases em ordem
├── src/
│   ├── config.py                    # caminhos, endereços, regimes e categorias
│   ├── coletar.py                   # Fase 1 — coleta, manifesto e verificação de integridade
│   ├── preparar.py                  # Fase 2 — limpeza, enriquecimento e validação
│   └── analisar.py                  # Fases 3/4 — análises A1–A7, gráficos e relatório
├── notebooks/
│   └── analise.ipynb                # análise exploratória (o "caderno de laboratório")
├── dados/
│   ├── bruto/                       # JSON original da API + metadados_coleta.json (hashes)
│   └── tratado/                     # base limpa e validada (CSV)
├── relatorios/
│   ├── relatorio_validacao.md       # resultado das 9 verificações de qualidade
│   ├── resultados.md                # todos os números das análises A1–A7
│   ├── execucao.log                 # log da última execução
│   └── tabelas/                     # uma tabela CSV por análise
├── imagens/                         # gráficos gerados (um por análise)
├── docs/
│   ├── METODOLOGIA.md               # CRISP-DM, rastreabilidade e reprodutibilidade
│   ├── REGISTRO_DE_DECISOES.md      # decisões D1–D11 com justificativas
│   ├── DICIONARIO_DE_DADOS.md       # descrição de cada coluna e arquivo
│   └── nota_tecnica_ssp_...pdf      # documentação oficial da fonte
├── tests/
│   └── test_preparar.py             # testes automatizados da limpeza e validação
├── requirements.txt
└── LICENSE
```

---

## 11. Tecnologias

| Tecnologia | Uso no projeto |
|---|---|
| **Python 3.11** | Linguagem principal |
| **requests** | Coleta via API, com novas tentativas automáticas |
| **pandas** | Limpeza, transformação, agregações e tabelas dinâmicas |
| **NumPy** | Cálculos vetorizados, taxa de crescimento composta (CAGR) e regressão linear |
| **Matplotlib** | Visualizações |
| **Jupyter** | Análise exploratória documentada |
| **pytest** | Testes automatizados |
| **hashlib / logging** | Integridade dos dados (SHA-256) e log de execução (biblioteca padrão) |

---

## 12. Lições aprendidas e próximos passos

**Lições aprendidas**
- Ler a documentação da fonte (a Nota Técnica) mudou completamente a interpretação dos dados: os maiores "crescimentos" da série eram mudanças de critério.
- Validações automáticas encontram problemas reais — a divergência no total de homicídios (V07) só foi percebida porque havia uma verificação para isso.
- Separar dado bruto, dado tratado e resultado, com um registro de cada decisão, torna o estudo defensável diante de qualquer questionamento.

**Próximos passos**
- Calcular **taxas por 100 mil mulheres** cruzando com as estimativas populacionais do IBGE.
- Desagregar por **município ou delegacia**, usando outras bases da SSP.
- Aplicar **modelos de séries temporais** (decomposição sazonal, previsão) dentro do regime R3, à medida que novos anos forem publicados.
- Automatizar a coleta mensal com **GitHub Actions** e publicar um painel interativo.

---

> 💜 **Se você ou alguém que você conhece está em situação de violência:** ligue **180** (Central de Atendimento à Mulher,
> gratuito, 24 h) ou **190** (Polícia Militar) em caso de emergência.

---

## 13. Autor

**Reginaldo da Silva Leme**
Analista de Sistemas e Desenvolvedor Backend

- LinkedIn: [linkedin.com/in/reginaldoleme](https://www.linkedin.com/in/reginaldoleme)
- E-mail: [reginaldoleme2018@gmail.com](mailto:reginaldoleme2018@gmail.com)

Projeto distribuído sob a licença MIT. Os dados são públicos e de responsabilidade da SSP-SP.
