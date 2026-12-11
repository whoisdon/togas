import unittest

from togas.registro import mes_seguinte, nome_identifica, normalizar_nome, ordem_id


class TestNormalizacao(unittest.TestCase):
    def test_remove_acentos_titulos_e_pontuacao(self):
        self.assertEqual(normalizar_nome("Des. José da Silva-Souza"), "JOSE DA SILVA SOUZA")
        self.assertEqual(normalizar_nome("Dra.  Ana   Conceição"), "ANA CONCEICAO")
        self.assertEqual(normalizar_nome("Min. João D'Ávila"), "JOAO D AVILA")

    def test_titulo_dentro_do_nome_nao_e_removido(self):
        self.assertEqual(normalizar_nome("Mindelo Juizado"), "MINDELO JUIZADO")

    def test_nome_que_identifica(self):
        self.assertTrue(nome_identifica("ANA SOUZA"))
        self.assertFalse(nome_identifica("ANA"))

    def test_meses_e_ids(self):
        self.assertEqual(mes_seguinte("2026-12"), "2027-01")
        self.assertEqual(ordem_id("TRT11-00042"), ("TRT11", 42))


if __name__ == "__main__":
    unittest.main()
