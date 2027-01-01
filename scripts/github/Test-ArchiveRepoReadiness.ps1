#requires -Version 5.1
<#
.SYNOPSIS
  Read-only readiness check for creating ATomchuk/Archive-SvitloSk on GitHub.

.DESCRIPTION
  Verifies gh CLI authentication and scopes, target repository availability,
  git identity and local branch, TLS/credential configuration, required files
  and JSON syntax. It does not create or modify anything and never prints secrets.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/github/Test-ArchiveRepoReadiness.ps1
#>
[CmdletBinding()]
param(
    [string]$Owner = 'ATomchuk',
    [string]$Repo  = 'Archive-SvitloSk'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $root

$script:checks = New-Object System.Collections.Generic.List[object]
function Add-Result {
    param([ValidateSet('PASS','WARN','FAIL')][string]$Status, [string]$Check, [string]$Detail)
    $script:checks.Add([pscustomobject]@{ Status = $Status; Check = $Check; Detail = $Detail })
}
function Invoke-External {
    param([string]$File, [string[]]$Arguments)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $output = & $File @Arguments 2>&1 | Out-String
    } finally {
        $ErrorActionPreference = $previous
    }
    [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = $output.Trim() }
}

# --- GitHub CLI and authentication ------------------------------------------
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Add-Result FAIL 'GitHub CLI' 'gh was not found in PATH'
} else {
    $ghVersion = (& gh --version | Select-Object -First 1)
    Add-Result PASS 'GitHub CLI' $ghVersion

    $auth = Invoke-External 'gh' @('auth', 'status')
    if ($auth.ExitCode -ne 0) {
        Add-Result FAIL 'gh authentication' 'gh auth status failed; run gh auth login'
    } else {
        $account = [regex]::Match($auth.Output, 'account\s+([A-Za-z0-9-]+)').Groups[1].Value
        if ($account -eq $Owner) {
            Add-Result PASS 'gh account' "active account: $account (keyring)"
        } else {
            Add-Result FAIL 'gh account' "expected $Owner, active '$account'"
        }
        $scopeLine = ($auth.Output -split "`n" | Where-Object { $_ -match 'Token scopes' } | Select-Object -First 1)
        foreach ($scope in @('repo', 'workflow')) {
            if ($scopeLine -match "'$([regex]::Escape($scope))'") {
                Add-Result PASS "Scope $scope" 'present'
            } else {
                Add-Result FAIL "Scope $scope" 'missing; required to create repo / push workflow files'
            }
        }
    }

    $user = Invoke-External 'gh' @('api', 'user', '--jq', '.login')
    if ($user.ExitCode -eq 0 -and $user.Output -eq $Owner) {
        Add-Result PASS 'GitHub API' "api.github.com responds as $($user.Output)"
    } else {
        Add-Result FAIL 'GitHub API' 'could not confirm the user via gh api user'
    }

    $repoCheck = Invoke-External 'gh' @('api', "repos/$Owner/$Repo")
    if ($repoCheck.ExitCode -eq 0) {
        Add-Result FAIL 'Target repository' "$Owner/$Repo already exists; creation is not needed/blocked"
    } elseif ($repoCheck.Output -match '404|Not Found') {
        Add-Result PASS 'Target repository' "$Owner/$Repo does not exist; the name is available"
    } else {
        Add-Result FAIL 'Target repository' 'availability could not be verified (not a 404); check network/token'
    }

    $cred = "protocol=https`nhost=github.com`n`n" | & gh auth git-credential get 2>$null
    $credText = ($cred -join "`n")
    if ($LASTEXITCODE -eq 0 -and $credText -match '(?m)^username=.+$' -and $credText -match '(?m)^password=.+$') {
        Add-Result PASS 'gh credential backend' 'gh auth git-credential returns username/password (secret not printed)'
    } else {
        Add-Result FAIL 'gh credential backend' 'gh auth git-credential returned no credentials'
    }
}

