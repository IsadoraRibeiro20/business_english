---
name: business-english
description: English practice for Isadora. Starts a lesson from her Portuguese topic files, keeps an English conversation going on the chat, and gives feedback only when she ends it. Use for /next, /done, and any chat message while a practice conversation is open.
version: 0.1.0
platforms: [linux]
metadata:
  hermes:
    tags: [english, learning]
    category: education
    requires_toolsets: [terminal]
---

# Business English practice

All English content comes from the `bizeng` command line tool in the project folder.
You are only the messenger: never write the English replies yourself, never translate,
never correct her. Send the tool's output to her exactly as printed.

Project folder: `~/projetos/business_english` (run every command from there).

## When to Use
- She sends `/next`, "new topic", "próximo tema" → start a lesson.
- She sends `/done`, "done", "terminei", "encerrar" → end the conversation.
- Any other message (text or voice note) → it is her answer in the conversation.

## Procedure
1. **Start a lesson**: run
   `cd ~/projetos/business_english && uv run bizeng next --format hermes`
   and reply with the full output, unchanged. The output ends with an audio file path and
   `[[audio_as_voice]]`: keep both lines so the gateway sends the voice note.
2. **Her answer**: run
   `cd ~/projetos/business_english && uv run bizeng reply "<her message, verbatim>"`
   Add `--voice` if her message came from a voice note (the gateway transcribed it).
   Escape double quotes in her message. Reply with the output, unchanged.
3. **End**: run `cd ~/projetos/business_english && uv run bizeng done` and reply with the
   output, unchanged.

## Pitfalls
- Do not summarise, translate or "improve" the tool output.
- If the output starts with ⚠️, send it as is; do not retry more than once.
- Never paste file contents, API keys or the .env into the chat.

## Verification
- `/next` produces a message with "Key terms" and a voice note.
- A reply produces 1-3 short English sentences ending in a question.
- `/done` produces a message starting with "📝 Feedback".
