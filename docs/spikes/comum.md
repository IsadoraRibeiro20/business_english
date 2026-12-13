# Preparação comum (fazer uma vez, antes dos dois testes)

Tudo dentro do **WSL2 (Ubuntu)** no notebook.

1. WSL: no PowerShell como administrador, `wsl --install`, reiniciar, abrir "Ubuntu".
2. Ferramentas:
   ```bash
   sudo apt update && sudo apt install -y git ffmpeg
   curl -LsSf https://astral.sh/uv/install.sh | sh
   curl -fsSL https://claude.ai/install.sh | bash
   ```
3. Login do Claude Code com o plano Pro (abre o navegador): `claude auth login`
   Conferir: `claude auth status`.
4. Projeto:
   ```bash
   git clone https://github.com/IsadoraRibeiro20/business_english.git ~/projetos/business_english
   cd ~/projetos/business_english && uv sync
   cp .env.example .env   # preencher ELEVENLABS_API_KEY (elevenlabs.io → Developers → API Keys)
   mkdir -p ~/BusinessEnglish/temas && cp exemplos/temas/* ~/BusinessEnglish/temas/
   ```
5. Teste do núcleo, sem chat:
   ```bash
   uv run bizeng next                 # gera a lição do arquivo mais antigo
   uv run bizeng reply "I think we need more tests"
   uv run bizeng done                 # feedback
   ```
   O áudio fica em `data/audio/<id>.ogg`.

Se a voz Odette der erro 4xx: em elevenlabs.io, abrir a Voice Library, adicionar a Odette em
"My Voices" e tentar de novo (vozes da biblioteca podem precisar ser adicionadas — VALIDAR).
