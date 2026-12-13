# Fase 0 — Spikes (checklist)

Rodam **na máquina da Isadora**. Para cada um, registrar: **funcionou / não funcionou / limitação**.

| # | Spike | Resultado | Notas |
|---|---|---|---|
| S1 | Hermes no WSL2, provedor Anthropic, gateway Telegram, transcrição de voice note | | |
| S2 | Allowlist: só o user ID da Isadora é atendido | | |
| S3 | Granola MCP (`https://mcp.granola.ai/mcp`, OAuth) dentro do Hermes | | |
| S4 | ElevenLabs: 2 vozes × 2 modelos, mp3 → ogg/opus, envio como voice note | | |
| S5 | Cron do Hermes: dias úteis, janela 08–19h, fuso America/Sao_Paulo | | |

## Confirmado na doc oficial (README + docs do repositório NousResearch/hermes-agent, lidos em 2026-12-13)

- **Instalação WSL2/Linux:** `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash`,
  depois `source ~/.bashrc` e `hermes`. Configuração em `~/.hermes/` (`config.yaml`, `.env`, `skills/`, `cron/`).
  Windows nativo também é suportado (`iex (irm https://hermes-agent.nousresearch.com/install.ps1)`, dados em `%LOCALAPPDATA%\hermes`).
- **Provedor Anthropic:** `hermes model`. OAuth com assinatura só funciona em **Claude Max + créditos de uso extra**;
  Claude Pro **não** funciona por OAuth → usar `ANTHROPIC_API_KEY` (cobrança por token, separada da assinatura).
- **Telegram:** token via @BotFather (`/newbot`); user ID numérico via @userinfobot;
  `hermes gateway setup` (ou `TELEGRAM_BOT_TOKEN` + `TELEGRAM_ALLOWED_USERS` em `~/.hermes/.env`); subir com `hermes gateway`.
  → No nosso `.env.example`, `TELEGRAM_ALLOWED_CHAT_ID` equivale ao `TELEGRAM_ALLOWED_USERS` do Hermes.
- **Voice notes recebidas (STT):** transcritas automaticamente. `stt.provider`: `local` (faster-whisper, sem chave),
  `elevenlabs`, `openai`, `groq`…
- **Envio de áudio:** se a resposta da skill contém um caminho absoluto de arquivo de mídia, o gateway envia o arquivo;
  a diretiva `[[audio_as_voice]]` faz o áudio sair como voice note (bolha redonda).
- **Skills:** `~/.hermes/skills/<nome>/SKILL.md` com frontmatter `name`/`description`;
  pastas extras via `skills.external_dirs` no `config.yaml` (dá para apontar para `hermes/skills` deste repo).
- **Cron:** `hermes cron create "<schedule>" "<prompt>"`, aceita expressão cron (`"*/20 8-18 * * 1-5"`),
  `--timezone`, `--skill`, `--deliver telegram`. **Modo sem agente:** `--no-agent --script <arquivo>` roda o script,
  envia o stdout; **stdout vazio = nada é enviado** e nenhum token é gasto (encaixa no F2 "silêncio é feature").
- **MCP remoto com OAuth:** `hermes mcp add granola --url https://mcp.granola.ai/mcp --auth oauth`
  (se o login travar: `hermes mcp login granola`). Funcionamento com o Granola em si: ainda **VALIDAR** no S3.
- **Aprovação de comandos:** `approvals.mode: smart | manual | off` em `config.yaml`; manter `manual` ou `smart`.
