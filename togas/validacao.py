"""Validação do registro e das contribuições. Executada em todo pull request.

Garante que:
1. todo id segue o formato SIGLA-00000, é único e tem o prefixo do seu órgão;
2. nenhum id da versão anterior desaparece ou muda de órgão;
3. nome_normalizado corresponde exatamente ao nome da fonte normalizado;
4. o mesmo nome não aparece em dois ids do mesmo órgão;
5. grafias alteram apenas acentos, caixa e pontuação;
6. apelidos, grafias, mesclagens e inclusões apontam para ids existentes e trazem fonte pública;
7. mesclagens ocorrem dentro do mesmo órgão e não formam ciclos;
8. categoria e origem têm valores conhecidos.
"""
from __future__ import annotations

from pathlib import Path

from .registro import (
    CATEGORIAS,
    COLUNAS_PESSOAS,
    ORIGENS,
    RE_ID,
    RE_MES,
    Caminhos,
    cabecalho_csv,
    ler_csv,
    nome_identifica,
    normalizar_nome,
)


def _tem_fonte(linha: dict) -> bool:
    return (linha.get("fonte_url") or "").startswith(("https://", "http://"))


def validar(caminhos: Caminhos, base: Path | None = None) -> list[str]:
    erros: list[str] = []

    cabecalho = cabecalho_csv(caminhos.pessoas)
    if cabecalho != COLUNAS_PESSOAS:
        erros.append(f"pessoas.csv: colunas esperadas {COLUNAS_PESSOAS}, encontradas {cabecalho}")

    por_id: dict[str, dict] = {}
    chaves: dict[tuple[str, str], str] = {}
    for n, r in enumerate(ler_csv(caminhos.pessoas), start=2):
        m = RE_ID.match(r["id"])
        if not m:
            erros.append(f"pessoas.csv linha {n}: id invalido {r['id']!r}")
            continue
        if m.group(1) != r["orgao"]:
            erros.append(f"pessoas.csv linha {n}: id {r['id']} nao pertence ao orgao {r['orgao']}")
        if r["id"] in por_id:
            erros.append(f"pessoas.csv linha {n}: id repetido {r['id']}")
        por_id[r["id"]] = r
        esperado = normalizar_nome(r["nome_fonte"])
        for campo in ("nome_fonte", "cargo", "lotacao", "matricula"):
            valor = r.get(campo) or ""
            if valor != " ".join(valor.split()):
                erros.append(f"pessoas.csv linha {n}: {campo} de {r['id']} tem quebra de linha ou espaço sobrando")
        if r["nome_normalizado"] != esperado:
            erros.append(f"pessoas.csv linha {n}: nome_normalizado de {r['id']} deveria ser {esperado!r}")
        chave = (r["orgao"], r["nome_normalizado"])
        if chave in chaves:
            erros.append(f"pessoas.csv linha {n}: {r['id']} repete o nome de {chaves[chave]} no mesmo orgao")
        chaves[chave] = r["id"]
        for campo in ("primeiro_mes", "ultimo_mes"):
            if r[campo] and not RE_MES.match(r[campo]):
                erros.append(f"pessoas.csv linha {n}: {campo} invalido em {r['id']}")
        if r["categoria"] not in CATEGORIAS:
            erros.append(f"pessoas.csv linha {n}: categoria invalida em {r['id']}")
        if r["origem"] not in ORIGENS:
            erros.append(f"pessoas.csv linha {n}: origem invalida em {r['id']}")
        if r["homonimo_suspeito"] not in ("", "1"):
            erros.append(f"pessoas.csv linha {n}: homonimo_suspeito deve ser vazio ou 1")

    if base is not None:
        for r in ler_csv(base):
            atual = por_id.get(r["id"])
            if not atual:
                erros.append(f"o id {r['id']} existia na versao anterior e foi removido; ids nunca podem sair")
            elif atual["orgao"] != r["orgao"]:
                erros.append(f"o id {r['id']} mudou de orgao")

    for n, g in enumerate(ler_csv(caminhos.grafias), start=2):
        alvo = por_id.get(g["id"])
        if not alvo:
            erros.append(f"grafias.csv linha {n}: id inexistente {g['id']}")
        elif normalizar_nome(g["nome_exibicao"]) != alvo["nome_normalizado"]:
            erros.append(f"grafias.csv linha {n}: {g['nome_exibicao']!r} nao corresponde ao nome de {g['id']}; "
                         "a grafia so pode mudar acentos, caixa e pontuacao")

    for n, a in enumerate(ler_csv(caminhos.apelidos), start=2):
        alvo = por_id.get(a["id"])
        if not alvo:
            erros.append(f"apelidos.csv linha {n}: id inexistente {a['id']}")
            continue
        chave = (alvo["orgao"], normalizar_nome(a["apelido"]))
        if not nome_identifica(chave[1]):
            erros.append(f"apelidos.csv linha {n}: apelido curto demais para identificar alguem")
        dono = chaves.get(chave)
        if dono and dono != a["id"]:
            erros.append(f"apelidos.csv linha {n}: {a['apelido']!r} ja e o nome de {dono}")
        if not _tem_fonte(a):
            erros.append(f"apelidos.csv linha {n}: informe um link publico em fonte_url")

    for n, i in enumerate(ler_csv(caminhos.inclusoes), start=2):
        alvo = por_id.get(i["id"])
        if not alvo:
            erros.append(f"inclusoes.csv linha {n}: id inexistente {i['id']}")
        if not _tem_fonte(i):
            erros.append(f"inclusoes.csv linha {n}: informe um link publico em fonte_url")
    incluidos = {i["id"] for i in ler_csv(caminhos.inclusoes)}
    for r in por_id.values():
        if r["origem"] == "contribuicao" and r["id"] not in incluidos:
            erros.append(f"{r['id']} foi incluido manualmente sem registro em inclusoes.csv")

    redirecionamentos: dict[str, str] = {}
    for n, m in enumerate(ler_csv(caminhos.mesclagens), start=2):
        duplicado, canonico = por_id.get(m["id_duplicado"]), por_id.get(m["id_canonico"])
        if not duplicado or not canonico:
            erros.append(f"mesclagens.csv linha {n}: id inexistente")
            continue
        if duplicado["orgao"] != canonico["orgao"]:
            erros.append(f"mesclagens.csv linha {n}: a mesclagem precisa ser dentro do mesmo orgao")
        if not _tem_fonte(m):
            erros.append(f"mesclagens.csv linha {n}: informe um link publico em fonte_url")
        redirecionamentos[m["id_duplicado"]] = m["id_canonico"]
    for inicio in redirecionamentos:
        atual, vistos = inicio, set()
        while atual in redirecionamentos:
            if atual in vistos:
                erros.append(f"mesclagens.csv: ciclo a partir de {inicio}")
                break
            vistos.add(atual)
            atual = redirecionamentos[atual]

    return erros
