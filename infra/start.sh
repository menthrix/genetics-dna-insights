#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"
settings="${1:-infra/settings.env}"
if ! [[ -r "$settings" ]]; then
  printf '%s\n' 'Copy infra/settings.example and configure the local paths.' >&2
  exit 1
fi
# The settings file is trusted, shell-compatible user configuration.
set -a
source "$settings"
set +a
if [[ "$DNA_UID" != "$(id -u)" || "$DNA_GID" != "$(id -g)" || "$DNA_UID" == 0 ]]; then
  printf '%s\n' 'Run as the non-root user owning the private vault.' >&2
  exit 1
fi
python3 -m infra.vault_tools check "$DNA_VAULT"
install -d -m 0700 -- "$DNA_RUN"
mkdir -p -- "$DNA_REFERENCES" "$DNA_PUBLIC_INPUTS" "$DNA_SIGNATURES"
python3 -m infra.check_mounts "$DNA_VAULT" "$DNA_RUN" "$DNA_REFERENCES" "$DNA_PUBLIC_INPUTS" "$DNA_SIGNATURES"
docker compose --env-file "$settings" -f infra/compose.yaml up -d engine
printf '%s\n' "Run the local browser gateway with:" "python3 -m dna.gateway --socket \"$DNA_RUN/engine.sock\""
