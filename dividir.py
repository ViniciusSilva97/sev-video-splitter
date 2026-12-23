import argparse
import hashlib
import math
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import urllib.request
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE = Path(__file__).resolve().parent
LIMITE_PADRAO = 450_000_000
URL = 'https://files.pythonhosted.org/packages/d9/07/73b19acba7237928a8199c5526d9370b842bf51db457c4cbe835d7d2b9cd/imageio_ffmpeg-0.8.2-py3-none-win_amd64.whl'


def motor():
    exe = BASE / 'motor' / 'ffmpeg.exe'
    if exe.exists():
        return str(exe)
    instalado = shutil.which('ffmpeg')
    if instalado:
        return instalado
    if os.name != 'nt':
        raise ValueError('Instale o FFmpeg no PATH.')
    exe.parent.mkdir(parents=True, exist_ok=True)
    print('Preparando FFmpeg (39 MB). Aguarde...')
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        wheel = Path(tmp) / 'pacote.zip'
        urllib.request.urlretrieve(URL, wheel)
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != 'c5d528e1daa9c17c71d7a600c31e1a0983ca739a20dd014159b2b7431b0b1ea7':
            raise ValueError('Download incompleto ou diferente do esperado.')
        with zipfile.ZipFile(wheel) as z:
            path = z.extract('imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe', tmp)
            os.replace(path, exe)
    return str(exe)


def escolher():
    script = """Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'SEV Games | Escolha a live'
$d.Filter = 'Videos|*.mp4;*.mkv;*.mov;*.webm;*.ts'
if ($d.ShowDialog() -eq 'OK') { [Console]::Write($d.FileName) }"""
    return sp.check_output(['powershell.exe', '-NoProfile', '-STA', '-Command', script], encoding='utf-8')


def limite_mb(valor):
    """Converte MB decimais em bytes inteiros, sem arredondar para cima."""
    try:
        mb = Decimal(valor)
        if not mb.is_finite() or mb <= 0 or mb > Decimal('1000000'):
            raise ValueError
        bytes_ = int(mb * 1_000_000)
        if bytes_ < 1:
            raise ValueError
        return bytes_
    except (InvalidOperation, ValueError, OverflowError):
        raise argparse.ArgumentTypeError('Informe um limite positivo em MB (até 1000000), usando ponto decimal.') from None


def inspecionar(src, ff):
    # Mantém o pacote portátil compatível: não exige um segundo binário (ffprobe).
    info = sp.run([ff, '-hide_banner', '-nostdin', '-i', str(src)],
                  stdout=sp.DEVNULL, stderr=sp.PIPE).stderr.decode(errors='replace')
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', info)
    if not m:
        raise ValueError(f'Não consegui ler a duração de {src.name}. Confira se a gravação terminou.')
    dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    if not math.isfinite(dur) or dur <= 0:
        raise ValueError(f'Duração inválida: {src.name}.')
    streams = re.findall(r'^\s*Stream #0:\d+[^\r\n]*?:\s*(Video|Audio):\s*([\w-]+)([^\r\n]*)',
                         info, re.MULTILINE)
    videos = [codec for tipo, codec, resto in streams
              if tipo == 'Video' and '(attached pic)' not in resto]
    if not videos:
        raise ValueError(f'Nenhum fluxo de vídeo encontrado: {src.name}.')
    audios = [codec for tipo, codec, _ in streams if tipo == 'Audio']
    return dur, videos[0], audios


