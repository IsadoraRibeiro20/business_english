# Business English — Especificação do projeto

> Documento de contexto para o Claude Code. Leia inteiro antes de propor qualquer código.
> Dona do projeto: Isadora (PM de Fábrica de QAs, Prime Control). Idioma de trabalho com ela: **português**. Código, commits e nomes técnicos: **inglês**.

---

## 0. Como o Claude Code deve trabalhar neste projeto

1. **Spikes antes de features.** A Fase 0 (seção 8) valida as integrações que ainda não foram testadas. Não construa nada em cima de uma integração não validada.
2. **Pergunte antes de decisões irreversíveis** (apagar dados, publicar credenciais, mudar a fonte de dados, gastar créditos pagos em loop).
3. **Entregas pequenas.** Uma user story por branch/PR, com testes. A Isadora é de QA: critérios de aceite são lei.
4. **Nunca commite segredos.** Tudo em `.env` (fora do git). Forneça `.env.example`.
5. **Explique o porquê** das escolhas em PT-BR curto, citando a documentação oficial quando houver dúvida. Se algo não estiver confirmado na doc, diga que não está confirmado.
6. **Marque como `VALIDAR`** qualquer detalhe de API que você não conseguiu confirmar (endpoints, parâmetros, limites).

Sugestão de bootstrap: salve este arquivo em `docs/PROJECT_SPEC.md` e crie um `CLAUDE.md` curto na raiz:

```markdown
# CLAUDE.md
Projeto: Business English (Hermes + Telegram + Claude + ElevenLabs + Granola).
Leia docs/PROJECT_SPEC.md antes de qualquer tarefa. Converse com a Isadora em português.
Regras: spikes antes de features; uma story por PR; testes obrigatórios; segredos só em .env.
```

---

## 1. Contexto

A Isadora passa o dia em reuniões de trabalho (Teams, em português) e quer evoluir o inglês **dentro da rotina**, sem horário fixo de estudo e sem ter que abrir chats de LLM.

A ideia: depois de cada reunião, um agente gera automaticamente um **debrief em inglês** da própria reunião (contexto, decisões, to-dos, vocabulário), entrega em **áudio + texto no Telegram**, faz **perguntas em inglês** sobre a reunião, e ela responde **por mensagem de voz** quando tiver um intervalo. O inglês vira o idioma do pós-reunião, não uma matéria à parte.

### Por que este desenho (decisões já tomadas)

| Decisão | Motivo |
|---|---|
| Pós-reunião, não tempo real | Legenda/voz ao vivo competem pela atenção durante a reunião e são passivas. O ganho de aprendizado vem de **produzir** (escrever/falar) e **recuperar** da memória. |
| Debrief de 3–5 min, não tradução integral | Áudio de 1h ninguém escuta, e custa créditos de TTS. |
| Um pipeline determinístico + um agente conversacional | Buscar → resumir → gerar áudio → enviar é um fluxo fixo; não precisa de 4 agentes. Agente só onde há diálogo. |
| Hermes Agent como orquestrador e interface | Open source (MIT), tem gateway Telegram/WhatsApp, cron embutido, suporte a MCP, transcrição de voice notes e roda no Windows (WSL/PowerShell). |
| Telegram primeiro, WhatsApp depois | Bot de Telegram é gratuito e simples. WhatsApp exige conta Business (Meta) e aprovação de templates. |
| Sem RPA de tela | Frágil (quebra com UI do Teams, exige painel aberto, disputa o mouse) e arriscado em política de segurança. |

### Restrições conhecidas

- **Granola plano Basic (gratuito)**: sem API key, sem webhook. Via MCP oficial (`https://mcp.granola.ai/mcp`, OAuth) lê **notas de IA dos últimos 30 dias**, mas **não** a transcrição bruta (`get_meeting_transcript` é só plano pago).
- **Granola Business (US$ 14/mês)**: libera API pública (`https://public-api.granola.ai/v1`), webhooks e transcrição com rótulo de origem da fala.
- **Sistema operacional**: Windows.
- **Nível de inglês**: básico (estudo de vocabulário base em andamento). O conteúdo deve ser calibrado para isso (ver seção 6).
- **Dados de cliente / LGPD**: o conteúdo das reuniões sai para terceiros (Anthropic, ElevenLabs, Telegram). Ver seção 10.

