#requires -Version 5.1
<#
.SYNOPSIS
  Creates the public ATomchuk/Archive-SvitloSk repository, publishes main,
  creates a bootstrap data branch and enables GitHub Pages.

.DESCRIPTION
  Dry-run by default: prints the plan and changes nothing on GitHub.
  With -Execute it creates the repository and publishes content.
  Run the read-only preflight first:
    powershell -ExecutionPolicy Bypass -File scripts/github/Test-ArchiveRepoReadiness.ps1

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1
  powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1 -Execute
#>
[CmdletBinding()]
param(
    [switch]$Execute,
    [switch]$SkipDataBranch,
    [switch]$SkipPages
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $root

$meta = Get-Content -LiteralPath '.github/repository-metadata.json' -Raw -Encoding utf8 | ConvertFrom-Json
$Owner = [string]$meta.owner
$Repo  = [string]$meta.name
$Full  = "$Owner/$Repo"
$WebUrl = "https://github.com/$Full.git"
$PagesBase = [string]$meta.homepage_planned
$topics = @($meta.topics | ForEach-Object { [string]$_ })

function Fail([string]$Message) {
    Write-Host "ERROR: $Message" -ForegroundColor Red
    exit 1
}

function Write-Plan {
    Write-Host "PLAN: create $Full (dry-run; nothing is changed)" -ForegroundColor Cyan
    Write-Host "  1. gh repo create $Full --public --description '<description>' --disable-wiki"
    Write-Host "  2. gh repo edit: topics=$($topics.Count); issues=on; wiki/projects/discussions=off; squash=on; merge/rebase=off; delete-branch-on-merge=on"
    Write-Host "  3. add remote origin $WebUrl; local TLS backend=openssl; local gh credential helper"
    Write-Host "  4. git push -u origin main"
    if (-not $SkipDataBranch) {
        Write-Host "  5. create orphan branch data: .nojekyll, .gitattributes, data/README.md; push origin data"
    } else {
        Write-Host "  5. data branch skipped (-SkipDataBranch)"
    }
    if (-not $SkipPages -and -not $SkipDataBranch) {
        Write-Host "  6. enable GitHub Pages: source=data, path=/ (base $PagesBase)"
    } else {
        Write-Host "  6. GitHub Pages is not enabled by this run"
    }
    Write-Host ""
    Write-Host "Description (EN): $($meta.description)"
    Write-Host "Description (UK): $($meta.description_uk)"
    Write-Host "To execute: powershell -ExecutionPolicy Bypass -File scripts/github/New-ArchiveRepository.ps1 -Execute"
}

if (-not $Execute) {
    Write-Plan
    exit 0
}

# --- Preflight --------------------------------------------------------------
$user = (& gh api user --jq '.login' 2>$null)
if ($LASTEXITCODE -ne 0 -or $user -ne $Owner) { Fail "gh is not authenticated as $Owner (or API is unavailable)." }

$previousErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    $existing = & gh api "repos/$Full" 2>&1 | Out-String
} finally {
    $ErrorActionPreference = $previousErrorAction
}
if ($LASTEXITCODE -eq 0) { Fail "Repository $Full already exists. This script never overwrites an existing repository." }
if ($existing -notmatch '404|Not Found') { Fail "Could not confirm that $Full is absent: $($existing.Trim())" }

$branch = (& git branch --show-current)
if ($branch -ne 'main') { Fail "Expected branch main, active branch is '$branch'." }
$dirty = (& git status --porcelain)
if ($dirty) { Fail 'Working tree is not clean. Commit changes before creating the repository.' }
foreach ($p in @('README.md', 'LICENSE', 'LICENSE-DATA', 'SPECIFICATION.md', 'docs/07-github-readiness.md', '.github/repository-metadata.json')) {
    if (-not (Test-Path -LiteralPath $p)) { Fail "Missing required file: $p" }
}
# From here on, native tools may legitimately exit non-zero (for example an
# absent remote or page). We check $LASTEXITCODE explicitly instead of letting
# Windows PowerShell turn stderr into a terminating error.
$ErrorActionPreference = 'Continue'

# --- 1. Create repository ---------------------------------------------------
Write-Host "1/6 Creating $Full ..." -ForegroundColor Cyan
& gh repo create $Full --public --description $meta.description --disable-wiki
if ($LASTEXITCODE -ne 0) { Fail 'gh repo create failed.' }

# --- 2. Repository settings -------------------------------------------------
Write-Host '2/6 Applying description, topics and features ...' -ForegroundColor Cyan
$editArgs = @(
    'repo', 'edit', $Full,
    '--description', $meta.description,
    '--enable-issues', '--enable-wiki=false', '--enable-projects=false', '--enable-discussions=false',
    '--enable-squash-merge', '--enable-merge-commit=false', '--enable-rebase-merge=false',
    '--delete-branch-on-merge'
)
foreach ($t in $topics) { $editArgs += @('--add-topic', $t) }
& gh @editArgs
if ($LASTEXITCODE -ne 0) { Fail 'gh repo edit failed; the repository exists, configure metadata manually.' }

