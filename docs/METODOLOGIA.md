# Metodologia

O estudo segue o **CRISP-DM** (*Cross-Industry Standard Process for Data Mining*), modelo de processo
amplamente usado em projetos de dados. Ele organiza o trabalho em fases com entradas, saídas e critérios
de conclusão bem definidos, o que torna o processo **auditável** e **reprodutível**.

```mermaid
flowchart LR
    F1[1. Entendimento<br/>do problema] --> F2[2. Entendimento<br/>dos dados]
    F2 --> F3[3. Preparação<br/>e validação]
    F3 --> F4[4. Análise]
    F4 --> F5[5. Avaliação]
    F5 --> F6[6. Comunicação]
    F5 -. nova pergunta .-> F2
```

## Fases, entradas, saídas e critérios de conclusão

| Fase | Atividades | Saídas (artefatos rastreáveis) | Critério para avançar |
|---|---|---|---|
| **1. Entendimento do problema** | Definir objetivo, perguntas de pesquisa e escopo | Seções 2 e 3 do `README.md` | Perguntas respondíveis com dados públicos |
| **2. Entendimento dos dados** | Localizar a fonte, entender a estrutura da API, ler a Nota Técnica, explorar a série | `notebooks/analise.ipynb`, `docs/DICIONARIO_DE_DADOS.md`, `docs/nota_tecnica_...pdf` | Estrutura e limitações conhecidas e documentadas |
| **3. Preparação e validação** | Coletar, guardar o bruto com hash, limpar, enriquecer e validar | `dados/bruto/*`, `dados/tratado/violencia_mulher_sp.csv`, `relatorios/relatorio_validacao.md` | Nenhuma verificação **bloqueante** reprovada |
| **4. Análise** | Executar as análises A1–A7 | `relatorios/tabelas/a*.csv`, `imagens/a*.png` | Cada pergunta de pesquisa com ao menos uma análise |
| **5. Avaliação** | Confrontar resultados com a metodologia da fonte; listar limitações | `relatorios/resultados.md`, seção de limitações do `README.md` | Nenhuma conclusão compara regimes diferentes |
| **6. Comunicação** | Redigir conclusões, gráficos e documentação | `README.md` | Todos os números do README rastreáveis até uma tabela |

## Cadeia de rastreabilidade

Qualquer número do README pode ser seguido até a fonte oficial:

```text
README.md  (ex.: "feminicídio +98,5% entre 2018 e 2025")
   └── relatorios/resultados.md            seção A2
        └── relatorios/tabelas/a2_feminicidio_por_regiao.csv
             └── src/analisar.py → a2_feminicidio()
                  └── dados/tratado/violencia_mulher_sp.csv     (validado: relatorio_validacao.md)
                       └── src/preparar.py → limpar(), enriquecer(), validar()
                            └── dados/bruto/ssp_violencia_mulher_2018.json ... _2025.json
                                 └── metadados_coleta.json  (URL, data/hora, SHA-256)
                                      └── API pública da SSP-SP
```

## Garantias de reprodutibilidade

| Garantia | Como é obtida |
|---|---|
| Mesmos dados | Bruto versionado no repositório + hash SHA-256 conferido a cada execução (`--offline`) |
| Mesmo código | Versionamento com Git |
| Mesmo ambiente | Versões fixadas em `requirements.txt` |
| Mesmo processo | Um único comando executa todas as fases, na ordem (`python main.py`) |
| Execução auditável | Log com data/hora de cada etapa em `relatorios/execucao.log` |
| Qualidade verificada | 9 verificações automáticas (V01–V09) + testes automatizados (`pytest`) |
| Decisões explícitas | `docs/REGISTRO_DE_DECISOES.md` (D1–D11) |

## Verificações de qualidade (V01–V09)

| Código | Verificação | Severidade |
|---|---|---|
| V01 | Hash SHA-256 dos arquivos brutos confere com o manifesto | bloqueante |
| V02 | Nenhum valor nulo nas contagens | bloqueante |
| V03 | Nenhuma duplicidade de (ano, mês, natureza) | bloqueante |
| V04 | Nenhuma contagem negativa | bloqueante |
| V05 | Meses entre 1 e 12 | bloqueante |
| V06 | Capital + Grande SP + Interior = Total | bloqueante |
| V07 | Homicídio doloso total = partes | alerta (D8) |
| V08 | Todas as naturezas classificadas | bloqueante |
| V09 | Identificação de anos incompletos | alerta (D4) |

**Bloqueante:** se falhar, a execução para — preferimos não concluir nada a concluir sobre dados inconsistentes.
**Alerta:** a falha é registrada no relatório e tratada por uma decisão documentada.
