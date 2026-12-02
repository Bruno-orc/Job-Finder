#!/usr/bin/env bash
# Instala as skills que o vagas-linkedin usa. Rode uma vez no terminal.
# Requer Node.js (npx) e Python 3.
for p in \
  "rahulbsw/resume-builder@resume-intelligence" \
  "schwepps/skills@linkedin-personal-branding" \
  "vercel-labs/agent-browser" \
  "blader/humanizer" \
  "felipegomss/agent-skills@humanizer-ptbr"; do
  echo "Instalando $p ..."
  npx -y skills add "$p" -g -y
done
echo
echo "Pronto. Reabra o Claude Code e digite /vagas-linkedin"
