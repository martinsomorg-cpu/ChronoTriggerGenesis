# video.ps1 entrada.avi saida.mp4 : comprime com o conversor do Windows (H.264 + AAC)
param([string]$entra, [string]$sai, [int]$taxa = 9000000, [int]$largura = 1056)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Media.Transcoding.MediaTranscoder, Windows.Media.Transcoding, ContentType = WindowsRuntime]
[void][Windows.Media.MediaProperties.MediaEncodingProfile, Windows.Media.MediaProperties, ContentType = WindowsRuntime]
$m = [System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' }
function Espera($op, $tipo) { $t = ($m | ? { $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0].MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(); $t.Result }
$a = Espera ([Windows.Storage.StorageFile]::GetFileFromPathAsync($entra)) ([Windows.Storage.StorageFile])
$p = Espera ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path $sai))) ([Windows.Storage.StorageFolder])
$b = Espera ($p.CreateFileAsync((Split-Path $sai -Leaf), [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
$f = [Windows.Media.MediaProperties.MediaEncodingProfile]::CreateMp4([Windows.Media.MediaProperties.VideoEncodingQuality]::HD720p)
$f.Video.Width = $largura; $f.Video.Height = 496; $f.Video.Bitrate = $taxa; $f.Video.FrameRate.Numerator = 60000; $f.Video.FrameRate.Denominator = 1001
$t = New-Object Windows.Media.Transcoding.MediaTranscoder
$r = Espera ($t.PrepareFileTranscodeAsync($a, $b, $f)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
if (-not $r.CanTranscode) { "nao converte: $($r.FailureReason)"; exit 1 }
$q = ($m | ? { $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' })[0].MakeGenericMethod([double]).Invoke($null, @($r.TranscodeAsync())); $q.Wait()
"mp4 pronto: $((Get-Item $sai).Length / 1MB) MB"
