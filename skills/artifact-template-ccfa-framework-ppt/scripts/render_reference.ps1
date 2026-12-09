param(
    [Parameter(Mandatory=$true)][string]$InputPath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [int]$WidthPixels = 2400
)
$ErrorActionPreference = 'Stop'
if ($WidthPixels -lt 800 -or $WidthPixels -gt 8000) { throw 'WidthPixels must be between 800 and 8000' }
$source = (Resolve-Path -LiteralPath $InputPath).Path
if ([IO.Path]::GetExtension($source) -ne '.pptx') { throw 'Input must be a PPTX file' }
$destination = [IO.Path]::GetFullPath($OutputDirectory)
if ((Test-Path -LiteralPath $destination) -and (Get-ChildItem -LiteralPath $destination -Force | Select-Object -First 1)) {
    throw 'Use a new or empty output directory'
}
New-Item -ItemType Directory -Path $destination -Force | Out-Null
$sourceHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
$renderCopy = Join-Path $destination ('render-source-' + [guid]::NewGuid().ToString('N') + '.pptx')
Copy-Item -LiteralPath $source -Destination $renderCopy
$app = $null
$deck = $null
try {
    $app = New-Object -ComObject PowerPoint.Application
    $deck = $app.Presentations.Open($renderCopy, -1, 0, 0)
    $canvasWidth = $deck.PageSetup.SlideWidth
    $canvasHeight = $deck.PageSetup.SlideHeight
    $heightPixels = [int][Math]::Round($WidthPixels * $canvasHeight / $canvasWidth)
    $measurements = @()
    for ($i=1; $i -le $deck.Slides.Count; $i++) {
        $s = $deck.Slides.Item($i)
        $s.Export((Join-Path $destination ('slide-' + $i + '.png')), 'PNG', $WidthPixels, $heightPixels)
        if ($s.Shapes.Count -eq 0) { continue }
        $range = $s.Shapes.Range()
        $range.Export((Join-Path $destination ('content-' + $i + '.png')), 2, $WidthPixels, $heightPixels)
        $measurements += [pscustomobject]@{slide=$i; leftPt=$range.Left; topPt=$range.Top; widthPt=$range.Width; heightPt=$range.Height; ratio=$range.Width/$range.Height}
    }
    [pscustomobject]@{canvasWidthPt=$canvasWidth; canvasHeightPt=$canvasHeight; sourceSha256=$sourceHash; slides=$measurements} |
        ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $destination 'render-report.json') -Encoding utf8
    Write-Output ('Rendered ' + $deck.Slides.Count + ' slides')
} finally {
    if ($null -ne $deck) {
        $deck.Close()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($deck) | Out-Null
    }
    if ($null -ne $app) { [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null }
    if (Test-Path -LiteralPath $renderCopy) { Remove-Item -LiteralPath $renderCopy }
}
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $sourceHash) { throw 'Source checksum changed' }