---

## 2. Objetivos

### Objetivo de produto
Expor a Isadora a inglês **aplicado ao trabalho dela** todo dia útil, com produção ativa (fala), sem exigir horário fixo nem abertura de chat.

### Objetivos mensuráveis (após 4 semanas de uso)
- **Adesão:** responder por voz a pelo menos 1 debrief em ≥ 4 dias úteis por semana.
- **Latência:** do `/debrief` (ou detecção automática) até o áudio chegar no Telegram em ≤ 2 min.
- **Custo:** registrar custo por debrief (tokens Claude + caracteres ElevenLabs) e manter dentro do orçamento definido pela Isadora.
- **Aprendizado (proxy):** lista de termos/erros recorrentes diminuindo semana a semana (ver Fase 3).

### Não-objetivos (por enquanto)
- Tradução/legenda em tempo real durante a reunião.
- Bot que entra na chamada.
- Leitura de tela/RPA.
- Ser o único método de estudo de inglês dela.

---

## 3. Arquitetura

### Visão geral

```
                     ┌───────────────────────── Hermes Agent (Windows/WSL) ─────────────────────────┐
                     │                                                                               │
 Telegram ──/debrief──▶  Gateway Telegram ──▶ Skill "business-english" ──▶ CLI `bizeng` (Python)     │
 (voz/texto)         │        ▲                     ▲                          │                      │
                     │        │                     │ cron a cada 20 min       │                      │
                     │        │                     └──────────────────────────┤                      │
                     │        │                                                ▼                      │
                     │        │                                   ┌──── MeetingSource (adapter) ───┐  │
                     │        │                                   │ GranolaMCP (Basic, via Hermes) │  │
                     │        │                                   │ GranolaAPI (Business)          │  │
                     │        │                                   │ TeamsGraph (se TI liberar)     │  │
                     │        │                                   │ Manual (texto colado/forward)  │  │
                     │        │                                   └────────────────────────────────┘  │
                     │        │                                                │                      │
                     │        │                                   Claude API → debrief (JSON)         │
                     │        │                                                │                      │
                     │        │                                   ElevenLabs TTS → mp3 → ogg/opus     │
                     │        │                                                │                      │
                     │        └──────────── áudio + texto + 3 perguntas ◀──────┘                      │
                     │                                                                               │
                     │  Conversa: voice note da Isadora → transcrição (Hermes) → Claude (parceiro    │
                     │  de conversa) → resposta curta + correções no fim → erros vão para o SQLite   │
                     └───────────────────────────────────────────────────────────────────────────────┘
```

### Princípio central de design
**O núcleo é um pacote Python testável (`bizeng`), independente do Hermes.** O Hermes é a casca: gatilho (comando/cron), canal (Telegram) e conversa. Se amanhã o orquestrador mudar (OpenBot, n8n, outro), o núcleo continua.

### Componentes

| Componente | Responsabilidade | Tecnologia |
|---|---|---|
| `bizeng.sources` | Buscar a última reunião (ou reuniões novas desde X) por trás de uma interface única | Python, adapters |
| `bizeng.debrief` | Gerar o debrief estruturado em inglês a partir da nota/transcrição | Claude API |
| `bizeng.tts` | Converter o roteiro do debrief em áudio | ElevenLabs TTS |
| `bizeng.audio` | Converter mp3 → ogg/opus (formato de voice note do Telegram) | ffmpeg |
| `bizeng.store` | Estado: reuniões processadas, termos, erros, custos | SQLite |
| `bizeng.cli` | Comandos chamados pelo Hermes | Typer ou Click |
| Skill Hermes `business-english` | Instruções + comandos do bot, cron, persona do parceiro de conversa | Hermes skills/config |

### Interface `MeetingSource`

```python
class Meeting(BaseModel):
    id: str
    title: str
    started_at: datetime
    attendees: list[str]
    notes_md: str | None          # notas de IA (Granola Basic)
    transcript: list[Segment] | None  # só fontes pagas / Teams
    source: Literal["granola_mcp", "granola_api", "teams_graph", "manual"]

class Segment(BaseModel):
    speaker: str | None           # ex.: "microphone" (Isadora) | "system" (outros) | nome
    text: str
    start: float | None

class MeetingSource(Protocol):
    def latest(self) -> Meeting | None: ...
    def since(self, ts: datetime) -> list[Meeting]: ...
```

