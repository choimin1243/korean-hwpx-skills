# Visual Check

## Pass Criteria

- The notice is one page.
- The header image, school slogan, URL, phone number, and `가 정 통 신 문` title are unchanged.
- The generated title is centered in the title box and does not touch cell borders.
- Body rows have comfortable spacing; text is not clipped by the lower border.
- Date and `인천이음초등학교장` are visible near the bottom.
- No table borders, rows, or columns look distorted after saving.

## Screenshot Fallback

After opening the HWPX in Hancom Office and fitting the page to screen, this PowerShell snippet captures the current screen to a PNG:

```powershell
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
$graphics = [System.Drawing.Graphics]::FromImage($bmp)
$graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$out = "C:\Users\Public\Pictures\family-notice-check.png"
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bmp.Dispose()
$out
```

Inspect the PNG before finalizing. Regenerate if the page is crowded or uneven.
