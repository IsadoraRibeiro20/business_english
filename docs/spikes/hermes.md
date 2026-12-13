# Spike — caminho Hermes

**Pergunta:** o Hermes entrega a experiência completa (lição + áudio + conversa + feedback) com
custo zero além do que já é pago?

## Limitações conhecidas (doc oficial)
- **Modelo do Hermes:** o Hermes precisa de um modelo próprio para decidir qual comando rodar.
  Plano Pro **não** pode ser usado nele. Opções: modelo gratuito (ex.: OpenRouter `:free`,
  com limite de uso e possível uso dos dados para treino) ou local (Ollama). As frases em inglês
  continuam vindo do `bizeng` (Claude via Pro).
- **WhatsApp:** o Hermes usa o Baileys (não oficial, risco de bloqueio do número) ou a Cloud API
  da Meta (conta Business + túnel público + janela de 24 h). Recomendação: testar com um
  **número secundário**, ou testar o Hermes pelo **Telegram**.

## Passos
1. Instalar: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash` → `source ~/.bashrc`
2. Modelo: `hermes model` (escolher o provedor gratuito decidido).
3. Canal: `hermes gateway setup` (WhatsApp ou Telegram). Allowlist só com o seu número/ID.
4. Transcrição de voz: em `~/.hermes/config.yaml`, `stt.provider: local` (grátis) ou `elevenlabs`.
5. Skill: em `~/.hermes/config.yaml`:
   ```yaml
   skills:
     external_dirs:
       - ~/projetos/business_english/hermes/skills
   ```
6. Subir: `hermes gateway`. No chat: `/next`, responder por voz, `/done`.
7. Envio automático (opcional):
   ```bash
   hermes cron create "*/20 8-18 * * 1-5" --timezone America/Sao_Paulo \
     --no-agent --script ~/projetos/business_english/hermes/cron/next-lesson.sh \
     --deliver whatsapp --name business-english-next
   ```
   VALIDAR: se o modo sem agente aceita o caminho do script fora de `~/.hermes` e se envia o
   `.ogg` como voice note.

## Registrar
| Critério | Resultado |
|---|---|
| `/next` chega com texto + voice note | |
| Resposta por voz é transcrita e respondida em < 15 s | |
| O agente repassa a saída sem reescrever | |
| `/done` traz feedback | |
| Envio automático funciona | |
| Custo extra (modelo do Hermes) | |
| Facilidade de instalar/manter (1–5) | |
