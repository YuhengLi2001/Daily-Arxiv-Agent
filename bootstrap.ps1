$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$altVenvPython = Join-Path $root ".venv\bin\python.exe"
$venvDir = Join-Path $root ".venv"
$mirrorUrl = "https://pypi.tuna.tsinghua.edu.cn/simple"

if (-not (Test-Path $venvPython) -and -not (Test-Path $altVenvPython)) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        & py -3.11 -m venv $venvDir
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create venv with Python 3.11."
        }
    }
    else {
        python -m venv $venvDir
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create venv with default python."
        }
    }
}

if (-not (Test-Path $venvPython) -and (Test-Path $altVenvPython)) {
    $venvPython = $altVenvPython
}

$env:PYTHONPATH = $root
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"

& $venvPython -m pip install --upgrade pip -i $mirrorUrl --trusted-host pypi.tuna.tsinghua.edu.cn
if ($LASTEXITCODE -ne 0) {
    throw "Failed to upgrade pip."
}

& $venvPython -m pip install -r (Join-Path $root "requirements.txt") -i $mirrorUrl --trusted-host pypi.tuna.tsinghua.edu.cn
if ($LASTEXITCODE -ne 0) {
    throw "Failed to install requirements."
}

& $venvPython (Join-Path $root "scripts\download_llamafactory.py")
if ($LASTEXITCODE -ne 0) {
    throw "Failed to download LLaMA-Factory."
}

Write-Host "Bootstrap finished."
