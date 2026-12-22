# Registro de Decisões Metodológicas

Este documento registra **cada escolha feita durante o estudo**, com a justificativa e o impacto.
O objetivo é que qualquer pessoa — avaliador, aluno ou outro analista — consiga entender
*por que* o resultado é o que é, e refazer o estudo chegando aos mesmos números.

Formato de cada decisão: **contexto → decisão → justificativa → onde é aplicada no código**.

---

### D1 — Fonte de dados: API pública da SSP-SP

- **Contexto:** a página [Violência contra a Mulher da SSP-SP](https://www.ssp.sp.gov.br/estatistica/violencia-contra-a-mulher) exibe tabelas interativas e oferece planilhas `.xlsx` para download.
- **Decisão:** usar a API JSON que alimenta as tabelas da própria página (`/v1/ViolenciaMulher/RecuperaDadosPorAno`). As planilhas foram descartadas.
- **Justificativa:** as planilhas tratam de outro tema (reclassificação de homicídios) e contêm números de boletins de ocorrência. A API traz apenas **contagens agregadas** (sem nenhum dado pessoal), é pública, não exige login nem chave e cobre toda a série histórica.
- **Código:** `src/config.py` (endereços), `src/coletar.py`.

### D2 — Dado bruto imutável, com manifesto e hash

- **Decisão:** salvar a resposta da API **byte a byte**, sem nenhuma alteração, e registrar em `dados/bruto/metadados_coleta.json` a URL, a data e hora (UTC), o status HTTP, o número de registros e o **hash SHA-256** de cada arquivo.
- **Justificativa:** garante a cadeia de custódia do dado. Se um arquivo bruto for alterado, o hash deixa de conferir e a verificação V01 reprova a execução.
- **Código:** `src/coletar.py` (`coletar`, `verificar_integridade`); verificação V01 em `src/preparar.py`.

### D3 — Valores nulos: remover, nunca imputar

- **Decisão:** linhas sem contagem são removidas e contabilizadas no relatório de validação.
- **Justificativa:** não existe forma estatisticamente honesta de "estimar" um número de crimes que não foi publicado. Imputar (preencher com média, por exemplo) criaria dados que não existem.
- **Resultado nesta coleta:** 0 linhas com nulos.
- **Código:** `src/preparar.py` → `limpar()`.

### D4 — Anos incompletos fora das comparações anuais

- **Contexto:** 2011 tem apenas set–dez; o ano corrente (2026) tem apenas jan–out na data da coleta.
- **Decisão:** anos incompletos ficam na base (coluna `ano_completo = False`), mas **não entram em totais anuais**. O ano corrente é usado apenas em comparação com **os mesmos meses** do ano anterior (análise A2).
- **Justificativa:** somar 10 meses e comparar com 12 meses produziria uma queda artificial.
- **Código:** `src/preparar.py` → `enriquecer()`; `src/analisar.py` → `totais_anuais()` e `a2_feminicidio()`.

### D5 — Regimes metodológicos: só comparar o que é comparável

- **Contexto:** a [Nota Técnica da SSP (fev/2024)](nota_tecnica_ssp_violencia_contra_mulher_2024.pdf) informa que a forma de contagem mudou em 2018, 2023 e 2024.
- **Decisão:** cada ano recebe um código de regime (R0 a R3), e **variações só são interpretadas dentro do mesmo regime**.

| Regime | Anos | O que caracteriza |
|---|---|---|
| R0 | 2011–2017 | Anterior à nota técnica: critérios não documentados |
| R1 | 2018–2022 | Crimes contra a vida e estupros contados **por vítima** (fonte R.D.O.); demais naturezas via Boletim Estatístico Eletrônico (B.E.E.) |
| R2 | 2023 | Crimes contra a vida e estupros via Sistema Estadual de Estatística e SP VIDA; demais naturezas via B.E.E. |
| R3 | 2024 em diante | Demais naturezas passam a contar **apenas casos vinculados à violência doméstica** (fonte SPJ), após inconsistências identificadas no B.E.E. |

- **Código:** `src/config.py` → `REGIMES_METODOLOGICOS`; coluna `regime_metodologico` na base tratada.

### D6 — Critério objetivo para "quebra de série"

- **Decisão:** um salto anual é sinalizado como possível quebra de série quando a variação é **≥ +100%** (dobrou) ou **≤ −50%** (caiu pela metade), **desde que o ano anterior tenha pelo menos 50 registros**.
- **Justificativa:** fenômenos sociais raramente dobram de um ano para o outro; saltos desse porte indicam mudança na forma de medir. A base mínima evita falsos alarmes em séries pequenas (ex.: 3 → 7 casos = +133%).
- **Código:** `src/analisar.py` → `a1_quebras_de_serie()`.

### D7 — Sazonalidade medida dentro de cada ano, com estatísticas robustas

- **Decisão:** índice sazonal = registros do mês ÷ média mensal do mesmo ano × 100. Entre os anos, usa-se a **mediana** e o **intervalo interquartil** (Q1–Q3).
- **Justificativa:** comparar cada mês com o próprio ano anula o efeito das mudanças de metodologia (que mudam o *nível* da série, não o *padrão* dentro do ano). Mediana e quartis não são distorcidos por anos atípicos como 2020.
- **Código:** `src/analisar.py` → `a4_sazonalidade()`.

### D8 — Total de homicídios recalculado como soma das partes

- **Contexto:** a verificação V07 encontrou 3 meses (de 106) em que o "Homicídio doloso – total" publicado pela SSP difere da soma "homicídio (exclui feminicídio) + feminicídio" (2019/04: −1; 2022/01: −8; 2025/02: −1).
- **Decisão:** registrar como **alerta** (não bloqueia o estudo) e, na análise A3, usar o total recalculado como soma das partes. O valor publicado é mantido na tabela para comparação.
- **Justificativa:** a diferença é pequena (máx. 8 vítimas em um mês) e a soma das partes garante que a proporção de feminicídios seja internamente coerente (nunca acima de 100%).
- **Código:** `src/preparar.py` → `validar()` (V07); `src/analisar.py` → `a3_proporcao_feminicidio()`.

### D9 — Naturezas agregadas não entram em somatórios

- **Decisão:** "HOMICÍDIO DOLOSO – TOTAL" é marcada com `eh_agregado = True` e excluída de somas entre naturezas.
- **Justificativa:** ela já é a soma de duas outras naturezas; somá-la novamente causaria **dupla contagem**.
- **Código:** `src/config.py` → `NATUREZAS_AGREGADAS`; `src/analisar.py` → `a5_regime_atual()`.

### D10 — Números absolutos, sem taxa por habitante

- **Decisão:** o estudo trabalha com contagens absolutas.
- **Justificativa:** a fonte não divulga a população feminina por recorte (Capital / Grande SP / Interior) e cruzar com outra base exigiria compatibilizar recortes territoriais diferentes. Fica registrado como **limitação** e **próximo passo** (cruzamento com estimativas populacionais do IBGE).

### D11 — Efeito da pandemia comparado dentro do regime R1

- **Decisão:** a comparação 2019 → 2020 (análise A6) é válida porque os dois anos pertencem ao mesmo regime (R1).
- **Cuidado de interpretação:** queda de **registros** não significa necessariamente queda de **violência** — no isolamento, vítimas tiveram mais dificuldade de chegar a uma delegacia (hipótese de subnotificação).
