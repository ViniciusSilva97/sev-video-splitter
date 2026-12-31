# Roadmap — SEV Video Splitter

## 1.0 — Base recuperada
- Divisão local sem recompressão, limite fixo de 450 MB e saída MP4.
- Código versionado, documentação e teste de integração.

## 1.1 — Confiabilidade e OBS (em desenvolvimento)
- [x] Preservar todas as faixas de áudio compatíveis (microfone, jogo e Discord).
- [x] Permitir escolher limite de tamanho e pasta de destino pela linha de comando.
- [x] Verificar cabeçalhos, codecs, número de faixas, tamanho e espaço disponível.
- [x] Melhorar tratamento de erros e cancelamento sem publicar partes incompletas.
- [ ] Homologar no Windows com gravações reais do OBS, inclusive metadados e sincronização.
- [x] Produzir manifesto JSON com ordem, tamanho, timestamps e SHA-256 de cada parte.
- [x] Validar a lista de segmentos e emitir avisos de continuidade temporal.
- [x] Oferecer verificação integral por decodificação, sem modificar os arquivos.
- [ ] Validar sincronismo por faixa e casos de timestamps atípicos em gravações reais.
- [x] Verificar arquivos após transferência pelo manifesto, independentemente do FFmpeg.
- [x] Empacotador reproduzível de código e opção de Python embarcado a partir de ZIP local verificado.
- [x] Roteiro de homologação no Windows.
- [ ] Gerar e homologar pacote com Python oficial x64 em Windows real.

## 1.2 — Interface gráfica (em desenvolvimento, depende da base 1.1)
- [x] Interface desktop em Tkinter com identidade visual escura SEV Games.
- [x] Seleção de múltiplas gravações, fila sequencial, configuração de limites e destino.
- [x] Status por arquivo, progresso por quantidade processada, registro de atividade e acesso à saída.
- [x] Parada segura após o arquivo atual, retomada manual das pendências e falhas.
- [ ] Arrastar e soltar diretamente na janela, reordenação e persistência da fila.
- [x] Progresso temporal da tentativa de divisão, estimativa parcial e progresso de validação.
- [x] Perfis padrão e personalizados persistidos localmente.
- [x] Lançador compatível com Python 3.11+ e diagnóstico de Tkinter.
- [x] Cancelamento do arquivo atual com encerramento do subprocesso, limpeza e preservação das saídas concluídas.
- [ ] Estimativa global da fila.
- [x] Verificador de manifesto integrado à interface, em segundo plano.
- [ ] Distribuição portátil com Tcl/Tk.
- [x] Abertura da interface anterior confirmada em Windows com Python 3.15.3 via PowerShell.
- [ ] Homologação visual e funcional completa no Windows, incluindo o lançador atualizado.

## 1.3 — Ferramentas para editores
- Dividir por duração ou intervalos e extrair trechos por timestamps.
- Exportar marcações para planejamento de edição e revisar áudio.
- Perfis para envio de arquivos, Shorts e edição de lives.

## Futuro
- Avaliar detecção de cenas e momentos de interesse (picos de áudio e eventos de gameplay).
- Avaliar proxy de edição opcional e integração com editores.
- Priorizar uso local, qualidade do original e controle do usuário.

Versões futuras são propostas, não funcionalidades já implementadas.