# --- Git, local repository, network -----------------------------------------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Add-Result FAIL 'Git' 'git was not found in PATH'
} else {
    $gitVersion = (& git --version)
    Add-Result PASS 'Git' $gitVersion

    $name = (& git config --get user.name 2>$null)
    $email = (& git config --get user.email 2>$null)
    if ($name -and $email) {
        Add-Result PASS 'Git identity' "$name <$email>"
    } else {
        Add-Result FAIL 'Git identity' 'user.name/user.email is not configured'
    }

    $inRepo = Invoke-External 'git' @('rev-parse', '--is-inside-work-tree')
    if ($inRepo.ExitCode -ne 0) {
        Add-Result FAIL 'Local git' 'the directory is not a git repository; run git init -b main'
    } else {
        $branch = (& git branch --show-current)
        if ($branch -eq 'main') {
            Add-Result PASS 'Local branch' 'main'
        } else {
            Add-Result FAIL 'Local branch' "expected main, active '$branch'"
        }
        $dirty = (& git status --porcelain)
        if (-not $dirty) {
            Add-Result PASS 'Working tree' 'clean'
        } else {
            Add-Result WARN 'Working tree' 'uncommitted changes; commit before creating the repository'
        }
        $origin = Invoke-External 'git' @('remote', 'get-url', 'origin')
        if ($origin.ExitCode -eq 0) {
            Add-Result WARN 'Remote origin' "already configured: $($origin.Output)"
        } else {
            Add-Result PASS 'Remote origin' 'not configured yet (the creation script adds it)'
        }
        $sslBackend = (& git config --local --get http.sslBackend 2>$null)
        if ($sslBackend -eq 'openssl') {
            Add-Result PASS 'Git TLS backend' 'local: openssl (works around schannel failure in this environment)'
        } else {
            Add-Result WARN 'Git TLS backend' 'local openssl is not configured; HTTPS via schannel fails in this environment'
        }
        $helper = (& git config --local --get 'credential.https://github.com.helper' 2>$null)
        if ($helper -and $helper -match 'gh auth git-credential') {
            Add-Result PASS 'Git credential helper' 'local: gh auth git-credential'
        } else {
            Add-Result WARN 'Git credential helper' 'local helper is not configured; use gh auth setup-git or repo-local helper'
        }
    }

    $probe = Invoke-External 'git' @('-c', 'http.sslBackend=openssl', 'ls-remote', "https://github.com/$Owner/Parser-SvitloSk-2.git", 'HEAD')
    if ($probe.ExitCode -eq 0 -and $probe.Output -match '^[0-9a-f]{40}\s+HEAD') {
        Add-Result PASS 'GitHub HTTPS (git)' 'OpenSSL backend: ls-remote to Parser-SvitloSk-2 succeeded'
    } else {
        Add-Result FAIL 'GitHub HTTPS (git)' 'could not reach GitHub via git/OpenSSL'
    }
}

# --- Repository content -----------------------------------------------------
$required = @(
    'README.md', 'SPECIFICATION.md', 'LICENSE', 'LICENSE-DATA', 'NOTICE', 'SOURCES.md',
    'CHANGELOG.md', 'CONTRIBUTING.md', 'SECURITY.md', 'SUPPORT.md', 'CODE_OF_CONDUCT.md',
    'docs/README.md', 'docs/00-TZ-Archive-SvitloSk.md', 'docs/01-scope-and-glossary.md',
    'docs/02-data-contract.md', 'docs/03-metrics.md', 'docs/04-ingestion-and-operations.md',
    'docs/05-pwa-integration.md', 'docs/06-quality-and-acceptance.md',
    'docs/07-github-readiness.md',
    'docs/adr/README.md', 'schemas/archive-month-1.0.schema.json', 'schemas/index-1.0.schema.json',
    'examples/2026-11.synthetic.json', 'examples/2026-12.draft.synthetic.json',
    'examples/index.synthetic.json', '.github/repository-metadata.json',
    '.github/CODEOWNERS', 'scripts/github/Test-ArchiveRepoReadiness.ps1',
    'scripts/github/New-ArchiveRepository.ps1'
)
$missing = @($required | Where-Object { -not (Test-Path -LiteralPath $_) })
if ($missing.Count -eq 0) {
    Add-Result PASS 'Required files' "$($required.Count) files present"
} else {
    Add-Result FAIL 'Required files' ("missing: " + ($missing -join ', '))
}

$jsonDirs = @('.github', 'schemas', 'examples', 'docs', 'scripts') | Where-Object { Test-Path -LiteralPath $_ }
$jsonFiles = @(Get-ChildItem -LiteralPath $jsonDirs -Recurse -File -Filter '*.json') + @(Get-ChildItem -LiteralPath '.' -File -Filter '*.json')
$badJson = @()
foreach ($file in $jsonFiles) {
    try { $null = Get-Content -LiteralPath $file.FullName -Raw -Encoding utf8 | ConvertFrom-Json }
    catch { $badJson += $file.FullName.Substring($root.Length + 1) }
}
if ($badJson.Count -eq 0) {
    Add-Result PASS 'JSON files' "$($jsonFiles.Count) files parse successfully"
} else {
    Add-Result FAIL 'JSON files' ("invalid: " + ($badJson -join ', '))
}

if ((Test-Path 'LICENSE') -and (Select-String -Path 'LICENSE' -Pattern 'MIT License' -Quiet) -and
    (Test-Path 'LICENSE-DATA') -and (Select-String -Path 'LICENSE-DATA' -Pattern 'CC BY 4.0' -Quiet)) {
    Add-Result PASS 'Licenses' 'MIT (code) + CC BY 4.0 (data); Q9 recorded'
} else {
    Add-Result FAIL 'Licenses' 'missing or not matching MIT / CC BY 4.0'
}

# --- Report -----------------------------------------------------------------
$script:checks | Format-Table -AutoSize Status, Check, Detail | Out-String -Width 220 | Write-Host
$failCount = @($script:checks | Where-Object Status -eq 'FAIL').Count
$warnCount = @($script:checks | Where-Object Status -eq 'WARN').Count
if ($failCount -eq 0) {
    Write-Host "READINESS: GO - $($script:checks.Count) checks, $warnCount warnings, 0 blockers." -ForegroundColor Green
    exit 0
} else {
    Write-Host "READINESS: NO-GO - $failCount blockers, $warnCount warnings." -ForegroundColor Red
    exit 1
}
