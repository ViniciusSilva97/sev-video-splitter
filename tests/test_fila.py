import unittest
from pathlib import Path
from threading import Event

from dividir import DivisaoCancelada
from fila import Configuracao, Trabalho, executar_fila, executar_verificacao


class TestFila(unittest.TestCase):
    def setUp(self):
        self.trabalhos = [Trabalho(str(i), Path(f'live-{i}.mkv')) for i in range(1, 4)]
        self.config = Configuracao(100_000_000, Path('destino'), True)
        self.parar = Event()
        self.eventos = []
        self.chamadas = []

    def emitir(self, *evento):
        self.eventos.append(evento)

    def processar(self, arquivo, ff, limite, destino, verificar, *, notificar, progresso, cancelamento):
        self.chamadas.append((arquivo, ff, limite, destino, verificar))
        notificar('Etapa de teste')
        progresso('Divisão', .5, 3.)
        return Path('saida') / arquivo.stem

    def rodar(self, processar=None, preparar=lambda: 'ffmpeg'):
        executar_fila(self.trabalhos, self.config, self.parar, self.emitir,
                       preparar=preparar, processar=processar or self.processar)

    def test_processa_sequencialmente_e_encaminha_config(self):
        self.rodar()
        self.assertEqual(self.chamadas, [(t.origem, 'ffmpeg', self.config.limite,
                                          self.config.destino, True) for t in self.trabalhos])
        self.assertEqual([e[1] for e in self.eventos if e[0] == 'sucesso'], ['1', '2', '3'])
        self.assertEqual(self.eventos[-1][0], 'fim')
        self.assertIn(('log', '1', 'Etapa de teste'), self.eventos)
        self.assertIn(('progresso', '1', ('Divisão', .5, 3.)), self.eventos)

    def test_falha_individual_nao_interrompe_fila(self):
        def processar(*args, **kwargs):
            if args[0].stem == 'live-2':
                raise ValueError('Arquivo inválido')
            return self.processar(*args, **kwargs)
        self.rodar(processar)
        self.assertIn(('falha', '2', 'Arquivo inválido'), self.eventos)
        self.assertEqual([e[1] for e in self.eventos if e[0] == 'sucesso'], ['1', '3'])

    def test_parada_preserva_conclusao_do_atual(self):
        def processar(*args, **kwargs):
            self.parar.set()
            return self.processar(*args, **kwargs)
        self.rodar(processar)
        self.assertEqual(len(self.chamadas), 1)
        self.assertEqual([e[1] for e in self.eventos if e[0] == 'sucesso'], ['1'])
        self.assertIn('interrompida', self.eventos[-1][2])

    def test_parada_antes_de_iniciar(self):
        self.parar.set()
        self.rodar(preparar=lambda: self.fail('Não deve preparar o FFmpeg'))
        self.assertEqual(self.chamadas, [])
        self.assertEqual(len(self.eventos), 1)

    def test_cancelamento_distingue_atual_de_pendentes(self):
        cancelar = Event()
        def processar(*args, **kwargs):
            self.assertIs(kwargs['cancelamento'], cancelar)
            cancelar.set()
            raise DivisaoCancelada('Cancelado')
        executar_fila(self.trabalhos, self.config, self.parar, self.emitir,
                       preparar=lambda: 'ffmpeg', processar=processar, cancelar=cancelar)
        self.assertIn(('cancelado', '1', 'Cancelado'), self.eventos)
        self.assertFalse(any(e[1] in ('2', '3') for e in self.eventos))
        self.assertEqual(self.eventos[-1][0], 'fim')

    def test_verificacao_resultado_e_falha(self):
        executar_verificacao(Path('saida'), self.emitir, conferir=lambda _: (2, ['Parte ausente']))
        self.assertEqual(self.eventos, [('verificacao_resultado', '', (2, ['Parte ausente'])),
                                        ('verificacao_fim', '', '')])
        self.eventos.clear()
        def falhar(_):
            raise ValueError('Manifesto inválido')
        executar_verificacao(Path('saida'), self.emitir, conferir=falhar)
        self.assertEqual(self.eventos, [('verificacao_erro', '', 'Manifesto inválido'),
                                        ('verificacao_fim', '', '')])

    def test_falha_do_motor_libera_fila(self):
        def preparar():
            raise OSError('Sem FFmpeg')
        self.rodar(preparar=preparar)
        self.assertEqual(self.chamadas, [])
        self.assertIn(('erro_motor', '', 'Sem FFmpeg'), self.eventos)
        self.assertEqual(self.eventos[-1][0], 'fim')


if __name__ == '__main__':
    unittest.main()