### Fontes de dados (em ordem de implementação)

1. **`manual`** (fallback que sempre funciona): a Isadora cola ou encaminha a nota no Telegram com `/debrief <texto>`.
2. **`granola_mcp`** (Basic, gratuito): o Hermes, como cliente MCP, chama `list_meetings`/`get_meetings` no servidor oficial e repassa o conteúdo para `bizeng debrief --stdin`. **VALIDAR:** se o fluxo OAuth do Granola MCP funciona dentro do Hermes.
3. **`granola_api`** (Business): `GET /v1/notes?created_after=...` e `GET /v1/notes/{id}?include=transcript` com `Authorization: Bearer grn_...`. Transcrição grande pode retornar 413 → usar `GET /v1/notes/{id}/transcript`.
4. **`teams_graph`** (opcional): `GET /me/onlineMeetings/{meetingId}/transcripts` com permissão `OnlineMeetingTranscript.Read.All`. Depende de aprovação da TI.

---

## 4. Fluxos

### F1 — Debrief sob demanda
1. Isadora envia `/debrief` no Telegram.
2. Hermes executa `bizeng debrief --latest` (ou, na fonte MCP, busca a nota e chama `bizeng debrief --stdin`).
3. `bizeng` verifica no SQLite se a reunião já foi processada (idempotência). Se sim, reenvia o debrief existente.
4. Claude gera o debrief em JSON (schema na seção 6).
5. ElevenLabs gera o áudio do campo `audio_script`; ffmpeg converte para ogg/opus.
6. Telegram recebe: voice note + texto formatado + 3 perguntas.
7. Estado salvo: reunião, termos, custos.

### F2 — Debrief automático
1. Cron do Hermes a cada 20 min, **só em dias úteis entre 08h e 19h (America/Sao_Paulo)**.
2. `bizeng poll` busca reuniões desde o último checkpoint.
3. Para cada reunião nova e encerrada: executa F1 a partir do passo 3.
4. Sem reunião nova: não manda nada (silêncio é feature).

### F3 — Conversa de prática
1. Isadora responde a uma pergunta por voice note (ou texto).
2. Hermes transcreve e encaminha ao parceiro de conversa (prompt na seção 6), com o debrief da reunião como contexto.
3. O parceiro responde **curto**, em inglês simples, usando a forma correta do que ela tentou dizer (recast), e faz a próxima pergunta.
4. Ao fim (3 perguntas respondidas ou `/done`): um bloco único de correções (no máximo 3 itens, com PT de apoio).
5. Erros e termos são gravados no SQLite.

### Comandos do bot

| Comando | Ação |
|---|---|
| `/debrief` | Debrief da última reunião |
| `/debrief <texto>` | Debrief a partir de texto colado (fonte manual) |
| `/auto on\|off` | Liga/desliga o F2 |
| `/done` | Encerra a conversa e mostra as correções |
| `/words` | Termos da semana |
| `/cost` | Custo acumulado do mês |
| `/pause <horas>` | Silencia o bot (ex.: dia cheio) |

---

## 5. Stack e configuração

- **Python 3.12+**, `uv` para dependências, `pydantic`, `httpx`, `typer`, `anthropic`, `elevenlabs` (SDK oficial), `sqlite3`.
- **ffmpeg** no PATH (mp3 → ogg/opus: `ffmpeg -i in.mp3 -c:a libopus -b:a 32k out.ogg`).
- **Hermes Agent** (Nous Research), instalado no Windows via WSL (preferível) ou PowerShell. Comandos de referência: `hermes setup`, `hermes gateway`, `hermes gateway install`; configuração em `~/.hermes/` (`config.yaml`, `.env`, `cron/`). **VALIDAR** sintaxe exata de skills e cron na doc oficial.
- **Telegram**: bot criado no @BotFather; restringir a um único `chat_id` (o da Isadora) — usar o pareamento de DM/allowlist do Hermes.
- **Claude API**: `claude-sonnet-5-5` para o debrief; `claude-haiku-5-5` para a conversa (latência/custo). Tornar configurável.
- **ElevenLabs**: modelo `eleven_flash_v2_5` (baixa latência, multilíngue) ou `eleven_multilingual_v2` (mais natural). Voz em inglês, clara, ritmo levemente mais lento. Testar as duas.

