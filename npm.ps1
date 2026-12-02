param(
    [string]$action = "",
    [string]$script = ""
)

if ($action -eq "run" -and $script -eq "test") {
    python test_app.py
} else {
    Write-Host "Starting Flask Development Server..." -ForegroundColor Cyan
    python app.py
}
