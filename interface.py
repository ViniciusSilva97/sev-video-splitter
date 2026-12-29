"""Interface desktop SEV Video Splitter — primeiro incremento 1.2."""
import argparse
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from dividir import limite_mb
from fila import Configuracao, Trabalho, executar_fila

BG = '#10171f'
PANEL = '#1a2632'
FIELD = '#243443'
TEXT = '#edf4f7'
MUTED = '#a7b9c7'
ACCENT = '#66e3ae'


class Aplicativo:
    def __init__(self, root, arquivos=()):
        self.root = root
        root.title('SEV Video Splitter | 1.2 em desenvolvimento')
        root.geometry('1000x690')
        root.minsize(800, 590)
        root.configure(bg=BG)
        self.eventos = queue.Queue()
        self.parar = threading.Event()
        self.ativa = False
        self.itens = {}
        self.proximo = 0
        self.total_lote = self.finalizados = 0
        self.limite = tk.StringVar(value='450')
        self.destino = tk.StringVar()
        self.verificar = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='Selecione uma ou mais gravações.')
        self.contagem = tk.StringVar(value='0 arquivos')
        self._estilo()
        self._layout()
        self.adicionar(arquivos)
        self.root.protocol('WM_DELETE_WINDOW', self.fechar)
        self.root.after(100, self.consumir_eventos)

    def _estilo(self):
        estilo = ttk.Style(self.root)
        estilo.theme_use('clam')
        estilo.configure('.', background=PANEL, foreground=TEXT, font=('Segoe UI', 10),
                         fieldbackground=FIELD, bordercolor=FIELD, lightcolor=FIELD, darkcolor=FIELD)
        estilo.configure('TFrame', background=BG)
        estilo.configure('Panel.TFrame', background=PANEL)
        estilo.configure('TLabel', background=BG, foreground=TEXT)
        estilo.configure('Muted.TLabel', foreground=MUTED)
        estilo.configure('Panel.TLabel', background=PANEL)
        estilo.configure('Title.TLabel', foreground=TEXT, font=('Segoe UI', 24, 'bold'))
        estilo.configure('Brand.TLabel', foreground=ACCENT, font=('Segoe UI', 11, 'bold'))
        estilo.configure('TButton', background=FIELD, foreground=TEXT, padding=(11, 7))
        estilo.map('TButton', background=[('disabled', PANEL), ('active', '#345064')],
                   foreground=[('disabled', '#718391')])
        estilo.configure('Primary.TButton', background=ACCENT, foreground=BG, font=('Segoe UI', 10, 'bold'))
        estilo.map('Primary.TButton', background=[('disabled', FIELD), ('active', '#a0f1cf')],
                   foreground=[('disabled', MUTED), ('active', BG)])
        estilo.configure('TEntry', insertcolor=TEXT, padding=6)
        estilo.configure('TCheckbutton', background=PANEL, foreground=TEXT)
        estilo.map('TCheckbutton', background=[('active', PANEL)])
        estilo.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                         rowheight=32, borderwidth=0)
        estilo.configure('Treeview.Heading', background=FIELD, foreground=MUTED, padding=7)
        estilo.map('Treeview', background=[('selected', '#365568')], foreground=[('selected', TEXT)])
        estilo.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor=FIELD,
                         bordercolor=FIELD, lightcolor=ACCENT, darkcolor=ACCENT)

    def _layout(self):
        area = ttk.Frame(self.root, padding=22)
        area.pack(fill='both', expand=True)
        area.columnconfigure(0, weight=1)
        area.rowconfigure(3, weight=3)
        area.rowconfigure(5, weight=2)
        ttk.Label(area, text='SEV GAMES  /  FERRAMENTAS DE CRIAÇÃO', style='Brand.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(area, text='Video Splitter', style='Title.TLabel').grid(row=1, column=0, sticky='w', pady=(2, 14))
        config = ttk.Frame(area, style='Panel.TFrame', padding=13)
        config.grid(row=2, column=0, sticky='ew', pady=(0, 12))
        config.columnconfigure(3, weight=1)
        ttk.Label(config, text='Limite por parte (MB)', style='Panel.TLabel').grid(row=0, column=0, sticky='w', padx=(0, 8))
        self.campo_limite = ttk.Entry(config, textvariable=self.limite, width=9)
        self.campo_limite.grid(row=0, column=1, sticky='w', padx=(0, 20))
        ttk.Label(config, text='Destino', style='Panel.TLabel').grid(row=0, column=2, sticky='w', padx=(0, 8))
        self.campo_destino = ttk.Entry(config, textvariable=self.destino)
        self.campo_destino.grid(row=0, column=3, sticky='ew')
        self.btn_destino = ttk.Button(config, text='Escolher', command=self.escolher_destino)
        self.btn_destino.grid(row=0, column=4, padx=(6, 0))
        ttk.Label(config, text='Destino vazio: ao lado de cada original.', style='Panel.TLabel').grid(row=1, column=2, columnspan=3, sticky='w', pady=(8, 0))
        self.check = ttk.Checkbutton(config, text='Verificação integral', variable=self.verificar)
        self.check.grid(row=1, column=0, columnspan=2, sticky='w', pady=(8, 0))

        quadro = ttk.Frame(area)
        quadro.grid(row=3, column=0, sticky='nsew')
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(1, weight=1)
        barra = ttk.Frame(quadro)
        barra.grid(row=0, column=0, sticky='ew', pady=(0, 6))
        ttk.Label(barra, text='Fila de gravações', font=('Segoe UI', 12, 'bold')).pack(side='left')
        ttk.Label(barra, textvariable=self.contagem, style='Muted.TLabel').pack(side='left', padx=10)
        self.btn_add = ttk.Button(barra, text='+ Adicionar vídeos', command=self.escolher_arquivos)
        self.btn_add.pack(side='right')
        self.btn_rem = ttk.Button(barra, text='Remover seleção', command=self.remover)
        self.btn_rem.pack(side='right', padx=6)
        self.tabela = ttk.Treeview(quadro, columns=('arquivo', 'status', 'saida'), show='headings', selectmode='extended')
        for coluna, titulo, largura, estica in [('arquivo', 'Gravação', 330, True),
                                                ('status', 'Status', 120, False),
                                                ('saida', 'Destino / resultado', 310, True)]:
            self.tabela.heading(coluna, text=titulo)
            self.tabela.column(coluna, width=largura, minwidth=100, stretch=estica)
        self.tabela.tag_configure('Concluído', foreground=ACCENT)
        self.tabela.tag_configure('Falha', foreground='#ff9999')
        self.tabela.grid(row=1, column=0, sticky='nsew')
        scroll = ttk.Scrollbar(quadro, orient='vertical', command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky='ns')

        acoes = ttk.Frame(area)
        acoes.grid(row=4, column=0, sticky='ew', pady=(10, 8))
        self.btn_iniciar = ttk.Button(acoes, text='Iniciar fila', style='Primary.TButton', command=self.iniciar)
        self.btn_iniciar.pack(side='right')
        self.btn_parar = ttk.Button(acoes, text='Parar após atual', command=self.solicitar_parada, state='disabled')
        self.btn_parar.pack(side='right', padx=6)
        self.btn_abrir = ttk.Button(acoes, text='Abrir saída selecionada', command=self.abrir_saida)
        self.btn_abrir.pack(side='left')
        self.progress = ttk.Progressbar(area, mode='determinate')
        self.progress.grid(row=6, column=0, sticky='ew', pady=(12, 4))
        painel_log = ttk.Frame(area)
        painel_log.grid(row=5, column=0, sticky='nsew')
        painel_log.columnconfigure(0, weight=1)
        painel_log.rowconfigure(1, weight=1)
        ttk.Label(painel_log, text='Atividade', font=('Segoe UI', 11, 'bold')).grid(row=0, column=0, sticky='w', pady=(0, 4))
        self.log = tk.Text(painel_log, height=5, bg=PANEL, fg=MUTED, insertbackground=TEXT, relief='flat',
                           font=('Consolas', 10), padx=9, pady=7, wrap='word', state='disabled')
        self.log.grid(row=1, column=0, sticky='nsew')
        scroll_log = ttk.Scrollbar(painel_log, orient='vertical', command=self.log.yview)
        self.log.configure(yscrollcommand=scroll_log.set)
        scroll_log.grid(row=1, column=1, sticky='ns')
        ttk.Label(area, textvariable=self.status, style='Muted.TLabel', wraplength=730).grid(row=7, column=0, sticky='w')
        self.controles = (self.campo_limite, self.campo_destino, self.btn_destino, self.check,
                          self.btn_add, self.btn_rem, self.btn_iniciar)

    def escrever(self, texto):
        self.log.configure(state='normal')
        self.log.insert('end', texto + '\n')
        # Mantém a interface responsiva em filas longas.
        if int(self.log.index('end-1c').split('.')[0]) > 1500:
            self.log.delete('1.0', '301.0')
        self.log.see('end')
        self.log.configure(state='disabled')

    def escolher_arquivos(self):
        self.adicionar(filedialog.askopenfilenames(title='Selecionar gravações', filetypes=[
            ('Vídeos', '*.mp4 *.mkv *.mov *.webm *.ts *.avi'), ('Todos os arquivos', '*.*')]))

    def adicionar(self, arquivos):
        existentes = {item['origem'] for item in self.itens.values()}
        for arquivo in arquivos:
            caminho = Path(arquivo).resolve()
            if caminho in existentes or not caminho.is_file():
                continue
            self.proximo += 1
            iid = str(self.proximo)
            existentes.add(caminho)
            self.itens[iid] = {'origem': caminho, 'status': 'Pendente', 'saida': ''}
            self.tabela.insert('', 'end', iid=iid, values=(str(caminho), 'Pendente', ''))
        self.contagem.set(f'{len(self.itens)} arquivo(s)')

    def remover(self):
        if self.ativa:
            return
        for iid in self.tabela.selection():
            self.tabela.delete(iid)
            del self.itens[iid]
        self.contagem.set(f'{len(self.itens)} arquivo(s)')

    def escolher_destino(self):
        pasta = filedialog.askdirectory(title='Pasta de destino')
        if pasta:
            self.destino.set(pasta)

    def atualizar(self, iid, status, saida=''):
        item = self.itens[iid]
        item.update(status=status, saida=saida)
        self.tabela.item(iid, values=(str(item['origem']), status, saida), tags=(status,))

    def iniciar(self):
        if self.ativa:
            return
        trabalhos = [Trabalho(iid, item['origem']) for iid, item in self.itens.items() if item['status'] != 'Concluído']
        if not trabalhos:
            messagebox.showinfo('Fila', 'Adicione gravações pendentes para iniciar.')
            return
        try:
            limite = limite_mb(self.limite.get().strip())
            destino = Path(self.destino.get().strip()).resolve() if self.destino.get().strip() else None
            if destino is not None and not destino.is_dir():
                raise ValueError('A pasta de destino deve existir.')
        except (argparse.ArgumentTypeError, OSError, ValueError) as e:
            messagebox.showerror('Configuração inválida', str(e))
            return
        for trabalho in trabalhos:
            self.atualizar(trabalho.id, 'Pendente')
        config = Configuracao(limite, destino, self.verificar.get())
        self.parar.clear()
        self.ativa = True
        self.total_lote, self.finalizados = len(trabalhos), 0
        self.progress.configure(maximum=self.total_lote, value=0)
        for controle in self.controles:
            controle.configure(state='disabled')
        self.btn_parar.configure(state='normal')
        self.status.set('Preparando fila...')
        threading.Thread(target=executar_fila, args=(trabalhos, config, self.parar,
                         lambda *evento: self.eventos.put(evento)), daemon=False).start()

    def solicitar_parada(self):
        self.parar.set()
        self.btn_parar.configure(state='disabled')
        self.escrever('Parada solicitada. O arquivo atual será finalizado com segurança.')

    def consumir_eventos(self):
        for _ in range(100):
            try:
                tipo, iid, msg = self.eventos.get_nowait()
            except queue.Empty:
                break
            if tipo == 'log':
                self.escrever(msg)
                if not self.parar.is_set():
                    self.status.set(msg)
            elif tipo == 'estado':
                self.atualizar(iid, msg)
            elif tipo in ('sucesso', 'falha'):
                self.finalizados += 1
                self.progress.configure(value=self.finalizados)
                self.atualizar(iid, 'Concluído' if tipo == 'sucesso' else 'Falha', msg)
                self.escrever(('Saída: ' if tipo == 'sucesso' else 'Erro: ') + msg)
            elif tipo == 'erro_motor':
                self.escrever('Erro ao preparar o motor: ' + msg)
                messagebox.showerror('FFmpeg', msg)
            elif tipo == 'fim':
                self.ativa = False
                for controle in self.controles:
                    controle.configure(state='normal')
                self.btn_parar.configure(state='disabled')
                self.status.set(f'{msg} {self.finalizados}/{self.total_lote} arquivo(s) processado(s).')
        self.root.after(100, self.consumir_eventos)

    def abrir_saida(self):
        selecao = self.tabela.selection()
        if len(selecao) != 1 or self.itens[selecao[0]]['status'] != 'Concluído':
            messagebox.showinfo('Saída', 'Selecione um arquivo concluído.')
            return
        pasta = self.itens[selecao[0]]['saida']
        try:
            if os.name == 'nt':
                os.startfile(pasta)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', pasta])
            elif shutil.which('xdg-open'):
                subprocess.Popen(['xdg-open', pasta])
            else:
                messagebox.showinfo('Pasta de saída', pasta)
        except OSError as e:
            messagebox.showerror('Saída', str(e))

    def fechar(self):
        if self.ativa:
            messagebox.showinfo('Processamento ativo', 'Aguarde a conclusão ou use Parar após atual antes de fechar.')
        else:
            self.root.destroy()


def main():
    root = tk.Tk()
    Aplicativo(root, sys.argv[1:])
    root.mainloop()


if __name__ == '__main__':
    main()
