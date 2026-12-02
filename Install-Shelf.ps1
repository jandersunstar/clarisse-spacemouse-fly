param(
    [string]$Profile = (Join-Path $env:APPDATA 'Isotropix/Clarisse/5.0')
)
$ErrorActionPreference = 'Stop'

function Install-DriverProfile {
    $userConfig = Join-Path $env:APPDATA '3Dconnexion/3DxWare/Cfg'
    $systemConfig = Join-Path $env:ProgramData '3Dconnexion/3DxWare/Cfg'
    $vendorConfig = Join-Path $env:ProgramFiles '3Dconnexion/3DxWare/3DxWinCore/Cfg'
    $name = 'clarisse-KMJ.xml'
    foreach ($directory in @($userConfig, $systemConfig, $vendorConfig)) {
        if (-not (Test-Path -LiteralPath $directory -PathType Container)) { continue }
        foreach ($file in Get-ChildItem -LiteralPath $directory -File -Filter '*.xml') {
            $matchesClarisse = $file.Name -in @($name, 'clarisse.xml')
            if (-not $matchesClarisse) {
                try { $xml = [xml][IO.File]::ReadAllText($file.FullName) }
                catch [System.Management.Automation.RuntimeException] { continue }
                foreach ($signature in $xml.SelectNodes('/AppCfg/AppInfo/Signature/ExecutableName')) {
                    $executable = $signature.InnerText.Trim()
                    try {
                        $matchesExecutable = $executable -and [regex]::IsMatch(
                            'clarisse.exe', $executable, 'IgnoreCase', [TimeSpan]::FromMilliseconds(100)
                        )
                    } catch {
                        $matchesExecutable = $false
                    }
                    if ($matchesExecutable) {
                        $matchesClarisse = $true
                        break
                    }
                }
            }
            if ($matchesClarisse) {
                Write-Output "Existing 3DxWare profile kept: $($file.FullName)"
                return
            }
        }
    }

    [IO.Directory]::CreateDirectory($userConfig) | Out-Null
    $destination = Join-Path $userConfig $name
    try {
        [IO.File]::Copy((Join-Path $PSScriptRoot $name), $destination, $false)
    } catch [IO.IOException] {
        if (-not (Test-Path -LiteralPath $destination -PathType Leaf)) { throw }
        Write-Output "Existing 3DxWare profile kept: $destination"
        return
    }
    Write-Output "3DxWare profile installed: $destination"
    Write-Output 'If 3DxWare is running, use Stop 3DxWare and Start 3DxWare to load the new profile.'
}

