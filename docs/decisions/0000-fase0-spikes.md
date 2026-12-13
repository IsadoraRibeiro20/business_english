# Fase 0 — Spikes (checklist)

Estes spikes rodam **na máquina Windows da Isadora** (não dá para validá-los no ambiente de nuvem
onde o núcleo foi escrito). Para cada um, registre aqui: **funcionou / não funcionou / limitação**.

| # | Spike | Resultado | Notas |
|---|---|---|---|
| S1 | Hermes no Windows (WSL), provedor de modelo, gateway Telegram, transcrição de voice note | | |
| S2 | Allowlist: só o `chat_id` da Isadora é atendido | | |
| S3 | Granola MCP (`https://mcp.granola.ai/mcp`, OAuth) dentro do Hermes | | |
| S4 | ElevenLabs: 2 vozes × 2 modelos, mp3 → ogg/opus, envio como voice note | | |
| S5 | Cron do Hermes: dias úteis, janela 08–19h, fuso America/Sao_Paulo | | |

**VALIDAR** na doc oficial do Hermes (https://hermes-agent.nousresearch.com/docs/): sintaxe de skills,
de cron e de allowlist. Nada disso foi confirmado ainda.

Teste rápido do núcleo dentro do WSL, depois do S1:

```bash
uv run bizeng debrief --stdin < tests/fixtures/meeting_ficticia.md
```
