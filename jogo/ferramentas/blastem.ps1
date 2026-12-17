# Joga uma ROM no BlastEm sem precisar da tela: fotos internas em out/fotos_blastem (.ppm) e, se pedido, o som em arquivo (float, 48 kHz, 2 canais).
# Uso: powershell -File ferramentas/blastem.ps1 -rom C:\...\rom.bin -saida C:\...\out\bl -tempos "10:50,24:0D,27:41,30" [-som C:\...\som.raw]
# tempos: segundo:tecla em hexadecimal (50 = foto, 0D = START, 41 = A, 25 a 28 = setas); o ultimo, sem tecla, e quando fechar. Som e fotos em rodadas separadas.
param([string]$rom,[string]$saida,[string]$tempos,[int]$w=1280,[int]$h=960,[string]$som="")
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;using System.Runtime.InteropServices;
public class J{[DllImport("user32.dll")]public static extern bool GetClientRect(IntPtr h,out R r);[DllImport("user32.dll")]public static extern bool ClientToScreen(IntPtr h,ref P p);
[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr dc,uint f);[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")]public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);[DllImport("user32.dll")]public static extern uint MapVirtualKey(uint c,uint t);
public static void Tecla(IntPtr h,uint v,bool b){uint s=MapVirtualKey(v,0);PostMessage(h,b?0x100u:0x101u,(IntPtr)v,(IntPtr)(long)(1u|(s<<16)|(v>=0x25&&v<=0x28?1u<<24:0u)|(b?0u:0xC0000000u)));}
public struct R{public int l,t,r,b;} public struct P{public int x,y;}}
"@
[J]::SetProcessDPIAware() | Out-Null
$pasta="$PSScriptRoot\..\out\blastem"; $fotos="$PSScriptRoot\..\out\fotos_blastem"; New-Item -ItemType Directory -Force $fotos | Out-Null
if(-not (Test-Path $pasta)){                      # copia so para teste: a do autor nao e mexida
  Copy-Item -Recurse "$PSScriptRoot\..\..\ferramentas\blastem\blastem-win32-0.6.2" $pasta
  $c=(Get-Content "$pasta\default.cfg") -replace '^(\s*)screenshot_path .*',('$1screenshot_path '+((Resolve-Path $fotos).Path -replace '\\','/')) -replace '^(\s*)screenshot_template .*','$1screenshot_template f_%H%M%S.ppm'
  [IO.File]::WriteAllLines("$pasta\default.cfg",$c) }
$exe=(Resolve-Path "$pasta\blastem.exe").Path
if($som){$env:SDL_AUDIODRIVER="disk";$env:SDL_DISKAUDIOFILE=$som}
$p=Start-Process $exe -ArgumentList "`"$rom`"",$w,$h -PassThru -RedirectStandardOutput "$saida-saida.txt" -RedirectStandardError "$saida-erro.txt" -WorkingDirectory (Split-Path $exe)
$t0=Get-Date
foreach($x in $tempos.Split(',')){
  $s,$k=$x.Split(':')
  $falta=[double]$s-((Get-Date)-$t0).TotalSeconds; if($falta -gt 0){Start-Sleep -Milliseconds ([int]($falta*1000))}
  if($k){ $p.Refresh(); $v=[Convert]::ToUInt32($k,16); [J]::Tecla($p.MainWindowHandle,$v,$true); Start-Sleep -Milliseconds 80; [J]::Tecla($p.MainWindowHandle,$v,$false)
    if($k -eq '50'){ $h=$p.MainWindowHandle; $a=Get-Date; while(((Get-Date)-$a).TotalSeconds -lt 3){ Start-Sleep -Milliseconds 30; $p.Refresh(); if($p.MainWindowHandle -ne $h){ [J]::PostMessage($p.MainWindowHandle,0x111,[IntPtr]2,[IntPtr]0)|Out-Null; [J]::PostMessage($p.MainWindowHandle,0x111,[IntPtr]1,[IntPtr]0)|Out-Null; while($p.MainWindowHandle -ne $h -and ((Get-Date)-$a).TotalSeconds -lt 3){Start-Sleep -Milliseconds 20;$p.Refresh()}; break } }
      $t0=$t0.AddSeconds(((Get-Date)-$a).TotalSeconds) }
    continue }
  $p.Refresh(); $r=New-Object J+R; [J]::GetClientRect($p.MainWindowHandle,[ref]$r)|Out-Null
  $b=New-Object System.Drawing.Bitmap ([Math]::Max(1,$r.r)),([Math]::Max(1,$r.b)); $g=[System.Drawing.Graphics]::FromImage($b); $dc=$g.GetHdc()
  [J]::PrintWindow($p.MainWindowHandle,$dc,3)|Out-Null; $g.ReleaseHdc($dc); $b.Save("$saida-$s.png"); Write-Output "$s $($r.r)x$($r.b)"
}
Stop-Process -Id $p.Id
