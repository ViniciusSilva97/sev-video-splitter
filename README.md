# SEV Video Splitter

Divisor de lives do SEV Games para preparar gravações grandes para edição. A versão 1.0 nasceu da necessidade de enviar trechos de uma live de Delta Force em arquivos menores, sem recomprimir o vídeo.

## Versão 1.0 — funcionalidades

- Divide gravações em partes MP4 numeradas de até 450 MB (450.000.000 bytes).
- Copia o primeiro fluxo de vídeo e a primeira faixa de áudio, sem recodificação.
- Ajusta os intervalos automaticamente se alguma parte exceder o limite, respeitando os quadros-chave.
- Preserva a gravação original e cria uma pasta de saída ao lado dela.
- Processamento local, com download inicial do FFmpeg verificado por SHA-256.

## Como usar no Windows 10/11 x64

**Pacote portátil original:** extraia o ZIP completo, abra `Dividir.cmd` e escolha a gravação. Também é possível arrastar o arquivo para o lançador.

**Código-fonte deste repositório:** instale Python 3.13 x64 com o lançador `py` (ou coloque o Python embarcado 3.13.5 em `motor/`). Execute `Dividir.cmd` ou:

```powershell
py -3 dividir.py "C:\Videos\live.mp4"
```

Na primeira execução, o programa baixa o FFmpeg para `motor/`; é necessária internet nessa etapa. Envie as partes `SEV-0001.mp4`, `SEV-0002.mp4` etc. em ordem. Reserve espaço livre equivalente à gravação mais cerca de 10%.

## Limitações

- O limite não é configurável pela interface da versão 1.0.
- Apenas a primeira faixa de áudio é preservada. Se o microfone do OBS estiver separado, confira a saída.
- Cortes nos quadros-chave podem variar em duração; é possível falhar quando não existe corte válido abaixo do limite.
- Para a saída MP4, prefira H.264/AAC. Não há conversão automática de codecs incompatíveis.
- O repositório guarda apenas código e documentação, não os binários portáteis, gravações, memes ou arquivos de edição.

## Desenvolvimento

Para rodar os testes automatizados de integração, instale FFmpeg e FFprobe no PATH:

```shell
python -m unittest discover -s tests -v
```

Os testes geram arquivos sintéticos temporários e conferem o limite, a ordem das partes, a duração aproximada, os streams e a preservação do original. Não exigem as gravações do canal.

Veja [ROADMAP.md](ROADMAP.md) para os próximos passos e [CHANGELOG.md](CHANGELOG.md) para as versões.
