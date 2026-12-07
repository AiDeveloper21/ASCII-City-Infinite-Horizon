Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = folder
On Error Resume Next
shell.Run "pyw.exe " & Chr(34) & folder & "\main.pyw" & Chr(34), 0, False
If Err.Number <> 0 Then
    Err.Clear
    shell.Run "pythonw.exe " & Chr(34) & folder & "\main.pyw" & Chr(34), 0, False
    If Err.Number <> 0 Then
        MsgBox "Python 3.10+ was not found. Install Python with the Windows launcher and Tcl/Tk support, then try again.", 48, "ASCII City"
    End If
End If
