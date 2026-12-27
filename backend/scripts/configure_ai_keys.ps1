<#
.SYNOPSIS
Safely configures GEMINI_API_KEY_1, GEMINI_API_KEY_2, and GROK_API_KEY inside backend\.env
without echoing secrets, logging keys, committing .env, or overwriting existing keys without confirmation.
#>

$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$envPath = Join-Path $repoRoot 'backend\.env'
$examplePath = Join-Path $repoRoot 'backend\.env.example'

# 1. Verify .env remains Git-ignored before modifying anything
Push-Location $repoRoot
try {
    git check-ignore -q 'backend/.env'
    if ($LASTEXITCODE -ne 0) {
        Write-Error 'Refusing to write keys: backend/.env is NOT ignored by .gitignore.'
        exit 1
    }
} finally {
    Pop-Location
}

if (-not (Test-Path $envPath)) {
    if (Test-Path $examplePath) {
        Copy-Item $examplePath $envPath
        Write-Host 'Created backend\.env from backend\.env.example.'
    } else {
        New-Item -ItemType File -Path $envPath -Force | Out-Null
    }
}

# 2. Create timestamped backup before making changes (matches .env.* gitignore rule)
$timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupPath = Join-Path $repoRoot "backend\.env.ai_bak.$timestamp"
Copy-Item -Path $envPath -Destination $backupPath -Force
Write-Host "Backup created at: $backupPath"

$existingLines = Get-Content -Path $envPath -Encoding UTF8
$existingMap = @{}
foreach ($line in $existingLines) {
    $trimmed = $line.Trim()
    if ($trimmed -and -not $trimmed.StartsWith('#') -and $trimmed.Contains('=')) {
        $parts = $trimmed.Split('=', 2)
        $k = $parts[0].Trim()
        $v = $parts[1].Trim().Trim('"').Trim("'")
        $existingMap[$k] = $v
    }
}

$targetSpecs = @(
    @{ Key = 'GEMINI_API_KEY_1'; Label = 'Google Gemini Primary API Key (GEMINI_API_KEY_1)' },
    @{ Key = 'GEMINI_API_KEY_2'; Label = 'Google Gemini Secondary API Key (GEMINI_API_KEY_2)' },
    @{ Key = 'GROK_API_KEY';     Label = 'xAI Grok Final Fallback API Key (GROK_API_KEY)' }
)

$newValues = @{}

foreach ($spec in $targetSpecs) {
    $keyName = $spec.Key
    $alreadyConfigured = $existingMap.ContainsKey($keyName) -and -not [string]::IsNullOrWhiteSpace($existingMap[$keyName])

    if ($alreadyConfigured) {
        $confirm = Read-Host "$keyName already exists in backend\.env. Overwrite? [y/N]"
        if ($confirm -notin @('y', 'Y', 'yes', 'YES')) {
            Write-Host "Preserving existing $keyName."
            continue
        }
    }

    $sec = Read-Host "Enter $($spec.Label) privately (leave blank to skip)" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
        $plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
        if (-not [string]::IsNullOrWhiteSpace($plain)) {
            $newValues[$keyName] = $plain.Trim()
            Write-Host "Queued update for $keyName (value hidden)."
        } else {
            Write-Host "Skipped empty input for $keyName."
        }
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
        $plain = $null
        Remove-Variable sec, bstr -ErrorAction SilentlyContinue
    }
}

if ($newValues.Count -eq 0) {
    Write-Host 'No changes requested. Existing backend\.env left untouched.'
    exit 0
}

# 3. Preserve existing unrelated environment variables and comments
$updatedKeys = New-Object System.Collections.Generic.HashSet[string]
$outputLines = New-Object System.Collections.Generic.List[string]

foreach ($line in $existingLines) {
    $trimmed = $line.Trim()
    if ($trimmed -and -not $trimmed.StartsWith('#') -and $trimmed.Contains('=')) {
        $k = $trimmed.Split('=', 2)[0].Trim()
        if ($newValues.ContainsKey($k)) {
            $escaped = $newValues[$k].Replace('"', '\"')
            $outputLines.Add("$k=""$escaped""")
            [void]$updatedKeys.Add($k)
            continue
        }
    }
    $outputLines.Add($line)
}

foreach ($k in $newValues.Keys) {
    if (-not $updatedKeys.Contains($k)) {
        $escaped = $newValues[$k].Replace('"', '\"')
        $outputLines.Add("$k=""$escaped""")
    }
}

Set-Content -Path $envPath -Value $outputLines -Encoding UTF8
$newValues.Clear()

Write-Host 'Updated backend\.env successfully without printing secrets. Restart uvicorn to apply.'

