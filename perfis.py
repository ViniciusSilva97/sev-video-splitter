"""Perfis locais de limite e integridade; não armazenam caminhos de gravações."""
import json
import os
import tempfile
from pathlib import Path

PADROES = {
    'SEV padrão · 450 MB': {'limite': 450_000_000, 'verificar': False},
    'Partes menores · 100 MB': {'limite': 100_000_000, 'verificar': False},
    'Transferência · 250 MB': {'limite': 250_000_000, 'verificar': False},
    'Edição · 1 GB': {'limite': 1_000_000_000, 'verificar': False},
    'Conferência integral · 450 MB': {'limite': 450_000_000, 'verificar': True},
}


def caminho_perfis():
    base = Path(os.environ.get('LOCALAPPDATA') or Path.home() / '.config')
    return base / 'SEV-Video-Splitter' / 'perfis.json'


def validar(nome, dados):
    if not isinstance(nome, str) or not 1 <= len(nome) <= 64 or nome.strip() != nome or any(ord(c) < 32 for c in nome):
        raise ValueError('Nome de perfil inválido (1 a 64 caracteres).')
    if nome in PADROES:
        raise ValueError('Não é possível sobrescrever um perfil padrão.')
    if not isinstance(dados, dict) or set(dados) != {'limite', 'verificar'}:
        raise ValueError('Configuração de perfil inválida.')
    if type(dados['limite']) is not int or not 1 <= dados['limite'] <= 1_000_000_000_000 or type(dados['verificar']) is not bool:
        raise ValueError('Limite ou opção de integridade inválido no perfil.')


def carregar(caminho):
    caminho = Path(caminho)
    if not caminho.exists():
        return {}
    dados = json.loads(caminho.read_text(encoding='utf-8'))
    if not isinstance(dados, dict) or dados.get('versao') != 1 or not isinstance(dados.get('perfis'), dict):
        raise ValueError('Arquivo de perfis inválido.')
    for nome, perfil in dados['perfis'].items():
        validar(nome, perfil)
    return dados['perfis']


def salvar(caminho, perfis):
    caminho = Path(caminho)
    for nome, dados in perfis.items():
        validar(nome, dados)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=caminho.parent,
                                         prefix='perfis_', suffix='.tmp', delete=False) as arquivo:
            temp = Path(arquivo.name)
            json.dump({'versao': 1, 'perfis': perfis}, arquivo, ensure_ascii=False, indent=2)
        temp.replace(caminho)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
