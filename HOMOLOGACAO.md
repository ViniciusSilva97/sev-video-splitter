# Homologação da versão 1.1 — Windows 10/11 x64

Use uma gravação de teste, não a única cópia de uma live importante. O divisor
e o verificador não alteram o original. Não grave dados pessoais no repositório.

## 1. Preparar e testar o pacote

- [ ] Extraia o ZIP em uma pasta gravável cujo nome contenha espaços e acentos.
- [ ] Confira se o Python embarcado inicia (`motor\python.exe --version`) ou instale Python 3.13 x64 se usar o ZIP de código.
- [ ] Confira o FFmpeg (`ffmpeg -version`) quando instalado no PATH. Caso contrário, teste a preparação inicial automática em uma máquina Windows conectada à internet.
- [ ] Abra `Dividir.cmd`, cancele a seleção e confirme que nenhuma pasta foi criada.
- [ ] Arraste uma gravação curta para `Dividir.cmd` e verifique a abertura da pasta de saída.

## 2. OBS real — conteúdo e tamanho

- [ ] Grave 30–60 segundos em MKV H.264/AAC, com faixas separadas para jogo,
  microfone e, se disponível, chamada de voz. Faça sinais identificáveis de
  áudio e vídeo no início, meio e fim, evitando música ou dados privados.
- [ ] Compare o SHA-256 do original antes e depois (`Get-FileHash -Algorithm SHA256 "C:\Videos\teste.mkv"`).
- [ ] Crie uma pasta destino e ajuste o limite para um tamanho que produza várias
  partes, por exemplo 10 MB:

```powershell
.\Dividir.cmd "C:\Videos\teste.mkv" --limite-mb 10 --destino "D:\Edicao" --verificar-integridade
```

- [ ] Confira que todas as partes estão dentro do limite; se nenhum quadro-chave
  permitir o corte, use um limite maior ou uma gravação com GOP menor.
- [ ] Confira a ordem do manifesto e a presença de todas as faixas em cada arquivo.
- [ ] Abra os arquivos no editor, compare início/fim das partes adjacentes e
  confira sincronização, nomes das faixas (quando preservados), voz e jogo em
  cada trilha. Compare também os sinais identificáveis com o original.
- [ ] Repita com vídeo sem áudio e, se disponível, gravação OBS com taxa de
  quadros variável ou com timestamp inicial atípico. Registre alertas temporais
  em vez de presumir que garantem sincronismo.

## 3. Conferência após transferência

Arraste a pasta SEV_Partes_... para `Verificar.cmd` ou execute:

```powershell
.\Verificar.cmd "D:\Edicao\SEV_Partes_EXEMPLO"
```

- [ ] Confirme código de saída zero para um conjunto íntegro.
- [ ] Copie o conjunto para outra pasta de teste; renomeie uma parte nessa cópia
  e confirme que o verificador indica arquivos ausentes/não listados.
- [ ] Restaure a cópia e altere um byte de uma parte **somente na cópia de
  teste**; confirme detecção de hash divergente.

## 4. Falhas e resultados

- [ ] Teste limite impossível e destino inexistente; nenhuma pasta final deve ser publicada.
- [ ] Cancele pelo Ctrl+C durante processamento; confira o original e a ausência
  de saída final. Interrupção forçada pode deixar temporários.
- [ ] Com FFmpeg/FFprobe no PATH e o código-fonte disponível, execute
  `py -3 -m unittest discover -s tests -v` e confira falhas e testes ignorados.

Registre versão do Windows, Python, FFmpeg, editor, codecs, quantidade de faixas,
limite aplicado, situações testadas e resultado. Não marque a homologação como
concluída antes de executar os testes em Windows real.

## 5. Interface 1.2 experimental (somente branch 1.2)

- [x] Abertura da interface anterior confirmada pelo usuário via `py -3 interface.py`
  em Windows/Python 3.15.3.
- [ ] Com Python 3.11+ x64 completo com Tcl/Tk, abra `SEV-Video-Splitter.cmd`
  pelo duplo clique, também com Python 3.15.3; confirme que não exige 3.13.
- [ ] Teste o diagnóstico em máquina sem Python/Tkinter e a alternativa `python`
  quando o lançador `py` não estiver presente.
- [ ] Confira a janela em diferentes escalas de exibição e resoluções; verifique
  legibilidade, navegação com Tab e redimensionamento.
- [ ] Adicione três gravações de teste, inclusive um caminho com espaços e acentos.
  Tente adicionar a mesma gravação novamente: não deve duplicar a fila.
- [ ] Selecione/remova uma gravação, defina o limite e destino e inicie a fila.
- [ ] Observe as etapas no log, estado individual e progresso por arquivo.
  A janela deve continuar respondendo durante o processamento.
- [ ] Teste um vídeo longo e um limite que exija novas tentativas. Confira barra
  individual, ETA parcial, reinício do progresso e etapa de validação.
- [ ] Escolha um perfil padrão, ajuste os valores e salve um perfil personalizado.
  Feche e reabra a janela; confira a persistência e que o destino não é salvo.
- [ ] Simule uma falha (por exemplo, arquivo inválido) e confira se a próxima
  gravação é processada normalmente.
- [ ] Durante a primeira divisão, use Parar após atual; confira que ela termina
  e as seguintes permanecem pendentes. Reinicie depois e confira que a primeira
  não é dividida novamente.
- [ ] Inicie outra fila, use Cancelar atual durante a divisão e confirme que
  não há saída final incompleta, o original e saídas anteriores não mudaram e
  os demais itens estão pendentes. Reinicie a fila.
- [ ] Repita o cancelamento durante a verificação integral ou cálculo de hashes.
- [ ] Selecione uma saída concluída, clique em Verificar partes e confirme a
  pasta. Repita com outra pasta copiada, com uma parte ausente e com uma parte
  alterada (somente cópia de teste). Confira os detalhes no log e a concordância
  com Verificar.cmd. A janela deve continuar respondendo enquanto confere.

Os testes automatizados da fila não substituem a execução real da janela.
