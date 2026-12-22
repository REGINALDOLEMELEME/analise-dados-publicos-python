"""
preparar.py — FASE 2: Preparação (limpeza, enriquecimento e validação).

O que este módulo faz:
1. Lê os arquivos JSON brutos e os transforma em uma tabela (DataFrame).
2. Limpa: padroniza textos, corrige tipos, trata nulos e duplicados.
3. Enriquece: acrescenta data, categoria do crime e regime metodológico.
4. Valida: executa verificações automáticas de qualidade e gera um
   relatório com o resultado de cada uma (aprovado/reprovado).

Regra de ouro: nunca alteramos o dado bruto. Toda transformação gera
um NOVO arquivo em dados/tratado/, e cada decisão fica registrada.
"""

import json
import logging
import unicodedata
from datetime import datetime

import pandas as pd

from src import config

log = logging.getLogger(__name__)

COLUNAS_CONTAGEM = ["capital", "demacro", "interior", "total"]


# ---------------------------------------------------------------------------
# 1. Leitura
# ---------------------------------------------------------------------------
def json_para_linhas(dados: dict, ano: int) -> list[dict]:
    """Converte a resposta da API (aninhada) em uma lista de linhas simples.

    A API devolve: ano -> meses -> naturezas. Para analisar, precisamos de
    uma tabela "longa", em que cada linha é: um mês + uma natureza criminal.
    """
    linhas = []
    for mes in dados["data"]:
        for item in mes["dadosMes"]:
            linhas.append({
                "ano": ano,
                "mes": mes["mes"],
                "natureza": item["delito"]["delito"],
                "ordem_ssp": item["delito"]["ordem"],
                "capital": item.get("capital"),
                "demacro": item.get("demacro"),
                "interior": item.get("interior"),
                "total": item.get("total"),
            })
    return linhas


def carregar_bruto() -> pd.DataFrame:
    """Lê todos os arquivos brutos listados no manifesto da coleta."""
    manifesto = json.loads(config.ARQUIVO_MANIFESTO.read_text(encoding="utf-8"))
    linhas = []
    for item in manifesto["arquivos"]:
        caminho = config.PASTA_BRUTO / item["arquivo"]
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        linhas.extend(json_para_linhas(dados, item["ano"]))
    df = pd.DataFrame(linhas)
    log.info("Dados brutos carregados: %d linhas, %d colunas", *df.shape)
    return df


# ---------------------------------------------------------------------------
# 2. Limpeza
# ---------------------------------------------------------------------------
def gerar_codigo(texto: str) -> str:
    """Cria um código simples a partir do nome (ex.: 'LESÃO CORPORAL' -> 'lesao_corporal')."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    permitido = "".join(c if c.isalnum() else "_" for c in sem_acento.lower())
    return "_".join(parte for parte in permitido.split("_") if parte)


def limpar(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Aplica a limpeza e devolve (tabela limpa, resumo do que foi feito)."""
    resumo = {"linhas_entrada": len(df)}
    df = df.copy()

    # 2.1 Textos: remove espaços extras no início/fim e espaços duplicados
    df["natureza"] = df["natureza"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)

    # 2.2 Tipos: contagens devem ser números. Valores inválidos viram NaN (nulo)
    for coluna in COLUNAS_CONTAGEM + ["ano", "mes"]:
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

    # 2.3 Nulos: não é possível "inventar" uma contagem de crimes.
    #     Linhas sem contagem são removidas e registradas (decisão D3).
    nulos = df[COLUNAS_CONTAGEM + ["ano", "mes"]].isna().any(axis=1)
    resumo["linhas_com_nulos_removidas"] = int(nulos.sum())
    df = df[~nulos]

    # 2.4 Duplicados: a mesma natureza no mesmo mês não pode aparecer duas vezes
    duplicados = df.duplicated(subset=["ano", "mes", "natureza"], keep="first")
    resumo["linhas_duplicadas_removidas"] = int(duplicados.sum())
    df = df[~duplicados]

    # Depois de tratar os nulos, podemos converter com segurança para inteiro
    df = df.astype({c: "int64" for c in COLUNAS_CONTAGEM + ["ano", "mes"]})

    resumo["linhas_saida"] = len(df)
    log.info("Limpeza: %s", resumo)
    return df.reset_index(drop=True), resumo


# ---------------------------------------------------------------------------
# 3. Enriquecimento
# ---------------------------------------------------------------------------
def regime_do_ano(ano: int) -> str:
    """Devolve o código do regime metodológico (R0, R1, R2, R3) de um ano."""
    for inicio, fim, codigo, _ in config.REGIMES_METODOLOGICOS:
        if inicio <= ano <= fim:
            return codigo
    return "desconhecido"


