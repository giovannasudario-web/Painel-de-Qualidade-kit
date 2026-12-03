# Instala as skills deste repositório no Claude Code (pasta ~/.claude/skills do seu usuário).
#   powershell -ExecutionPolicy Bypass -File .\skills\instalar.ps1            # todas
#   powershell -ExecutionPolicy Bypass -File .\skills\instalar.ps1 dev-code-review
# Uma skill que já existe com o mesmo nome é substituída pela versão daqui.
param([string[]]$Skills = @('dev-code-review', 'dev-pr-description', 'escrita-tarefas-jira'))
$destino = Join-Path $HOME '.claude\skills'
New-Item -ItemType Directory -Force $destino | Out-Null
foreach ($s in $Skills) {
  $origem = Join-Path $PSScriptRoot $s
  if (-not (Test-Path (Join-Path $origem 'SKILL.md'))) { Write-Host "Nao achei a skill $s" -ForegroundColor Red; continue }
  $alvo = Join-Path $destino $s
  if (Test-Path $alvo) { Remove-Item $alvo -Recurse -Force }
  Copy-Item $origem $alvo -Recurse
  Write-Host "instalada: $s -> $alvo" -ForegroundColor Green
}
Write-Host 'Abra uma sessao nova do Claude Code para as skills aparecerem.'
