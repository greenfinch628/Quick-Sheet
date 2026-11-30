#requires -Version 5.1
<# Per-user shell tasks; uses Windows' built-in WPF shell wrapper, no COM package. #>
param(
    [string]$Target = (Join-Path $PSScriptRoot 'Quick-Sheet.exe'),
    [string]$SourceScript = '',
    [string]$Icon = $Target,
    [switch]$Remove,
    [switch]$RegisterAssociation
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework
Add-Type @'
using System.Runtime.InteropServices;
public static class QuickSheetShellIdentity {
    [DllImport("shell32.dll", CharSet=CharSet.Unicode, PreserveSig=false)]
    public static extern void SetCurrentProcessExplicitAppUserModelID(string id);
    [DllImport("shell32.dll")]
    public static extern void SHChangeNotify(uint change, uint flags, System.IntPtr item1, System.IntPtr item2);
}
'@
[QuickSheetShellIdentity]::SetCurrentProcessExplicitAppUserModelID('QuickSheet.Desktop')
if (-not $Remove -and -not (Test-Path -LiteralPath $Target -PathType Leaf)) {
    throw "Quick-Sheet shell target is missing: $Target"
}
$PrefixArguments = ''
if ($SourceScript) {
    $PrefixArguments = '"' + (Resolve-Path -LiteralPath $SourceScript).Path + '"'
}
if ($RegisterAssociation -and -not $Remove) {
    # Advertise a handler. Never change .qsheet's default value or UserChoice.
    $classes = 'HKCU:\Software\Classes'
    $progid = 'QuickSheet.Workbook'
    $command = '"' + $Target + '" ' + $PrefixArguments + ' "%1"'
    $values = @{
        "$classes\$progid" = 'Quick-Sheet Spreadsheet'
        "$classes\$progid\DefaultIcon" = ('"' + $Icon + '",0')
        "$classes\$progid\shell\open\command" = $command
        'HKCU:\Software\Quick-Sheet\Capabilities' = ''
    }
    foreach ($key in $values.Keys) {
        New-Item -Path $key -Force | Out-Null
        Set-Item -LiteralPath $key -Value $values[$key]
    }
    New-ItemProperty -LiteralPath "$classes\$progid" -Name AppUserModelID -Value 'QuickSheet.Desktop' -Force | Out-Null
    $openWith = "$classes\.qsheet\OpenWithProgids"
    New-Item -Path $openWith -Force | Out-Null
    New-ItemProperty -LiteralPath $openWith -Name $progid -Value '' -Force | Out-Null
    $capabilities = 'HKCU:\Software\Quick-Sheet\Capabilities'
    New-ItemProperty -LiteralPath $capabilities -Name ApplicationName -Value 'Quick-Sheet' -Force | Out-Null
    New-ItemProperty -LiteralPath $capabilities -Name ApplicationDescription -Value 'Quick-Sheet Spreadsheet' -Force | Out-Null
    New-ItemProperty -LiteralPath $capabilities -Name ApplicationIcon -Value ('"' + $Icon + '",0') -Force | Out-Null
    New-Item -Path "$capabilities\FileAssociations" -Force | Out-Null
    New-ItemProperty -LiteralPath "$capabilities\FileAssociations" -Name '.qsheet' -Value $progid -Force | Out-Null
    New-Item -Path 'HKCU:\Software\RegisteredApplications' -Force | Out-Null
    New-ItemProperty -LiteralPath 'HKCU:\Software\RegisteredApplications' -Name 'Quick-Sheet' -Value 'Software\Quick-Sheet\Capabilities' -Force | Out-Null
    [QuickSheetShellIdentity]::SHChangeNotify(0x08000000, 0, [IntPtr]::Zero, [IntPtr]::Zero)
}
$app = New-Object System.Windows.Application
$list = New-Object System.Windows.Shell.JumpList
$script:rejections = @()
$list.add_JumpItemsRejected({ param($sender, $eventArgs) $script:rejections = @($eventArgs.RejectionReasons) })
if (-not $Remove) {
    $task = New-Object System.Windows.Shell.JumpTask
    $task.Title = 'New Window'
    $task.Description = 'Open an empty Quick-Sheet window'
    $task.ApplicationPath = $Target
    $task.Arguments = ($PrefixArguments + ' --new-window').Trim()
    $task.IconResourcePath = $Icon
    $task.WorkingDirectory = Split-Path -Parent $Target
    $list.JumpItems.Add($task)
}
try {
    [System.Windows.Shell.JumpList]::SetJumpList($app, $list)
    if ($script:rejections.Count) { throw "Windows rejected the Jump List task: $script:rejections" }
    Write-Output 'Quick-Sheet Jump List updated.'
} finally {
    $app.Shutdown()
}
