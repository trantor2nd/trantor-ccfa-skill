param(
    [Parameter(Mandatory=$true)][string]$InputPath,
    [Parameter(Mandatory=$true)][string]$OutputJson,
    [int[]]$SlideNumbers=@(),
    [string[]]$ContentShapeNames=@(),
    [double]$PaperWidthMm=180
)
$ErrorActionPreference='Stop'
if ([double]::IsNaN($PaperWidthMm) -or [double]::IsInfinity($PaperWidthMm) -or $PaperWidthMm -le 0) {throw 'PaperWidthMm must be positive and finite'}
if ($ContentShapeNames.Count -gt 0 -and $SlideNumbers.Count -ne 1) {throw 'ContentShapeNames requires exactly one selected slide'}
$source=(Resolve-Path -LiteralPath $InputPath).Path
$out=[IO.Path]::GetFullPath($OutputJson)
if ($source -eq $out -or (Test-Path -LiteralPath $out)) {throw 'Choose a new output report path'}
$hash=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
$items=[Collections.Generic.List[object]]::new()
function Measure-Shape($shape,$trail) {
    if ($shape.Visible -ne -1) {return}
    $name=$trail+'/'+$shape.Name
    if ($shape.Type -eq 6) {
        for ($j=1; $j -le $shape.GroupItems.Count; $j++) {Measure-Shape $shape.GroupItems.Item($j) $name}
        return
    }
    if ($shape.Line.Visible -ne -1 -or $shape.Line.Weight -le 0) {return}
    $label=''
    if ($shape.HasTextFrame -eq -1 -and $shape.TextFrame.HasText -eq -1) {$label=$shape.TextFrame.TextRange.Text}
    $items.Add([pscustomobject]@{
        name=$shape.Name;path=$name;label=$label;connector=($shape.Connector -eq -1)
        line_pt=[double]$shape.Line.Weight
        begin_style=[int]$shape.Line.BeginArrowheadStyle;end_style=[int]$shape.Line.EndArrowheadStyle
        begin_width=[int]$shape.Line.BeginArrowheadWidth;begin_length=[int]$shape.Line.BeginArrowheadLength
        end_width=[int]$shape.Line.EndArrowheadWidth;end_length=[int]$shape.Line.EndArrowheadLength
    })
}
$app=$null
$deck=$null
try {
    $app=New-Object -ComObject PowerPoint.Application
    $deck=$app.Presentations.Open($source,-1,0,0)
    if ($SlideNumbers.Count -eq 0) {$SlideNumbers=@(1..$deck.Slides.Count)}
    $pages=@()
    foreach ($number in $SlideNumbers) {
        if ($number -lt 1 -or $number -gt $deck.Slides.Count) {throw 'Invalid slide number'}
        $s=$deck.Slides.Item($number)
        $items.Clear()
        $selected=@()
        if ($ContentShapeNames.Count -gt 0) {
            foreach ($name in $ContentShapeNames) {$selected += $s.Shapes.Item($name)}
        } else {
            for ($i=1; $i -le $s.Shapes.Count; $i++) {if ($s.Shapes.Item($i).Visible -eq -1) {$selected += $s.Shapes.Item($i)}}
        }
        if ($selected.Count -eq 0) {throw 'No content shapes'}
        $left=[double]::PositiveInfinity;$top=$left
        $right=[double]::NegativeInfinity;$bottom=$right
        foreach ($shape in $selected) {
            $left=[Math]::Min($left,[double]$shape.Left);$top=[Math]::Min($top,[double]$shape.Top)
            $right=[Math]::Max($right,[double]$shape.Left+[double]$shape.Width)
            $bottom=[Math]::Max($bottom,[double]$shape.Top+[double]$shape.Height)
            Measure-Shape $shape ''
        }
        $width=$right-$left;$height=$bottom-$top
        if ($width -le 0 -or $height -le 0 -or $width -gt 100000 -or $height -gt 100000) {throw 'Invalid content bounds'}
        $hist=@($items | Group-Object connector,line_pt | ForEach-Object {
            $v=$_.Group[0]
            [pscustomobject]@{connector=$v.connector;line_pt=[Math]::Round($v.line_pt,5);count=$_.Count;paper_line_pt=[Math]::Round($v.line_pt*($PaperWidthMm*72/25.4)/$width,4)}
        })
        $heads=@($items | Where-Object {$_.connector -and ($_.begin_style -ne 1 -or $_.end_style -ne 1)} | Group-Object begin_style,end_style,begin_width,begin_length,end_width,end_length | ForEach-Object {[pscustomobject]@{native_settings=$_.Name;count=$_.Count}})
        $pages += [pscustomobject]@{slide=$number;content_bounds_pt=@($left,$top,$width,$height);content_aspect_ratio=$width/$height;selected_top_level_names=@($selected | ForEach-Object {$_.Name});line_histogram=$hist;native_arrowhead_histogram=$heads;line_objects=@($items.ToArray())}
    }
    $report=[pscustomobject]@{
        source_sha256=$hash;canvas_pt=@([double]$deck.PageSetup.SlideWidth,[double]$deck.PageSetup.SlideHeight)
        paper_width_mm=$PaperWidthMm;paper_width_basis='effective_content';slides=$pages
        limits=@('Native PowerPoint line weights and selected object bounds, not visible pixel or glyph measurements.','Shape ranges with multiple objects can report mixed Width values. This script computes the union explicitly.','Select content explicitly when a full-canvas background, hidden working debris, or rotated top-level objects distort the bounds.','Counts do not assign semantic roles. Filled block arrows, alpha, dash density, and arrowhead appearance require rendered review.')
    }
    $parent=Split-Path -Parent $out
    if (-not (Test-Path -LiteralPath $parent)) {New-Item -ItemType Directory -Path $parent | Out-Null}
    $report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $out -Encoding UTF8
    Write-Output ('Measured '+$pages.Count+' slides without editing the source')
} finally {
    if ($null -ne $deck) {$deck.Close();[System.Runtime.InteropServices.Marshal]::ReleaseComObject($deck)|Out-Null}
    if ($null -ne $app) {[System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)|Out-Null}
}
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash) {throw 'Source changed during read-only measurement'}
