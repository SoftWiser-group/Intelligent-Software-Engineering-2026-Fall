[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '../..')).FullName
$encoder=[Text.UTF8Encoding]::new($false)
$read={param($p) [IO.File]::ReadAllText($p,$encoder)}
$spec=& $read (Join-Path $PSScriptRoot 'Spec.cs.txt')
$dialogue=& $read (Join-Path $PSScriptRoot 'Dialogue.cs.txt')
$dialogue=$dialogue.Replace('namespace SproutHarbor','namespace SproutHarbor.Study.Dialogue')
$core=& $read (Join-Path $root 'Assets/_Game/Editor/ShippingStudyCases.cs')
# Compile the original candidates independently; the alternate type only changes namespace.
foreach($source in @($spec,$dialogue,$core)){Add-Type -TypeDefinition $source -Language CSharp}
$options=[Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields=$true
$options.IgnoreReadOnlyProperties=$true
$reload=[Func[object,type,object]]{
    param($state,$kind)
    $json=[Text.Json.JsonSerializer]::Serialize($state,$kind,$options)
    [Text.Json.JsonSerializer]::Deserialize($json,$kind,$options)
}
$report=[ordered]@{serializer='System.Text.Json fields'; whenUtc=[DateTime]::UtcNow.ToString('o'); arms=@()}
foreach($arm in @(@('spec',[SproutHarbor.ShippingBox]),@('dialogue',[SproutHarbor.Study.Dialogue.ShippingBox]))){
    $cases=[SproutHarbor.Study.ShippingStudyCases]::Run($arm[1],$reload)
    $passed=@($cases | Where-Object passed).Length
    $report.arms+=@([ordered]@{name=$arm[0];passed=$passed;cases=@($cases | ForEach-Object {[ordered]@{group=$_.group;id=$_.id;passed=$_.passed;failure=$_.failure}})})
    Write-Output ("{0} passed={1}/{2}. Failed scenarios: {3}" -f $arm[0],$passed,$cases.Count,(($cases | Where-Object {!$_.passed}).id -join ','))
}
$logs=Join-Path $root 'Logs'
[IO.Directory]::CreateDirectory($logs) | Out-Null
[IO.File]::WriteAllText((Join-Path $logs 'ShippingStudy-dotnet.json'),($report | ConvertTo-Json -Depth 6),$encoder)
if(@($report.arms[0].cases | Where-Object {!$_.passed}).Count -gt 0 -or @($report.arms[1].cases | Where-Object {!$_.passed -and $_.group -eq 'shared'}).Count -gt 0){throw 'Unexpected shipping regression'}
