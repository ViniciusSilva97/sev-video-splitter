# SEV Video Splitter

Divisor de lives do SEV Games para preparar gravações grandes para edição, sem recomprimir o vídeo e o áudio. O processamento é local.

## Versão 1.1 em desenvolvimento — primeiro incremento

- Divide gravações em partes MP4 numeradas, com limite configurável (450 MB por padrão).
- Copia o primeiro fluxo de vídeo real e **todas as faixas de áudio** sem recodificação, desde que compatíveis com MP4. Não mistura microfone, jogo e Discord.
- Ajusta os intervalos automaticamente se alguma parte exceder o limite, respeitando os quadros-chave.
- Preserva a gravação original, permite escolher uma pasta de destino existente e verifica o espaço disponível nela.
- Confere o vídeo, os codecs e a quantidade/ordem das faixas de áudio de cada parte antes de publicar a pasta de saída.
- Trata cancelamento pelo teclado e falhas normais sem publicar partes incompletas.

## Como usar no Windows 10/11 x64

**Pacote portátil original:** extraia o ZIP completo, substitua os arquivos de código pelos desta versão e abra `Dividir.cmd` para escolher a gravação. Também é possível arrastar o arquivo para o lançador (limite padrão).

**Código-fonte:** instale Python 3.13 x64 com o lançador `py` (ou coloque o Python embarcado 3.13.5 em `motor/`). Execute `Dividir.cmd` ou, no PowerShell:

```powershell
py -3 dividir.py "C:\Videos\live.mkv"
py -3 dividir.py "C:\Videos\live.mkv" --limite-mb 100 --destino "D:\Edicao"
.\Dividir.cmd "C:\Videos\live.mkv" --limite-mb 250
```

O limite usa MB decimais (1 MB = 1.000.000 bytes); aceita valores fracionários com ponto, como 99.5. Sem argumentos de configuração, mantém 450 MB. A pasta de destino deve existir; as partes são publicadas em uma nova subpasta `SEV_Partes_...`. Reserve espaço equivalente à gravação mais 10%.

O programa utiliza o FFmpeg embarcado ou instalado no PATH; se nenhum estiver disponível no Windows, baixa o mesmo pacote da 1.0 para `motor/`, verificando o SHA-256. Internet é necessária apenas nessa etapa. Envie as partes `SEV-0001.mp4`, `SEV-0002.mp4` etc. em ordem. Use Ctrl+C para cancelar.

## Limitações

- Cortes nos quadros-chave podem variar em duração; é possível falhar quando não existe corte válido abaixo do limite.
- Para saída MP4, prefira H.264/AAC. Não há conversão automática nem descarte silencioso de faixas incompatíveis; a divisão falha nesses casos. Legendas, dados e outros vídeos não são copiados.
- A verificação em execução examina os cabeçalhos e codecs via FFmpeg; não decodifica integralmente as partes nem garante preservação de todos os metadados (por exemplo, nomes de faixas). Confira as faixas no editor.
- Fechar a janela à força ou uma queda de energia pode deixar uma pasta `SEV_temp_...`; ela não contém o original. As configurações são feitas por linha de comando; não há interface gráfica de configurações ainda.
- O repositório guarda apenas código e documentação, não os binários portáteis, gravações, memes ou arquivos de edição.

## Desenvolvimento

Para rodar os testes automatizados, instale FFmpeg (com libx264 e AAC) e FFprobe no PATH:

```shell
python -m unittest discover -s tests -v
```

Os testes geram arquivos sintéticos temporários e conferem limite, ordem, duração aproximada, streams (inclusive seis faixas como no OBS), preservação do original, destino, argumentos, falhas e cancelamento. Não exigem gravações do canal.

Veja [ROADMAP.md](ROADMAP.md) e [CHANGELOG.md](CHANGELOG.md).