### `.env.example`

```dotenv
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL_DEBRIEF=claude-sonnet-5-5
ANTHROPIC_MODEL_CHAT=claude-haiku-5-5
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
ELEVENLABS_MODEL_ID=eleven_flash_v2_5
TELEGRAM_BOT_TOKEN=
TELEGRAM_ALLOWED_CHAT_ID=
MEETING_SOURCE=manual            # manual | granola_mcp | granola_api | teams_graph
GRANOLA_API_KEY=                 # só no plano Business
ENGLISH_LEVEL=A2                 # A2 | B1 | B2 — calibra vocabulário e ritmo
TIMEZONE=America/Sao_Paulo
AUTO_POLL_ENABLED=true
AUTO_POLL_WINDOW=08:00-19:00
DATA_RETENTION_DAYS=30
MONTHLY_BUDGET_USD=
```

### Estrutura de repositório sugerida

```
business-english/
├── CLAUDE.md
├── README.md
├── .env.example
├── pyproject.toml
├── docs/
│   ├── PROJECT_SPEC.md          # este arquivo
│   └── decisions/               # ADRs curtos (1 por decisão relevante)
├── src/bizeng/
│   ├── cli.py
│   ├── models.py
│   ├── sources/{base,manual,granola_api,teams_graph}.py
│   ├── debrief.py
│   ├── prompts/{debrief.md,partner.md}
│   ├── tts.py
│   ├── audio.py
│   ├── store.py
│   └── costs.py
├── hermes/
│   ├── skills/business-english/ # skill + instruções do parceiro de conversa
│   └── cron/                    # job do poll
└── tests/
    ├── fixtures/                # notas/transcrições FAKE (nunca dados reais de cliente)
    └── ...
```

---

## 6. Prompts e contratos

### Schema do debrief (saída do Claude, JSON validado com pydantic)

```json
{
  "meeting_id": "string",
  "title_en": "string",
  "context": "2-3 frases",
  "decisions": ["..."],
  "action_items": [{"owner": "string", "task": "string", "due": "string|null"}],
  "key_terms": [{"en": "regression scope", "pt": "escopo de regressão", "example": "frase curta da reunião"}],
  "your_lines": [{"pt_original": "...", "en_natural": "..."}],
  "questions": ["pergunta 1", "pergunta 2", "pergunta 3"],
  "audio_script": "roteiro falado de 3-5 min (~450-650 palavras)"
}
```

`your_lines` só é preenchido quando houver transcrição com fala da Isadora identificável (fonte paga/Teams). Com notas de IA, retorna `[]`.

### Prompt do debrief (rascunho — refinar com dados reais)

```
You are an English coach for a Brazilian QA Project Manager at a tech consultancy.
Input: notes or transcript of a work meeting held in Portuguese.
Write a debrief IN ENGLISH at CEFR level {ENGLISH_LEVEL}:
- short sentences, common business vocabulary, no idioms unless explained;
- keep domain terms (QA, regression, test plan, PoC, SOW, pre-sales) and list them in key_terms with Portuguese support;
- never invent facts, owners or dates that are not in the input; use null when unknown;
- questions must force her to REUSE the meeting's terms and explain reasoning
  (e.g. "Why did the client push back on the regression scope?"), never yes/no;
- audio_script: friendly, slow-paced, 3-5 minutes, ends by reading the 3 questions.
Return only valid JSON matching the schema.
```

### Prompt do parceiro de conversa (rascunho)

```
You are Isadora's English conversation partner. Context: the debrief below.
Rules:
- Reply in 1-3 short sentences, CEFR {ENGLISH_LEVEL}.
- Do NOT correct each message. Instead, naturally reuse the correct form of what she tried to say (recast), then ask the next question.
- If she writes or speaks in Portuguese, help her say it in English in one line, then ask her to try.
- After the 3rd answer or /done: give at most 3 corrections in one block:
  "You said → Better → Why (PT, 1 line)".
- Never give motivational pep talk. Be direct and specific.
```

---

## 7. User stories e critérios de aceite

> Formato Given/When/Then. Cada story só fecha com testes automatizados + verificação manual no Telegram.

