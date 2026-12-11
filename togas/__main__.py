"""Linha de comando do togas.

    python -m togas sincronizar [--desde AAAA-MM] [--orgaos tjam,mpam] [--paralelo 8]
    python -m togas publicar
    python -m togas validar [--base caminho/pessoas.csv]
    python -m togas incluir --orgao TJAM --nome "Nome Completo" --fonte-url https://...
    python -m togas processo 0601234-56.2024.8.04.0001
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .registro import Caminhos


def _meses_atras(n: int) -> str:
    hoje = dt.date.today()
    total = hoje.year * 12 + hoje.month - 1 - n
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="togas", description="Catálogo aberto de magistrados e membros do Ministério Público.")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("sincronizar", help="atualiza o registro a partir do DadosJusBr")
    p.add_argument("--desde", default=_meses_atras(6), help="primeiro mês lido, no formato AAAA-MM")
    p.add_argument("--orgaos", default="", help="siglas separadas por vírgula; padrão: todos")
    p.add_argument("--paralelo", type=int, default=8, help="downloads simultâneos")

    sub.add_parser("publicar", help="gera os arquivos da API em api/v1")

    p = sub.add_parser("validar", help="confere o registro e as contribuições")
    p.add_argument("--base", type=Path, help="pessoas.csv da versão anterior")

    p = sub.add_parser("incluir", help="inclui manualmente quem ainda não está na fonte")
    p.add_argument("--orgao", required=True, help="sigla do órgão, por exemplo TJAM ou MPAM")
    p.add_argument("--categoria", default="magistrado", choices=["magistrado", "membro_mp"])
    p.add_argument("--nome", required=True)
    p.add_argument("--fonte-url", required=True, help="link público que comprova o cargo")
    p.add_argument("--cargo", default="")
    p.add_argument("--lotacao", default="")

    p = sub.add_parser("processo", help="mostra o tribunal de um número de processo CNJ")
    p.add_argument("numero")

    args = parser.parse_args(argv)
    caminhos = Caminhos()

    if args.comando == "sincronizar":
        from .sincronizacao import sincronizar

        filtro = {t.strip().lower() for t in args.orgaos.split(",") if t.strip()} or None
        r = sincronizar(caminhos, args.desde, filtro, args.paralelo)
        print(f"registro com {r['pessoas']} pessoas; {r['novos']} novas em {r['orgaos']} orgaos")
        return 0

    if args.comando == "publicar":
        from .publicacao import publicar

        r = publicar(caminhos)
        print(f"api gerada: {r['pessoas']} pessoas em {r['orgaos']} orgaos")
        return 0

    if args.comando == "validar":
        from .validacao import validar

        erros = validar(caminhos, args.base)
        if erros:
            print(f"{len(erros)} problema(s) encontrado(s):")
            for e in erros[:200]:
                print(f"  {e}")
            return 1
        print("registro e contribuicoes validos")
        return 0

    if args.comando == "incluir":
        from .inclusao import InclusaoInvalida, incluir

        try:
            novo = incluir(caminhos, args.orgao, args.nome, args.fonte_url, args.categoria, args.cargo, args.lotacao)
        except InclusaoInvalida as e:
            print(e)
            return 1
        print(f"incluido com o id {novo}; para exibir com acentos, registre a grafia em contribuicoes/grafias.csv")
        return 0

    if args.comando == "processo":
        from .cnj import tribunal_do_processo

        info = tribunal_do_processo(args.numero)
        if not info:
            print("numero de processo invalido ou tribunal desconhecido")
            return 1
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
