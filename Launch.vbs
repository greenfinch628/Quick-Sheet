Option Explicit
Dim shell, fs, appDirectory, pythonExe, command, argument
Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
appDirectory = fs.GetParentFolderName(WScript.ScriptFullName)
pythonExe = fs.BuildPath(appDirectory, ".venv\Scripts\pythonw.exe")
If Not fs.FileExists(pythonExe) Then pythonExe = "pythonw.exe"
command = QuoteArgument(pythonExe) & " " & QuoteArgument(fs.BuildPath(appDirectory, "main.py"))
For Each argument In WScript.Arguments
    command = command & " " & QuoteArgument(argument)
Next
shell.Run command, 0, False

Function QuoteArgument(value)
    Dim result, slashes, i, character
    result = Chr(34)
    slashes = 0
    For i = 1 To Len(value)
        character = Mid(value, i, 1)
        If character = "\" Then
            slashes = slashes + 1
        ElseIf character = Chr(34) Then
            result = result & String(slashes * 2 + 1, "\") & Chr(34)
            slashes = 0
        Else
            result = result & String(slashes, "\") & character
            slashes = 0
        End If
    Next
    QuoteArgument = result & String(slashes * 2, "\") & Chr(34)
End Function
