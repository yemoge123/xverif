param(
    [Parameter(Mandatory)][string]$Runtime,
    [Parameter(Mandatory)][string]$Python,
    [string]$Wheelhouse,
    [ValidateSet('install','smoke')][string]$Mode = 'install'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$Runtime = [IO.Path]::GetFullPath($Runtime)
$env:TMP = Join-Path $Runtime 'tmp'
$env:TEMP = $env:TMP
$env:MPLCONFIGDIR = Join-Path $Runtime 'mpl'
$env:MPLBACKEND = 'Agg'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PIP_CONFIG_FILE = 'NUL'
$cache = Join-Path $Runtime 'pip-cache'
New-Item -Force -ItemType Directory $env:TMP,$env:MPLCONFIGDIR,$cache | Out-Null
$lock = Join-Path $PSScriptRoot 'requirements-win-amd64-cp311.lock'
$venv = Join-Path $Runtime 'venv'
$venvPython = Join-Path $venv 'Scripts\python.exe'
$marker = Join-Path $venv '.ams-lock'
$hash = (Get-FileHash -LiteralPath $lock -Algorithm SHA256).Hash
& $Python -c 'import sys,sysconfig; assert sys.version_info[:2] == (3, 11) and sysconfig.get_platform() == "win-amd64"'
if ($Mode -eq 'install') {
    if (!(Test-Path -LiteralPath $venvPython)) { & $Python -m venv $venv }
    if ((Test-Path -LiteralPath $marker) -and (Get-Content -LiteralPath $marker -Raw).Trim() -ne $hash) {
        throw 'Lock changed. Use a new dedicated runtime.'
    }
    if (!(Test-Path -LiteralPath $marker)) {
        $source = @('--index-url','https://pypi.org/simple')
        if ($Wheelhouse) { $source = @('--no-index','--find-links',$Wheelhouse) }
        & $venvPython -m pip --isolated --disable-pip-version-check --cache-dir $cache install @source --only-binary=:all: --require-hashes --no-compile --force-reinstall -r $lock
        & $venvPython -m pip check
        & $venvPython "$PSScriptRoot/verify_env.py" $lock
        Set-Content -LiteralPath $marker -Value $hash -Encoding ascii
    }
}
if (!(Test-Path -LiteralPath $marker) -or (Get-Content -LiteralPath $marker -Raw).Trim() -ne $hash) { throw 'Run install with a matching lock first.' }
& $venvPython -m pip check
& $venvPython "$PSScriptRoot/verify_env.py" $lock
& $venvPython -m coverage --version
$env:AMS_PROFILE = 'python'
& $venvPython -m pytest -c "$PSScriptRoot/pytest.ini" "$PSScriptRoot/tests"
