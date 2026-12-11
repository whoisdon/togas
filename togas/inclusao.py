"""Inclusão manual de quem ainda não aparece na fonte.

A fonte publica com dois a três meses de atraso. A inclusão manual reserva o
próximo id do órgão; quando o nome chegar pela fonte, a sincronização casa com
o mesmo id, pois órgão e nome normalizado são iguais.
"""
from __future__ import annotations

import datetime as dt

from .registro import (
    COLUNAS_INCLUSOES,
    CATEGORIAS,
    COLUNAS_PESSOAS,
    Caminhos,
    gravar_csv,
    ler_csv,
    nome_identifica,
    normalizar_nome,
    novo_id,
    ordem_id,
)


class InclusaoInvalida(ValueError):
    pass


def incluir(caminhos: Caminhos, orgao: str, nome: str, fonte_url: str, categoria: str = "magistrado",
            cargo: str = "", lotacao: str = "") -> str:
    sigla = orgao.strip().upper()
    if categoria not in CATEGORIAS:
        raise InclusaoInvalida(f"categoria deve ser uma de {', '.join(CATEGORIAS)}")
    chave = normalizar_nome(nome)
    if not nome_identifica(chave):
        raise InclusaoInvalida("informe o nome completo")
    if not fonte_url.startswith(("https://", "http://")):
        raise InclusaoInvalida("a fonte precisa ser um link publico")

    registro = ler_csv(caminhos.pessoas)
    existente = next((r for r in registro if r["orgao"] == sigla and r["nome_normalizado"] == chave), None)
    if existente:
        raise InclusaoInvalida(f"ja existe no catalogo: {existente['id']}")

    sequencia = max((ordem_id(r["id"])[1] for r in registro if r["orgao"] == sigla), default=0) + 1
    mes = dt.date.today().strftime("%Y-%m")
    linha = {
        "id": novo_id(sigla, sequencia),
        "orgao": sigla,
        "categoria": categoria,
        "nome_fonte": chave,
        "nome_normalizado": chave,
        "cargo": cargo.strip().upper(),
        "lotacao": lotacao.strip().upper(),
        "matricula": "",
        "primeiro_mes": mes,
        "ultimo_mes": mes,
        "origem": "contribuicao",
        "homonimo_suspeito": "",
    }
    registro.append(linha)
    registro.sort(key=lambda r: ordem_id(r["id"]))
    gravar_csv(caminhos.pessoas, registro, COLUNAS_PESSOAS)

    inclusoes = ler_csv(caminhos.inclusoes)
    inclusoes.append({"id": linha["id"], "fonte_url": fonte_url})
    gravar_csv(caminhos.inclusoes, inclusoes, COLUNAS_INCLUSOES)
    return linha["id"]
