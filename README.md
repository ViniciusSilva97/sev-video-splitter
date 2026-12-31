# SEV Video Splitter

Divisor de lives do SEV Games para preparar gravações grandes para edição, sem recomprimir o vídeo e o áudio. O processamento é local.

## Versão 1.1 em desenvolvimento

- Divide gravações em partes MP4 numeradas, com limite configurável (450 MB por padrão).
- Copia o primeiro fluxo de vídeo real e **todas as faixas de áudio** sem recodificação, desde que compatíveis com MP4. Não mistura microfone, jogo e Discord.
- Ajusta os intervalos automaticamente se alguma parte exceder o limite, respeitando os quadros-chave.
- Preserva a gravação original, permite escolher uma pasta de destino existente e verifica o espaço disponível nela.
- Confere o vídeo, os codecs e a quantidade/ordem das faixas de áudio de cada parte antes de publicar a pasta de saída.
- Trata cancelamento pelo teclado e falhas normais sem publicar partes incompletas.
- Gera `manifesto.json` com ordem, tamanho, timestamps reais dos segmentos, codecs e SHA-256 de cada parte.
- Valida a lista de segmentos e sinaliza diferenças de continuidade temporal; opcionalmente decodifica todas as partes para detectar erros.

## Versão 1.2 em desenvolvimento — interface desktop

A interface experimental usa a mesma base de divisão 1.1. Instale Python 3.11 ou superior x64 completo com Tcl/Tk e execute `SEV-Video-Splitter.cmd` ou:

```powershell
py -3 interface.py
```

Selecione vários vídeos, configure o limite/destino e inicie a fila. A divisão usa
o mesmo motor local e mantém as faixas de áudio. Cada gravação tem uma saída
independente. A barra da fila informa o número de arquivos processados (incluindo falhas).
A barra individual acompanha o tempo de mídia reportado pelo FFmpeg em cada tentativa
de divisão, e estima o tempo restante dessa tentativa quando existe amostragem suficiente.
Ela reinicia quando há novos cortes para respeitar o limite e, posteriormente, mostra
a quantidade de partes validadas. A ETA não inclui novas tentativas, verificação ou hash. Uma falha individual não
interrompe as outras gravações. Após a execução, abra a saída selecionada ou
reinicie a fila para tentar novamente os itens pendentes, cancelados e com falha.

O botão **Parar após atual** evita começar o próximo arquivo, mas permite que
o atual termine. **Cancelar atual** interrompe o processamento em andamento
e para a fila; o motor encerra apenas o subprocesso FFmpeg da divisão, aguarda
sua saída e descarta a pasta temporária. O original e as saídas já concluídas
são preservados. A fila mantém as pendências e permite reiniciar. Se o pedido
chegar depois da publicação final, a saída completa é mantida. Durante o
download inicial do FFmpeg ou operações de disco bloqueadas, o cancelamento
pode aguardar a etapa em execução; não feche o console à força.

Use **Verificar partes** para selecionar uma pasta com manifesto.json,
inclusive uma pasta copiada de outro computador. A conferência funciona
em segundo plano, sem FFmpeg, verifica ordem, nomes, tamanho e SHA-256 e
mostra resultado e divergências no registro de atividade. Não modifica
os arquivos. A conferência não pode ser interrompida pela interface nesta
versão; aguarde sua conclusão antes de fechar a janela ou iniciar uma fila.
O Python embeddable não inclui Tcl/Tk; o ZIP portátil anterior continua
compatível com os lançadores de terminal, mas a interface exige Python completo.
O lançador detecta Python 3.11+ com Tkinter por `py -3` e, como alternativa,
por `python`. Exibe mensagem se nenhum funcionar. A abertura da versão anterior
foi confirmada pelo usuário no Windows com Python 3.15.3 via PowerShell; este
novo lançador ainda precisa de homologação em Windows.

Escolha um perfil padrão (100, 250, 450 MB ou 1 GB, além de conferência integral).
Para salvar um perfil próprio, configure limite e verificação e clique em
**Salvar perfil**. Os perfis são gravados em `%LOCALAPPDATA%\SEV-Video-Splitter\perfis.json`
no Windows, sem nomes ou caminhos das gravações. O destino continua independente.
Por enquanto não há arrastar e soltar dentro da janela. A interface ainda requer
homologação visual e funcional em Windows real.

## Como usar no Windows 10/11 x64

**Pacote portátil original:** extraia o ZIP completo, substitua os arquivos de código pelos desta versão e abra `Dividir.cmd` para escolher a gravação. Também é possível arrastar o arquivo para o lançador (limite padrão).

**Código-fonte:** instale Python 3.13 x64 com o lançador `py` (ou coloque o Python embarcado 3.13.5 em `motor/`). Execute `Dividir.cmd` ou, no PowerShell:

```powershell
py -3 dividir.py "C:\Videos\live.mkv"
py -3 dividir.py "C:\Videos\live.mkv" --limite-mb 100 --destino "D:\Edicao"
.\Dividir.cmd "C:\Videos\live.mkv" --limite-mb 250
py -3 dividir.py "C:\Videos\live.mkv" --verificar-integridade
```

O limite usa MB decimais (1 MB = 1.000.000 bytes); aceita valores fracionários com ponto, como 99.5. Sem argumentos de configuração, mantém 450 MB. A pasta de destino deve existir; as partes são publicadas em uma nova subpasta `SEV_Partes_...`. Reserve espaço equivalente à gravação mais 10%.

