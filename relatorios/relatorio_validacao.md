# Relatório de Validação dos Dados

Gerado automaticamente em 22/12/2026 13:24 por `src/preparar.py`.

## Resumo da limpeza

| Etapa | Quantidade |
|---|---:|
| Linhas lidas dos arquivos brutos | 2968 |
| Linhas removidas por valores nulos | 0 |
| Linhas removidas por duplicidade | 0 |
| Linhas na base tratada | 2968 |

## Cobertura da base tratada

- Período: 09/2011 a 10/2026
- Naturezas criminais distintas: 21
- Total de ocorrências registradas (sem naturezas agregadas): 2.919.006

## Verificações de qualidade

Severidade **bloqueante**: se falhar, a execução é interrompida. Severidade **alerta**: a falha é registrada e tratada por uma decisão documentada em `docs/REGISTRO_DE_DECISOES.md`.

| Código | Verificação | Severidade | Resultado | Detalhe |
|---|---|---|---|---|
| V01 | Arquivos brutos íntegros (hash SHA-256 confere com o manifesto) | bloqueante | ✅ Aprovado | 16/16 arquivos íntegros |
| V02 | Nenhum valor nulo nas contagens | bloqueante | ✅ Aprovado | 0 nulos |
| V03 | Nenhuma duplicidade de (ano, mês, natureza) | bloqueante | ✅ Aprovado | 0 duplicados |
| V04 | Nenhuma contagem negativa | bloqueante | ✅ Aprovado | 0 valores negativos |
| V05 | Meses dentro do intervalo 1 a 12 | bloqueante | ✅ Aprovado | 0 meses inválidos |
| V06 | Capital + Grande SP + Interior = Total (em cada linha) | bloqueante | ✅ Aprovado | 0 linhas divergentes de 2968 |
| V07 | Homicídio doloso total = homicídio (exclui feminicídio) + feminicídio | alerta | ⚠️ Alerta | 3 meses divergentes de 106 (2019/04: -1, 2022/01: -8, 2025/02: -1) — tratado pela decisão D8 |
| V08 | Todas as naturezas classificadas em uma categoria | bloqueante | ✅ Aprovado | todas classificadas |
| V09 | Identificação de anos incompletos | alerta | ✅ Aprovado | 2011: meses 9 a 12; 2026: meses 1 a 10 — tratado pela decisão D4 |

## Regimes metodológicos aplicados

| Regime | Anos | Descrição |
|---|---|---|
| R0 | 2011–2017 | Anterior à nota técnica: critérios de contagem não documentados pela SSP |
| R1 | 2018–2022 | Crimes contra a vida e estupros por vítima (fonte R.D.O.); demais naturezas via B.E.E. da Polícia Civil |
| R2 | 2023–2023 | Crimes contra a vida e estupros via Sistema Estadual de Estatística e SP VIDA; demais naturezas via B.E.E. |
| R3 | 2024 em diante | Demais naturezas passam a contar só casos vinculados à violência doméstica (fonte SPJ) |
