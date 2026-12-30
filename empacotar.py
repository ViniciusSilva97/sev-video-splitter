"""Monta ZIPs reproduzíveis sem baixar ou versionar binários."""
import argparse
import hashlib
import re
import struct
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
ARQUIVOS = ('dividir.py', 'verificar.py', 'Dividir.cmd', 'Verificar.cmd',
            'LEIA-ME.txt', 'README.md', 'CHANGELOG.md', 'ROADMAP.md', 'HOMOLOGACAO.md',
            'interface.py', 'fila.py', 'perfis.py', 'SEV-Video-Splitter.cmd')
OBRIGATORIOS = {'python.exe', 'python313.dll', 'python313.zip', 'python313._pth', 'license.txt'}
MAX_PYTHON = 100 * 1024 * 1024


def igual_sha256(caminho, esperado):
    if not isinstance(esperado, str) or not re.fullmatch(r'[a-fA-F0-9]{64}', esperado):
        raise ValueError('Informe o SHA-256 esperado do ZIP oficial do Python (64 caracteres).')
    with caminho.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != esperado.lower():
            raise ValueError('SHA-256 do ZIP do Python não corresponde ao esperado.')


def conferir_x64(exe):
    # Apenas confere o cabeçalho PE; não executa binários fornecidos.
    if len(exe) < 64 or exe[:2] != b'MZ':
        raise ValueError('python.exe não possui cabeçalho PE válido.')
    pos = struct.unpack_from('<I', exe, 60)[0]
    if pos + 6 > len(exe) or exe[pos:pos+4] != b'PE\0\0' or struct.unpack_from('<H', exe, pos+4)[0] != 0x8664:
        raise ValueError('O pacote deve conter Python Windows x64 (AMD64).')


def carregar_python(caminho, sha):
    igual_sha256(caminho, sha)
    arquivos = {}
    nomes = set()
    with zipfile.ZipFile(caminho) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_PYTHON:
            raise ValueError('Tamanho extraído do ZIP do Python acima do limite de segurança.')
        for info in z.infolist():
            nome = info.filename
            # O ZIP embeddable oficial usa apenas arquivos no nível raiz.
            # Bloqueia travessia de diretórios e nomes ambíguos no Windows.
            if (not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', nome)
                    or nome.endswith('.') or nome.lower() in nomes or info.is_dir()
                    or re.fullmatch(r'(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?', nome, re.I)
                    or (info.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError(f'Entrada inválida no ZIP do Python: {nome}')
            nomes.add(nome.lower())
            arquivos[nome] = z.read(info)
    if not OBRIGATORIOS <= nomes:
        raise ValueError('ZIP incompleto: use o pacote embeddable oficial do Python 3.13 x64.')
    exe = next(dados for nome, dados in arquivos.items() if nome.lower() == 'python.exe')
    conferir_x64(exe)
    return arquivos


def montar(saida, python_zip=None, python_sha256=None):
    saida = Path(saida)
    if saida.suffix.lower() != '.zip':
        raise ValueError('A saída deve terminar em .zip.')
    if bool(python_zip) != bool(python_sha256):
        raise ValueError('Informe --python-zip e --python-sha256 juntos.')
    itens = {nome: (BASE / nome).read_bytes() for nome in ARQUIVOS}
    if python_zip:
        itens.update({f'motor/{nome}': dados for nome, dados in
                      carregar_python(Path(python_zip), python_sha256).items()})
    # ZIP_STORED, ordenação fixa e metadados constantes: mesma entrada, mesmos bytes.
    # A abertura exclusiva protege arquivos já existentes.
    with saida.open('xb') as arquivo:
        try:
            with zipfile.ZipFile(arquivo, 'w', compression=zipfile.ZIP_STORED) as z:
                for nome, dados in sorted(itens.items()):
                    info = zipfile.ZipInfo(nome, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 0
                    info.external_attr = 0x20
                    z.writestr(info, dados)
        except BaseException:
            arquivo.close()
            saida.unlink(missing_ok=True)
            raise
    return saida


def main(argv=None):
    parser = argparse.ArgumentParser(description='SEV Games | Empacotador de distribuição — 1.1')
    parser.add_argument('saida', type=Path, help='Novo ZIP de saída, nunca sobrescrito')
    parser.add_argument('--python-zip', type=Path, help='ZIP embeddable oficial Python 3.13 Windows x64')
    parser.add_argument('--python-sha256', help='SHA-256 confiável do ZIP fornecido')
    args = parser.parse_args(argv)
    try:
        montar(args.saida, args.python_zip, args.python_sha256)
        print('Pacote criado:', args.saida, '|', 'Python embarcado' if args.python_zip else 'requer Python instalado')
        print('FFmpeg não incluído; utilize o PATH ou a instalação inicial do divisor.')
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as e:
        print('Erro:', e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Empacotamento cancelado.')
        return 130


if __name__ == '__main__':
    sys.exit(main())
