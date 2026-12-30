$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$img=[Drawing.Image]::FromFile("$PSScriptRoot\Zdroj.png")
$sizes=16,20,24,32,40,48,64,96,128,256
$buf=[IO.MemoryStream]::new()
$bw=[IO.BinaryWriter]::new($buf)
$bw.Write([uint16]0)
$bw.Write([uint16]1)
$bw.Write([uint16]$sizes.Length)
$offset=6+16*$sizes.Length
$frames=[Collections.ArrayList]::new()
foreach($dim in ($sizes+@(70,150,310,620))){
    $bmp=[Drawing.Bitmap]::new($dim,$dim)
    $g=[Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.DrawImage($img,0,0,$dim,$dim)
    $g.Dispose()
    if($dim -in $sizes){
        $m=[IO.MemoryStream]::new()
        $bmp.Save($m,[Drawing.Imaging.ImageFormat]::Png)
        $bw.Write([byte]($dim%256))
        $bw.Write([byte]($dim%256))
        $bw.Write([uint16]0)
        $bw.Write([uint16]1)
        $bw.Write([uint16]32)
        $bw.Write([int]$m.Length)
        $bw.Write([int]$offset)
        $offset+=$m.Length
        [void]$frames.Add($m.ToArray())
        $m.Dispose()
    }else{
        $bmp.Save("$PSScriptRoot\Tile$dim.png",[Drawing.Imaging.ImageFormat]::Png)
    }
    $bmp.Dispose()
}
foreach($bytes in $frames){$bw.Write([byte[]]$bytes)}
[IO.File]::WriteAllBytes("$PSScriptRoot\Lettering.ico",$buf.ToArray())
$bw.Dispose()
$img.Dispose()
& 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /target:winexe /codepage:65001 /win32icon:Lettering.ico /out:Lettering.exe Lettering.cs
