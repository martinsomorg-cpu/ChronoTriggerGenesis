# Foto so da janela do BlastEm, copiando os pontos da tela (PrintWindow sai branco: a janela e OpenGL). A janela tem de estar visivel.
# uso: powershell -File ferramentas\blastem_tela.ps1 saida.png
param([string]$saida = "out\bl_tela.png")
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W { [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
 [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 public struct R { public int l, t, r, b; } public struct P { public int x, y; } }
"@
[W]::SetProcessDPIAware() | Out-Null
$p = Get-Process blastem -ErrorAction Stop | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
$h = $p.MainWindowHandle; [W]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 400
$r = New-Object W+R; [W]::GetClientRect($h, [ref]$r) | Out-Null; $q = New-Object W+P; [W]::ClientToScreen($h, [ref]$q) | Out-Null
$bmp = New-Object System.Drawing.Bitmap $r.r, $r.b; $g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($q.x, $q.y, 0, 0, (New-Object System.Drawing.Size $r.r, $r.b)); $bmp.Save($saida); "$saida $($r.r)x$($r.b)"
