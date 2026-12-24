# Presses real keys in a CrashBang! window that project.play opened (CB-18), and in no other window: input timelines press
# actions, never keys, so they cannot test a rebind. Messages go to that window only, which needs no focus.
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/keys.ps1 "<seconds>:<key>[:<hold seconds>] ..." "<Scene>"
# Seconds count from when that scene has loaded, as the log of a windowed scenario says. Keys: letters, SPACE, ENTER, ESC, UP, DOWN, LEFT, RIGHT.
param([string]$Keys, [string]$Scene, [int]$Wait = 150)
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices;
public static class Win {
  delegate bool Each(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(Each e, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  public static IntPtr Find(uint pid) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); var s = new StringBuilder(64); GetClassName(h, s, 64);
      if (p == pid && s.ToString().StartsWith("GLFW3") && !s.ToString().Contains("Helper")) found = h; return true; }, IntPtr.Zero);
    return found;
  }
}
"@
$vk = @{ SPACE = 0x20; ENTER = 0x0D; ESC = 0x1B; LEFT = 0x25; UP = 0x26; RIGHT = 0x27; DOWN = 0x28 }
$scan = @{ SPACE = 0x39; ENTER = 0x1C; ESC = 0x01; LEFT = 0x14B; UP = 0x148; RIGHT = 0x14D; DOWN = 0x150 }
$rows = @("QWERTYUIOP", 0x10), @("ASDFGHJKL", 0x1E), @("ZXCVBNM", 0x2C)          # scan codes: the place of the key, not its letter
foreach ($r in $rows) { for ($i = 0; $i -lt $r[0].Length; $i++) { $c = [string]$r[0][$i]; $vk[$c] = [int][char]$c; $scan[$c] = $r[1] + $i } }
$build = (Join-Path (Split-Path $PSScriptRoot) ".skate\play\build")
$began = Get-Date
$until = $began.AddSeconds($Wait); $window = [IntPtr]::Zero
while ($window -eq [IntPtr]::Zero -and (Get-Date) -lt $until) {
  $game = Get-CimInstance Win32_Process -Filter "Name='java.exe' or Name='javaw.exe'" | Where-Object { $_.CommandLine -like "*$build*" }
  foreach ($g in $game) { $w = [Win]::Find($g.ProcessId); if ($w -ne [IntPtr]::Zero) { $window = $w; Write-Output "window of process $($g.ProcessId)" } }
  Start-Sleep -Milliseconds 200
}
if ($window -eq [IntPtr]::Zero) { Write-Output "no game window"; exit 1 }
$logs = Join-Path (Split-Path $PSScriptRoot) "Captures\scenarios\*\game-log.jsonl"
$loaded = $false
while (-not $loaded -and (Get-Date) -lt $until) {
  Start-Sleep -Milliseconds 200
  $log = Get-ChildItem $logs -ErrorAction SilentlyContinue | Where-Object { $_.CreationTime -gt $began } | Sort-Object CreationTime | Select-Object -Last 1
  if ($log) { $loaded = [bool](Select-String -Path $log.FullName -SimpleMatch "Scene $Scene loaded" -Quiet) }
}
if (-not $loaded) { Write-Output "$Scene did not load"; exit 1 }
$events = foreach ($k in $Keys.Trim() -split "\s+") {
  $p = $k -split ":"; $hold = if ($p.Count -gt 2) { [double]$p[2] } else { 0.12 }
  @{ t = [double]$p[0]; key = $p[1]; down = $true }; @{ t = [double]$p[0] + $hold; key = $p[1]; down = $false }
}
$start = Get-Date
foreach ($e in ($events | Sort-Object { $_.t })) {
  $left = $e.t - ((Get-Date) - $start).TotalSeconds
  if ($left -gt 0) { Start-Sleep -Milliseconds ([int]($left * 1000)) }
  $l = 1 -bor ($scan[$e.key] -shl 16)
  if ($e.down) { $sent = [Win]::PostMessage($window, 0x100, [IntPtr]$vk[$e.key], [IntPtr]$l) }
  else { $sent = [Win]::PostMessage($window, 0x101, [IntPtr]$vk[$e.key], [IntPtr](([int64]$l) -bor 0xC0000000L)) }
  if (-not $sent) { Write-Output "the window is gone at $($e.t) s"; exit 1 }
}
Write-Output "keys sent"
