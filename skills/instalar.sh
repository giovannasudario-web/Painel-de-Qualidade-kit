#!/usr/bin/env sh
# Instala as skills deste repositório no Claude Code (~/.claude/skills).
#   sh skills/instalar.sh                    # todas
#   sh skills/instalar.sh dev-code-review    # só uma
# Uma skill que já existe com o mesmo nome é substituída pela versão daqui.
set -e
aqui=$(cd "$(dirname "$0")" && pwd)
destino="$HOME/.claude/skills"
mkdir -p "$destino"
[ $# -gt 0 ] || set -- dev-code-review dev-pr-description escrita-tarefas-jira
for s in "$@"; do
  if [ ! -f "$aqui/$s/SKILL.md" ]; then echo "Nao achei a skill $s"; continue; fi
  rm -rf "${destino:?}/$s"
  cp -R "$aqui/$s" "$destino/$s"
  echo "instalada: $s -> $destino/$s"
done
echo "Abra uma sessao nova do Claude Code para as skills aparecerem."
