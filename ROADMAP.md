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
- [ ] Verificação de integridade mais profunda e continuidade temporal.
- [ ] Produzir manifesto com ordem, tamanho e timestamps de cada parte.

## 1.2 — Interface gráfica
- Arrastar e soltar, seleção de arquivos e fila de gravações.
- Progresso, estimativa de tempo, status e configuração de perfis.
- Identidade visual SEV Games e pacote portátil reproduzível.

## 1.3 — Ferramentas para editores
- Dividir por duração ou intervalos e extrair trechos por timestamps.
- Exportar marcações para planejamento de edição e revisar áudio.
- Perfis para envio de arquivos, Shorts e edição de lives.

## Futuro
- Avaliar detecção de cenas e momentos de interesse (picos de áudio e eventos de gameplay).
- Avaliar proxy de edição opcional e integração com editores.
- Priorizar uso local, qualidade do original e controle do usuário.

Versões futuras são propostas, não funcionalidades já implementadas.
