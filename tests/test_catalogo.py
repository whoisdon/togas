"""Fluxo completo sobre um repositório temporário com dados fictícios."""
import json
import tempfile
import unittest
from pathlib import Path

from togas.inclusao import InclusaoInvalida, incluir
from togas.publicacao import publicar
from togas.registro import (
    COLUNAS_APELIDOS,
    COLUNAS_GRAFIAS,
    COLUNAS_MESCLAGENS,
    COLUNAS_ORGAOS,
    COLUNAS_PESSOAS,
    Caminhos,
    gravar_csv,
    normalizar_nome,
)
from togas.validacao import validar


def pessoa(id_, nome, ultimo="2026-09", categoria="magistrado"):
    return {"id": id_, "orgao": id_.split("-")[0], "categoria": categoria, "nome_fonte": nome,
            "nome_normalizado": normalizar_nome(nome), "cargo": "CARGO FICTICIO", "lotacao": "LOTACAO FICTICIA",
            "matricula": "", "primeiro_mes": "2020-01", "ultimo_mes": ultimo, "origem": "dadosjusbr",
            "homonimo_suspeito": ""}


class TestCatalogo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = Caminhos(Path(self.tmp.name))
        gravar_csv(self.c.pessoas, [
            pessoa("TJXX-00001", "FULANO DE TAL"),
            pessoa("TJXX-00002", "BELTRANA SICRANA", ultimo="2025-03"),
            pessoa("TJXX-00003", "BELTRANA SICRANA SILVA"),
            pessoa("MPXX-00001", "CICLANO EXEMPLO", categoria="membro_mp"),
        ], COLUNAS_PESSOAS)
        gravar_csv(self.c.orgaos, [
            {"sigla": "TJXX", "nome": "Tribunal Ficticio", "tipo": "tribunal", "segmento": "Estadual",
             "uf": "XX", "codigos_cnj": "8.99", "ultimo_mes_fonte": "2026-09"},
            {"sigla": "MPXX", "nome": "Ministerio Publico Ficticio", "tipo": "ministerio_publico",
             "segmento": "Estadual", "uf": "XX", "codigos_cnj": "", "ultimo_mes_fonte": "2026-09"},
        ], COLUNAS_ORGAOS)
        gravar_csv(self.c.grafias, [{"id": "TJXX-00001", "nome_exibicao": "Fulano de Tál"}], COLUNAS_GRAFIAS)
        gravar_csv(self.c.apelidos, [], COLUNAS_APELIDOS)
        gravar_csv(self.c.mesclagens, [{"id_duplicado": "TJXX-00002", "id_canonico": "TJXX-00003",
                                        "fonte_url": "https://exemplo.invalid/ato", "justificativa": "teste"}],
                   COLUNAS_MESCLAGENS)

    def tearDown(self):
        self.tmp.cleanup()

    def ler(self, relativo):
        return json.loads((self.c.api / relativo).read_text(encoding="utf-8"))

    def test_validacao_aceita_dados_corretos(self):
        self.assertEqual(validar(self.c), [])

    def test_validacao_barra_id_removido(self):
        base = Path(self.tmp.name) / "base.csv"
        gravar_csv(base, [pessoa("TJXX-00009", "OUTRA PESSOA")], COLUNAS_PESSOAS)
        self.assertTrue(any("TJXX-00009" in e for e in validar(self.c, base)))

    def test_validacao_barra_grafia_de_outro_nome(self):
        gravar_csv(self.c.grafias, [{"id": "TJXX-00001", "nome_exibicao": "Outro Nome"}], COLUNAS_GRAFIAS)
        self.assertTrue(any("grafias.csv" in e for e in validar(self.c)))

    def test_publicacao(self):
        publicar(self.c)
        indice = self.ler("index.json")
        self.assertEqual(indice["totais"]["pessoas"], 3)
        self.assertEqual(indice["totais"]["por_categoria"], {"magistrado": 2, "membro_mp": 1})
        self.assertEqual(indice["totais"]["mesclados"], 1)

        orgaos = {o["sigla"]: o for o in self.ler("orgaos.json")["orgaos"]}
        self.assertEqual(orgaos["MPXX"]["tipo"], "ministerio_publico")
        self.assertEqual(orgaos["TJXX"]["codigos_cnj"], ["8.99"])

        fulano = self.ler("pessoas/tjxx/TJXX-00001.json")
        self.assertEqual(fulano["nome"], "Fulano de Tál")
        self.assertEqual(fulano["situacao"], "na_fonte")

        redirecionado = self.ler("pessoas/tjxx/TJXX-00002.json")
        self.assertEqual(redirecionado["redirecionado_para"], "TJXX-00003")
        canonico = self.ler("pessoas/tjxx/TJXX-00003.json")
        self.assertIn("BELTRANA SICRANA", canonico["apelidos"])

        nomes = self.ler("indices/tjxx.json")["nomes"]
        self.assertEqual(nomes["BELTRANA SICRANA"], "TJXX-00003")
        self.assertEqual(self.ler("cnj.json")["tribunais"]["8.04"], "TJAM")

    def test_situacao_fora_da_fonte(self):
        gravar_csv(self.c.mesclagens, [], COLUNAS_MESCLAGENS)
        publicar(self.c)
        saiu = self.ler("pessoas/tjxx/TJXX-00002.json")
        self.assertEqual(saiu["situacao"], "fora_da_fonte")
        self.assertEqual(saiu["fora_da_fonte_desde"], "2025-04")

    def test_inclusao_manual(self):
        novo = incluir(self.c, "tjxx", "Nova Magistrada Exemplo", "https://exemplo.invalid/posse",
                       cargo="Juiz Substituto")
        self.assertEqual(novo, "TJXX-00004")
        self.assertEqual(validar(self.c), [])
        with self.assertRaises(InclusaoInvalida):
            incluir(self.c, "TJXX", "Fulano de Tal", "https://exemplo.invalid/x")
        with self.assertRaises(InclusaoInvalida):
            incluir(self.c, "TJXX", "Outra Pessoa Exemplo", "https://exemplo.invalid/x", categoria="pensionista")


if __name__ == "__main__":
    unittest.main()
