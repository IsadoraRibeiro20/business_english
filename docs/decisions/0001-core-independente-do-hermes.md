# ADR 0001 — Núcleo `bizeng` independente do orquestrador

**Status:** aceito · 2026-12-13

## Decisão
Toda lógica (fonte → debrief → custo → estado) fica no pacote Python `bizeng`, exposto por CLI
com saída JSON. O Hermes só dispara comandos e entrega mensagens.

## Detalhes
- **Structured outputs** (`client.beta.messages.parse(output_format=Debrief)`): o SDK valida a
  resposta contra o modelo pydantic, então JSON inválido não chega ao Telegram.
- **Fallback de recusa no servidor** (`fallbacks="default"`, beta `server-side-fallback-2026-07-01`):
  se o modelo recusar, a API reexecuta em outro modelo na mesma chamada. Pode ser removido se a
  Isadora preferir falhar explicitamente.
- **`meeting_id` é do pipeline, não do LLM**: sobrescrevemos o campo após a resposta.
- **Checagem determinística de grounding**: donos e prazos precisam aparecer no texto de entrada
  (ignorando maiúsculas/acentos). Saem como `warnings`, não bloqueiam o envio.
- **Custo**: preço por modelo em `costs.py` (tabela de nov/2026 — revisar antes de usar para orçamento).

## Consequências
Trocar Hermes por outro orquestrador não mexe no núcleo. Testes não precisam de rede.
