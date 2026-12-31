# Histórico

## 1.2 — em desenvolvimento
- Primeira interface desktop Tkinter com seleção múltipla, fila sequencial, configuração, log, status e abertura de saída.
- Progresso por arquivos processados e parada segura após a gravação atual.
- Orquestrador separado da interface, com testes de falhas, ordem, configuração e parada.
- Motor 1.1 emite notificações de etapa para a interface sem alterar o modo de terminal.
- Lançador Windows detecta Python 3.11+ com Tcl/Tk usando `py -3` ou `python`, sem exigir 3.13.
- Progresso real de cada tentativa FFmpeg, ETA parcial e progresso de validação, além da barra da fila.
- Perfis padrão e personalizados de limite e verificação, persistidos localmente sem caminhos de gravações.
- Abertura da interface anterior confirmada pelo usuário em Windows/Python 3.15.3 via PowerShell; novo lançador e recursos ainda precisam de homologação.

- Cancelamento do arquivo atual na interface: encerra subprocessos da divisão, verifica cancelamento durante hashes, limpa temporários e mantém pendências.
- Verificador independente do manifesto integrado à interface, com resultado e divergências no log.
- Testes de cancelamento real, processo sem saída, retomada e verificador em segundo plano.

## 1.1 — em desenvolvimento
- Copia todas as faixas de áudio compatíveis com MP4, sem misturá-las ou recodificá-las.
- Limite configurável por `--limite-mb` e pasta existente por `--destino`, com 450 MB como padrão.
- Valida entrada, espaço no destino, tamanho, cabeçalhos e codecs de cada parte; detecta mudanças de tamanho/data do original.
- Publica a pasta de saída após validação e limpa temporários em falhas normais e Ctrl+C.
- Aceita FFmpeg instalado no PATH e encaminha argumentos pelo lançador Windows.
- Testes sintéticos de seis faixas de áudio, vídeo mudo, limite impossível, destino e cancelamento.

- Gera manifesto JSON com ordem, tamanho, timestamps reais do muxer, codecs e SHA-256 de cada parte.
- Confere a lista de segmentos da tentativa final e registra avisos de continuidade e cobertura temporal.
- Adiciona a opção `--verificar-integridade` para decodificar todas as partes sem alterar os arquivos.
- Amplia testes para manifesto, hashes de pacotes multifaixa, decodificação e falhas de validação.

- Adiciona verificador independente do manifesto, com detecção de partes ausentes, extras e alteradas.
- Adiciona empacotador ZIP reproduzível, opção de Python embarcado verificado por SHA-256 e roteiro de homologação Windows.

## 1.0 — 2026-12-23
- Recuperação do divisor portátil utilizado no fluxo editorial do SEV Games.
- Código original preservado, com criação da pasta do motor quando ausente.
- Lançador aceita Python embarcado ou o lançador Python instalado no Windows.
- Documentação, roadmap e testes sintéticos de integração.
