param([string]$Destination, [string[]]$Projects)
$ErrorActionPreference = 'Stop'
if (Get-Process -Name 'Cursor' -ErrorAction SilentlyContinue) { throw 'Quit Cursor completely before exporting.' }
if (!$Destination) { $Destination = Read-Host 'New backup folder (e.g. E:\CursorMigration)' }
$Destination = [IO.Path]::GetFullPath($Destination.Trim('"'))
if (Test-Path -LiteralPath $Destination) { throw 'Choose a NEW backup folder.' }
if (!$Projects) {
    $Projects = @()
    while ($true) {
        $p = Read-Host 'Full project folder path (blank when done)'
        if (!$p) { break }
        $Projects += $p.Trim('"')
    }
}
if (!$Projects.Count) { throw 'No projects selected.' }
function Copy-Tree($source,$target) {
    if (!(Test-Path -LiteralPath $source -PathType Container)) { return }
    & robocopy $source $target /E /XJ /SL /R:1 /W:1 /COPY:DAT /DCOPY:DAT /NP /NFL /NDL
    if ($LASTEXITCODE -ge 8) { throw "Robocopy failed: $source ($LASTEXITCODE)" }
}
$entries = @(); $i=0
foreach ($p in $Projects) {
    $full = (Get-Item -LiteralPath $p).FullName
    if (!(Test-Path -LiteralPath $full -PathType Container)) { throw "Not a folder: $full" }
    if (($Destination+'\').StartsWith($full.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Backup cannot be inside a project.' }
    $i++; $entries += [pscustomobject]@{ windows=$full; name=(Split-Path $full -Leaf); backup=('Projects\'+$i) }
}
foreach ($source in @("$env:APPDATA\Cursor\User", "$env:USERPROFILE\.cursor")) {
    if (($Destination+'\').StartsWith($source.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Backup cannot be inside Cursor storage.' }
}
if (!(Test-Path "$env:APPDATA\Cursor\User")) { throw 'Cursor User data not found.' }
New-Item -ItemType Directory -Path $Destination | Out-Null
Copy-Tree "$env:APPDATA\Cursor\User" "$Destination\User"
Copy-Tree "$env:USERPROFILE\.cursor" "$Destination\CursorHome"
foreach ($entry in $entries) { Copy-Tree $entry.windows (Join-Path $Destination $entry.backup) }
@{ projects=@($entries); windowsHome=$env:USERPROFILE } | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 "$Destination\manifest.json"
Write-Host "Backup complete: $Destination. Keep the original Windows data."
