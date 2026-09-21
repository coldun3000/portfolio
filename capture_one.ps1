param(
    [int]$sheetIdx,
    [string]$rangeStr,
    [string]$outPath
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$excelPath = "C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\clean_lab2.xlsx"

$xl = New-Object -ComObject Excel.Application
$xl.Visible = $true
$xl.DisplayAlerts = $false

try {
    $wb = $xl.Workbooks.Open($excelPath, 0, $true)
    $ws = $wb.Sheets.Item($sheetIdx)
    $ws.Activate()
    Start-Sleep -Milliseconds 200
    
    $rng = $ws.Range($rangeStr)
    [System.Windows.Forms.Clipboard]::Clear()
    $rng.CopyPicture(1, 2)
    Start-Sleep -Milliseconds 300
    
    $img = [System.Windows.Forms.Clipboard]::GetImage()
    if ($null -ne $img) {
        $img.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
        $img.Dispose()
        Write-Output "SAVED: $outPath ($($img.Width)x$($img.Height))"
    } else {
        Write-Output "EMPTY CLIPBOARD"
    }
    $wb.Close($false)
} finally {
    $xl.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($xl) | Out-Null
}