def dividir(src, ff, limite=LIMITE_PADRAO, destino=None):
    """Divide localmente, mantendo o primeiro vídeo e todas as faixas de áudio."""
    if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
        raise ValueError('O limite deve ser um número inteiro positivo de bytes.')
    src = Path(src).resolve()
    if not src.is_file() or not src.stat().st_size:
        raise ValueError('Escolha uma gravação existente e não vazia.')
    estado = src.stat()
    dur, video, audios = inspecionar(src, ff)
    size = estado.st_size
    base = Path(destino).resolve() if destino is not None else src.parent
    if not base.is_dir():
        raise ValueError('A pasta de destino deve existir.')
    if shutil.disk_usage(base).free < size * 1.10:
        raise ValueError('Libere espaço no disco de destino para uma cópia da live mais 10%.')
    print(f'Faixas de áudio detectadas: {len(audios)} | Limite: {limite / 1e6:g} MB', flush=True)
    tempo = max(.1, dur * limite * .94 / size)
    work = Path(tempfile.mkdtemp(dir=base, prefix='SEV_temp_'))
    try:
        for tentativa in range(10):
            print(f'Dividindo sem recomprimir | intervalo alvo {tempo:.2f} s', flush=True)
            cmd = [ff, '-hide_banner', '-nostdin', '-loglevel', 'error', '-stats', '-xerror',
                   '-i', str(src), '-map', '0:V:0', '-map', '0:a?', '-c', 'copy',
                   '-f', 'segment', '-segment_time', str(tempo), '-segment_start_number', '1',
                   '-reset_timestamps', '1', '-segment_format_options', 'movflags=+faststart',
                   'SEV-%04d.mp4']
            if sp.run(cmd, cwd=work).returncode:
                raise ValueError('Falha no FFmpeg. Confira o espaço livre e os codecs de todas as faixas; não há conversão automática.')
            partes = sorted(work.glob('SEV-*.mp4'), key=lambda p: int(p.stem.split('-')[1]))
            if not partes or any(p.stat().st_size == 0 for p in partes):
                raise ValueError('O FFmpeg não produziu partes válidas.')
            maior = max(p.stat().st_size for p in partes)
            if maior <= limite:
                break
            for p in partes:
                p.unlink()
            if tempo <= .1:
                raise ValueError('Não há corte válido abaixo do limite sem recomprimir.')
            # Redução mínima garante progresso mesmo se o excesso for pequeno.
            tempo = max(.1, tempo * min(.85, limite * .94 / maior))
            print('Ajustando os cortes para respeitar o limite.')
        else:
            raise ValueError('Não foi possível respeitar o limite sem recomprimir.')
        for p in partes:
            _, video_parte, audios_parte = inspecionar(p, ff)
            if video_parte != video or audios_parte != audios:
                raise ValueError(f'Fluxos de vídeo ou áudio divergentes em {p.name}. Nenhuma saída será publicada.')
            print(p.name, round(p.stat().st_size / 1e6, 2), 'MB')
        atual = src.stat()
        if (atual.st_size, atual.st_mtime_ns) != (size, estado.st_mtime_ns):
            raise ValueError('A gravação mudou durante a divisão. Finalize a gravação antes de tentar novamente.')
        # Publica a pasta inteira somente depois de validar todas as partes.
        dest = work.with_name(work.name.replace('SEV_temp_', 'SEV_Partes_', 1))
        if dest.exists():
            raise ValueError('A pasta de saída já existe. Tente novamente.')
        work.rename(dest)
        return dest
    finally:
        # Limpa apenas a pasta temporária exclusiva desta execução, nunca o original.
        if work.exists():
            shutil.rmtree(work)


def main(argv=None):
    parser = argparse.ArgumentParser(description='SEV Games | Divisor de lives — 1.1')
    parser.add_argument('arquivo', nargs='?', help='Gravação original')
    parser.add_argument('--limite-mb', type=limite_mb, default=LIMITE_PADRAO,
                        help='Tamanho máximo por parte em MB decimais (padrão: 450)')
    parser.add_argument('--destino', type=Path, help='Pasta existente onde as partes serão criadas')
    args = parser.parse_args(argv)
    try:
        nome = args.arquivo or escolher()
        if not nome:
            return 0
        pasta = dividir(Path(nome), motor(), args.limite_mb, args.destino)
        print('Concluído!', pasta)
        if os.name == 'nt':
            try:
                os.startfile(str(pasta))
            except OSError:
                print('Não foi possível abrir a pasta automaticamente.')
        return 0
    except KeyboardInterrupt:
        print('Cancelado. A gravação original foi preservada.')
        return 130
    except (OSError, ValueError, sp.SubprocessError) as e:
        print('Erro:', e, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