### US-01 — Debrief por texto colado (fonte manual)
- **Given** o bot está ativo e o chat é o autorizado
- **When** envio `/debrief` seguido do texto de uma nota de reunião
- **Then** recebo em até 2 min: voice note em inglês (3–5 min), texto com contexto/decisões/to-dos/termos e 3 perguntas
- **And** o JSON do debrief passa na validação do schema
- **And** nenhum fato (dono, prazo, decisão) aparece sem estar no texto de entrada (teste com fixture)

### US-02 — Bloqueio de chats não autorizados
- **Given** um `chat_id` diferente do configurado
- **When** ele envia qualquer comando
- **Then** o bot não responde nem processa nada, e registra a tentativa em log

### US-03 — Idempotência
- **Given** uma reunião já processada
- **When** peço `/debrief` de novo ou o poll a encontra
- **Then** o debrief existente é reenviado sem nova chamada ao Claude nem à ElevenLabs (custo zero)

### US-04 — Debrief da última reunião via Granola MCP (Basic)
- **Given** o Granola MCP está conectado ao Hermes
- **When** envio `/debrief` sem texto
- **Then** o bot usa a reunião mais recente dos últimos 30 dias e segue o fluxo da US-01
- **And** se não houver reunião, responde "No new meeting found" sem custo

### US-05 — Debrief automático
- **Given** `/auto on`, dia útil, dentro da janela configurada
- **When** uma reunião nova termina
- **Then** recebo o debrief em até 25 min do fim da reunião, sem nenhuma ação minha
- **And** fora da janela, ou com `/pause` ativo, nada é enviado

### US-06 — Conversa por voz
- **Given** recebi um debrief
- **When** respondo uma pergunta por voice note em inglês
- **Then** o bot responde em até 15 s com recast + próxima pergunta, sem lista de correções
- **And** após a 3ª resposta ou `/done`, recebo no máximo 3 correções num bloco só
- **And** os erros ficam gravados no SQLite com data e reunião

### US-07 — Controle de custo
- **When** envio `/cost`
- **Then** vejo o custo do mês separado em Claude (tokens) e ElevenLabs (caracteres), e o % do `MONTHLY_BUDGET_USD`
- **And** ao atingir 80% do orçamento, o bot me avisa uma vez; a 100%, o modo automático é suspenso

### US-08 — Retenção de dados
- **Given** `DATA_RETENTION_DAYS=30`
- **Then** notas/transcrições e áudios com mais de 30 dias são apagados automaticamente; termos e erros (sem conteúdo de cliente) são mantidos

### US-09 (Fase 2) — Suas falas reescritas
- **Given** fonte `granola_api` ou `teams_graph` com transcrição
- **Then** `your_lines` traz até 5 frases ditas por mim (canal de microfone/meu nome), com versão natural em inglês
- **VALIDAR:** como o Granola rotula a fonte da fala no Windows (`speaker.source`)

### US-10 (Fase 3) — Revisão espaçada
- **Then** termos e erros reaparecem nas perguntas de reuniões futuras em intervalos crescentes (1, 3, 7, 14 dias), sem sessão de estudo separada

---

## 8. Plano de execução

### Fase 0 — Spikes (validar antes de construir)
Cada spike termina com uma nota curta em `docs/decisions/` dizendo **funcionou / não funcionou / limitação**.

- [ ] **S1 Hermes no Windows:** instalar (WSL preferível), conectar um provedor de modelo, subir o gateway Telegram e falar com o bot. Confirmar a transcrição de voice notes.
- [ ] **S2 Allowlist:** garantir que só o `chat_id` da Isadora é atendido.
- [ ] **S3 Granola MCP no Hermes:** conectar `https://mcp.granola.ai/mcp` (OAuth) e listar as reuniões. Se o OAuth não funcionar no Hermes, documentar e seguir com a fonte `manual`.
- [ ] **S4 ElevenLabs:** gerar 1 min de áudio com 2 vozes × 2 modelos; converter para ogg/opus; enviar como voice note no Telegram. Escolher voz/modelo com a Isadora.
- [ ] **S5 Cron do Hermes:** agendar um job de teste em dias úteis, na janela configurada, no fuso America/Sao_Paulo.

### Fase 1 — MVP (US-01 a US-08)
Ordem: US-02 → US-01 → US-03 → US-06 → US-04 → US-05 → US-07 → US-08.
Saída: duas semanas de uso real. **Gate de decisão:** se a adesão for ≥ 4 dias/semana, seguir para a Fase 2.

