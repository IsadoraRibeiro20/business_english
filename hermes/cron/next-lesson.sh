#!/usr/bin/env bash
# Hermes no-agent cron job: prints a lesson when there is a new topic file, nothing otherwise.
# Empty stdout = Hermes sends nothing and spends no tokens.
set -euo pipefail
cd "$HOME/projetos/business_english"
exec uv run --quiet bizeng next --format hermes --quiet-if-none 2>>data/cron.log
