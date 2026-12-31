import hashlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from dividir import DivisaoCancelada, dividir, executar_cancelavel, sha256_arquivo


class TestCancelamento(unittest.TestCase):
    def test_processo_sem_saida_e_encerrado(self):
        evento = threading.Event()
        timer = threading.Timer(.2, evento.set)
        timer.start()
        inicio = time.monotonic()
        try:
            with self.assertRaises(DivisaoCancelada):
                executar_cancelavel([sys.executable, '-c', 'import time; time.sleep(15)'],
                                     evento, stdout=subprocess.PIPE)
            self.assertLess(time.monotonic() - inicio, 5)
        finally:
            timer.cancel()
            timer.join()

    def test_hash_cancelado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / 'parte.mp4'
            caminho.write_bytes(b'teste')
            evento = threading.Event()
            self.assertEqual(sha256_arquivo(caminho, evento), hashlib.sha256(b'teste').hexdigest())
            evento.set()
            with self.assertRaises(DivisaoCancelada):
                sha256_arquivo(caminho, evento)
            self.assertEqual(caminho.read_bytes(), b'teste')

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg não instalado')
    def test_cancelamento_divisao_real_limpa_temporarios(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            original = raiz / 'original.mp4'
            ff = shutil.which('ffmpeg')
            subprocess.run([ff, '-v', 'error', '-f', 'lavfi', '-i',
                            'testsrc2=size=160x90:rate=25', '-t', '3', '-c:v', 'mpeg4',
                            '-g', '25', str(original)], check=True)
            hash_original = hashlib.sha256(original.read_bytes()).hexdigest()
            for fase_alvo in ('Divisão', 'Validação'):
                with self.subTest(fase=fase_alvo):
                    evento = threading.Event()
                    def progresso(fase, fracao, eta):
                        if fase.startswith(fase_alvo) and (fase_alvo == 'Validação' or fracao > 0):
                            evento.set()
                    with self.assertRaises(DivisaoCancelada):
                        dividir(original, ff, 100_000, progresso=progresso, cancelamento=evento)
                    self.assertEqual(list(raiz.iterdir()), [original])
                    self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), hash_original)
            # Uma nova tentativa pode concluir normalmente.
            saida = dividir(original, ff, 100_000, cancelamento=threading.Event())
            self.assertTrue((saida / 'manifesto.json').is_file())


if __name__ == '__main__':
    unittest.main()
