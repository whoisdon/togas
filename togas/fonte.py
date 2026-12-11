"""Leitura do DadosJusBr (https://dadosjusbr.org), a fonte primária do catálogo.

O DadosJusBr coleta os dados de pessoal publicados nos portais de transparência dos
tribunais e dos Ministérios Públicos e os disponibiliza sob CC BY 4.0. Cada órgão tem
um pacote por mês com o arquivo contracheque.csv (nome, matrícula quando publicada,
cargo e local de trabalho de cada membro).
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import os
import sys
import time
import unicodedata
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import __version__
from .registro import mes_str

URL_API = "https://api.dadosjusbr.org/v2"
USER_AGENT = f"togas/{__version__} (catalogo aberto de magistrados e membros do MP)"
# Entidades do DadosJusBr incluídas no catálogo e o tipo de órgão correspondente.
TIPO_POR_ENTIDADE = {"TRIBUNAL": "tribunal", "MINISTERIO": "ministerio_publico"}


def baixar(url: str, tentativas: int = 4) -> bytes:
    erro: Exception | None = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception as e:  # rede instável: nova tentativa com espera crescente
            erro = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"falha ao baixar {url}: {erro}")


def baixar_json(url: str):
    return json.loads(baixar(url).decode("utf-8"))


def _sem_acento(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in s if not unicodedata.combining(c)).upper().strip()


def tipo_do_orgao(orgao: dict) -> str | None:
    return TIPO_POR_ENTIDADE.get(_sem_acento(orgao.get("entidade", "")))


def listar_orgaos(filtro: set[str] | None = None) -> list[dict]:
    """Tribunais e Ministérios Públicos cobertos pela fonte, com o campo "tipo" preenchido."""
    saida = []
    for o in baixar_json(f"{URL_API}/orgaos"):
        tipo = tipo_do_orgao(o)
        if tipo and (not filtro or o["id_orgao"] in filtro):
            saida.append({**o, "tipo": tipo})
    return sorted(saida, key=lambda o: o["id_orgao"])


def meses_publicados(orgao: str, desde: str) -> list[tuple[str, str]]:
    """Pares (mês, url do pacote) publicados pelo órgão a partir de `desde` (AAAA-MM)."""
    saida = []
    for ano in range(int(desde[:4]), dt.date.today().year + 1):
        try:
            meses = baixar_json(f"{URL_API}/dados/{orgao}/{ano}")
        except RuntimeError:
            continue
        if not isinstance(meses, list):
            continue
        for m in meses:
            url = (m.get("pacote_de_dados") or {}).get("url")
            mes = mes_str(ano, m["mes"])
            if url and mes >= desde:
                saida.append((mes, url))
    return sorted(saida)


def _pacote_valido(caminho: Path) -> bool:
    return caminho.exists() and caminho.stat().st_size > 0 and zipfile.is_zipfile(caminho)


def _baixar_para(destino: Path, url: str) -> None:
    conteudo = baixar(url)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(".tmp")
    temporario.write_bytes(conteudo)
    os.replace(temporario, destino)  # troca atômica: o cache nunca guarda arquivo pela metade


def baixar_pacotes(cache: Path, orgaos: list[str], desde: str, paralelo: int = 8) -> dict[str, list[str]]:
    """Baixa para o cache os pacotes mensais que faltam, vários tribunais ao mesmo tempo.

    Retorna, por órgão, os meses disponíveis no cache.
    """
    with ThreadPoolExecutor(paralelo) as executor:
        publicados = dict(zip(orgaos, executor.map(lambda o: meses_publicados(o, desde), orgaos)))
        faltantes = [
            (cache / orgao / f"{mes}.zip", url)
            for orgao, meses in publicados.items()
            for mes, url in meses
            if not _pacote_valido(cache / orgao / f"{mes}.zip")
        ]
        total_meses = sum(len(m) for m in publicados.values())
        print(f"{len(orgaos)} orgaos, {total_meses} meses publicados, "
              f"{len(faltantes)} pacotes a baixar com {paralelo} conexoes", flush=True)
        concluidos = 0
        tarefas = [executor.submit(_baixar_para, destino, url) for destino, url in faltantes]
        for tarefa in as_completed(tarefas):
            concluidos += 1
            try:
                tarefa.result()
            except RuntimeError as e:
                print(f"aviso: {e}", file=sys.stderr, flush=True)
            if concluidos % 250 == 0:
                print(f"{concluidos}/{len(faltantes)} pacotes baixados", flush=True)
    return {
        orgao: [mes for mes, _ in meses if _pacote_valido(cache / orgao / f"{mes}.zip")]
        for orgao, meses in publicados.items()
    }


def ler_contracheque(pacote: Path) -> list[dict]:
    """Linhas do contracheque.csv de um pacote mensal (separador ponto e vírgula)."""
    with zipfile.ZipFile(pacote) as z:
        nome = next((n for n in z.namelist() if n.endswith("contracheque.csv")), None)
        if not nome:
            return []
        texto = z.read(nome).decode("utf-8", errors="replace")
    return list(csv.DictReader(io.StringIO(texto), delimiter=";"))
