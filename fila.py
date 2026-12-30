"""Orquestra processamento sequencial; independente de Tkinter."""
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from dividir import dividir, motor


@dataclass(frozen=True)
class Configuracao:
    limite: int
    destino: Path | None
    verificar: bool


@dataclass(frozen=True)
class Trabalho:
    id: str
    origem: Path


def executar_fila(trabalhos, config, parar: Event, emitir, preparar=motor, processar=dividir):
    """Emite eventos (tipo, id, mensagem). Finaliza o atual antes de parar."""
    try:
        if parar.is_set() or not trabalhos:
            return
        emitir('log', '', 'Preparando o FFmpeg...')
        ff = preparar()
        for item in trabalhos:
            if parar.is_set():
                break
            emitir('estado', item.id, 'Processando')
            emitir('log', item.id, f'Iniciando: {item.origem.name}')
            try:
                pasta = processar(item.origem, ff, config.limite, config.destino, config.verificar,
                                   notificar=lambda mensagem: emitir('log', item.id, mensagem),
                                   progresso=lambda *dados: emitir('progresso', item.id, dados))
            except Exception as e:
                emitir('falha', item.id, str(e))
            else:
                emitir('sucesso', item.id, str(pasta))
    except Exception as e:
        emitir('erro_motor', '', str(e))
    finally:
        emitir('fim', '', 'Fila interrompida após o arquivo atual.' if parar.is_set() else 'Execução encerrada.')
