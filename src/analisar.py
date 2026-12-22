"""
analisar.py — FASES 3 e 4: Análise e Avaliação dos resultados.

Cada análise recebe um código (A1, A2, ...). O mesmo código aparece:
- no nome da tabela salva em relatorios/tabelas/;
- no nome do gráfico salvo em imagens/;
- no relatório relatorios/resultados.md e no README.

Assim, qualquer número citado no README pode ser rastreado até a tabela,
e a tabela até a base tratada e os arquivos brutos da fonte oficial.

Princípio metodológico central: só comparamos anos que pertencem ao MESMO
regime metodológico (ver config.REGIMES_METODOLOGICOS e docs/METODOLOGIA.md).
"""

import json
import logging
from datetime import datetime

import matplotlib

matplotlib.use("Agg")  # gera imagens sem precisar abrir janelas (útil em servidores)
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

from src import config

log = logging.getLogger(__name__)

# Paleta de cores usada em todos os gráficos (consistência visual)
COR_PRINCIPAL = "#7B2D8E"   # roxo — cor associada ao enfrentamento da violência contra a mulher
COR_SECUNDARIA = "#C9A0DC"
COR_NEUTRA = "#9E9E9E"
CORES_REGIOES = {"Capital": "#4A148C", "Grande SP (exceto Capital)": "#8E44AD", "Interior": "#D2B4DE"}
CORES_REGIMES = {"R0": "#F5F5F5", "R1": "#EDE7F6", "R2": "#E1F5FE", "R3": "#FFF3E0"}


# ---------------------------------------------------------------------------
# Funções auxiliares de formatação (padrão brasileiro: 1.234 e 12,5%)
# ---------------------------------------------------------------------------
def fmt_int(valor) -> str:
    return f"{int(round(valor)):,}".replace(",", ".")


def fmt_pct(valor, casas: int = 1, sinal: bool = True) -> str:
    texto = f"{valor:+.{casas}f}%" if sinal else f"{valor:.{casas}f}%"
    return texto.replace(".", ",")


def rotulo(natureza: str) -> str:
    """'LESÃO CORPORAL DOLOSA' -> 'Lesão corporal dolosa' (só a primeira letra maiúscula)."""
    return natureza.capitalize()


def eixo_milhar(ax, eixo: str = "x") -> None:
    """Formata o eixo com separador de milhar brasileiro (20.000 em vez de 20000)."""
    formatador = matplotlib.ticker.FuncFormatter(lambda v, _: fmt_int(v))
    (ax.xaxis if eixo == "x" else ax.yaxis).set_major_formatter(formatador)


def variacao_percentual(inicial, final) -> float:
    return (final / inicial - 1) * 100


def data_da_coleta() -> str:
    manifesto = json.loads(config.ARQUIVO_MANIFESTO.read_text(encoding="utf-8"))
    data = datetime.strptime(manifesto["data_coleta_utc"], "%Y-%m-%dT%H:%M:%SZ")
    return data.strftime("%d/%m/%Y")


def rodape(ax, texto_extra: str = "") -> None:
    """Escreve a fonte dos dados no rodapé do gráfico — boa prática obrigatória."""
    texto = f"Fonte: SSP-SP — Estatísticas de Violência contra a Mulher (coleta em {data_da_coleta()})."
    if texto_extra:
        texto += f"\n{texto_extra}"
    ax.figure.text(0.01, 0.01, texto, fontsize=8, color="#555555", ha="left", va="bottom")


def salvar_figura(fig, nome: str) -> None:
    config.PASTA_IMAGENS.mkdir(parents=True, exist_ok=True)
    caminho = config.PASTA_IMAGENS / nome
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)
    log.info("Gráfico salvo: %s", caminho.relative_to(config.RAIZ).as_posix())


def salvar_tabela(tabela: pd.DataFrame, nome: str) -> None:
    config.PASTA_TABELAS.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(config.PASTA_TABELAS / nome, encoding="utf-8")