# --- 3. Remote and local HTTPS configuration --------------------------------
Write-Host '3/6 Configuring git remote and local HTTPS ...' -ForegroundColor Cyan
$origin = & git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0) {
    & git remote add origin $WebUrl
    if ($LASTEXITCODE -ne 0) { Fail 'Could not add remote origin.' }
} elseif ($origin -ne $WebUrl -and $origin -ne "https://github.com/$Full") {
    Fail "origin points to a different URL: $origin"
}
& git config --local http.sslBackend openssl
& git config --local credential.helper ''
& git config --local --replace-all 'credential.https://github.com.helper' '!gh auth git-credential'

# --- 4. Push main -----------------------------------------------------------
Write-Host '4/6 Publishing main ...' -ForegroundColor Cyan
& git push -u origin main
if ($LASTEXITCODE -ne 0) {
    Fail 'git push main failed. If this is a sandbox restriction, rerun outside the sandbox or allow access. The repository already exists; do not run the script again - push manually and continue with docs/07.'
}
& gh repo edit $Full --default-branch main | Out-Null

# --- 5. Bootstrap data branch ------------------------------------------------
if (-not $SkipDataBranch) {
    $remoteData = (& git ls-remote --heads origin data 2>$null)
    if ($LASTEXITCODE -eq 0 -and $remoteData) {
        Write-Host '5/6 data branch already exists - skipped.' -ForegroundColor Yellow
    } else {
        Write-Host '5/6 Creating bootstrap data branch ...' -ForegroundColor Cyan
        $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("archive-data-bootstrap-" + [guid]::NewGuid().ToString('N'))
        & git worktree add --detach $tmp
        if ($LASTEXITCODE -ne 0) { Fail 'Could not create a temporary worktree for data.' }
        $oldLocation = Get-Location
        try {
            Set-Location $tmp
            & git checkout --orphan data-bootstrap 2>$null
            & git rm -rf --cached . 2>$null | Out-Null
            Get-ChildItem -LiteralPath $tmp -Force | Where-Object { $_.Name -ne '.git' } | Remove-Item -Recurse -Force
            Copy-Item -LiteralPath (Join-Path $root '.gitattributes') -Destination (Join-Path $tmp '.gitattributes')
            $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
            [System.IO.File]::WriteAllText((Join-Path $tmp '.nojekyll'), '', $utf8NoBom)
            New-Item -ItemType Directory -Path (Join-Path $tmp 'data') -Force | Out-Null
            $dataReadme = @'
# Archive-SvitloSk - data branch

This branch contains **generated archive data only**. Do not edit it manually;
the nightly pipeline is the only writer.

- `data/index.json` - list of published months with SHA-256 (PWA entry point).
- `data/months/YYYY-MM.json` - monthly archive (`archive-month` 1.0 contract).
- `data/status/nightly.json` - operational status of the latest build.

Public base URL: https://atomchuk.github.io/Archive-SvitloSk/data/

Code, schemas and documentation live on `main`. Code is MIT; derived data is
CC BY 4.0. Primary source: JSC "Khmelnytskoblenergo" (hoe.com.ua); upstream
processing: Parser-SvitloSk-2.

Bootstrap placeholder until the first data publication: `data/index.json` will
appear after the first successful pipeline run.
'@
            [System.IO.File]::WriteAllText((Join-Path $tmp 'data/README.md'), (($dataReadme -replace "`r`n", "`n") + "`n"), $utf8NoBom)
            & git add .nojekyll .gitattributes data/README.md
            & git commit -m 'data: bootstrap data branch and Pages'
            if ($LASTEXITCODE -ne 0) { Fail 'Could not create the bootstrap data commit.' }
            & git push origin HEAD:refs/heads/data
            if ($LASTEXITCODE -ne 0) { Fail 'Could not push data. main is already published; create data manually per docs/07.' }
        } finally {
            Set-Location $oldLocation
            & git worktree remove --force $tmp 2>$null
            & git branch -D data-bootstrap 2>$null | Out-Null
        }
    }
}

# --- 6. GitHub Pages --------------------------------------------------------
if (-not $SkipPages -and -not $SkipDataBranch) {
    Write-Host '6/6 Enabling GitHub Pages (data /) ...' -ForegroundColor Cyan
    $pagesBody = @{ source = @{ branch = 'data'; path = '/' } } | ConvertTo-Json -Depth 4 -Compress
    $existingPages = & gh api "repos/$Full/pages" 2>$null
    if ($LASTEXITCODE -eq 0) {
        $pagesBody | & gh api --method PUT "repos/$Full/pages" --input - | Out-Null
    } else {
        $pagesBody | & gh api --method POST "repos/$Full/pages" --input - | Out-Null
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'WARN: Could not enable GitHub Pages automatically. Use Settings > Pages: source = Deploy from a branch, branch = data, / (root).' -ForegroundColor Yellow
    }
}

Write-Host ''
Write-Host "DONE: https://github.com/$Full" -ForegroundColor Green
if (-not $SkipPages -and -not $SkipDataBranch) { Write-Host "Pages (after the first deploy): $PagesBase" }
Write-Host "Verify: gh repo view $Full --web; gh api repos/$Full/pages"
