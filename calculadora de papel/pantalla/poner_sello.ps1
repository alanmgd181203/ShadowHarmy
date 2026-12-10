# Clava el anillo en el escritorio de esta computadora. Se abre una vez.
$ErrorActionPreference = "Stop"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$casa = Split-Path -Parent $aqui
$abrir = Join-Path $aqui "abrir.py"
$icono = Join-Path $aqui "icono.ico"

$py = $null
foreach ($nombre in @("pyw.exe", "pythonw.exe", "py.exe", "python.exe")) {
    $cmd = Get-Command $nombre -ErrorAction SilentlyContinue
    if ($cmd) { $py = $cmd; break }
}

Add-Type -AssemblyName System.Windows.Forms
if (-not $py) {
    [System.Windows.Forms.MessageBox]::Show("En esta computadora falta Python. El sello no puede despertar la casa.")
    exit 1
}
if (-not (Test-Path $abrir) -or -not (Test-Path $icono)) {
    [System.Windows.Forms.MessageBox]::Show("El sello no encuentra la casa. Tiene que estar junto a ella.")
    exit 1
}

$escritorio = [Environment]::GetFolderPath("Desktop")
$destino = Join-Path $escritorio "Casa de papel.lnk"
$sello = (New-Object -ComObject WScript.Shell).CreateShortcut($destino)
$sello.TargetPath = $py.Source
if ($py.Name -like "py*") {
    $sello.Arguments = "-3 `"$abrir`""
} else {
    $sello.Arguments = "`"$abrir`""
}
$sello.WorkingDirectory = $casa
$sello.IconLocation = "$icono,0"
$sello.WindowStyle = 7
$sello.Description = "Abre la casa de papel"
$sello.Save()

[System.Windows.Forms.MessageBox]::Show("El anillo ya está en el escritorio. Un doble clic abre la casa.")