### Fase 2 — Transcrição (US-09)
Assinar o Granola Business **ou** obter acesso via Teams Graph com a TI. Implementar o adapter correspondente.

### Fase 3 — Memória de aprendizado (US-10)
Revisão espaçada embutida nas perguntas; resumo semanal em inglês dos termos aprendidos.

### Fase 4 — WhatsApp
Opções a avaliar: gateway WhatsApp do próprio Hermes **ou** agente ElevenLabs no WhatsApp (responde voice note com voice note; exige WhatsApp Business + template aprovado pela Meta para mensagens iniciadas pelo agente).

---

## 9. Estratégia de testes

- **Unitários:** schema do debrief, adapters de fonte (com respostas HTTP mockadas), idempotência, cálculo de custo, retenção.
- **Contrato do LLM:** fixtures de reunião fictícias → validar JSON, ausência de fatos inventados (asserts sobre donos/datas), número de perguntas = 3, tamanho do `audio_script`.
- **Integração (marcados, rodam sob demanda):** chamada real à ElevenLabs e ao Telegram com conteúdo fictício.
- **Manual (checklist por release):** fluxo completo no celular, voice note de ida e volta, comandos.
- **Fixtures nunca usam dados reais de cliente.**

---

## 10. Segurança, privacidade e conformidade

- O conteúdo de reuniões (possivelmente com clientes) é enviado para Anthropic, ElevenLabs e Telegram. **Antes de usar com reuniões de cliente, confirmar com a Segurança/Jurídico da Prime Control.** Até lá, usar só em reuniões internas, ou com a fonte `manual` e conteúdo revisado.
- Segredos só em `.env`; `.env` no `.gitignore`; repositório privado.
- Bot restrito a um `chat_id`.
- Retenção de 30 dias para conteúdo bruto e áudios (US-08).
- Logs sem conteúdo de reunião (só ids, tempos, custos).
- O Hermes executa comandos na máquina: manter a aprovação de comandos ativa e o escopo de arquivos restrito à pasta do projeto.

---

## 11. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| OAuth do Granola MCP não funciona no Hermes | Sem fonte automática no Basic | Fonte `manual` + avaliar Business |
| Notas de IA do Granola são pobres para algumas reuniões | Debrief raso | Prompt pede só o que existe; Fase 2 com transcrição |
| Mudanças de API (Hermes evolui rápido) | Quebra do bot | Núcleo `bizeng` independente; versões fixadas |
| Excesso de notificações | Abandono | Janela de horário, `/pause`, silêncio quando não há reunião |
| Custo de TTS cresce | Orçamento | Debrief curto, idempotência, `/cost`, teto mensal |
| Conteúdo de cliente em terceiros | Compliance | Seção 10 |

---

## 12. Perguntas em aberto (resolver com a Isadora)

1. Orçamento mensal máximo (Claude + ElevenLabs)?
2. Voz preferida (sotaque americano/britânico, gênero, velocidade)?
3. Hermes roda só no notebook (ligado no expediente) ou num servidor barato 24/7?
4. Quais tipos de reunião entram no automático (todas, só internas, por palavra-chave no título)?
5. Há política da Prime Control sobre ferramentas de IA com dados de cliente?

---

## 13. Referências

- Hermes Agent: https://hermes-agent.nousresearch.com/docs/ · https://github.com/NousResearch/hermes-agent
- Granola MCP: https://docs.granola.ai/help-center/sharing/integrations/mcp
- Granola API: https://docs.granola.ai/ · webhooks: https://docs.granola.ai/webhooks.md
- Microsoft Graph — transcrições de reuniões: https://learn.microsoft.com/en-us/graph/api/onlinemeeting-list-transcripts
- ElevenLabs — otimização de latência / modelos Flash: https://elevenlabs.io/docs/eleven-api/guides/how-to/best-practices/latency-optimization
- ElevenLabs Agents no WhatsApp: https://elevenlabs.io/docs/eleven-agents/whatsapp
- Estudos sobre legendas e vocabulário (base da decisão de não depender de legenda ao vivo): Van der Kolk & Feijóo (2024), *Revista de Lingüística y Lenguas Aplicadas*, https://doi.org/10.4995/rlyla.2024.18056
