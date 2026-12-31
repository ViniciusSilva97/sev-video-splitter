import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from contextlib import contextmanager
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


class DivisaoCancelada(Exception):
    """Cancelamento solicitado antes da publicação da pasta final."""


def checar_cancelamento(cancelamento):
    if cancelamento is not None and cancelamento.is_set():
        raise DivisaoCancelada('Divisão cancelada; gravação original preservada.')


@contextmanager
def processo_cancelavel(cmd, cancelamento=None, **kwargs):
    """Encerra somente o subprocesso desta divisão e aguarda sua saída."""
    checar_cancelamento(cancelamento)
    terminou = threading.Event()
    with sp.Popen(cmd, **kwargs) as processo:
        def vigiar():
            while not terminou.wait(.05):
                if cancelamento.is_set():
                    try:
                        processo.kill()
                    except OSError:
                        # Pode ter terminado naturalmente enquanto o cancelamento chegou.
                        if processo.poll() is None:
                            raise
                    return

        vigia = None
        if cancelamento is not None:
            vigia = threading.Thread(target=vigiar, daemon=True)
            vigia.start()
        try:
            yield processo
            checar_cancelamento(cancelamento)
        except BaseException:
            if processo.poll() is None:
                processo.kill()
            processo.wait()
            raise
        finally:
            terminou.set()
            if vigia is not None:
                vigia.join()


def executar_cancelavel(cmd, cancelamento=None, **kwargs):
    if cancelamento is None:
        return sp.run(cmd, **kwargs)
    with processo_cancelavel(cmd, cancelamento, **kwargs) as processo:
        stdout, stderr = processo.communicate()
        return sp.CompletedProcess(cmd, processo.returncode, stdout, stderr)


