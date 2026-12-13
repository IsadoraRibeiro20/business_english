# CLAUDE.md
Projeto: Business English (arquivos PT → lição em inglês + áudio + conversa no WhatsApp/Telegram).
LLM via Claude Code CLI (plano Pro). Canais em teste: Hermes e OpenBot (ver docs/decisions/0002).
Leia docs/PROJECT_SPEC.md antes de qualquer tarefa. Converse com a Isadora em português.
Regras: spikes antes de features; uma story por PR; testes obrigatórios; segredos só em .env.

## Comandos
- Instalar: `uv sync`
- Testes: `uv run pytest`
- Lint: `uv run ruff check .`
- CLI: `uv run bizeng --help`

## Convenções
- Núcleo `bizeng` não depende do Hermes nem do OpenBot. Eles só chamam a CLI.
- Clientes externos (Claude, ElevenLabs) são injetáveis; testes nunca chamam rede.
- Fixtures só com reuniões fictícias. Logs sem conteúdo de reunião.
- Detalhe de API não confirmado na doc: marcar `VALIDAR`.
