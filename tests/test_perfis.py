import tempfile
import unittest
from pathlib import Path

from dividir import interpretar_progresso
from perfis import PADROES, carregar, salvar


class TestPerfis(unittest.TestCase):
    def test_persistencia_e_acentos(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / 'config' / 'perfis.json'
            self.assertEqual(carregar(caminho), {})
            dados = {'Edição rápida': {'limite': 123_456_789, 'verificar': True}}
            salvar(caminho, dados)
            self.assertEqual(carregar(caminho), dados)
            self.assertEqual(list(caminho.parent.iterdir()), [caminho])

    def test_rejeita_perfil_invalido_sem_modificar_anterior(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / 'perfis.json'
            salvar(caminho, {})
            antes = caminho.read_bytes()
            for nome, perfil in (
                ('zero', {'limite': 0, 'verificar': False}),
                ('inválido', {'limite': True, 'verificar': True}),
                (next(iter(PADROES)), {'limite': 100, 'verificar': False}),
                ('vazio', {'limite': 100, 'verificar': 'sim'}),
            ):
                with self.subTest(nome=nome), self.assertRaises(ValueError):
                    salvar(caminho, {nome: perfil})
                self.assertEqual(caminho.read_bytes(), antes)

    def test_arquivo_corrompido_nao_e_reescrito(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / 'perfis.json'
            caminho.write_text('inválido', encoding='utf-8')
            with self.assertRaises(ValueError):
                carregar(caminho)
            self.assertEqual(caminho.read_text(encoding='utf-8'), 'inválido')


class TestProgresso(unittest.TestCase):
    def test_eta_e_limites(self):
        self.assertEqual(interpretar_progresso('5000000', 10, 4), (.5, 4.))
        self.assertEqual(interpretar_progresso('-1000', 10, 2), (0., None))
        self.assertEqual(interpretar_progresso('5000000', 10, .1), (.5, None))
        self.assertEqual(interpretar_progresso('20000000', 10, 2)[0], .99)
        self.assertIsNone(interpretar_progresso('N/A', 10, 1))


if __name__ == '__main__':
    unittest.main()