O programa utiliza o FFmpeg embarcado ou instalado no PATH; se nenhum estiver disponível no Windows, baixa o mesmo pacote da 1.0 para `motor/`, verificando o SHA-256. Internet é necessária apenas nessa etapa. Envie as partes `SEV-0001.mp4`, `SEV-0002.mp4` etc. em ordem. Use Ctrl+C para cancelar.

## Criar um pacote de distribuição

A partir do código-fonte, gere um ZIP que requer Python instalado:

```powershell
py -3 empacotar.py dist-sev-1.1.zip
```

Para embarcar o Python, obtenha o ZIP oficial **embeddable Python 3.13 Windows
x64**, verifique sua procedência e forneça o SHA-256 esperado de uma fonte
confiável (não somente o hash de um download não verificado):

```powershell
py -3 empacotar.py sev-portatil-1.1.zip --python-zip python-3.13.5-embed-amd64.zip --python-sha256 HASH_ESPERADO
```

Substitua `HASH_ESPERADO` pelos 64 caracteres do hash confiável. O empacotador
valida o hash, a estrutura e a arquitetura do executável, inclui a licença do
Python, não executa binários e não sobrescreve arquivos de saída. As mesmas
entradas produzem o mesmo ZIP. Não baixa dependências nem inclui FFmpeg: use
o FFmpeg no PATH ou a preparação inicial do divisor no Windows. O pacote com
Python evita instalá-lo separadamente, mas não é um pacote totalmente offline.

Siga [HOMOLOGACAO.md](HOMOLOGACAO.md) antes de distribuir uma versão final.

## Manifesto e verificação

Cada pasta de saída inclui `manifesto.json` (UTF-8, esquema 1). Contém o nome (sem caminho absoluto), tamanho e duração do contêiner original, limite em bytes, codecs de vídeo e áudio e uma lista de partes em ordem numérica. Cada parte registra:

- nome, ordem, tamanho em bytes e hash SHA-256;
- início e fim em segundos, reportados pelo muxer segment do FFmpeg na tentativa final;
- duração do segmento (fim menos início) e duração aproximada do contêiner de saída, lida do cabeçalho.

A lista é conferida com os arquivos efetivamente produzidos. Nomes, ordens ou timestamps inválidos impedem a publicação. Diferenças temporais superiores a 0,1 s entre segmentos ou 0,5 s entre a cobertura e a duração do contêiner original **geram avisos**, registrados no manifesto; não impedem a saída, pois quadros-chave, atrasos de codec, outros fluxos e timestamps da fonte podem causar diferenças legítimas.

A leitura e o hash SHA-256 são feitos localmente. O hash permite conferir se um arquivo foi alterado após a divisão; não demonstra que a mídia foi decodificada corretamente. No PowerShell, é possível comparar `Get-FileHash -Algorithm SHA256 .\SEV-0001.mp4` com o hash correspondente no manifesto.

Após copiar ou enviar os arquivos, é possível verificar o conjunto sem FFmpeg:

```powershell
.\Verificar.cmd "D:\Edicao\SEV_Partes_EXEMPLO"
```

Também funciona com `py -3 verificar.py "D:\Edicao\SEV_Partes_EXEMPLO"` ou
arrastando a pasta para `Verificar.cmd`. O verificador é somente leitura:
confere ordem, nomes, tamanhos, limite e SHA-256, sinalizando arquivos ausentes,
extras ou alterados; retorna código 1 em caso de divergência. Ele verifica
consistência com o manifesto, não autenticidade de um manifesto adulterado.

A opção `--verificar-integridade` decodifica todos os fluxos selecionados de cada parte para uma saída nula. Isso não recodifica os arquivos exportados, mas aumenta o tempo de processamento. Qualquer falha de decodificação detectada interrompe a publicação do conjunto; o original permanece intacto. O manifesto informa se esse modo foi utilizado.

## Limitações

- Cortes nos quadros-chave podem variar em duração; é possível falhar quando não existe corte válido abaixo do limite.
- Para saída MP4, prefira H.264/AAC. Não há conversão automática nem descarte silencioso de faixas incompatíveis; a divisão falha nesses casos. Legendas, dados e outros vídeos não são copiados.
- A verificação padrão examina cabeçalhos, codecs, lista temporal e hashes; somente o modo opcional decodifica integralmente as partes. Nem a decodificação nem os avisos temporais garantem sincronismo exato de todas as faixas ou preservação de todos os metadados (por exemplo, nomes de faixas). Os timestamps são relativos à linha temporal do muxer, não timecodes absolutos do OBS. Confira as faixas no editor.
- Fechar a janela à força ou uma queda de energia pode deixar uma pasta `SEV_temp_...`; ela não contém o original. Na 1.1, as configurações são feitas por linha de comando; a 1.2 traz uma interface experimental.
- O repositório guarda apenas código e documentação, não os binários portáteis, gravações, memes ou arquivos de edição.

## Desenvolvimento

Para rodar os testes automatizados, instale FFmpeg (com libx264 e AAC) e FFprobe no PATH:

```shell
python -m unittest discover -s tests -v
```

Os testes geram arquivos sintéticos temporários e conferem limite, ordem, duração aproximada, streams (inclusive seis faixas como no OBS), preservação do original, destino, argumentos, falhas, cancelamento, manifesto, hashes dos pacotes do exemplo multifaixa, avisos de continuidade e decodificação integral. Também há testes do empacotador, verificador independente, orquestrador da fila, perfis locais, cálculo de progresso e integração das notificações do motor. Não exigem gravações do canal.

Veja [ROADMAP.md](ROADMAP.md) e [CHANGELOG.md](CHANGELOG.md).
