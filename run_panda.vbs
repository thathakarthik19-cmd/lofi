Set WshShell = CreateObject("WScript.Shell")
WshShell.Run Chr(34) & "F:\lofi-companion\.venv\Scripts\pythonw.exe" & Chr(34) & " " & Chr(34) & "F:\lofi-companion\main.py" & Chr(34), 0
Set WshShell = Nothing