def totais_anuais(df: pd.DataFrame) -> pd.DataFrame:
    """Tabela natureza x ano, somente com anos completos (12 meses)."""
    completos = df[df["ano_completo"]]
    return completos.pivot_table(index="natureza", columns="ano", values="total", aggfunc="sum")


# ---------------------------------------------------------------------------
# A1 — Detecção de quebras de série
# ---------------------------------------------------------------------------
def a1_quebras_de_serie(df: pd.DataFrame) -> dict:
    """Procura saltos anuais muito bruscos e verifica se coincidem com mudança de regime.

    Critério (decisão D6): variação anual >= +100% (o valor dobrou) ou <= -50%
    (caiu pela metade) é tratada como possível quebra de série, e não como
    mudança real do fenômeno, até que se prove o contrário. Para evitar ruído
    de séries muito pequenas (ex.: 3 -> 7 casos = +133%), só avaliamos saltos
    em que o ano anterior tem pelo menos BASE_MINIMA registros.
    """
    BASE_MINIMA = 50
    anual = totais_anuais(df)
    variacao = anual.pct_change(axis=1, fill_method=None) * 100

    regime = {ano: r for ano, r in df.groupby("ano")["regime_metodologico"].first().items()}
    registros = []
    for natureza, linha in variacao.iterrows():
        for ano, var in linha.dropna().items():
            anterior = ano - 1
            if anual.loc[natureza, anterior] < BASE_MINIMA:
                continue
            if var >= 100 or var <= -50:
                registros.append({
                    "natureza": natureza,
                    "ano_anterior": anterior,
                    "ano": ano,
                    "valor_anterior": anual.loc[natureza, anterior],
                    "valor": anual.loc[natureza, ano],
                    "variacao_pct": round(var, 1),
                    "mudou_regime": regime[anterior] != regime[ano],
                    "transicao": f"{regime[anterior]}→{regime[ano]}",
                })
    quebras = pd.DataFrame(registros)
    salvar_tabela(quebras.set_index("natureza"), "a1_quebras_de_serie.csv")

    # Gráfico: escala logarítmica permite ver no mesmo eixo crimes com
    # milhares e com centenas de registros. As faixas coloridas são os regimes.
    selecao = {
        "ESTUPRO DE VULNERÁVEL CONSUMADO": "#4A148C",
        "ESTUPRO CONSUMADO": "#8E44AD",
        "CALÚNIA - DIFAMAÇÃO - INJÚRIA": "#E67E22",
        "DANO": "#C0392B",
        "LESÃO CORPORAL DOLOSA": "#2E86C1",
        "AMEAÇA": "#17A589",
    }
    fig, ax = plt.subplots(figsize=(11, 6))
    for inicio, fim, codigo, _ in config.REGIMES_METODOLOGICOS:
        fim_plot = min(fim, anual.columns.max())
        ax.axvspan(max(inicio, anual.columns.min()) - 0.5, fim_plot + 0.5,
                   color=CORES_REGIMES[codigo], zorder=0)
        ax.text((max(inicio, anual.columns.min()) + fim_plot) / 2, 1.02, codigo,
                transform=ax.get_xaxis_transform(), ha="center", fontsize=10, fontweight="bold")
    for natureza, cor in selecao.items():
        serie = anual.loc[natureza]
        ax.plot(serie.index, serie.values, marker="o", markersize=4, color=cor,
                label=rotulo(natureza), linewidth=2)
    ax.set_yscale("log")
    ax.set_title("A1 — Quebras de série e regimes metodológicos (R0 a R3)",
                 fontsize=13, fontweight="bold", pad=22)
    ax.set_ylabel("Registros por ano (escala logarítmica)")
    ax.set_xticks(anual.columns)
    ax.tick_params(axis="x", rotation=45)
    ax.legend(fontsize=9, loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    ax.grid(axis="y", alpha=0.3, which="both")
    rodape(ax, "Faixas coloridas = regimes metodológicos definidos pela Nota Técnica da SSP (fev/2024). "
               "Apenas anos completos.")
    fig.subplots_adjust(bottom=0.2)
    salvar_figura(fig, "a1_quebras_de_serie.png")

    coincidentes = int(quebras["mudou_regime"].sum()) if not quebras.empty else 0
    nao_documentadas = quebras.loc[~quebras["mudou_regime"]]
    return {
        "n_quebras": len(quebras),
        "n_coincidentes": coincidentes,
        "nao_documentadas": [(n, int(a)) for n, a in zip(nao_documentadas["natureza"], nao_documentadas["ano"])],
        "estupro_2017": anual.loc["ESTUPRO CONSUMADO", 2017],
        "estupro_2018": anual.loc["ESTUPRO CONSUMADO", 2018],
        "vulneravel_2017": anual.loc["ESTUPRO DE VULNERÁVEL CONSUMADO", 2017],
        "vulneravel_2018": anual.loc["ESTUPRO DE VULNERÁVEL CONSUMADO", 2018],
        "calunia_2021": anual.loc["CALÚNIA - DIFAMAÇÃO - INJÚRIA", 2021],
        "calunia_2023": anual.loc["CALÚNIA - DIFAMAÇÃO - INJÚRIA", 2023],
    }


# ---------------------------------------------------------------------------
# A2 — Feminicídio: evolução e distribuição regional (2018 em diante)
# ---------------------------------------------------------------------------
def a2_feminicidio(df: pd.DataFrame) -> dict:
    fem = df[df["natureza"] == "FEMINICÍDIO"]
    completos = fem[fem["ano_completo"]]
    anual = completos.groupby("ano")[["capital", "demacro", "interior", "total"]].sum()
    anual["pct_interior"] = (anual["interior"] / anual["total"] * 100).round(1)
    salvar_tabela(anual, "a2_feminicidio_por_regiao.csv")

    primeiro, ultimo = anual.index.min(), anual.index.max()
    n_anos = ultimo - primeiro
    # Taxa de crescimento anual composta (CAGR): "quanto cresceu, em média, por ano"
    cagr = (np.power(anual.loc[ultimo, "total"] / anual.loc[primeiro, "total"], 1 / n_anos) - 1) * 100

    # Comparação do ano em curso (incompleto) com os MESMOS meses do ano anterior
    ano_parcial = fem.loc[~fem["ano_completo"], "ano"].max()
    resultado_parcial = {}
    if pd.notna(ano_parcial):
        meses = sorted(fem.loc[fem["ano"] == ano_parcial, "mes"].unique())
        atual = fem[(fem["ano"] == ano_parcial) & fem["mes"].isin(meses)]["total"].sum()
        anterior = fem[(fem["ano"] == ano_parcial - 1) & fem["mes"].isin(meses)]["total"].sum()
        resultado_parcial = {"ano_parcial": int(ano_parcial), "mes_final": int(max(meses)),
                             "parcial_atual": int(atual), "parcial_anterior": int(anterior),
                             "var_parcial": variacao_percentual(anterior, atual)}

    # Gráfico de barras empilhadas por região
    fig, ax = plt.subplots(figsize=(10, 5.5))
    base = np.zeros(len(anual))
    for coluna, nome in config.REGIOES.items():
        ax.bar(anual.index, anual[coluna], bottom=base, color=CORES_REGIOES[nome], label=nome, width=0.65)
        base += anual[coluna].to_numpy()
    for ano, total in anual["total"].items():
        ax.text(ano, total + 3, fmt_int(total), ha="center", fontsize=10, fontweight="bold")
    ax.set_title(f"A2 — Feminicídios no Estado de São Paulo por região ({primeiro}–{ultimo})",
                 fontsize=13, fontweight="bold")
    ax.set_ylabel("Vítimas por ano")
    ax.set_xticks(anual.index)
    ax.set_ylim(0, anual["total"].max() * 1.15)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    rodape(ax, "Série iniciada em 2018, primeiro ano em que a SSP publica o feminicídio separadamente.")
    fig.subplots_adjust(bottom=0.18)
    salvar_figura(fig, "a2_feminicidio_por_regiao.png")

    return {"primeiro": int(primeiro), "ultimo": int(ultimo),
            "total_primeiro": int(anual.loc[primeiro, "total"]),
            "total_ultimo": int(anual.loc[ultimo, "total"]),
            "var_total": variacao_percentual(anual.loc[primeiro, "total"], anual.loc[ultimo, "total"]),
            "cagr": cagr,
            "pct_interior_min": anual["pct_interior"].min(),
            "pct_interior_max": anual["pct_interior"].max(),
            **resultado_parcial}


# ---------------------------------------------------------------------------
# A3 — Proporção de feminicídios entre os homicídios dolosos de mulheres
# ---------------------------------------------------------------------------
def a3_proporcao_feminicidio(df: pd.DataFrame) -> dict:
    """Se o total de homicídios de mulheres fica estável e o feminicídio cresce,
    parte do crescimento pode vir de MELHOR CLASSIFICAÇÃO dos casos, e não só
    de mais mortes. Esta análise testa essa hipótese."""
    anual = totais_anuais(df)
    # Decisão D8: a SSP publica um "total" que diverge da soma das partes em
    # poucos meses (ver V07). Recalculamos o total como soma das partes para
    # que a proporção seja internamente coerente.
    feminicidio = anual.loc["FEMINICÍDIO"].dropna()
    outros = anual.loc["HOMICÍDIO DOLOSO (exclui FEMINICÍDIO)", feminicidio.index]
    tabela = pd.DataFrame({
        "homicidio_doloso_total_publicado": anual.loc["HOMICÍDIO DOLOSO - TOTAL", feminicidio.index],
        "homicidio_doloso_total": outros + feminicidio,
        "feminicidio": feminicidio,
    })
    tabela["pct_feminicidio"] = (tabela["feminicidio"] / tabela["homicidio_doloso_total"] * 100).round(1)
    salvar_tabela(tabela, "a3_proporcao_feminicidio.csv")

    # Gráfico: barras = total de homicídios dolosos de mulheres; parte escura = feminicídios
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar(tabela.index, tabela["homicidio_doloso_total"], color=COR_NEUTRA, alpha=0.45,
           width=0.65, label="Homicídio doloso de mulheres (total)")
    ax.bar(tabela.index, tabela["feminicidio"], color=COR_PRINCIPAL, width=0.65,
           label="Classificados como feminicídio")
    for ano, linha in tabela.iterrows():
        ax.text(ano, linha["feminicidio"] / 2, fmt_pct(linha["pct_feminicidio"], 0, sinal=False),
                ha="center", va="center", color="white", fontsize=10, fontweight="bold")
        ax.text(ano, linha["homicidio_doloso_total"] + 6, fmt_int(linha["homicidio_doloso_total"]),
                ha="center", fontsize=9, color="#333333")
    ax.set_title("A3 — O total de homicídios de mulheres fica estável; a parcela de feminicídios dobra",
                 fontsize=12, fontweight="bold")
    ax.set_ylabel("Vítimas por ano")
    ax.set_xticks(tabela.index)
    ax.set_ylim(0, tabela["homicidio_doloso_total"].max() * 1.15)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    rodape(ax, "Percentual dentro da barra = feminicídios / homicídios dolosos de mulheres. "
               "Total recalculado como soma das partes (decisão D8).")
    fig.subplots_adjust(bottom=0.18)
    salvar_figura(fig, "a3_proporcao_feminicidio.png")

    # Reta de tendência (regressão linear simples com NumPy): a inclinação diz
    # quantas vítimas a mais (ou a menos) houve, em média, a cada ano.
    # Inclinação perto de zero = total estável.
    anos = tabela.index.to_numpy()
    inclinacao_total = np.polyfit(anos, tabela["homicidio_doloso_total"].to_numpy(), 1)[0]
    p, u = tabela.index.min(), tabela.index.max()
    return {"pct_primeiro": tabela.loc[p, "pct_feminicidio"], "pct_ultimo": tabela.loc[u, "pct_feminicidio"],
            "hom_min": int(tabela["homicidio_doloso_total"].min()),
            "hom_max": int(tabela["homicidio_doloso_total"].max()),
            "inclinacao_total": inclinacao_total}


# ---------------------------------------------------------------------------
# A4 — Sazonalidade (padrão dentro do ano)
# ---------------------------------------------------------------------------
def a4_sazonalidade(df: pd.DataFrame) -> dict:
    """Mede o "peso" de cada mês dentro do próprio ano.

    Índice = registros do mês / média mensal daquele ano x 100.
    Como cada ano é comparado só consigo mesmo, as mudanças de metodologia
    entre anos não distorcem o resultado (decisão D7).
    """
    naturezas = {"LESÃO CORPORAL DOLOSA": "#2E86C1", "AMEAÇA": "#17A589"}
    base = df[df["ano_completo"] & df["natureza"].isin(naturezas)].copy()
    base["media_ano"] = base.groupby(["natureza", "ano"])["total"].transform("mean")
    base["indice"] = base["total"] / base["media_ano"] * 100
    # Estatísticas por mês, entre os anos. Usamos MEDIANA e INTERVALO INTERQUARTIL
    # (Q1 a Q3), que são robustos a anos atípicos — decisão D7.
    resumo = base.groupby(["natureza", "mes"])["indice"].agg(
        media="mean", desvio_padrao="std", mediana="median",
        q1=lambda x: x.quantile(0.25), q3=lambda x: x.quantile(0.75)).round(1)
    salvar_tabela(resumo, "a4_sazonalidade.csv")

    nomes_meses = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    deslocamento = {"LESÃO CORPORAL DOLOSA": -0.2, "AMEAÇA": 0.2}
    for natureza, cor in naturezas.items():
        dados = resumo.loc[natureza]
        erro = [dados["mediana"] - dados["q1"], dados["q3"] - dados["mediana"]]
        ax.bar(dados.index + deslocamento[natureza], dados["mediana"], width=0.4, color=cor,
               yerr=erro, capsize=3, ecolor="#444444", label=rotulo(natureza), alpha=0.9)
    ax.axhline(100, color="#333333", linestyle="--", linewidth=1)
    ax.text(12.6, 100.5, "média do ano", fontsize=8, ha="right")
    ax.set_xticks(range(1, 13), nomes_meses)
    ax.set_ylim(75, 120)
    ax.set_ylabel("Índice sazonal (média do ano = 100)")
    anos = sorted(base["ano"].unique())
    ax.set_title(f"A4 — Sazonalidade: lesão corporal e ameaça por mês ({anos[0]}–{anos[-1]})",
                 fontsize=13, fontweight="bold")
    ax.legend(frameon=False, loc="upper center", ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    rodape(ax, "Barras = mediana do índice entre os anos; linhas de erro = intervalo interquartil (Q1 a Q3).")
    fig.subplots_adjust(bottom=0.18)
    salvar_figura(fig, "a4_sazonalidade.png")

    resultado = {}
    for natureza in naturezas:
        serie = resumo.loc[natureza, "mediana"]
        resultado[natureza] = {"mes_max": int(serie.idxmax()), "max": serie.max(),
                               "mes_min": int(serie.idxmin()), "min": serie.min()}
    resultado["anos"] = (int(anos[0]), int(anos[-1]))
    return resultado


# ---------------------------------------------------------------------------
# A5 — Comparação 2024 x 2025 (mesmo regime R3) e ranking
# ---------------------------------------------------------------------------
def a5_regime_atual(df: pd.DataFrame) -> dict:
    anual = totais_anuais(df)
    regime = df.groupby("ano")["regime_metodologico"].first()
    anos_r3 = [a for a in anual.columns if regime[a] == "R3"]
    a0, a1 = anos_r3[-2], anos_r3[-1]

    tabela = anual[[a0, a1]].dropna()
    tabela = tabela[~tabela.index.isin(config.NATUREZAS_AGREGADAS)]
    tabela["variacao_pct"] = ((tabela[a1] / tabela[a0] - 1) * 100).round(1)
    tabela = tabela.sort_values(a1, ascending=False)
    salvar_tabela(tabela, "a5_comparacao_regime_atual.csv")

    # Gráfico: as 12 naturezas com mais registros no último ano
    top = tabela.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    y = np.arange(len(top))
    ax.barh(y - 0.2, top[a0], height=0.4, color=COR_SECUNDARIA, label=str(a0))
    ax.barh(y + 0.2, top[a1], height=0.4, color=COR_PRINCIPAL, label=str(a1))
    for i, (_, linha) in enumerate(top.iterrows()):
        ax.text(linha[a1] + top[a1].max() * 0.01, i + 0.2,
                f"{fmt_int(linha[a1])} ({fmt_pct(linha['variacao_pct'], 0)})", va="center", fontsize=8)
    ax.set_yticks(y, [rotulo(n) for n in top.index], fontsize=9)
    eixo_milhar(ax, "x")
    ax.set_xlim(0, top[a1].max() * 1.25)
    ax.set_xlabel("Registros no ano")
    ax.set_title(f"A5 — As 12 naturezas mais registradas: {a0} x {a1} (mesma metodologia, regime R3)",
                 fontsize=12, fontweight="bold")
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    rodape(ax, "Entre parênteses: variação percentual em relação ao ano anterior.")
    fig.subplots_adjust(bottom=0.15)
    salvar_figura(fig, "a5_comparacao_regime_atual.png")

    def linha(nome):
        return tabela.loc[nome]

    return {"a0": int(a0), "a1": int(a1),
            "ranking": [(n, int(v)) for n, v in tabela[a1].head(5).items()],
            "perseguir": linha("PERSEGUIR"),
            "psicologica": linha("VIOLÊNCIA PSICOLÓGICA CONTRA A MULHER"),
            "medida": linha("DESCUMPRIMENTO DE MEDIDA PROTETIVA DE URGÊNCIA"),
            "lesao": linha("LESÃO CORPORAL DOLOSA"),
            "ameaca": linha("AMEAÇA"),
            "fotos": linha("DIVULGAÇÃO DE FOTOS/VÍDEOS ÍNTIMOS"),
            "total_a0": int(tabela[a0].sum()), "total_a1": int(tabela[a1].sum())}


# ---------------------------------------------------------------------------
# A6 — Efeito da pandemia (2019 x 2020, dentro do regime R1)
# ---------------------------------------------------------------------------
def a6_pandemia(df: pd.DataFrame) -> dict:
    anual = totais_anuais(df)
    naturezas = ["LESÃO CORPORAL DOLOSA", "AMEAÇA", "ESTUPRO CONSUMADO",
                 "ESTUPRO DE VULNERÁVEL CONSUMADO", "FEMINICÍDIO"]
    tabela = anual.loc[naturezas, [2019, 2020, 2021]]
    tabela["var_2019_2020_pct"] = ((tabela[2020] / tabela[2019] - 1) * 100).round(1)
    salvar_tabela(tabela, "a6_pandemia.csv")
    return {n: tabela.loc[n, "var_2019_2020_pct"] for n in naturezas}


# ---------------------------------------------------------------------------
# A7 — Violência sexual: peso do estupro de vulnerável
# ---------------------------------------------------------------------------
def a7_violencia_sexual(df: pd.DataFrame) -> dict:
    anual = totais_anuais(df)
    tabela = pd.DataFrame({
        "estupro_consumado": anual.loc["ESTUPRO CONSUMADO"],
        "estupro_vulneravel_consumado": anual.loc["ESTUPRO DE VULNERÁVEL CONSUMADO"],
    }).loc[2018:]
    tabela["razao_vulneravel_por_estupro"] = (tabela["estupro_vulneravel_consumado"]
                                              / tabela["estupro_consumado"]).round(2)
    tabela["pct_vulneravel"] = (tabela["estupro_vulneravel_consumado"]
                                / tabela[["estupro_consumado", "estupro_vulneravel_consumado"]].sum(axis=1)
                                * 100).round(1)
    salvar_tabela(tabela, "a7_violencia_sexual.csv")
    u = tabela.index.max()
    return {"ultimo": int(u), "razao_min": tabela["razao_vulneravel_por_estupro"].min(),
            "razao_max": tabela["razao_vulneravel_por_estupro"].max(),
            "pct_ultimo": tabela.loc[u, "pct_vulneravel"],
            "vulneravel_ultimo": int(tabela.loc[u, "estupro_vulneravel_consumado"]),
            "media_dia": tabela.loc[u, "estupro_vulneravel_consumado"] / 365}


# ---------------------------------------------------------------------------
# Relatório de resultados
# ---------------------------------------------------------------------------
def escrever_resultados(r: dict) -> None:
    """Gera relatorios/resultados.md com todos os números citados no README."""
    nomes_meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
                   "agosto", "setembro", "outubro", "novembro", "dezembro"]
    a1, a2, a3, a4, a5, a6, a7 = (r[k] for k in ["a1", "a2", "a3", "a4", "a5", "a6", "a7"])
    lc, am = a4["LESÃO CORPORAL DOLOSA"], a4["AMEAÇA"]

    t = [
        "# Resultados da Análise",
        "",
        f"Gerado automaticamente em {datetime.now():%d/%m/%Y %H:%M} por `src/analisar.py`. "
        f"Dados coletados em {data_da_coleta()}.",
        "",
        "Cada seção corresponde a uma análise (A1 a A7). As tabelas completas estão em "
        "`relatorios/tabelas/` e os gráficos em `imagens/`, com o mesmo código no nome do arquivo.",
        "",
        "## A1 — Quebras de série",
        f"- {a1['n_quebras']} saltos anuais bruscos (≥ +100% ou ≤ −50%, base mínima de 50 registros) foram detectados; "
        f"{a1['n_coincidentes']} coincidem com uma mudança de regime metodológico.",
        f"- Estupro consumado: {fmt_int(a1['estupro_2017'])} (2017) → {fmt_int(a1['estupro_2018'])} (2018). "
        f"Estupro de vulnerável: {fmt_int(a1['vulneravel_2017'])} → {fmt_int(a1['vulneravel_2018'])}.",
        f"- Calúnia/difamação/injúria: {fmt_int(a1['calunia_2021'])} (2021) → {fmt_int(a1['calunia_2023'])} (2023).",
        "- Saltos sem mudança de regime documentada (\"quebras não documentadas\"): "
        + ("; ".join(f"{rotulo(n)} em {a}" for n, a in a1["nao_documentadas"]) or "nenhum") + ".",
        "",
        "## A2 — Feminicídio",
        f"- {fmt_int(a2['total_primeiro'])} vítimas em {a2['primeiro']} → {fmt_int(a2['total_ultimo'])} em "
        f"{a2['ultimo']} ({fmt_pct(a2['var_total'])}); crescimento médio de {fmt_pct(a2['cagr'])} ao ano (CAGR).",
        f"- O Interior concentra entre {fmt_pct(a2['pct_interior_min'], sinal=False)} e "
        f"{fmt_pct(a2['pct_interior_max'], sinal=False)} dos casos a cada ano.",
    ]
    if "ano_parcial" in a2:
        t.append(f"- Parcial de {a2['ano_parcial']} (janeiro a {nomes_meses[a2['mes_final'] - 1]}): "
                 f"{fmt_int(a2['parcial_atual'])} vítimas, contra {fmt_int(a2['parcial_anterior'])} no mesmo "
                 f"período de {a2['ano_parcial'] - 1} ({fmt_pct(a2['var_parcial'])}).")
    t += [
        "",
        "## A3 — Proporção de feminicídios entre os homicídios dolosos de mulheres",
        f"- A proporção passou de {fmt_pct(a3['pct_primeiro'], sinal=False)} para "
        f"{fmt_pct(a3['pct_ultimo'], sinal=False)}.",
        f"- O total de homicídios dolosos de mulheres oscilou entre {fmt_int(a3['hom_min'])} e "
        f"{fmt_int(a3['hom_max'])} por ano (tendência linear de "
        f"{str(round(a3['inclinacao_total'], 1)).replace('.', ',')} vítimas/ano).",
        "",
        f"## A4 — Sazonalidade ({a4['anos'][0]}–{a4['anos'][1]})",
        f"- Lesão corporal dolosa: pico em {nomes_meses[lc['mes_max'] - 1]} (índice "
        f"{str(lc['max']).replace('.', ',')}) e mínimo em {nomes_meses[lc['mes_min'] - 1]} "
        f"({str(lc['min']).replace('.', ',')}).",
        f"- Ameaça: pico em {nomes_meses[am['mes_max'] - 1]} ({str(am['max']).replace('.', ',')}) e mínimo em "
        f"{nomes_meses[am['mes_min'] - 1]} ({str(am['min']).replace('.', ',')}).",
        "",
        f"## A5 — {a5['a0']} x {a5['a1']} (regime R3)",
        "- Ranking do último ano: " + "; ".join(f"{i + 1}º {rotulo(n)} ({fmt_int(v)})"
                                               for i, (n, v) in enumerate(a5["ranking"])) + ".",
    ]
    for chave, nome in [("perseguir", "Perseguição (stalking)"), ("psicologica", "Violência psicológica"),
                        ("medida", "Descumprimento de medida protetiva"), ("fotos", "Divulgação de fotos/vídeos íntimos"),
                        ("lesao", "Lesão corporal dolosa"), ("ameaca", "Ameaça")]:
        linha = a5[chave]
        t.append(f"- {nome}: {fmt_int(linha[a5['a0']])} → {fmt_int(linha[a5['a1']])} "
                 f"({fmt_pct(linha['variacao_pct'])}).")
    t.append(f"- Soma de todas as naturezas: {fmt_int(a5['total_a0'])} → {fmt_int(a5['total_a1'])} "
             f"({fmt_pct(variacao_percentual(a5['total_a0'], a5['total_a1']))}).")
    t += ["", "## A6 — Pandemia (2019 → 2020, regime R1)"]
    t += [f"- {rotulo(n)}: {fmt_pct(v)}" for n, v in a6.items()]
    t += [
        "",
        "## A7 — Violência sexual",
        f"- Entre 2018 e {a7['ultimo']}, para cada estupro consumado foram registrados de "
        f"{str(a7['razao_min']).replace('.', ',')} a {str(a7['razao_max']).replace('.', ',')} estupros de vulnerável.",
        f"- Em {a7['ultimo']}, o estupro de vulnerável representou {fmt_pct(a7['pct_ultimo'], sinal=False)} "
        f"dos estupros consumados ({fmt_int(a7['vulneravel_ultimo'])} vítimas — cerca de "
        f"{fmt_int(a7['media_dia'])} por dia).",
        "",
    ]
    (config.PASTA_RELATORIOS / "resultados.md").write_text("\n".join(t), encoding="utf-8")
    log.info("Relatório de resultados salvo: relatorios/resultados.md")


def analisar(df: pd.DataFrame) -> dict:
    """Executa todas as análises, na ordem, e grava o relatório final."""
    plt.rcParams.update({"font.size": 10, "axes.titlelocation": "left"})
    resultados = {
        "a1": a1_quebras_de_serie(df),
        "a2": a2_feminicidio(df),
        "a3": a3_proporcao_feminicidio(df),
        "a4": a4_sazonalidade(df),
        "a5": a5_regime_atual(df),
        "a6": a6_pandemia(df),
        "a7": a7_violencia_sexual(df),
    }
    escrever_resultados(resultados)
    return resultados
