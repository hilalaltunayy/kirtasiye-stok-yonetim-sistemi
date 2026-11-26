# DOCX dosyalarını Microsoft Word ile PDF'ye çevirir; içindekiler ve sayfa numarası alanlarını günceller.
# Kullanım: powershell -ExecutionPolicy Bypass -File scripts\docx_to_pdf.ps1 <klasör>
param([Parameter(Mandatory = $true)][string]$Folder)
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    Get-ChildItem -LiteralPath $Folder -Filter *.docx | Where-Object { $_.Name -notlike '~$*' } | ForEach-Object {
        $doc = $word.Documents.Open($_.FullName)
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $doc.Fields.Update() | Out-Null
        $doc.Save()
        $pdf = [IO.Path]::ChangeExtension($_.FullName, ".pdf")
        $doc.ExportAsFixedFormat($pdf, 17)          # 17 = wdExportFormatPDF
        $pages = $doc.ComputeStatistics(2)          # 2 = wdStatisticPages
        "{0}: {1} sayfa -> {2}" -f $_.Name, $pages, (Split-Path $pdf -Leaf)
        $doc.Close($false)
    }
} finally {
    $word.Quit()
}
