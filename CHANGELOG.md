# Histórico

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
