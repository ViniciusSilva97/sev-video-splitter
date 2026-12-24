"""Confere os arquivos de uma divisão usando o manifesto SEV (somente leitura)."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


def inteiro_positivo(valor):
    return type(valor) is int and valor > 0


def verificar(pasta):
    pasta = Path(pasta).resolve(strict=True)
    if not pasta.is_dir():
        raise ValueError('Informe a pasta SEV_Partes_...')
    manifesto = pasta / 'manifesto.json'
    if manifesto.is_symlink() or not manifesto.is_file():
        raise ValueError('Manifesto ausente ou inválido.')
    dados = json.loads(manifesto.read_text(encoding='utf-8'))
    if not isinstance(dados, dict) or type(dados.get('versao_esquema')) is not int or dados['versao_esquema'] != 1:
        raise ValueError('Versão de manifesto não suportada.')
    partes = dados.get('partes')
    limite = dados.get('limite_bytes')
    if not isinstance(partes, list) or not partes or not inteiro_positivo(limite):
        raise ValueError('Lista de partes ou limite inválido.')
    # Valida todos os registros antes de ler qualquer vídeo. Aceita somente os
    # nomes gerados pelo divisor, nunca caminhos absolutos ou relativos externos.
    esperados = set()
    for ordem, item in enumerate(partes, 1):
        if not isinstance(item, dict):
            raise ValueError('Registro de parte inválido.')
        nome = f'SEV-{ordem:04d}.mp4'
        if type(item.get('ordem')) is not int or item['ordem'] != ordem or item.get('arquivo') != nome:
            raise ValueError(f'Nome ou ordem inválido no registro {ordem}.')
        tamanho = item.get('tamanho_bytes')
        hash_ = item.get('sha256')
        if not inteiro_positivo(tamanho) or tamanho > limite or not isinstance(hash_, str) or not re.fullmatch(r'[a-f0-9]{64}', hash_):
            raise ValueError(f'Tamanho ou SHA-256 inválido em {nome}.')
        esperados.add(nome)
    presentes = {p.name for p in pasta.iterdir() if p.suffix.lower() == '.mp4'}
    ausentes = esperados - presentes
    extras = presentes - esperados
    erros = [f'Arquivo ausente: {nome}' for nome in sorted(ausentes)]
    erros += [f'Arquivo MP4 não listado: {nome}' for nome in sorted(extras)]
    for item in partes:
        nome = item['arquivo']
        if nome in ausentes:
            continue
        arquivo = pasta / nome
        if arquivo.is_symlink() or not arquivo.is_file():
            erros.append(f'Arquivo inválido: {nome}')
            continue
        estado = arquivo.stat()
        if estado.st_size != item['tamanho_bytes']:
            erros.append(f'Tamanho divergente: {nome}')
            continue
        with arquivo.open('rb') as f:
            hash_ = hashlib.file_digest(f, 'sha256').hexdigest()
        atual = arquivo.stat()
        if (estado.st_size, estado.st_mtime_ns) != (atual.st_size, atual.st_mtime_ns):
            erros.append(f'Arquivo modificado durante a verificação: {nome}')
        elif hash_ != item['sha256']:
            erros.append(f'SHA-256 divergente: {nome}')
    return len(partes), erros


def main(argv=None):
    parser = argparse.ArgumentParser(description='SEV Games | Verificador de partes — 1.1')
    parser.add_argument('pasta', help='Pasta SEV_Partes_... com manifesto.json')
    args = parser.parse_args(argv)
    try:
        quantidade, erros = verificar(args.pasta)
        if erros:
            for erro in erros:
                print('Erro:', erro, file=sys.stderr)
            return 1
        print(f'Conferência concluída: {quantidade} parte(s) correspondem ao manifesto.')
        return 0
    except (OSError, ValueError) as e:
        print('Erro:', e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Verificação cancelada.')
        return 130


if __name__ == '__main__':
    sys.exit(main())
