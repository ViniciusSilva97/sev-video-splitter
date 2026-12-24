import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from empacotar import ARQUIVOS, montar
from verificar import verificar, main


class TestVerificador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)
        self.parte = self.pasta / 'SEV-0001.mp4'
        self.parte.write_bytes(b'teste')
        self.manifesto = self.pasta / 'manifesto.json'
        self.dados = {'versao_esquema': 1, 'limite_bytes': 100, 'partes': [{
            'ordem': 1, 'arquivo': self.parte.name, 'tamanho_bytes': 5,
            'sha256': hashlib.sha256(b'teste').hexdigest()}]}
        self.salvar()

    def salvar(self):
        self.manifesto.write_text(json.dumps(self.dados), encoding='utf-8')

    def test_conjunto_valido_e_somente_leitura(self):
        antes = {p.name: p.read_bytes() for p in self.pasta.iterdir()}
        self.assertEqual(verificar(self.pasta), (1, []))
        self.assertEqual(main([str(self.pasta)]), 0)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in self.pasta.iterdir()})

    def test_alteracao_mesmo_tamanho(self):
        self.parte.write_bytes(b'falha')
        self.assertIn('SHA-256 divergente', verificar(self.pasta)[1][0])

    def test_parte_ausente_extra_e_tamanho(self):
        self.parte.rename(self.pasta / 'outro.mp4')
        erros = verificar(self.pasta)[1]
        self.assertEqual(len(erros), 2)
        self.assertTrue(any('ausente' in e for e in erros))
        self.assertTrue(any('não listado' in e for e in erros))
        (self.pasta / 'outro.mp4').rename(self.parte)
        self.parte.write_bytes(b'menor ou maior')
        self.assertIn('Tamanho divergente', verificar(self.pasta)[1][0])

    def test_rejeita_caminho_e_ordem(self):
        for nome in ('../outro.mp4', 'C:\\arquivo.mp4', 'SEV-0002.mp4'):
            self.dados['partes'][0]['arquivo'] = nome
            self.salvar()
            with self.subTest(nome=nome), self.assertRaises(ValueError):
                verificar(self.pasta)

    def test_rejeita_limite_e_esquema_invalidos(self):
        self.dados['limite_bytes'] = 3
        self.salvar()
        with self.assertRaises(ValueError):
            verificar(self.pasta)
        self.dados['versao_esquema'] = 2
        self.salvar()
        with self.assertRaises(ValueError):
            verificar(self.pasta)


class TestPacote(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)

    def zip_python(self, extra=None, maquina=0x8664):
        exe = bytearray(70)
        exe[:2] = b'MZ'
        struct.pack_into('<I', exe, 60, 64)
        exe[64:68] = b'PE\0\0'
        struct.pack_into('<H', exe, 68, maquina)
        caminho = self.pasta / 'python.zip'
        # Estrutura sintética para validar o empacotador; não é um Python executável.
        with zipfile.ZipFile(caminho, 'w') as z:
            z.writestr('python.exe', exe)
            for nome in ('python313.dll', 'python313.zip', 'python313._pth', 'LICENSE.txt'):
                z.writestr(nome, b'exemplo')
            if extra:
                z.writestr(extra, b'exemplo')
        return caminho, hashlib.sha256(caminho.read_bytes()).hexdigest()

    def test_zip_fonte_reproduzivel_sem_sobrescrever(self):
        a, b = self.pasta / 'a.zip', self.pasta / 'b.zip'
        montar(a)
        montar(b)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertEqual(set(z.namelist()), set(ARQUIVOS))
            self.assertIsNone(z.testzip())
        antes = a.read_bytes()
        with self.assertRaises(FileExistsError):
            montar(a)
        self.assertEqual(a.read_bytes(), antes)

    def test_zip_portatil_inclui_licenca_e_motor(self):
        python, sha = self.zip_python()
        a, b = self.pasta / 'a.zip', self.pasta / 'b.zip'
        montar(a, python, sha)
        montar(b, python, sha)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertIn('motor/python.exe', z.namelist())
            self.assertIn('motor/LICENSE.txt', z.namelist())
            self.assertNotIn('motor/ffmpeg.exe', z.namelist())
            self.assertIsNone(z.testzip())

    def test_rejeita_sha_incorreto_e_arquitetura(self):
        python, sha = self.zip_python(maquina=0xaa64)
        saida = self.pasta / 'a.zip'
        for digest in ('0' * 64, sha):
            with self.assertRaises(ValueError):
                montar(saida, python, digest)
            self.assertFalse(saida.exists())

    def test_rejeita_travessia_e_nomes_ambiguos(self):
        for nome in ('../arquivo.dll', 'PYTHON.EXE', 'NUL.dll', 'pasta/arquivo.dll'):
            python, sha = self.zip_python(extra=nome)
            saida = self.pasta / 'a.zip'
            with self.subTest(nome=nome), self.assertRaises(ValueError):
                montar(saida, python, sha)
            self.assertFalse(saida.exists())


if __name__ == '__main__':
    unittest.main()
