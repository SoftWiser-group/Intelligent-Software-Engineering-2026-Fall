param([string]$Root, [int]$Port = 8088)
# Minimal static file server equivalent to the projects' server.js (same MIME map, no-cache, 403/404).
$Root = [IO.Path]::GetFullPath($Root).TrimEnd('\')
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://127.0.0.1:$Port/")
$listener.Start()
Write-Host "serving $Root at http://127.0.0.1:$Port/"
$mime = @{
  '.html' = 'text/html; charset=utf-8'; '.js' = 'application/javascript; charset=utf-8'
  '.css' = 'text/css; charset=utf-8'; '.json' = 'application/json; charset=utf-8'
  '.md' = 'text/markdown; charset=utf-8'; '.png' = 'image/png'; '.jpg' = 'image/jpeg'
  '.jpeg' = 'image/jpeg'; '.webp' = 'image/webp'; '.ico' = 'image/x-icon'
}
while ($listener.IsListening) {
  try { $ctx = $listener.GetContext() } catch { break }
  $req = $ctx.Request; $res = $ctx.Response
  $p = ($req.Url.AbsolutePath -split '\?')[0]
  $p = [Uri]::UnescapeDataString($p)
  if ($p -eq '/') { $p = '/index.html' }
  $full = [IO.Path]::GetFullPath((Join-Path $Root $p.TrimStart('/').Replace('/', '\')))
  $status = 200; $ct = 'application/octet-stream'
  if (-not $full.StartsWith($Root + '\', [StringComparison]::OrdinalIgnoreCase)) {
    $status = 403; $body = [Text.Encoding]::UTF8.GetBytes('Forbidden'); $ct = 'text/plain; charset=utf-8'
  } elseif (-not [IO.File]::Exists($full)) {
    $status = 404; $body = [Text.Encoding]::UTF8.GetBytes('Not Found'); $ct = 'text/plain; charset=utf-8'
  } else {
    try {
      $body = [IO.File]::ReadAllBytes($full)
      $ext = [IO.Path]::GetExtension($full).ToLower()
      if ($mime.ContainsKey($ext)) { $ct = $mime[$ext] }
    } catch {
      $status = 500; $body = [Text.Encoding]::UTF8.GetBytes('Server Error'); $ct = 'text/plain; charset=utf-8'
    }
  }
  try {
    $res.StatusCode = $status
    $res.ContentType = $ct
    $res.Headers['Cache-Control'] = 'no-cache'
    $res.ContentLength64 = $body.Length
    $res.OutputStream.Write($body, 0, $body.Length)
    $res.OutputStream.Close()
  } catch {}
  Write-Host ("{0} {1} {2}" -f $status, $req.HttpMethod, $p)
}
