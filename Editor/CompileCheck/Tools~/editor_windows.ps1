# In tiêu đề mọi cửa sổ đang hiện của Unity.exe mở project này, mỗi cửa sổ một dòng; không tiến trình nào thì không in gì.
# verify.sh gọi khi Editor không trả lời: hộp thoại modal là một cửa sổ riêng, MainWindowTitle của tiến trình không thấy nó.
param([Parameter(Mandatory = $true)][string]$Project)

$wanted = $Project.TrimEnd('\', '/').Replace('/', '\')
$editorIds = @(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine.Replace('/', '\').IndexOf($wanted, [StringComparison]::OrdinalIgnoreCase) -ge 0 } |
    ForEach-Object { [uint32]$_.ProcessId })
if ($editorIds.Count -eq 0) { exit 0 }

Add-Type -Namespace Horcrux -Name Win32 -MemberDefinition @'
public delegate bool WindowVisitor(System.IntPtr window, System.IntPtr state);
[DllImport("user32.dll")] public static extern bool EnumWindows(WindowVisitor visitor, System.IntPtr state);
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr window, out uint processId);
[DllImport("user32.dll")] public static extern bool IsWindowVisible(System.IntPtr window);
[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(System.IntPtr window, System.Text.StringBuilder text, int capacity);
'@

$titles = New-Object System.Collections.Generic.List[string]
$visitor = [Horcrux.Win32+WindowVisitor] {
    param($window, $state)
    $ownerId = [uint32]0
    [void][Horcrux.Win32]::GetWindowThreadProcessId($window, [ref]$ownerId)
    if (($editorIds -contains $ownerId) -and [Horcrux.Win32]::IsWindowVisible($window)) {
        $text = New-Object System.Text.StringBuilder 512
        if ([Horcrux.Win32]::GetWindowText($window, $text, $text.Capacity) -gt 0) { $titles.Add($text.ToString()) }
    }
    return $true
}
[void][Horcrux.Win32]::EnumWindows($visitor, [IntPtr]::Zero)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$titles | Select-Object -Unique
