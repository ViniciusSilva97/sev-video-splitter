import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from dividir import dividir


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg e FFprobe precisam estar no PATH")
class TestDividir(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