if (Get-Process -Name clarisse -ErrorAction SilentlyContinue) {
    throw 'Close all Clarisse windows before installing the Shelf button.'
}
$Profile = (Get-Item -LiteralPath $Profile).FullName
$shelf = Join-Path $Profile 'shelf.cfg'
if (-not (Test-Path -LiteralPath $shelf -PathType Leaf)) {
    throw 'Clarisse shelf.cfg was not found. Open and close Clarisse once, or add the button manually.'
}
$bytes = [IO.File]::ReadAllBytes($shelf)
# Latin-1 maps each byte to one character, preserving existing shelf labels.
$encoding = [Text.Encoding]::GetEncoding(28591)
$current = $encoding.GetString($bytes)
$target = Join-Path $Profile 'SpaceMouseFly'
$entry = (Join-Path $target 'shelf_toggle.py').Replace('\','/')
$oldEntry = (Join-Path $target 'shelf_speed.py').Replace('\','/')
if ($entry -match '[^\x20-\x7e]|"') { throw 'Use manual installation for this profile path.' }
$label = 'title "SpaceMouse Fly"'
$script = 'script_filename "' + $entry + '"'
$iconPath = (Join-Path $target 'spacemouse-fly.png').Replace('\','/')
$icon = 'icon_filename "' + $iconPath + '"'
$oldLabel = 'title "SpaceMouse Speed"'
$oldScript = 'script_filename "' + $oldEntry + '"'
$itemPattern = '(?ms)^[ \t]*shelf_item[ \t]*\{.*?^[ \t]*\}'
$items = [regex]::Matches($current, $itemPattern)
$existing = @($items | Where-Object { $_.Value.Contains($label) })
if ($existing.Count -and ($existing.Count -ne 1 -or -not $existing[0].Value.Contains($script))) {
    throw 'The shelf already has a different SpaceMouse Fly button. Use the manual instructions.'
}
$revised = $current
$obsolete = @($items | Where-Object { $_.Value.Contains($oldLabel) -and $_.Value.Contains($oldScript) })
foreach ($item in ($obsolete | Sort-Object Index -Descending)) {
    $length = $item.Length
    $tail = $current.Substring($item.Index + $item.Length)
    if ($tail.StartsWith("`r`n")) { $length += 2 }
    elseif ($tail.StartsWith("`n")) { $length++ }
    $revised = $revised.Remove($item.Index, $length)
}
$nl = if ($revised.Contains("`r`n")) { "`r`n" } else { "`n" }
if (-not $existing.Count) {
    $slot = [regex]::Match($revised, '(?m)^(?<indent>[ \t]*)category[ \t]+"[^"\r\n]+"[ \t]*\{')
    if (-not $slot.Success) { throw 'Could not find a shelf category. Add the button manually.' }
    $i = $slot.Groups['indent'].Value + '    '
    $add = $nl + $i + 'shelf_item {' + $nl + $i + '    ' + $label +
           $nl + $i + '    ' + $script + $nl + $i + '    ' + $icon + $nl + $i + '}'
    $revised = $revised.Insert($slot.Index + $slot.Length, $add)
} else {
    $button = [regex]::Matches($revised, $itemPattern) | Where-Object { $_.Value.Contains($label) }
    if ($button.Value -notmatch '(?m)^[ \t]*(?:icon_filename|preset_icon)[ \t]+"[^"]+') {
        $blank = [regex]::Match($button.Value, '(?m)^[ \t]*icon_filename[ \t]+(?<path>"")')
        if ($blank.Success) {
            $offset = $button.Index + $blank.Groups['path'].Index
            $revised = $revised.Remove($offset, 2).Insert($offset, '"' + $iconPath + '"')
        } else {
            $line = [regex]::Match($button.Value, '(?m)^(?<indent>[ \t]*)' + [regex]::Escape($script))
            $indent = $line.Groups['indent'].Value
            $revised = $revised.Insert($button.Index + $line.Index + $line.Length, $nl + $indent + $icon)
        }
    }
}

$null = [xml][IO.File]::ReadAllText((Join-Path $PSScriptRoot 'clarisse-KMJ.xml'))
$files = @('clarisse_spacemouse_fly.py', 'shelf_toggle.py', 'spacemouse-fly.png')
$previousHashes = @{
    'clarisse_spacemouse_fly.py' = @(
        'D49A1AA6D58BA36BF8848A7D9531C5103E57B4D93EB90626FEB5DC8B01C48178'
        '655D01E5D58A9B29DF3A9D02C8898167733A73D1ED3FE046C00AE4C839813B4B'
        '90909F2266D495ECB4D768E4BCD6E2D3B122467E3D1AC7C03D7D822D469A5F05'
    )
}
$upgrade = @{}
foreach ($name in $files) {
    $source = Join-Path $PSScriptRoot $name
    $destination = Join-Path $target $name
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Missing installer file: $source" }
    if (-not (Test-Path -LiteralPath $destination)) { continue }
    $existingHash = (Get-FileHash -LiteralPath $destination).Hash
    if ($existingHash -eq (Get-FileHash -LiteralPath $source).Hash) { continue }
    if ($existingHash -notin $previousHashes[$name]) {
        throw "An existing pilot file was customized: $destination. Use the manual instructions."
    }
    $upgrade[$name] = $existingHash
}

[IO.Directory]::CreateDirectory($target) | Out-Null
foreach ($name in $files) {
    $source = Join-Path $PSScriptRoot $name
    $destination = Join-Path $target $name
    if (-not (Test-Path -LiteralPath $destination)) {
        [IO.File]::Copy($source, $destination, $false)
    } elseif ($upgrade.ContainsKey($name)) {
        $suffix = [guid]::NewGuid().ToString('N')
        $pending = Join-Path $target "$name-$suffix.pending"
        $backup = Join-Path $target "$name-before-$suffix.bak"
        [IO.File]::Copy($source, $pending, $false)
        if ((Get-FileHash -LiteralPath $destination).Hash -ne $upgrade[$name]) {
            throw 'The installed pilot changed while preparing the update.'
        }
        [IO.File]::Replace($pending, $destination, $backup)
        Write-Output "Previous pilot backed up: $backup"
    }
}
if ($revised -cne $current) {
    $suffix = [guid]::NewGuid().ToString('N')
    $pending = Join-Path $Profile "shelf.spacemouse-$suffix.pending"
    $backup = Join-Path $Profile "shelf.before-spacemouse-$suffix.bak"
    [IO.File]::WriteAllBytes($pending, $encoding.GetBytes($revised))
    if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($shelf)) -ne [Convert]::ToBase64String($bytes)) {
        throw 'The shelf changed while preparing installation.'
    }
    [IO.File]::Replace($pending, $shelf, $backup)
    Write-Output "Shelf backup: $backup"
}
$retired = Join-Path $target 'shelf_speed.py'
if (Test-Path -LiteralPath $retired -PathType Leaf) {
    $knownSpeedScripts = @(
        '6E35F2AF8981CC662392C8CE30EFD7AA5D833394E839B0E774C6637A3E158064'
        'EFC10D686D63692FF9CC0F451C628DFB131031318066925468496D6AB8280D6A'
    )
    if ((Get-FileHash -LiteralPath $retired).Hash -in $knownSpeedScripts -and -not $revised.Contains($oldScript)) {
        $backup = Join-Path $target ("shelf_speed.py-retired-" + [guid]::NewGuid().ToString('N') + ".bak")
        [IO.File]::Move($retired, $backup)
        Write-Output "Retired Speed script backed up: $backup"
    }
}
Install-DriverProfile
Write-Output "SpaceMouse Fly installed: $target"