def enriquecer(df: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta colunas que facilitam a análise e a rastreabilidade."""
    df = df.copy()
    df["data"] = pd.to_datetime(dict(year=df["ano"], month=df["mes"], day=1))
    df["codigo_natureza"] = df["natureza"].map(gerar_codigo)
    df["categoria"] = df["natureza"].map(config.CATEGORIAS).fillna("Não classificada")
    df["eh_agregado"] = df["natureza"].isin(config.NATUREZAS_AGREGADAS)
    df["regime_metodologico"] = df["ano"].map(regime_do_ano)

    # Um ano só é "completo" se tiver os 12 meses publicados
    meses_por_ano = df.groupby("ano")["mes"].nunique()
    df["ano_completo"] = df["ano"].map(meses_por_ano == 12)

    colunas = ["data", "ano", "mes", "regime_metodologico", "ano_completo",
               "categoria", "natureza", "codigo_natureza", "eh_agregado", "ordem_ssp",
               "capital", "demacro", "interior", "total"]
    return df[colunas].sort_values(["ano", "mes", "ordem_ssp"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 4. Validação
# ---------------------------------------------------------------------------
def validar(df: pd.DataFrame, integridade: list[dict] | None = None) -> list[dict]:
    """Executa as verificações de qualidade. Cada uma vira uma linha do relatório."""
    checagens = []

    def registrar(codigo, descricao, aprovado, detalhe, severidade="bloqueante"):
        # severidade "bloqueante": se falhar, o estudo é interrompido.
        # severidade "alerta": a falha é registrada e tratada por uma decisão documentada.
        checagens.append({"codigo": codigo, "descricao": descricao, "aprovado": bool(aprovado),
                          "detalhe": detalhe, "severidade": severidade})

    if integridade is not None:
        falhas = [i["arquivo"] for i in integridade if not i["integro"]]
        registrar("V01", "Arquivos brutos íntegros (hash SHA-256 confere com o manifesto)",
                  not falhas, f"{len(integridade) - len(falhas)}/{len(integridade)} arquivos íntegros")
    else:
        registrar("V01", "Arquivos brutos íntegros (hash SHA-256 confere com o manifesto)",
                  True, "Dados coletados nesta execução; hashes gravados no manifesto")

    n_nulos = int(df[COLUNAS_CONTAGEM].isna().sum().sum())
    registrar("V02", "Nenhum valor nulo nas contagens", n_nulos == 0, f"{n_nulos} nulos")

    n_dup = int(df.duplicated(subset=["ano", "mes", "natureza"]).sum())
    registrar("V03", "Nenhuma duplicidade de (ano, mês, natureza)", n_dup == 0, f"{n_dup} duplicados")

    n_neg = int((df[COLUNAS_CONTAGEM] < 0).sum().sum())
    registrar("V04", "Nenhuma contagem negativa", n_neg == 0, f"{n_neg} valores negativos")

    n_mes = int((~df["mes"].between(1, 12)).sum())
    registrar("V05", "Meses dentro do intervalo 1 a 12", n_mes == 0, f"{n_mes} meses inválidos")

    soma = df["capital"] + df["demacro"] + df["interior"]
    n_soma = int((soma != df["total"]).sum())
    registrar("V06", "Capital + Grande SP + Interior = Total (em cada linha)",
              n_soma == 0, f"{n_soma} linhas divergentes de {len(df)}")

    # A natureza "HOMICÍDIO DOLOSO - TOTAL" deve ser a soma das duas partes
    pivo = df.pivot_table(index=["ano", "mes"], columns="natureza", values="total", aggfunc="sum")
    partes = ["HOMICÍDIO DOLOSO (exclui FEMINICÍDIO)", "FEMINICÍDIO", "HOMICÍDIO DOLOSO - TOTAL"]
    if all(p in pivo.columns for p in partes):
        sub = pivo[partes].dropna()
        diferenca = sub[partes[2]] - (sub[partes[0]] + sub[partes[1]])
        divergentes = diferenca[diferenca != 0]
        detalhe = f"{len(divergentes)} meses divergentes de {len(sub)}"
        if len(divergentes):
            detalhe += " (" + ", ".join(f"{a}/{m:02d}: {int(d):+d}" for (a, m), d in divergentes.items()) + \
                       ") — tratado pela decisão D8"
        registrar("V07", "Homicídio doloso total = homicídio (exclui feminicídio) + feminicídio",
                  divergentes.empty, detalhe, severidade="alerta")

    nao_class = sorted(df.loc[df["categoria"] == "Não classificada", "natureza"].unique())
    registrar("V08", "Todas as naturezas classificadas em uma categoria",
              not nao_class, ", ".join(nao_class) if nao_class else "todas classificadas")

    incompletos = df.loc[~df["ano_completo"]].groupby("ano")["mes"].agg(["min", "max"])
    detalhe = "; ".join(f"{a}: meses {r['min']} a {r['max']}" for a, r in incompletos.iterrows())
    registrar("V09", "Identificação de anos incompletos", True,
              (detalhe or "nenhum ano incompleto") + " — tratado pela decisão D4", severidade="alerta")

    aprovadas = sum(c["aprovado"] for c in checagens)
    log.info("Validação: %d de %d verificações aprovadas", aprovadas, len(checagens))
    return checagens


def escrever_relatorio_validacao(checagens: list[dict], resumo_limpeza: dict, df: pd.DataFrame) -> None:
    """Gera relatorios/relatorio_validacao.md, legível por qualquer pessoa."""
    linhas = [
        "# Relatório de Validação dos Dados",
        "",
        f"Gerado automaticamente em {datetime.now():%d/%m/%Y %H:%M} por `src/preparar.py`.",
        "",
        "## Resumo da limpeza",
        "",
        "| Etapa | Quantidade |",
        "|---|---:|",
        f"| Linhas lidas dos arquivos brutos | {resumo_limpeza['linhas_entrada']} |",
        f"| Linhas removidas por valores nulos | {resumo_limpeza['linhas_com_nulos_removidas']} |",
        f"| Linhas removidas por duplicidade | {resumo_limpeza['linhas_duplicadas_removidas']} |",
        f"| Linhas na base tratada | {resumo_limpeza['linhas_saida']} |",
        "",
        "## Cobertura da base tratada",
        "",
        f"- Período: {df['data'].min():%m/%Y} a {df['data'].max():%m/%Y}",
        f"- Naturezas criminais distintas: {df['natureza'].nunique()}",
        f"- Total de ocorrências registradas (sem naturezas agregadas): "
        f"{int(df.loc[~df['eh_agregado'], 'total'].sum()):,}".replace(",", "."),
        "",
        "## Verificações de qualidade",
        "",
        "Severidade **bloqueante**: se falhar, a execução é interrompida. "
        "Severidade **alerta**: a falha é registrada e tratada por uma decisão documentada "
        "em `docs/REGISTRO_DE_DECISOES.md`.",
        "",
        "| Código | Verificação | Severidade | Resultado | Detalhe |",
        "|---|---|---|---|---|",
    ]
    for c in checagens:
        if c["aprovado"]:
            resultado = "✅ Aprovado"
        else:
            resultado = "❌ Reprovado" if c["severidade"] == "bloqueante" else "⚠️ Alerta"
        linhas.append(f"| {c['codigo']} | {c['descricao']} | {c['severidade']} | {resultado} | {c['detalhe']} |")

    linhas += ["", "## Regimes metodológicos aplicados", "",
               "| Regime | Anos | Descrição |", "|---|---|---|"]
    for inicio, fim, codigo, descricao in config.REGIMES_METODOLOGICOS:
        anos = f"{inicio}–{fim}" if fim != 9999 else f"{inicio} em diante"
        linhas.append(f"| {codigo} | {anos} | {descricao} |")

    config.PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)
    (config.PASTA_RELATORIOS / "relatorio_validacao.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Execução da fase completa
# ---------------------------------------------------------------------------
def preparar(integridade: list[dict] | None = None) -> pd.DataFrame:
    """Executa leitura, limpeza, enriquecimento e validação. Salva a base tratada."""
    bruto = carregar_bruto()
    limpo, resumo = limpar(bruto)
    tratado = enriquecer(limpo)
    checagens = validar(tratado, integridade)
    escrever_relatorio_validacao(checagens, resumo, tratado)

    reprovadas = [c["codigo"] for c in checagens if not c["aprovado"] and c["severidade"] == "bloqueante"]
    if reprovadas:
        # Preferimos parar a análise a produzir conclusões sobre dados inconsistentes
        raise RuntimeError(f"Validação reprovada: {reprovadas}. Veja relatorios/relatorio_validacao.md")

    config.PASTA_TRATADO.mkdir(parents=True, exist_ok=True)
    tratado.to_csv(config.ARQUIVO_TRATADO, index=False, encoding="utf-8")
    log.info("Base tratada salva: %s (%d linhas)",
             config.ARQUIVO_TRATADO.relative_to(config.RAIZ).as_posix(), len(tratado))
    return tratado


def carregar_tratado() -> pd.DataFrame:
    """Lê a base tratada já pronta (usado pelo notebook e pela análise)."""
    df = pd.read_csv(config.ARQUIVO_TRATADO, parse_dates=["data"], encoding="utf-8")
    df["eh_agregado"] = df["eh_agregado"].astype(bool)
    df["ano_completo"] = df["ano_completo"].astype(bool)
    return df
