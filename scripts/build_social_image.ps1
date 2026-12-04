# Rebuild the committed 1200 x 630 social card with Windows' built-in renderer.
# The normal Python/Pages build uses the PNG and needs no image dependency.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$projectRoot = Split-Path -Parent $PSScriptRoot
$shotData = Get-Content -LiteralPath (Join-Path $projectRoot 'results/sports/nba-shot-profile.json') -Raw | ConvertFrom-Json
$drawing = [System.Drawing.Bitmap]::new(2400, 1260)
$graphics = [System.Drawing.Graphics]::FromImage($drawing)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$graphics.ScaleTransform(2, 2)
$objects = [System.Collections.Generic.List[System.IDisposable]]::new()
function Brush([string]$hex) {
    $value = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($hex))
    $objects.Add($value)
    return $value
}
function Pen([string]$hex, [single]$width = 1) {
    $value = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml($hex), $width)
    $objects.Add($value)
    return $value
}
function Text([string]$value, [single]$x, [single]$y, [single]$size, [string]$color = '#1a2330', [bool]$bold = $false) {
    $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    $font = [System.Drawing.Font]::new('Aptos', $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $objects.Add($font)
    $graphics.DrawString($value, $font, (Brush $color), $x, $y, [System.Drawing.StringFormat]::GenericTypographic)
}
try {
    $graphics.Clear([System.Drawing.ColorTranslator]::FromHtml('#f8f6f2'))
    $graphics.FillRectangle((Brush '#b9500e'), 64, 55, 7, 25)
    Text 'SHREYANSH MAHESHWARI' 88 51 22 '#1a2330' $true
    $graphics.DrawLine((Pen '#1a2330' 2), 64, 108, 1136, 108)
    Text 'Sports analytics.' 60 156 61 '#1a2330' $true
    Text 'Checked. Reproducible.' 64 249 35 '#b9500e' $true
    Text 'Statistical modeling & sports media.' 64 318 26 '#566173'
    Text 'NBA  /  NFL  /  Cricket  /  Soccer' 64 398 24 '#566173'

    # A compact rendering of the portfolio's actual Boston location bins.
    $graphics.FillRectangle((Brush '#f8f6f2'), 814, 148, 322, 342)
    Text 'Boston shot profile' 834 166 20 '#1a2330' $true
    $courtX = 841; $courtY = 209; $scale = 5.3
    $courtPen = Pen '#c8d0d8' 1.3
    $graphics.DrawRectangle($courtPen, $courtX, $courtY, 50*$scale, 47*$scale)
    $graphics.DrawRectangle($courtPen, $courtX+17*$scale, $courtY, 16*$scale, 19*$scale)
    $graphics.DrawLine($courtPen, $courtX+3*$scale, $courtY, $courtX+3*$scale, $courtY+14.2*$scale)
    $graphics.DrawLine($courtPen, $courtX+47*$scale, $courtY, $courtX+47*$scale, $courtY+14.2*$scale)
    $arc = [System.Collections.Generic.List[System.Drawing.PointF]]::new()
    for ($i=0; $i -le 100; $i++) {
        $theta = [Math]::PI*$i/100
        $px = 23.75*[Math]::Cos($theta)
        $py = 23.75*[Math]::Sin($theta)
        if ([Math]::Abs($px) -le 22) { $arc.Add([System.Drawing.PointF]::new($courtX+($px+25)*$scale, $courtY+($py+5.25)*$scale)) }
    }
    $graphics.DrawLines($courtPen, $arc.ToArray())
    $max = ($shotData.bins | Measure-Object -Property attempts -Maximum).Maximum
    foreach ($bin in $shotData.bins) {
        $x = $courtX+($bin.x+25)*$scale
        $y = $courtY+($bin.y+5.25)*$scale
        $radius = 11.5*[Math]::Sqrt($bin.attempts/$max)
        $color = if ($bin.attempts -lt 20 -or $bin.rest_attempts -lt 50) { '#a5b1b6' } elseif ($bin.fg_gap -ge 0) { '#1a2330' } else { '#b9500e' }
        $graphics.FillEllipse((Brush $color), [single]($x-$radius), [single]($y-$radius), [single](2*$radius), [single](2*$radius))
    }
    $graphics.FillEllipse((Brush '#1a2330'), $courtX+25*$scale-3, $courtY+5.25*$scale-3, 6, 6)
    Text '2023–24 · 7,396 attempts' 834 462 15 '#566173'
    $graphics.DrawLine((Pen '#dfe3e8'), 64, 524, 1136, 524)
    Text 'vansh2008s.github.io/sports-portfolio' 64 552 22 '#566173'

    $output = [System.Drawing.Bitmap]::new(1200, 630)
    $resize = [System.Drawing.Graphics]::FromImage($output)
    try {
        $resize.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $resize.DrawImage($drawing, 0, 0, 1200, 630)
        $path = Join-Path $projectRoot 'site/assets/social-preview.png'
        $output.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output "Created $path (1200 x 630)"
    } finally { $resize.Dispose(); $output.Dispose() }
} finally {
    $graphics.Dispose(); $drawing.Dispose()
    foreach ($item in $objects) { $item.Dispose() }
}
