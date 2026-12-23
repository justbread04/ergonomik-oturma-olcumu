"""Uyarı cümlelerini Windows'un Türkçe sesiyle (Microsoft Tolga) WAV dosyasına çevirir.

    python araclar/sesleri_olustur.py

Sadece oturma/ayarlar.py'deki METINLER değişince bir kez çalıştırılır. Dosyalar sesler/
klasörüne yazılır; program çalışırken Türkçe ses kurulu olması gerekmez.
"""

import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # oturma klasörünü bulmak için

from oturma.ayarlar import METINLER, SES_KLASORU

# Windows'un konuşma motoruna PowerShell üzerinden ulaşılır; internet gerekmez.

POWERSHELL_KODU = r"""
param([string]$GirdiDosyasi, [string]$Klasor)
$ErrorActionPreference = 'Stop'
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media, ContentType = WindowsRuntime]
[void][Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime]
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Bekle($islem, [Type]$tur) {
    $gorev = $asTask.MakeGenericMethod($tur).Invoke($null, @($islem))
    $gorev.Wait(-1) | Out-Null
    $gorev.Result
}
$sentez = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$ses = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices |
    Where-Object { $_.Language -eq 'tr-TR' } | Select-Object -First 1
if ($null -eq $ses) { Write-Error 'Türkçe ses bulunamadı (Ayarlar > Zaman ve dil > Konuşma).' }
$sentez.Voice = $ses
$metinler = [IO.File]::ReadAllText($GirdiDosyasi, [Text.Encoding]::UTF8) | ConvertFrom-Json
foreach ($ozellik in $metinler.PSObject.Properties) {
    $akis = Bekle ($sentez.SynthesizeTextToStreamAsync($ozellik.Value)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
    $okuyucu = New-Object Windows.Storage.Streams.DataReader($akis.GetInputStreamAt(0))
    $boyut = [uint32]$akis.Size
    [void](Bekle ($okuyucu.LoadAsync($boyut)) ([uint32]))
    $bayt = New-Object byte[] $boyut
    $okuyucu.ReadBytes($bayt)
    [IO.File]::WriteAllBytes((Join-Path $Klasor ($ozellik.Name + '.wav')), $bayt)
}
Write-Output ('Ses: ' + $ses.DisplayName)
"""


def main():
    if sys.platform != "win32":
        sys.exit("Ses üretimi sadece Windows'ta çalışır.")
    SES_KLASORU.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as gecici:
        betik = Path(gecici) / "ses_uret.ps1"
        girdi = Path(gecici) / "metinler.json"
        # PowerShell 5.1, Türkçe karakterleri ancak BOM'lu UTF-8 dosyada doğru okur.
        betik.write_text(POWERSHELL_KODU, encoding="utf-8-sig")
        girdi.write_text(json.dumps(METINLER, ensure_ascii=False), encoding="utf-8")
        sonuc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(betik),
             str(girdi), str(SES_KLASORU)],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
    if sonuc.returncode != 0:
        sys.exit("Ses üretilemedi:\n" + sonuc.stderr.strip())
    print(sonuc.stdout.strip())
    for ad, metin in METINLER.items():
        with wave.open(str(SES_KLASORU / f"{ad}.wav")) as dosya:
            sure = dosya.getnframes() / dosya.getframerate()
        print(f"  {ad + '.wav':18s} {sure:4.1f} sn  {metin}")


if __name__ == "__main__":
    main()
