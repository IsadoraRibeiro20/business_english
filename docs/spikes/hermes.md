# Spike — caminho Hermes

**Pergunta:** o Hermes entrega a experiência completa (lição + áudio + conversa + feedback) com
custo zero além do que já é pago?

## Limitações conhecidas (doc oficial)
- **Modelo do Hermes:** o Hermes precisa de um modelo próprio para decidir qual comando rodar.
  Plano Pro **não** pode ser usado nele. Opções: modelo gratuito (ex.: OpenRouter `:free`,
  com limite de uso e possível uso dos dados para treino) ou local (Ollama). As frases em inglês
  continuam vindo do `bizeng` (Claude via Pro).
- **WhatsApp:** o Hermes usa o Baileys (não oficial, risco de bloqueio do número) ou a Cloud API
  da Meta (conta Business + túnel público + janela de 24 h). Decidido: Hermes pelo Telegram.

## Decisões (2026-12-13)
- Canal do Hermes: **Telegram** (WhatsApp fica com o OpenBot).
- Modelo do Hermes: **OpenRouter, modelo gratuito** (`:free`) com suporte a ferramentas.

## Passos
0. Fazer antes a preparação comum (`comum.md`) **dentro do WSL**, incluindo `claude auth login`
   no WSL (o login do Windows/OpenBot não vale dentro do WSL).
1. Instalar: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash` →
   `source ~/.bashrc` → `hermes doctor`.
2. Modelo: criar conta em openrouter.ai; `hermes model` → OpenRouter → login (ou chave) →
   escolher um modelo terminado em `:free` que suporte *tools*.
3. Telegram: @BotFather `/newbot` (guardar o token); @userinfobot (seu ID numérico);
   `hermes gateway setup` → Telegram → token + ID.
4. `~/.hermes/config.yaml` (com `nano ~/.hermes/config.yaml`):
   ```yaml
   skills:
     external_dirs:
       - ~/projetos/business_english/hermes/skills
   stt:
     provider: local      # faster-whisper no notebook, grátis
     language: ""         # detecta inglês/português
   approvals:
     mode: smart
   timezone: "America/Sao_Paulo"
   ```
5. Subir: `hermes gateway`. No Telegram: `/business-english` e depois "next topic";
   responder por voz; "done".
6. Envio automático (opcional):
   ```bash
   hermes cron create "*/20 8-18 * * 1-5" --timezone America/Sao_Paulo \
     --no-agent --script ~/projetos/business_english/hermes/cron/next-lesson.sh \
     --deliver telegram --name business-english-next
   ```
   VALIDAR: caminho do script fora de `~/.hermes` e envio do `.ogg` como voice note no modo sem agente.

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
