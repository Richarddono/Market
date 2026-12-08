Dim objShell, objFSO, strPath
Set objShell = CreateObject("WScript.Shell")
Set objFSO   = CreateObject("Scripting.FileSystemObject")

strPath = objFSO.GetParentFolderName(WScript.ScriptFullName)

objShell.Run "cmd /c cd /d """ & strPath & """ && python main.py", 0, False