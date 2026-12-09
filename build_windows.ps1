$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot

try {
    $python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

    if (-not (Test-Path $python)) {
        throw "Virtual environment not found."
    }

    $buildArguments = @(
        "-m"
        "PyInstaller"
        "--noconfirm"
        "--clean"
        "--onedir"
        "--windowed"
        "--noupx"
        "--name"
        "ManOverboardDetection"
        "--add-data"
        "models/object_detection_nanodet_2022nov.onnx:models"
        "--add-data"
        "models/LICENSE.txt:models"
        "--add-data"
        "models/README.md:models"
        "main.py"
    )

    & $python @buildArguments

    if ($LASTEXITCODE -ne 0) {
        throw "Application build failed."
    }

    $executable = Join-Path $PSScriptRoot `
        "dist\ManOverboardDetection\ManOverboardDetection.exe"

    if (-not (Test-Path $executable)) {
        throw "Expected executable was not found."
    }

    Write-Host ""
    Write-Host "Build completed successfully." -ForegroundColor Green
    Write-Host "Executable: $executable"
}
finally {
    Pop-Location
}