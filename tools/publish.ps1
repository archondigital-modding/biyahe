# Uploads Biyahe to Paradox Mods with the game's own uploader, ModPublisher. Settings: Mod/Properties/PublishConfiguration.xml.
# It uses the Paradox account that you last signed in to in the game, and never asks for a password.
#
#   publish.ps1 -Folder <Biyahe>                       checks the package; uploads nothing
#   publish.ps1 -Folder <Biyahe> -Command Publish      the first upload; writes the new number into the settings
#   publish.ps1 -Folder <Biyahe> -Command NewVersion   a new version; first raise ModVersion and write a ChangeLog
#   publish.ps1 -Command Update                        only the page: text, pictures, who can see it
#
# <Biyahe> is the whole mod folder: Biyahe.dll, layouts, fonts, icons and Models. tools/pack.py puts it together.
param([string]$Folder = "", [ValidateSet("Check", "Publish", "NewVersion", "Update")][string]$Command = "Check")
$ErrorActionPreference = "Stop"
$root = Join-Path (Split-Path -Parent $PSScriptRoot) "Mod"
$config = Join-Path $root "Properties/PublishConfiguration.xml"
[xml]$xml = Get-Content -Raw -Encoding UTF8 -LiteralPath $config
$p = $xml.Publish
$id = "$($p.ModId.Value)".Trim(); $access = "$($p.AccessLevel.Value)"; $problems = @()

if ($access -cnotin @("Private", "Unlisted", "Public")) { $problems += "AccessLevel must be Private, Unlisted or Public, not '$access'." }
if ($Command -eq "Publish" -and $id) { $problems += "It has number $id already. Use NewVersion or Update, or there will be two of them." }
if ($Command -in @("NewVersion", "Update") -and -not $id) { $problems += "ModId is empty. The first upload is 'Publish'." }
foreach ($picture in @($p.Thumbnail.Value) + @($p.Screenshot | ForEach-Object { $_.Value })) {
    if (-not $picture) { continue }
    $file = Join-Path $root $picture
    if (-not (Test-Path -LiteralPath $file)) { $problems += "Picture is missing: $picture" }
    elseif ((Get-Item -LiteralPath $file).Length -gt 2MB) { $problems += "Picture is over 2 MB: $picture" }
}
if ($Command -ne "Update") {
    $dll = if ($Folder) { Join-Path $Folder "Biyahe.dll" } else { "" }
    if (-not $dll -or -not (Test-Path -LiteralPath $dll -PathType Leaf)) { $problems += "Give the packed mod: -Folder <the folder with Biyahe.dll>" }
    else {
        $built = [Diagnostics.FileVersionInfo]::GetVersionInfo((Resolve-Path -LiteralPath $dll).ProviderPath).ProductVersion -replace '\+.*$', ''
        if ($built -ne $p.ModVersion.Value) { $problems += "Biyahe.dll is version $built, the settings say $($p.ModVersion.Value)." }
        # 8 vehicles in three detail levels and 64 number plates
        $models = @(Get-ChildItem -LiteralPath $Folder -Recurse -Filter "BYH*.Geometry").Count
        if ($models -ne 88) { $problems += "$models models in the package, 88 expected." }
        foreach ($part in "layouts", "fonts", "icons") { if (-not (Test-Path -LiteralPath (Join-Path $Folder $part))) { $problems += "Missing: $part" } }
        $extra = @(Get-ChildItem -LiteralPath $Folder -Recurse -Filter "*.dll" | Where-Object { $_.Name -ne "Biyahe.dll" })
        if ($extra) { $problems += "Does not belong in it: $($extra.Name -join ', ')" }
    }
}
if ($problems) { $problems | ForEach-Object { Write-Host "STOP: $_" -ForegroundColor Red }; exit 1 }
Write-Host "$($p.DisplayName.Value) $($p.ModVersion.Value), $access, $(@($p.Screenshot | Where-Object { $_.Value }).Count) screenshots"
if ($Command -eq "Check") { Write-Host "All good. Nothing was uploaded."; exit 0 }

$publisher = $env:CSII_MODPUBLISHERPATH
if (-not $publisher) { $publisher = [Environment]::GetEnvironmentVariable('CSII_MODPUBLISHERPATH', 'User') }
if (-not $publisher -or -not (Test-Path -LiteralPath $publisher)) { Write-Host "STOP: ModPublisher was not found. In the game, open Options > Modding and install the toolchain, then open a new window and try again." -ForegroundColor Red; exit 1 }
$content = if ($Folder) { (Resolve-Path -LiteralPath $Folder).ProviderPath } else { (New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ("Biyahe-" + [Guid]::NewGuid().ToString("N")))).FullName }
Push-Location -LiteralPath $root   # the pictures are given from here
try { $out = & $publisher $Command $config -c $content -v 2>&1 | ForEach-Object { "$_" }; $code = $LASTEXITCODE } finally { Pop-Location }
$out | ForEach-Object { Write-Host $_ }
$found = $out | Select-String -Pattern 'Mod published with Id=(\d+)' | Select-Object -Last 1
if ($Command -eq "Publish" -and $found) {
    $id = $found.Matches[0].Groups[1].Value
    $text = [IO.File]::ReadAllText($config) -replace '<ModId Value="" />', "<ModId Value=`"$id`" />"
    [IO.File]::WriteAllText($config, $text, (New-Object Text.UTF8Encoding $false))
    Write-Host "Number $id is now in PublishConfiguration.xml: commit it." -ForegroundColor Green
}
exit $code
