# Business English

Debrief em inglês das suas reuniões de trabalho, entregue no Telegram (áudio + texto + 3 perguntas),
com prática por voz. Especificação completa: [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md).

## Estado atual

| Parte | Status |
|---|---|
| Núcleo `bizeng`: modelos, fonte `manual`, SQLite, debrief via Claude, custo | ✅ com testes (sem rede) |
| Checagem de fatos inventados (donos/prazos fora do texto de entrada) | ✅ |
| Idempotência (US-03) | ✅ no núcleo |
| TTS ElevenLabs + ffmpeg (ogg/opus) | ⏳ após spike S4 |
| Hermes / Telegram / cron | ⏳ após spikes S1, S2, S5 |
| Granola MCP | ⏳ após spike S3 |

## Rodando localmente

```bash
uv sync
cp .env.example .env   # preencha ANTHROPIC_API_KEY
uv run pytest
uv run bizeng debrief --stdin < tests/fixtures/meeting_ficticia.md
uv run bizeng cost
```

`bizeng debrief` imprime JSON no stdout (é o que o Hermes vai consumir) e logs no stderr,
sem conteúdo de reunião (só ids e flags). Rodar o mesmo texto de novo devolve
`"cached": true` sem nova chamada paga.

`warnings` lista donos/prazos que o Claude devolveu mas que **não aparecem** no texto de entrada.
