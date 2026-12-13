# Spike — caminho OpenBot

**Pergunta:** o OpenBot entrega a experiência completa no WhatsApp usando só o plano Pro?

## Limitações conhecidas (doc do projeto, nightly-labs/openbot)
- O agente é o Claude Code logado com o seu Pro. O próprio projeto classifica o risco de uso
  por assinatura como **"Not clear"** (a Anthropic orienta produtos com Agent SDK a usar chave
  de API). Uso pessoal e moderado reduz, mas não elimina, esse risco.
- WhatsApp **modo oficial** (Agent Platform): grátis, sem conta Business. Mensagens **sem
  criptografia de ponta a ponta**. Voz chega como arquivo de áudio (sem transcrição).
- **Não usar** o modo "Legacy: link a number as a device" (QR code, risco de bloqueio).
- Licença PolyForm Noncommercial (uso pessoal gratuito).

## Passos
1. Instalar o app em openbot.run (Windows). Garantir que o `claude` do Windows ou do WSL esteja
   logado (`claude auth status`) — o OpenBot no Windows exige Git for Windows.
2. Na linha Claude, **Connect** (login Anthropic no navegador).
3. Criar um agente "Business English" com o texto de `openbot/AGENT.md` e pasta de trabalho no
   projeto.
4. WhatsApp no celular: Configurações → Agentes → Adicionar agente → copiar a chave.
   No OpenBot: Marketplace → Apps → WhatsApp → Connect WhatsApp → colar a chave → escolher o agente.
5. No WhatsApp: `/next`, responder por voz, `/done`.
6. Envio automático: testar uma rotina do OpenBot que rode `uv run bizeng next --format json
   --quiet-if-none` em dias úteis. VALIDAR se o agente consegue **iniciar** a conversa no WhatsApp.

## Registrar
| Critério | Resultado |
|---|---|
| `/next` chega com texto + áudio | |
| Áudio chega como voice note (bolha) ou como arquivo | |
| Voz recebida → `bizeng transcribe` → resposta em < 15 s | |
| O agente repassa a saída sem reescrever | |
| `/done` traz feedback | |
| Agente consegue iniciar mensagem (rotina) | |
| Custo extra | |
| Facilidade de instalar/manter (1–5) | |
