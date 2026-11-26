# PPTX'i Microsoft PowerPoint ile PDF'ye çevirir ve isteğe bağlı olarak her slaytı PNG'ye aktarır.
# Kullanım: powershell -ExecutionPolicy Bypass -File scripts\pptx_to_pdf.ps1 <pptx> [png_klasörü]
# PPTX salt-okunur açılır; dosyanın kendisi değiştirilmez.
param([Parameter(Mandatory = $true)][string]$Pptx, [string]$PngFolder = "")
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open($Pptx, $true, $false, $false)   # ReadOnly, Untitled=false, WithWindow=false
    $pdf = [IO.Path]::ChangeExtension($Pptx, ".pdf")
    $pres.SaveCopyAs($pdf, 32)                                       # 32 = ppSaveAsPDF
    "{0}: {1} slayt -> {2}" -f (Split-Path $Pptx -Leaf), $pres.Slides.Count, (Split-Path $pdf -Leaf)
    if ($PngFolder) {
        New-Item -ItemType Directory -Force $PngFolder | Out-Null
        foreach ($slide in $pres.Slides) {
            $slide.Export((Join-Path $PngFolder ("slayt-{0:D2}.png" -f $slide.SlideIndex)), "PNG", 1600, 900)
        }
    }
    $pres.Close()
} finally {
    $app.Quit()
}
