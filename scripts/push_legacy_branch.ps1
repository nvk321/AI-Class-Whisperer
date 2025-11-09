param(
    [string]$Remote = "",
    [string]$BranchName = "legacy-branch"
)

function ExitWithError([string]$msg) {
    Write-Error $msg
    exit 1
}

# Ensure git is available
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    ExitWithError "git is not available in PATH. Install git and retry."
}

Push-Location (Get-Location)
try {
    # Optionally add remote if provided and origin is missing
    if ($Remote -ne "") {
        try {
            git remote get-url origin >$null 2>&1
        } catch {
            git remote add origin $Remote
            Write-Output "Added remote origin $Remote"
        }
    }

    $current = git rev-parse --abbrev-ref HEAD
    Write-Output "Current branch: $current"

    # Create and switch to the legacy branch
    git checkout -b $BranchName

    # If there are changes, stage and commit
    $status = git status --porcelain
    if ($status) {
        git add -A
        git commit -m "chore: add project snapshot as legacy branch"
    } else {
        Write-Output "No staged changes to commit."
    }

    Write-Output "Pushing branch $BranchName to origin (upstream)"
    git push -u origin $BranchName

    Write-Output "Done. If push fails, ensure you have permission and the remote exists."
} finally {
    Pop-Location
}
