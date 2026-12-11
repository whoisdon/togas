"""Caminhos, formato dos arquivos e normalização de nomes."""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

RAIZ_PADRAO = Path(__file__).resolve().parent.parent

COLUNAS_PESSOAS = [
    "id",
    "orgao",
    "categoria",
    "nome_fonte",
    "nome_normalizado",
    "cargo",
    "lotacao",
    "matricula",
    "primeiro_mes",
    "ultimo_mes",
    "origem",
    "homonimo_suspeito",
]

COLUNAS_ORGAOS = ["sigla", "nome", "tipo", "segmento", "uf", "codigos_cnj", "ultimo_mes_fonte"]
COLUNAS_HOMONIMOS = ["id", "orgao", "nome_normalizado", "motivo"]

CATEGORIAS = ("magistrado", "membro_mp")
TIPOS_ORGAO = ("tribunal", "ministerio_publico")
ORIGENS = ("dadosjusbr", "contribuicao")
COLUNAS_GRAFIAS = ["id", "nome_exibicao"]
COLUNAS_APELIDOS = ["id", "apelido", "fonte_url"]
COLUNAS_MESCLAGENS = ["id_duplicado", "id_canonico", "fonte_url", "justificativa"]
COLUNAS_INCLUSOES = ["id", "fonte_url"]

RE_ID = re.compile(r"^([A-Z0-9]+)-(\d{5})$")
RE_MES = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

_TITULOS = re.compile(
    r"\b(DR|DRA|DES|DESA|DESEMBARGADOR|DESEMBARGADORA|JUIZ|JUIZA|MINISTRO|MINISTRA|MIN|EXMO|EXMA)\b\.?"
)


@dataclass(frozen=True)
class Caminhos:
    """Locais dos arquivos do repositório. Os testes usam uma raiz temporária."""

    raiz: Path = RAIZ_PADRAO

    @property
    def dados(self) -> Path:
        return self.raiz / "dados"

    @property
    def pessoas(self) -> Path:
        return self.dados / "pessoas.csv"

    @property
    def orgaos(self) -> Path:
        return self.dados / "orgaos.csv"

    @property
    def homonimos(self) -> Path:
        return self.dados / "revisao" / "homonimos.csv"

    @property
    def contribuicoes(self) -> Path:
        return self.raiz / "contribuicoes"

    @property
    def grafias(self) -> Path:
        return self.contribuicoes / "grafias.csv"

    @property
    def apelidos(self) -> Path:
        return self.contribuicoes / "apelidos.csv"

    @property
    def mesclagens(self) -> Path:
        return self.contribuicoes / "mesclagens.csv"

    @property
    def inclusoes(self) -> Path:
        return self.contribuicoes / "inclusoes.csv"

    @property
    def api(self) -> Path:
        return self.raiz / "api" / "v1"

    @property
    def cache(self) -> Path:
        return self.raiz / ".cache"


def normalizar_nome(nome: str) -> str:
    """Chave de comparação de nomes.

    Converte para maiúsculas, remove acentos, títulos (Dr., Des., Min. e similares),
    pontuação e espaços repetidos. Exemplo: "Des. José da Silva-Souza" vira
    "JOSE DA SILVA SOUZA".
    """
    s = unicodedata.normalize("NFKD", nome or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    s = _TITULOS.sub(" ", s)
    s = re.sub(r"[^A-Z ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def nome_identifica(chave: str) -> bool:
    """Um nome só identifica alguém se tiver pelo menos prenome e sobrenome."""
    return len(chave.split()) >= 2


def mes_str(ano: int, mes: int) -> str:
    return f"{ano:04d}-{mes:02d}"


def mes_seguinte(mes: str) -> str:
    ano, m = int(mes[:4]), int(mes[5:7])
    return f"{ano + (m == 12):04d}-{m % 12 + 1:02d}"


def ordem_id(id_: str) -> tuple[str, int]:
    m = RE_ID.match(id_)
    return (m.group(1), int(m.group(2))) if m else (id_, 0)


def novo_id(sigla: str, sequencia: int) -> str:
    return f"{sigla}-{sequencia:05d}"


def ler_csv(caminho: Path) -> list[dict]:
    if not caminho.exists():
        return []
    with caminho.open(encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def cabecalho_csv(caminho: Path) -> list[str]:
    if not caminho.exists():
        return []
    with caminho.open(encoding="utf-8", newline="") as f:
        return next(csv.reader(f), [])


def gravar_csv(caminho: Path, linhas: list[dict], colunas: list[str]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colunas, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for linha in linhas:
            w.writerow({c: linha.get(c, "") for c in colunas})


def gravar_json(caminho: Path, dados, compacto: bool = False) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="\n") as f:
        if compacto:
            json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        f.write("\n")


def ler_json(caminho: Path, padrao=None):
    if not caminho.exists():
        return padrao
    return json.loads(caminho.read_text(encoding="utf-8"))
