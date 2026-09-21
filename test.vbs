Set xl = CreateObject("Excel.Application")
xl.Visible = True
xl.DisplayAlerts = False
Set wb = xl.Workbooks.Open("C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\clean_lab2.xlsx")
WScript.Sleep 1000

For i = 5 To 9
    Set ws = wb.Worksheets(i)
    ws.Activate
    WScript.Sleep 500
    If i = 9 Then
        Set rng = ws.Range("B3:L9")
    Else
        Set rng = ws.Range("B4:O20")
    End If
    rng.CopyPicture 1, 2
    WScript.Sleep 300
    WScript.Echo "Copied sheet " & i & " (" & ws.Name & ") successfully"
Next

wb.Close False
xl.Quit
WScript.Echo "ALL DONE"