def inspecionar(src, ff, cancelamento=None):
    # Mantém o pacote portátil compatível: não exige um segundo binário (ffprobe).
    info = executar_cancelavel([ff, '-hide_banner', '-nostdin', '-i', str(src)], cancelamento,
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


def ler_intervalos(lista, partes):
    """Lê os timestamps reais reportados pelo muxer segment, não intervalos estimados."""
    try:
        with lista.open(encoding='utf-8', newline='') as arquivo:
            linhas = list(csv.reader(arquivo, strict=True))
        if len(linhas) != len(partes):
            raise ValueError('quantidade de segmentos divergente')
        intervalos = []
        for ordem, (linha, parte) in enumerate(zip(linhas, partes), 1):
            if len(linha) != 3 or linha[0] != parte.name or parte.name != f'SEV-{ordem:04d}.mp4':
                raise ValueError('nomes ou ordem dos segmentos divergentes')
            inicio, fim = map(float, linha[1:])
            if not all(map(math.isfinite, (inicio, fim))) or fim <= inicio:
                raise ValueError('timestamps inválidos')
            if intervalos and inicio <= intervalos[-1][0]:
                raise ValueError('timestamps fora de ordem')
            intervalos.append((inicio, fim))
        return intervalos
    except (OSError, UnicodeError, csv.Error, ValueError) as e:
        raise ValueError(f'Lista de segmentos inválida: {e}. Nenhuma saída será publicada.') from e


def alertas_temporais(intervalos, duracao_original):
    """Identifica diferenças relevantes sem confundir timestamps com prova de sincronismo."""
    alertas = []
    for ordem, (anterior, atual) in enumerate(zip(intervalos, intervalos[1:]), 2):
        diferenca = atual[0] - anterior[1]
        if abs(diferenca) > .100:
            alertas.append(f'Entre as partes {ordem-1} e {ordem}: diferença temporal de {diferenca:+.3f} s.')
    cobertura = intervalos[-1][1] - intervalos[0][0]
    if abs(cobertura - duracao_original) > .5:
        alertas.append(f'Cobertura temporal ({cobertura:.3f} s) difere da duração do contêiner original ({duracao_original:.3f} s).')
    return alertas


def sha256_arquivo(caminho, cancelamento=None):
    with caminho.open('rb') as arquivo:
        if cancelamento is None:
            return hashlib.file_digest(arquivo, 'sha256').hexdigest()
        digest = hashlib.sha256()
        while True:
            checar_cancelamento(cancelamento)
            bloco = arquivo.read(1024 * 1024)
            if not bloco:
                break
            digest.update(bloco)
        checar_cancelamento(cancelamento)
        return digest.hexdigest()


def verificar_decodificacao(parte, ff, cancelamento=None):
    # Decodifica somente para validar, sem gravar mídia ou alterar os codecs da saída.
    cmd = [ff, '-hide_banner', '-nostdin', '-v', 'error', '-xerror',
           '-err_detect', 'explode', '-i', str(parte), '-map', '0:V:0', '-map', '0:a?',
           '-f', 'null', '-']
    if executar_cancelavel(cmd, cancelamento, stdout=sp.DEVNULL).returncode:
        raise ValueError(f'Falha na verificação integral de {parte.name}. Nenhuma saída será publicada.')


def interpretar_progresso(valor, duracao, decorrido):
    """FFmpeg reporta out_time_us em microssegundos; ETA vale só para a tentativa atual."""
    try:
        fracao = int(valor) / 1_000_000 / duracao
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return None
    if not math.isfinite(fracao):
        return None
    fracao = min(.99, max(0., fracao))
    eta = decorrido * (1 - fracao) / fracao if decorrido >= 1 and fracao >= .02 else None
    return fracao, eta


def executar_segmentacao(cmd, work, duracao, tentativa, progresso=None, cancelamento=None):
    if progresso is None:
        return executar_cancelavel(cmd, cancelamento, cwd=work).returncode
    fase = f'Divisão (tentativa {tentativa})'
    progresso(fase, 0., None)
    cmd = [arg for arg in cmd if arg != '-stats']
    cmd[1:1] = ['-nostats', '-progress', 'pipe:1']
    inicio = time.monotonic()
    maior = 0.
    with processo_cancelavel(cmd, cancelamento, cwd=work, stdout=sp.PIPE, text=True, encoding='utf-8',
                  errors='replace') as processo:
        for linha in processo.stdout:
            chave, sep, valor = linha.strip().partition('=')
            if sep and chave == 'out_time_us':
                dado = interpretar_progresso(valor, duracao, time.monotonic() - inicio)
                if dado is not None and dado[0] >= maior:
                    maior, eta = dado
                    progresso(fase, maior, eta)
        codigo = processo.wait()
    if codigo == 0:
        progresso(fase, 1., 0.)
    return codigo


def dividir(src, ff, limite=LIMITE_PADRAO, destino=None, verificar_integridade=False, *,
            notificar=None, progresso=None, cancelamento=None):
    """Divide localmente, mantendo o primeiro vídeo e todas as faixas de áudio."""
    def emitir(mensagem):
        if notificar is None:
            print(mensagem, flush=True)
        else:
            notificar(mensagem)

    checar_cancelamento(cancelamento)
    if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
        raise ValueError('O limite deve ser um número inteiro positivo de bytes.')
    src = Path(src).resolve()
    if not src.is_file() or not src.stat().st_size:
        raise ValueError('Escolha uma gravação existente e não vazia.')
    estado = src.stat()
    dur, video, audios = inspecionar(src, ff, cancelamento)
    size = estado.st_size
    base = Path(destino).resolve() if destino is not None else src.parent
    if not base.is_dir():
        raise ValueError('A pasta de destino deve existir.')
    if shutil.disk_usage(base).free < size * 1.10:
        raise ValueError('Libere espaço no disco de destino para uma cópia da live mais 10%.')
    emitir(f'Faixas de áudio detectadas: {len(audios)} | Limite: {limite / 1e6:g} MB')
    tempo = max(.1, dur * limite * .94 / size)
    work = Path(tempfile.mkdtemp(dir=base, prefix='SEV_temp_'))
    lista = work / 'segmentos.csv'
    try:
        for tentativa in range(10):
            checar_cancelamento(cancelamento)
            emitir(f'Dividindo sem recomprimir | intervalo alvo {tempo:.2f} s')
            cmd = [ff, '-hide_banner', '-nostdin', '-loglevel', 'error', '-stats', '-xerror',
                   '-i', str(src), '-map', '0:V:0', '-map', '0:a?', '-c', 'copy',
                   '-f', 'segment', '-segment_time', str(tempo), '-segment_start_number', '1',
                   '-reset_timestamps', '1', '-segment_format_options', 'movflags=+faststart',
                   '-segment_list', lista.name, '-segment_list_type', 'csv', '-segment_list_size', '0',
                   'SEV-%04d.mp4']
            if executar_segmentacao(cmd, work, dur, tentativa + 1, progresso, cancelamento):
                raise ValueError('Falha no FFmpeg. Confira o espaço livre e os codecs de todas as faixas; não há conversão automática.')
            partes = sorted(work.glob('SEV-*.mp4'), key=lambda p: int(p.stem.split('-')[1]))
            if not partes or any(p.stat().st_size == 0 for p in partes):
                raise ValueError('O FFmpeg não produziu partes válidas.')
            maior = max(p.stat().st_size for p in partes)
            if maior <= limite:
                break
            for p in partes:
                p.unlink()
            lista.unlink(missing_ok=True)
            if tempo <= .1:
                raise ValueError('Não há corte válido abaixo do limite sem recomprimir.')
            # Redução mínima garante progresso mesmo se o excesso for pequeno.
            tempo = max(.1, tempo * min(.85, limite * .94 / maior))
            emitir('Ajustando os cortes para respeitar o limite.')
        else:
            raise ValueError('Não foi possível respeitar o limite sem recomprimir.')
        intervalos = ler_intervalos(lista, partes)
        alertas = alertas_temporais(intervalos, dur)
        registros = []
        if progresso:
            progresso('Validação das partes', 0., None)
        for ordem, (p, (inicio, fim)) in enumerate(zip(partes, intervalos), 1):
            checar_cancelamento(cancelamento)
            duracao_parte, video_parte, audios_parte = inspecionar(p, ff, cancelamento)
            if video_parte != video or audios_parte != audios:
                raise ValueError(f'Fluxos de vídeo ou áudio divergentes em {p.name}. Nenhuma saída será publicada.')
            if verificar_integridade:
                emitir(f'Validando decodificação: {p.name}')
                verificar_decodificacao(p, ff, cancelamento)
            tamanho = p.stat().st_size
            registros.append({
                'ordem': ordem, 'arquivo': p.name, 'tamanho_bytes': tamanho,
                'inicio_segmento_s': inicio, 'fim_segmento_s': fim,
                'duracao_segmento_s': round(fim - inicio, 6),
                'duracao_container_s': duracao_parte,
                'sha256': sha256_arquivo(p, cancelamento),
            })
            emitir(f'{p.name} | {tamanho / 1e6:.2f} MB')
            if progresso:
                progresso('Validação das partes', ordem / len(partes), None)
        for alerta in alertas:
            emitir(f'Aviso: {alerta}')
        manifesto = {
            'versao_esquema': 1,
            'programa': 'SEV Video Splitter 1.1',
            'origem': {'arquivo': src.name, 'tamanho_bytes': size, 'duracao_container_s': dur},
            'limite_bytes': limite,
            'video_codec': video, 'audio_codecs': audios,
            'verificacao': {'cabecalhos': True, 'decodificacao_integral': verificar_integridade,
                            'alertas_temporais': alertas},
            'referencia_temporal': 'timestamps do muxer segment do FFmpeg, não timecodes absolutos do OBS',
            'partes': registros,
        }
        (work / 'manifesto.json').write_text(
            json.dumps(manifesto, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        lista.unlink()
        atual = src.stat()
        if (atual.st_size, atual.st_mtime_ns) != (size, estado.st_mtime_ns):
            raise ValueError('A gravação mudou durante a divisão. Finalize a gravação antes de tentar novamente.')
        checar_cancelamento(cancelamento)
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
    parser.add_argument('--verificar-integridade', action='store_true',
                        help='Também decodifica integralmente todas as partes para detectar erros (mais lento)')
    args = parser.parse_args(argv)
    try:
        nome = args.arquivo or escolher()
        if not nome:
            return 0
        pasta = dividir(Path(nome), motor(), args.limite_mb, args.destino, args.verificar_integridade)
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
