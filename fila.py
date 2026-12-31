"""Orquestra processamento sequencial; independente de Tkinter."""
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from dividir import DivisaoCancelada, dividir, motor
from verificar import verificar


@dataclass(frozen=True)
class Configuracao:
    limite: int
    destino: Path | None
    verificar: bool


@dataclass(frozen=True)
class Trabalho:
    id: str
    origem: Path


def executar_fila(trabalhos, config, parar: Event, emitir, preparar=motor, processar=dividir, *, cancelar=None):
    """Emite eventos (tipo, id, mensagem). Distingue parada e cancelamento."""
    def cancelado():
        return cancelar is not None and cancelar.is_set()

    try:
        if parar.is_set() or cancelado() or not trabalhos:
            return
        emitir('log', '', 'Preparando o FFmpeg...')
        ff = preparar()
        for item in trabalhos:
            if parar.is_set() or cancelado():
                break
            emitir('estado', item.id, 'Processando')
            emitir('log', item.id, f'Iniciando: {item.origem.name}')
            try:
                pasta = processar(item.origem, ff, config.limite, config.destino, config.verificar,
                                   notificar=lambda mensagem: emitir('log', item.id, mensagem),
                                   progresso=lambda *dados: emitir('progresso', item.id, dados),
                                   cancelamento=cancelar)
            except DivisaoCancelada as e:
                emitir('cancelado', item.id, str(e))
                break
            except Exception as e:
                emitir('falha', item.id, str(e))
            else:
                emitir('sucesso', item.id, str(pasta))
    except Exception as e:
        emitir('erro_motor', '', str(e))
    finally:
        mensagem = ('Cancelamento solicitado; fila interrompida.' if cancelado() else
                    'Fila interrompida após o arquivo atual.' if parar.is_set() else 'Execução encerrada.')
        emitir('fim', '', mensagem)


def executar_verificacao(pasta, emitir, conferir=verificar):
    try:
        quantidade, erros = conferir(pasta)
    except Exception as e:
        emitir('verificacao_erro', '', str(e))
    else:
        emitir('verificacao_resultado', '', (quantidade, erros))
    finally:
        emitir('verificacao_fim', '', '')

