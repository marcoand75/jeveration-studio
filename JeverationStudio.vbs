' Silent desktop launcher for Jeveration Studio (Windows)
Option Explicit
Dim fso, sh, root, exePath, pywPath, args, i, cmd

Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")
root    = fso.GetParentFolderName(WScript.ScriptFullName)

args = ""
For i = 0 To WScript.Arguments.Count - 1
    args = args & " """ & WScript.Arguments(i) & """"
Next

exePath = root & "\JeverationStudio.exe"
pywPath = root & "\.venv\Scripts\pythonw.exe"

If fso.FileExists(exePath) Then
    cmd = """" & exePath & """" & args
    sh.Run cmd, 1, False
ElseIf fso.FileExists(pywPath) Then
    cmd = """" & pywPath & """ """ & root & "\app_ui.py""" & args
    sh.Run cmd, 0, False
Else
    cmd = "cmd /c """"" & root & "\start.bat""" & args & """"
    sh.Run cmd, 1, False
End If
