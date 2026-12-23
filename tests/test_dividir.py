import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dividir import dividir, limite_mb, main


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg e FFprobe precisam estar no PATH")
class TestDividir(unittest.TestCase):
    def gerar_obs(self, original, faixas=6):
        comando = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                   "testsrc2=size=256x144:rate=25"]
        for n in range(faixas):
            comando += ["-f", "lavfi", "-i", f"sine=frequency={440+n*100}:sample_rate=48000"]
        comando += ["-map", "0:v:0"]
        for n in range(faixas):
            comando += ["-map", f"{n+1}:a:0", f"-metadata:s:a:{n}", f"language={'por' if n%2==0 else 'eng'}"]
        comando += ["-t", "5", "-c:v", "libx264", "-g", "25", "-sc_threshold", "0",
                    "-c:a", "aac", str(original)]
        subprocess.run(comando, check=True)

    def test_obs_seis_faixas_e_destino(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live OBS.mkv"
            self.gerar_obs(original)
            checksum = hashlib.sha256(original.read_bytes()).hexdigest()
            destino = raiz / "outra pasta"
            destino.mkdir()
            saida = dividir(original, shutil.which("ffmpeg"), 170_000, destino)
            self.assertEqual(saida.parent, destino)
            partes = sorted(saida.glob("*.mp4"))
            self.assertGreater(len(partes), 1)
            for parte in partes:
                self.assertLessEqual(parte.stat().st_size, 170_000)
                info = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(parte)
                ]))
                streams = info["streams"]
                self.assertEqual([s["codec_name"] for s in streams], ["h264"] + ["aac"] * 6)
                self.assertEqual([s["tags"]["language"] for s in streams[1:]], ["por", "eng"] * 3)
            self.assertEqual(checksum, hashlib.sha256(original.read_bytes()).hexdigest())
            self.assertFalse(list(destino.glob("SEV_temp_*")))

    def test_sem_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "mudo.mp4"
            self.gerar_obs(original, 0)
            saida = dividir(original, shutil.which("ffmpeg"), 100_000)
            for parte in saida.glob("*.mp4"):
                info = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(parte)
                ]))
                self.assertEqual([s["codec_type"] for s in info["streams"]], ["video"])

    def test_limite_impossivel_nao_publica_saida(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live.mp4"
            self.gerar_obs(original, 1)
            checksum = hashlib.sha256(original.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):
                dividir(original, shutil.which("ffmpeg"), 1)
            self.assertEqual(list(raiz.iterdir()), [original])
            self.assertEqual(checksum, hashlib.sha256(original.read_bytes()).hexdigest())

    def test_cancelamento_limpa_temporarios(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live.mp4"
            self.gerar_obs(original, 1)
            executar = subprocess.run

            def cancelar(cmd, **kwargs):
                if "segment" in cmd:
                    (Path(kwargs["cwd"]) / "SEV-0001.mp4").write_bytes(b"incompleto")
                    raise KeyboardInterrupt
                return executar(cmd, **kwargs)

            with patch("dividir.sp.run", side_effect=cancelar):
                with self.assertRaises(KeyboardInterrupt):
                    dividir(original, shutil.which("ffmpeg"))
            self.assertEqual(list(raiz.iterdir()), [original])

    def test_ffmpeg_falha_limpa_temporarios(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live.mp4"
            self.gerar_obs(original, 1)
            executar = subprocess.run

            def falhar(cmd, **kwargs):
                if "segment" in cmd:
                    (Path(kwargs["cwd"]) / "SEV-0001.mp4").write_bytes(b"incompleto")
                    return subprocess.CompletedProcess(cmd, 1)
                return executar(cmd, **kwargs)

            with patch("dividir.sp.run", side_effect=falhar):
                with self.assertRaisesRegex(ValueError, "Falha no FFmpeg"):
                    dividir(original, shutil.which("ffmpeg"))
            self.assertEqual(list(raiz.iterdir()), [original])

    def test_entrada_invalida(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "corrompido.mp4"
            original.write_bytes(b"nao e um video")
            with self.assertRaises(ValueError):
                dividir(original, shutil.which("ffmpeg"))
            self.assertEqual(list(raiz.iterdir()), [original])

    def test_partes_preservam_original_e_streams(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "live.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                "testsrc2=size=320x180:rate=25", "-f", "lavfi", "-i",
                "sine=frequency=440:sample_rate=48000", "-t", "8",
                "-c:v", "mpeg4", "-q:v", "3", "-g", "25",
                "-c:a", "aac", str(original),
            ], check=True)
            checksum = hashlib.sha256(original.read_bytes()).hexdigest()
            limite = 220_000
            destino = dividir(original, shutil.which("ffmpeg"), limite)
            partes = sorted(destino.glob("*.mp4"))
            self.assertGreater(len(partes), 1)
            self.assertEqual([p.name for p in partes],
                             [f"SEV-{n:04d}.mp4" for n in range(1, len(partes)+1)])
            duracao = 0
            for parte in partes:
                self.assertLessEqual(parte.stat().st_size, limite)
                info = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-show_streams",
                    "-show_format", "-of", "json", str(parte)
                ]))
                self.assertEqual([s["codec_name"] for s in info["streams"]],
                                 ["mpeg4", "aac"])
                duracao += float(info["format"]["duration"])
            self.assertAlmostEqual(duracao, 8, delta=0.5)
            self.assertEqual(checksum, hashlib.sha256(original.read_bytes()).hexdigest())


class TestArgumentos(unittest.TestCase):
    def test_limites(self):
        self.assertEqual(limite_mb("450"), 450_000_000)
        self.assertEqual(limite_mb("0.25"), 250_000)
        for valor in ("0", "-1", "NaN", "Infinity", "abc", "0.0000001", "1000001"):
            with self.subTest(valor=valor), self.assertRaises(argparse.ArgumentTypeError):
                limite_mb(valor)

    def test_cli_encaminha_argumentos(self):
        with patch("dividir.motor", return_value="ffmpeg"), \
             patch("dividir.dividir", return_value=Path("saida")) as executar:
            self.assertEqual(main(["live.mp4", "--limite-mb", "100", "--destino", "videos"]), 0)
            executar.assert_called_once_with(Path("live.mp4"), "ffmpeg", 100_000_000, Path("videos"))


if __name__ == "__main__":
    unittest.main()
