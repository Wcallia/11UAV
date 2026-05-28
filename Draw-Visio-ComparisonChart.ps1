param(
    [string]$SaveAs = (Join-Path (Get-Location) 'Visio-ComparisonChart.vsdx'),
    [switch]$Invisible,
    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$culture = [System.Globalization.CultureInfo]::InvariantCulture

function Format-Number {
    param([double]$Value)
    return $Value.ToString('0.###', $culture)
}

function Format-Inch {
    param([double]$Value)
    return "$(Format-Number $Value) in"
}

function Set-CellFormula {
    param(
        [Parameter(Mandatory)]$Shape,
        [Parameter(Mandatory)][string]$Cell,
        [Parameter(Mandatory)][string]$Formula
    )
    $Shape.CellsU($Cell).FormulaU = $Formula
}

function Set-NoFillNoLine {
    param([Parameter(Mandatory)]$Shape)
    Set-CellFormula $Shape 'FillPattern' '0'
    Set-CellFormula $Shape 'LinePattern' '0'
}

function Set-LineStyle {
    param(
        [Parameter(Mandatory)]$Shape,
        [string]$Color = 'RGB(0,0,0)',
        [int]$Pattern = 1,
        [double]$WeightPt = 1.0
    )
    Set-CellFormula $Shape 'LineColor' $Color
    Set-CellFormula $Shape 'LinePattern' ([string]$Pattern)
    Set-CellFormula $Shape 'LineWeight' "$(Format-Number $WeightPt) pt"
}

function Set-FillStyle {
    param(
        [Parameter(Mandatory)]$Shape,
        [string]$Color = 'RGB(255,255,255)'
    )
    Set-CellFormula $Shape 'FillPattern' '1'
    Set-CellFormula $Shape 'FillForegnd' $Color
}

function Add-TextBox {
    param(
        [Parameter(Mandatory)][double]$X1,
        [Parameter(Mandatory)][double]$Y1,
        [Parameter(Mandatory)][double]$X2,
        [Parameter(Mandatory)][double]$Y2,
        [Parameter(Mandatory)][string]$Text,
        [double]$SizePt = 10,
        [string]$Font = 'Times New Roman',
        [switch]$Bold,
        [ValidateSet('Left', 'Center', 'Right')][string]$Align = 'Center',
        [ValidateSet('Top', 'Middle', 'Bottom')][string]$Vertical = 'Middle',
        [double]$AngleDeg = 0
    )

    $shape = $script:Page.DrawRectangle($X1, $Y1, $X2, $Y2)
    $shape.Text = $Text
    Set-NoFillNoLine $shape
    Set-CellFormula $shape 'Char.Font' "FONT(`"$Font`")"
    Set-CellFormula $shape 'Char.Size' "$(Format-Number $SizePt) pt"
    Set-CellFormula $shape 'Char.Style' ($(if ($Bold) { '1' } else { '0' }))
    Set-CellFormula $shape 'Para.HorzAlign' (@{ Left = '0'; Center = '1'; Right = '2' }[$Align])
    Set-CellFormula $shape 'VerticalAlign' (@{ Top = '0'; Middle = '1'; Bottom = '2' }[$Vertical])

    if ([math]::Abs($AngleDeg) -gt 0.001) {
        Set-CellFormula $shape 'Angle' "$(Format-Number $AngleDeg) deg"
    }

    return $shape
}

function Add-Line {
    param(
        [Parameter(Mandatory)][double]$X1,
        [Parameter(Mandatory)][double]$Y1,
        [Parameter(Mandatory)][double]$X2,
        [Parameter(Mandatory)][double]$Y2,
        [string]$Color = 'RGB(0,0,0)',
        [int]$Pattern = 1,
        [double]$WeightPt = 1.0
    )
    $shape = $script:Page.DrawLine($X1, $Y1, $X2, $Y2)
    Set-LineStyle $shape $Color $Pattern $WeightPt
    return $shape
}

function Add-Polygon {
    param(
        [Parameter(Mandatory)][double[]]$Points,
        [string]$FillColor,
        [string]$LineColor = 'RGB(255,255,255)',
        [double]$LineWeightPt = 0.7
    )
    $shape = $script:Page.DrawPolyline($Points, 0)
    Set-FillStyle $shape $FillColor
    Set-LineStyle $shape $LineColor 1 $LineWeightPt
    return $shape
}

function Add-Marker {
    param(
        [Parameter(Mandatory)][double]$CenterX,
        [Parameter(Mandatory)][double]$CenterY,
        [Parameter(Mandatory)][string]$Kind,
        [Parameter(Mandatory)][string]$Color,
        [double]$Size = 0.145
    )

    [double]$cx = $CenterX
    [double]$cy = $CenterY
    [double]$r = $Size / 2.0

    switch ($Kind) {
        'circle' {
            $shape = $script:Page.DrawOval(($cx - $r), ($cy - $r), ($cx + $r), ($cy + $r))
        }
        'square' {
            $shape = $script:Page.DrawRectangle(($cx - $r), ($cy - $r), ($cx + $r), ($cy + $r))
        }
        'diamond' {
            $points = [double[]]@(
                $cx, ($cy + $r),
                ($cx - $r), $cy,
                $cx, ($cy - $r),
                ($cx + $r), $cy,
                $cx, ($cy + $r)
            )
            $shape = Add-Polygon $points $Color
            return $shape
        }
        'triangle-up' {
            $points = [double[]]@(
                $cx, ($cy + $r),
                ($cx - $r), ($cy - $r),
                ($cx + $r), ($cy - $r),
                $cx, ($cy + $r)
            )
            $shape = Add-Polygon $points $Color
            return $shape
        }
        'triangle-down' {
            $points = [double[]]@(
                $cx, ($cy - $r),
                ($cx - $r), ($cy + $r),
                ($cx + $r), ($cy + $r),
                $cx, ($cy - $r)
            )
            $shape = Add-Polygon $points $Color
            return $shape
        }
        'pentagon' {
            $angle0 = -90.0
            $list = New-Object 'System.Collections.Generic.List[double]'
            for ($i = 0; $i -lt 5; $i++) {
                $a = ($angle0 + $i * 72.0) * [math]::PI / 180.0
                $list.Add($cx + $r * [math]::Cos($a))
                $list.Add($cy + $r * [math]::Sin($a))
            }
            $list.Add($list[0])
            $list.Add($list[1])
            $shape = Add-Polygon ([double[]]$list.ToArray()) $Color
            return $shape
        }
        default {
            throw "Unknown marker kind: $Kind"
        }
    }

    Set-FillStyle $shape $Color
    Set-LineStyle $shape 'RGB(255,255,255)' 1 0.7
    return $shape
}

function Add-Series {
    param(
        [Parameter(Mandatory)]$Series,
        [Parameter(Mandatory)][double[]]$XValues
    )

    $yValues = [double[]]$Series.Values

    for ($i = 0; $i -lt ($XValues.Count - 1); $i++) {
        [double]$x1 = Map-X ($XValues[$i])
        [double]$y1 = Map-Y ($yValues[$i])
        [double]$x2 = Map-X ($XValues[$i + 1])
        [double]$y2 = Map-Y ($yValues[$i + 1])

        [void](Add-Line -X1 $x1 -Y1 $y1 -X2 $x2 -Y2 $y2 -Color $Series.Color -Pattern $Series.Pattern -WeightPt 1.7)
    }

    for ($i = 0; $i -lt $XValues.Count; $i++) {
        [double]$x = Map-X ($XValues[$i])
        [double]$y = Map-Y ($yValues[$i])

        [void](Add-Marker -X $x -Y $y -Kind $Series.Marker -Color $Series.Color -Size $Series.MarkerSize)
    }
}

function Map-X {
    param([double]$Value)
    return $script:Chart.Left + (($Value - $script:Chart.XMin) / ($script:Chart.XMax - $script:Chart.XMin)) * ($script:Chart.Right - $script:Chart.Left)
}

function Map-Y {
    param([double]$Value)
    return $script:Chart.Bottom + (($Value - $script:Chart.YMin) / ($script:Chart.YMax - $script:Chart.YMin)) * ($script:Chart.Top - $script:Chart.Bottom)
}

function Add-LegendItem {
    param(
        [double]$X,
        [double]$Y,
        [Parameter(Mandatory)]$Series
    )

    [void](Add-Line -X1 $X -Y1 $Y -X2 ($X + 0.34) -Y2 $Y -Color $Series.Color -Pattern $Series.Pattern -WeightPt 1.7)
    [void](Add-Marker -X ($X + 0.17) -Y $Y -Kind $Series.Marker -Color $Series.Color -Size 0.14)
    [void](Add-TextBox -X1 ($X + 0.42) -Y1 ($Y - 0.12) -X2 ($X + 0.92) -Y2 ($Y + 0.12) -Text $Series.Name -SizePt 10.3 -Align Left)
}

$savePath = [System.IO.Path]::GetFullPath($SaveAs)
if ((Test-Path -LiteralPath $savePath) -and -not $Force) {
    $dir = Split-Path -Parent $savePath
    $base = [System.IO.Path]::GetFileNameWithoutExtension($savePath)
    $ext = [System.IO.Path]::GetExtension($savePath)
    $savePath = Join-Path $dir ("{0}-{1}{2}" -f $base, (Get-Date -Format 'yyyyMMdd-HHmmss'), $ext)
}

$xValues = [double[]]@(50, 100, 150, 200, 250, 300)
$yTicks = [double[]]@(0.03, 0.04, 0.05, 0.06, 0.07, 0.08)

$series = @(
    [pscustomobject]@{
        Name       = 'TESer'
        Color      = 'RGB(226,37,42)'
        Pattern    = 1
        Marker     = 'circle'
        MarkerSize = 0.145
        Values     = [double[]]@(0.0310, 0.0314, 0.0330, 0.0335, 0.0340, 0.0338)
    },
    [pscustomobject]@{
        Name       = 'D3QNS'
        Color      = 'RGB(184,62,145)'
        Pattern    = 2
        Marker     = 'square'
        MarkerSize = 0.14
        Values     = [double[]]@(0.0320, 0.0366, 0.0367, 0.0378, 0.0387, 0.0410)
    },
    [pscustomobject]@{
        Name       = 'FTPPOS'
        Color      = 'RGB(44,59,103)'
        Pattern    = 2
        Marker     = 'square'
        MarkerSize = 0.14
        Values     = [double[]]@(0.0337, 0.0337, 0.0390, 0.0452, 0.0515, 0.0600)
    },
    [pscustomobject]@{
        Name       = 'DepGS'
        Color      = 'RGB(229,102,201)'
        Pattern    = 2
        Marker     = 'square'
        MarkerSize = 0.15
        Values     = [double[]]@(0.0520, 0.0570, 0.0585, 0.0645, 0.0725, 0.0670)
    },
    [pscustomobject]@{
        Name       = 'NPPOS'
        Color      = 'RGB(144,149,141)'
        Pattern    = 4
        Marker     = 'diamond'
        MarkerSize = 0.18
        Values     = [double[]]@(0.0367, 0.0388, 0.0410, 0.0498, 0.0634, 0.0702)
    },
    [pscustomobject]@{
        Name       = 'EDSP'
        Color      = 'RGB(31,119,180)'
        Pattern    = 3
        Marker     = 'triangle-up'
        MarkerSize = 0.17
        Values     = [double[]]@(0.0320, 0.0350, 0.0410, 0.0410, 0.0583, 0.0788)
    },
    [pscustomobject]@{
        Name       = 'RAND'
        Color      = 'RGB(142,96,200)'
        Pattern    = 4
        Marker     = 'triangle-down'
        MarkerSize = 0.17
        Values     = [double[]]@(0.0590, 0.0555, 0.0548, 0.0561, 0.0568, 0.0588)
    },
    [pscustomobject]@{
        Name       = 'ALLS'
        Color      = 'RGB(180,96,73)'
        Pattern    = 2
        Marker     = 'pentagon'
        MarkerSize = 0.145
        Values     = [double[]]@(0.0285, 0.0295, 0.0304, 0.0314, 0.0324, 0.0336)
    }
)

$script:Chart = [pscustomobject]@{
    PageWidth  = 7.11
    PageHeight = 5.13
    Left       = 0.97
    Right      = 6.94
    Bottom     = 0.69
    Top        = 4.85
    XMin       = 37.5
    XMax       = 312.5
    YMin       = 0.026
    YMax       = 0.0813
}

$visio = New-Object -ComObject Visio.Application
$visio.Visible = -not $Invisible

try {
    $visio.AlertResponse = 7
    try { $visio.ScreenUpdating = $false } catch { }

    $doc = $visio.Documents.Add('')
    $script:Page = $visio.ActivePage
    $script:Page.Name = 'Comparison chart'
    Set-CellFormula $script:Page.PageSheet 'PageWidth' (Format-Inch $script:Chart.PageWidth)
    Set-CellFormula $script:Page.PageSheet 'PageHeight' (Format-Inch $script:Chart.PageHeight)

    $background = $script:Page.DrawRectangle(0, 0, $script:Chart.PageWidth, $script:Chart.PageHeight)
    Set-FillStyle $background 'RGB(255,255,255)'
    Set-LineStyle $background 'RGB(255,255,255)' 0 0
    $background.SendToBack()

    foreach ($tick in $xValues) {
        $x = Map-X $tick
        [void](Add-Line -X1 $x -Y1 $script:Chart.Bottom -X2 $x -Y2 $script:Chart.Top -Color 'RGB(229,229,229)' -Pattern 2 -WeightPt 0.8)
    }
    foreach ($tick in $yTicks) {
        $y = Map-Y $tick
        [void](Add-Line -X1 $script:Chart.Left -Y1 $y -X2 $script:Chart.Right -Y2 $y -Color 'RGB(229,229,229)' -Pattern 2 -WeightPt 0.8)
    }

    $frame = $script:Page.DrawRectangle($script:Chart.Left, $script:Chart.Bottom, $script:Chart.Right, $script:Chart.Top)
    Set-CellFormula $frame 'FillPattern' '0'
    Set-LineStyle $frame 'RGB(0,0,0)' 1 1.1

    foreach ($tick in $xValues) {
        $x = Map-X $tick
        [void](Add-Line -X1 $x -Y1 $script:Chart.Bottom -X2 $x -Y2 ($script:Chart.Bottom - 0.07) -Color 'RGB(0,0,0)' -Pattern 1 -WeightPt 0.9)
        [void](Add-TextBox -X1 ($x - 0.24) -Y1 0.35 -X2 ($x + 0.24) -Y2 0.62 -Text ([string][int]$tick) -SizePt 12)
    }

    foreach ($tick in $yTicks) {
        $y = Map-Y $tick
        [void](Add-Line -X1 ($script:Chart.Left - 0.07) -Y1 $y -X2 $script:Chart.Left -Y2 $y -Color 'RGB(0,0,0)' -Pattern 1 -WeightPt 0.9)
        [void](Add-TextBox -X1 0.48 -Y1 ($y - 0.12) -X2 0.87 -Y2 ($y + 0.12) -Text ($tick.ToString('0.00', $culture)) -SizePt 12 -Align Right)
    }

    foreach ($item in $series) {
        Add-Series -Series $item -XValues $xValues
    }

    [void](Add-TextBox -X1 0.10 -Y1 2.15 -X2 0.55 -Y2 3.40 -Text 'Response time (s)' -SizePt 14 -Bold -AngleDeg 90)
    [void](Add-TextBox -X1 3.75 -Y1 0.05 -X2 4.17 -Y2 0.30 -Text '(a)' -SizePt 13 -Bold)

    $legendBox = $script:Page.DrawRectangle(1.05, 3.70, 3.25, 4.75)
    Set-FillStyle $legendBox 'RGB(255,255,255)'
    Set-LineStyle $legendBox 'RGB(80,80,80)' 1 1.0

    $legendRows = [double[]]@(4.60, 4.33, 4.06, 3.79)
    for ($i = 0; $i -lt 4; $i++) {
        Add-LegendItem -X 1.16 -Y $legendRows[$i] -Series $series[$i]
        Add-LegendItem -X 2.30 -Y $legendRows[$i] -Series $series[$i + 4]
    }

    try { $visio.ScreenUpdating = $true } catch { }
    $doc.SaveAs($savePath)
    Write-Host "Saved Visio chart: $savePath"
}
catch {
    try { $visio.ScreenUpdating = $true } catch { }
    throw
}
