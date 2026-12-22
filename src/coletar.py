"""
coletar.py — FASE 1: Coleta dos dados.

O que este módulo faz:
1. Pergunta ao portal da SSP-SP quais anos estão disponíveis.
2. Baixa os dados de cada ano pela API pública (formato JSON).
3. Salva cada resposta EXATAMENTE como veio (dado bruto e imutável).
4. Gera um "manifesto" com data da coleta, endereço consultado e a
   impressão digital (hash SHA-256) de cada arquivo.

Por que guardar o hash? Ele funciona como um lacre: se alguém alterar
um único caractere do arquivo bruto, o hash muda. Assim conseguimos
provar que a análise foi feita sobre os dados originais da fonte.
"""

import hashlib
import json
import logging
import time
from datetime import datetime, timezone

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src import config

log = logging.getLogger(__name__)


def criar_sessao() -> requests.Session:
    """Cria uma sessão HTTP que tenta de novo automaticamente em caso de falha.

    Servidores públicos às vezes ficam instáveis. Em vez de o programa
    quebrar na primeira falha, ele tenta até 3 vezes, esperando um pouco
    mais a cada tentativa (1s, 2s, 4s...) — técnica chamada "backoff".
    """
    sessao = requests.Session()
    tentativas = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    sessao.mount("https://", HTTPAdapter(max_retries=tentativas))
    sessao.headers.update({"User-Agent": config.USER_AGENT})
    return sessao


def calcular_sha256(conteudo: bytes) -> str:
    """Calcula a impressão digital (hash SHA-256) de um conteúdo."""
    return hashlib.sha256(conteudo).hexdigest()


def listar_anos_disponiveis(sessao: requests.Session) -> list[int]:
    """Consulta no próprio portal a lista de anos publicados."""
    resposta = sessao.get(config.URL_ANOS, timeout=config.TIMEOUT_SEGUNDOS)
    resposta.raise_for_status()  # gera erro se a resposta não for 200 (OK)
    anos = sorted(int(ano) for ano in resposta.json()["data"])
    log.info("Anos disponíveis no portal: %s a %s (%d anos)", anos[0], anos[-1], len(anos))
    return anos


def baixar_ano(sessao: requests.Session, ano: int) -> dict:
    """Baixa os dados de um ano, salva o arquivo bruto e devolve seus metadados."""
    url = config.URL_DADOS_ANO.format(ano=ano)
    resposta = sessao.get(url, timeout=config.TIMEOUT_SEGUNDOS)
    resposta.raise_for_status()

    conteudo = resposta.content          # bytes exatamente como recebidos
    dados = json.loads(conteudo)         # usado só para conferir e contar registros
    if not dados.get("success"):
        raise ValueError(f"A API informou falha para o ano {ano}.")

    arquivo = config.PASTA_BRUTO / f"ssp_violencia_mulher_{ano}.json"
    arquivo.write_bytes(conteudo)

    meses = [m["mes"] for m in dados["data"]]
    n_registros = sum(len(m["dadosMes"]) for m in dados["data"])
    log.info("Ano %d: %d meses, %d registros, %d bytes", ano, len(meses), n_registros, len(conteudo))

    return {
        "ano": ano,
        "url": url,
        "status_http": resposta.status_code,
        "arquivo": arquivo.name,
        "bytes": len(conteudo),
        "sha256": calcular_sha256(conteudo),
        "meses_publicados": meses,
        "n_registros": n_registros,
    }


def coletar() -> dict:
    """Executa a coleta completa e grava o manifesto. Devolve o manifesto."""
    config.PASTA_BRUTO.mkdir(parents=True, exist_ok=True)
    sessao = criar_sessao()

    inicio = datetime.now(timezone.utc)
    anos = listar_anos_disponiveis(sessao)

    arquivos = []
    for ano in anos:
        arquivos.append(baixar_ano(sessao, ano))
        time.sleep(config.PAUSA_ENTRE_REQUISICOES)  # gentileza com o servidor

    manifesto = {
        "fonte": "Secretaria da Segurança Pública do Estado de São Paulo (SSP-SP)",
        "pagina_publica": config.URL_PAGINA,
        "nota_tecnica": config.URL_NOTA_TECNICA,
        "endpoint_anos": config.URL_ANOS,
        "data_coleta_utc": inicio.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "user_agent": config.USER_AGENT,
        "algoritmo_hash": "SHA-256",
        "arquivos": arquivos,
    }
    config.ARQUIVO_MANIFESTO.write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    log.info("Manifesto gravado em %s", config.ARQUIVO_MANIFESTO.relative_to(config.RAIZ).as_posix())
    return manifesto


def verificar_integridade() -> list[dict]:
    """Confere se os arquivos brutos ainda batem com os hashes do manifesto.

    Usado no modo --offline: antes de analisar, provamos que os dados
    salvos são os mesmos que foram coletados.
    """
    manifesto = json.loads(config.ARQUIVO_MANIFESTO.read_text(encoding="utf-8"))
    resultado = []
    for item in manifesto["arquivos"]:
        caminho = config.PASTA_BRUTO / item["arquivo"]
        atual = calcular_sha256(caminho.read_bytes()) if caminho.exists() else None
        resultado.append({"arquivo": item["arquivo"], "integro": atual == item["sha256"]})
    return resultado


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    coletar()
