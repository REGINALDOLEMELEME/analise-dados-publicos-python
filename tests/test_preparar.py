"""
Testes automatizados da FASE 2 (preparação).

Testes garantem que a limpeza e a validação continuam funcionando quando
o código muda. Usamos dados pequenos e inventados, em que já sabemos qual
deve ser a resposta certa.

Executar:  python -m pytest -v
"""

import pandas as pd

from src.preparar import enriquecer, gerar_codigo, json_para_linhas, limpar, regime_do_ano, validar


def resposta_api_exemplo() -> dict:
    """Imita o formato real da API da SSP-SP, com 1 mês e 2 naturezas."""
    def item(nome, ordem, c, d, i):
        return {"capital": c, "demacro": d, "interior": i, "total": c + d + i,
                "delito": {"delito": nome, "ordem": ordem}}
    return {"success": True, "data": [
        {"mes": 1, "dadosMes": [item("FEMINICÍDIO", 2, 1, 2, 3), item("AMEAÇA", 10, 10, 20, 30)]},
    ]}


def tabela_exemplo() -> pd.DataFrame:
    return pd.DataFrame(json_para_linhas(resposta_api_exemplo(), 2024))


def test_json_vira_uma_linha_por_mes_e_natureza():
    df = tabela_exemplo()
    assert len(df) == 2
    assert set(df.columns) >= {"ano", "mes", "natureza", "capital", "demacro", "interior", "total"}


def test_limpeza_remove_duplicados_e_nulos():
    df = tabela_exemplo()
    duplicada = df.iloc[[0]]
    com_nulo = df.iloc[[1]].assign(total=None, mes=2)
    sujo = pd.concat([df, duplicada, com_nulo], ignore_index=True)

    limpo, resumo = limpar(sujo)

    assert len(limpo) == 2
    assert resumo["linhas_duplicadas_removidas"] == 1
    assert resumo["linhas_com_nulos_removidas"] == 1


def test_limpeza_padroniza_espacos_no_nome():
    df = tabela_exemplo()
    df.loc[0, "natureza"] = "  FEMINICÍDIO   "
    limpo, _ = limpar(df)
    assert "FEMINICÍDIO" in limpo["natureza"].values


def test_regimes_metodologicos():
    assert regime_do_ano(2015) == "R0"
    assert regime_do_ano(2018) == "R1"
    assert regime_do_ano(2023) == "R2"
    assert regime_do_ano(2025) == "R3"


def test_codigo_sem_acentos():
    assert gerar_codigo("LESÃO CORPORAL DOLOSA") == "lesao_corporal_dolosa"
    assert gerar_codigo("CALÚNIA - DIFAMAÇÃO - INJÚRIA") == "calunia_difamacao_injuria"


def test_validacao_aprova_dados_consistentes():
    df = enriquecer(limpar(tabela_exemplo())[0])
    checagens = {c["codigo"]: c for c in validar(df)}
    assert checagens["V06"]["aprovado"]  # soma das regiões = total


def test_validacao_detecta_soma_de_regioes_errada():
    df = enriquecer(limpar(tabela_exemplo())[0])
    df.loc[0, "total"] = 999  # total que não bate com a soma das regiões
    checagens = {c["codigo"]: c for c in validar(df)}
    assert not checagens["V06"]["aprovado"]
    assert checagens["V06"]["severidade"] == "bloqueante"
