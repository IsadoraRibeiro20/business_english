# Business English

Você coloca arquivos em português (`.md`, `.txt`, `.vtt`) numa pasta. O sistema gera uma lição
em inglês (versão em inglês, termos-chave, temas e perguntas), manda um áudio curto e conversa
com você em inglês no WhatsApp/Telegram. Feedback de escrita e fala só quando você encerra.

Especificação original: [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) ·
Decisão atual: [`docs/decisions/0002`](docs/decisions/0002-claude-code-e-dois-orquestradores.md)

## Como funciona
```
pasta de temas ─▶ bizeng next ─▶ Claude Code (Pro) ─▶ lição ─▶ ElevenLabs ─▶ .ogg
                                                                   │
WhatsApp/Telegram ◀── Hermes ou OpenBot (só repassam) ◀───────────┘
   │ resposta (voz/texto) ─▶ bizeng reply ─▶ recast + próxima pergunta
   └ /done ─────────────────▶ bizeng done  ─▶ feedback (máx. 3 correções)
```

## Comandos
| Comando | O que faz |
|---|---|
| `uv run bizeng next [--format text\|hermes\|json] [--quiet-if-none]` | Próximo arquivo não processado → lição + áudio, abre a conversa |
| `uv run bizeng debrief --file X.vtt` / `--stdin` | Lição de um arquivo/texto específico |
| `uv run bizeng reply "texto" [--voice]` | Resposta do parceiro de conversa |
| `uv run bizeng done` | Encerra e dá o feedback |
| `uv run bizeng transcribe audio.ogg` | Transcreve voz (ElevenLabs) para canais que entregam o arquivo |
| `uv run bizeng cost` | Uso do mês (`claude_code` = valor equivalente, coberto pelo Pro) |

Um mesmo arquivo nunca é processado duas vezes (o id vem do conteúdo); o áudio também é reaproveitado.

## Começar
Veja [`docs/spikes/comum.md`](docs/spikes/comum.md), depois
[`hermes.md`](docs/spikes/hermes.md) e [`openbot.md`](docs/spikes/openbot.md).

## Desenvolvimento
```bash
uv sync && uv run pytest && uv run ruff check .
```
Os testes não chamam rede: Claude, ElevenLabs e o runner do CLI são falsos; o ffmpeg é real.
