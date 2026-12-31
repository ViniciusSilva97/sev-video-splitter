import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dividir import alertas_temporais, dividir, ler_intervalos, limite_mb, main, verificar_decodificacao
from verificar import verificar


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

    @staticmethod
    def hashes_pacotes(caminho):
        info = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_packets", "-show_data_hash", "sha256",
            "-show_entries", "packet=stream_index,data_hash", "-of", "json", str(caminho)
        ]))
        fluxos = {}
        for pacote in info["packets"]:
            fluxos.setdefault(pacote["stream_index"], []).append(pacote["data_hash"])
        return fluxos

    def test_obs_seis_faixas_e_destino(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live OBS.mkv"
            self.gerar_obs(original)
            checksum = hashlib.sha256(original.read_bytes()).hexdigest()
            destino = raiz / "outra pasta"
            destino.mkdir()
            mensagens = []
            progresso = []
            saida = dividir(original, shutil.which("ffmpeg"), 170_000, destino, verificar_integridade=True, notificar=mensagens.append, progresso=lambda *e: progresso.append(e))
            self.assertTrue(any("Faixas de áudio detectadas: 6" in m for m in mensagens))
            self.assertTrue(any("Validando decodificação" in m for m in mensagens))
            self.assertTrue(any(f.startswith("Divisão") and v == 1 for f, v, _ in progresso))
            self.assertEqual(progresso[-1], ("Validação das partes", 1., None))
            self.assertTrue(all(0 <= fracao <= 1 for _, fracao, _ in progresso))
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
            self.assertFalse((saida / "segmentos.csv").exists())
            manifesto = json.loads((saida / "manifesto.json").read_text(encoding="utf-8"))
            self.assertEqual(manifesto["versao_esquema"], 1)
            self.assertEqual(manifesto["origem"]["arquivo"], original.name)
            self.assertEqual(manifesto["limite_bytes"], 170_000)
            self.assertEqual(manifesto["audio_codecs"], ["aac"] * 6)
            self.assertTrue(manifesto["verificacao"]["decodificacao_integral"])
            self.assertEqual(manifesto["verificacao"]["alertas_temporais"], [])
            self.assertEqual(len(manifesto["partes"]), len(partes))
            for ordem, (registro, parte) in enumerate(zip(manifesto["partes"], partes), 1):
                self.assertEqual(registro["ordem"], ordem)
                self.assertEqual(registro["arquivo"], parte.name)
                self.assertEqual(registro["tamanho_bytes"], parte.stat().st_size)
                self.assertEqual(registro["sha256"], hashlib.sha256(parte.read_bytes()).hexdigest())
                self.assertGreater(registro["fim_segmento_s"], registro["inicio_segmento_s"])
                self.assertAlmostEqual(registro["fim_segmento_s"] - registro["inicio_segmento_s"],
                                       registro["duracao_segmento_s"], places=5)
                if ordem > 1:
                    self.assertAlmostEqual(manifesto["partes"][ordem-2]["fim_segmento_s"],
                                           registro["inicio_segmento_s"], delta=.1)
            self.assertAlmostEqual(manifesto["partes"][-1]["fim_segmento_s"] -
                                   manifesto["partes"][0]["inicio_segmento_s"], 5, delta=.5)
            # Garante que todos os pacotes do exemplo OBS foram copiados na ordem
            # original em cada fluxo, sem substituição, mistura ou duplicação.
            reunidos = {}
            for parte in partes:
                for indice, hashes in self.hashes_pacotes(parte).items():
                    reunidos.setdefault(indice, []).extend(hashes)
            self.assertEqual(reunidos, self.hashes_pacotes(original))
            self.assertEqual(verificar(saida), (len(partes), []))

    def test_verificacao_integral_falha_em_arquivo_invalido(self):
        with tempfile.TemporaryDirectory() as directory:
            parte = Path(directory) / "parte.mp4"
            parte.write_bytes(b"arquivo corrompido")
            with self.assertRaisesRegex(ValueError, "Falha na verificação integral"):
                verificar_decodificacao(parte, shutil.which("ffmpeg"))

    def test_falha_verificacao_nao_publica_manifesto(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live.mp4"
            self.gerar_obs(original, 1)
            with patch("dividir.verificar_decodificacao", side_effect=ValueError("Falha simulada")):
                with self.assertRaisesRegex(ValueError, "Falha simulada"):
                    dividir(original, shutil.which("ffmpeg"), verificar_integridade=True)
            self.assertEqual(list(raiz.iterdir()), [original])

    def test_lista_invalida_nao_publica_manifesto(self):
        with tempfile.TemporaryDirectory() as directory:
            raiz = Path(directory)
            original = raiz / "live.mp4"
            self.gerar_obs(original, 1)
            executar = subprocess.run

            def alterar_lista(cmd, **kwargs):
                resultado = executar(cmd, **kwargs)
                if "segment" in cmd and resultado.returncode == 0:
                    (Path(kwargs["cwd"]) / "segmentos.csv").write_text("SEV-9999.mp4,0,5")
                return resultado

            with patch("dividir.sp.run", side_effect=alterar_lista):
                with self.assertRaisesRegex(ValueError, "Lista de segmentos inválida"):
                    dividir(original, shutil.which("ffmpeg"))
            self.assertEqual(list(raiz.iterdir()), [original])

    def test_sem_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "mudo.mp4"
            self.gerar_obs(original, 0)
            saida = dividir(original, shutil.which("ffmpeg"), 100_000)
            manifesto = json.loads((saida / "manifesto.json").read_text(encoding="utf-8"))
            self.assertFalse(manifesto["verificacao"]["decodificacao_integral"])
            self.assertEqual(manifesto["audio_codecs"], [])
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


class TestManifesto(unittest.TestCase):
    def test_lista_valida_e_invalida(self):
        partes = [Path("SEV-0001.mp4"), Path("SEV-0002.mp4")]
        with tempfile.TemporaryDirectory() as directory:
            lista = Path(directory) / "segmentos.csv"
            lista.write_text("SEV-0001.mp4,0,1\nSEV-0002.mp4,1,2\n", encoding="utf-8")
            self.assertEqual(ler_intervalos(lista, partes), [(0.0, 1.0), (1.0, 2.0)])
            for conteudo in (
                "SEV-0001.mp4,0,1",
                "SEV-0002.mp4,0,1\nSEV-0001.mp4,1,2",
                "SEV-0001.mp4,0,nan\nSEV-0002.mp4,1,2",
                "SEV-0001.mp4,0,1\nSEV-0002.mp4,0,2",
                "SEV-0001.mp4,0,1\nSEV-0002.mp4,2,1",
            ):
                with self.subTest(conteudo=conteudo):
                    lista.write_text(conteudo, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        ler_intervalos(lista, partes)

    def test_alertas_de_temporizacao(self):
        self.assertEqual(alertas_temporais([(0, 1), (1, 2)], 2), [])
        self.assertEqual(len(alertas_temporais([(0, 1), (1.2, 2)], 2)), 1)
        self.assertEqual(len(alertas_temporais([(0, 1), (.8, 2)], 2)), 1)
        self.assertEqual(len(alertas_temporais([(0, 1), (1, 2)], 3)), 1)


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
            self.assertEqual(main(["live.mp4", "--limite-mb", "100", "--destino", "videos", "--verificar-integridade"]), 0)
            executar.assert_called_once_with(Path("live.mp4"), "ffmpeg", 100_000_000, Path("videos"), True)


if __name__ == "__main__":
    unittest.main()
