# ADR 0002 — Claude Code como motor de LLM; Hermes e OpenBot em teste comparativo

**Status:** aceito · 2026-12-13

## Contexto
A Isadora tem Claude **Pro** e ElevenLabs **Starter** e não quer custo de API. O Hermes não aceita
o Pro (doc oficial). A entrada passa a ser uma pasta de arquivos `.md` / `.vtt` em português.

## Decisão
- O `bizeng` chama o **Claude Code CLI** em modo `-p` (`LLM_BACKEND=claude_code`, padrão), com
  `--json-schema` para saída estruturada, sem ferramentas e sem configurações do projeto.
  O backend `anthropic_api` continua disponível.
- Nova fonte `folder`; conversa com estado no SQLite; feedback só no `/done`, separando escrita e fala.
- Áudio curto (~90 s) para caber nos 40k créditos/mês do Starter. Voz padrão: Odette.
- Hermes e OpenBot são cascas finas que chamam a mesma CLI (`hermes/`, `openbot/`), para uma
  comparação justa. Roteiros em `docs/spikes/`.

## Riscos
- Uso do Pro por automação: limites do plano compartilhados com o uso normal; termos da Anthropic
  pedem chave de API para produtos com Agent SDK (relevante para o OpenBot).
- WhatsApp: Baileys (Hermes) tem risco de bloqueio; modo oficial do OpenBot não tem E2E.
