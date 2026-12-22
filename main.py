"""
main.py — Ponto de entrada do projeto. Executa todas as fases, em ordem.

Uso:
    python main.py            -> coleta dados atualizados da SSP-SP e refaz o estudo
    python main.py --offline  -> NÃO acessa a internet: confere a integridade dos
                                 dados já salvos (hash SHA-256) e refaz o estudo.
                                 Reproduz exatamente os resultados publicados.
"""

import argparse
import logging
import sys
import time

from src import config
from src.analisar import analisar
from src.coletar import coletar, verificar_integridade
from src.preparar import preparar


def configurar_log() -> None:
    """Mostra mensagens na tela e grava as mesmas mensagens em relatorios/execucao.log."""
    config.PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)-12s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(config.ARQUIVO_LOG, mode="w", encoding="utf-8"),
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Estudo da violência contra a mulher em SP (dados SSP-SP).")
    parser.add_argument("--offline", action="store_true",
                        help="usa os dados brutos já salvos, sem acessar a internet")
    args = parser.parse_args()

    configurar_log()
    log = logging.getLogger("main")
    inicio = time.perf_counter()

    log.info("=== FASE 1 — COLETA ===")
    if args.offline:
        integridade = verificar_integridade()
        log.info("Modo offline: %d/%d arquivos íntegros",
                 sum(i["integro"] for i in integridade), len(integridade))
    else:
        coletar()
        integridade = None

    log.info("=== FASE 2 — PREPARAÇÃO E VALIDAÇÃO ===")
    df = preparar(integridade)

    log.info("=== FASES 3 e 4 — ANÁLISE E AVALIAÇÃO ===")
    analisar(df)

    log.info("=== CONCLUÍDO em %.1f s ===", time.perf_counter() - inicio)
    log.info("Veja: relatorios/resultados.md, relatorios/relatorio_validacao.md e imagens/")


if __name__ == "__main__":
    main()
