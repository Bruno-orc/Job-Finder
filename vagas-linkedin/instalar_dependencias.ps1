# Instala as skills que o vagas-linkedin usa. Rode uma vez no PowerShell.
# Requer Node.js (npx) e Python 3.
$ErrorActionPreference = "Continue"
$pacotes = @(
  "rahulbsw/resume-builder@resume-intelligence",
  "schwepps/skills@linkedin-personal-branding",
  "vercel-labs/agent-browser",
  "blader/humanizer",
  "felipegomss/agent-skills@humanizer-ptbr"
)
foreach ($p in $pacotes) {
  Write-Host "Instalando $p ..."
  npx -y skills add $p -g -y
}
Write-Host ""
Write-Host "Pronto. Reabra o Claude Code e digite /vagas-linkedin"
