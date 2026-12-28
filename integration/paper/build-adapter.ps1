param(
  [Parameter(Mandatory=$true)][string]$Root
)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$root=(Resolve-Path $Root).Path
if((Split-Path $root -Leaf) -notin @('changan-test','changan-test-fawe','changan-test-p4','changan-test-p6')){throw 'Only isolated fixture directories are supported'}
$props=Get-Content (Join-Path $root 'server.properties')
foreach($line in 'server-ip=127.0.0.1','server-port=25575','online-mode=true','level-name=changan-fixture','enable-rcon=false'){
    if($line -notin $props){throw "Missing required isolation property: $line"}
}
$we=Join-Path $root 'plugins\worldedit-bukkit-7.4.6.jar'
if((Get-FileHash -Algorithm SHA512 $we).Hash -ne '1fe3975132857093f971fed9efc601299bfa76fa7885f52a542fee41e7a0165ca9cb3cbcf5ae244474887d774d650b0db6f8f79aa80f98b245dea44f1c1b4152'){throw 'Expected WorldEdit 7.4.6 official digest'}
$cp=(@($we)+@(Get-ChildItem (Join-Path $root 'libraries') -Recurse -Filter *.jar|ForEach-Object FullName)) -join ';'
$classes=Join-Path $repo 'build\p3-classes'
New-Item -ItemType Directory $classes -Force|Out-Null
$argsFile=Join-Path $repo 'build\p3-javac.args'
@('-encoding','UTF-8','-classpath',('"'+$cp.Replace('\','/')+'"'),'-d',('"'+$classes.Replace('\','/')+'"'),('"'+(Join-Path $PSScriptRoot 'P3Adapter.java').Replace('\','/')+'"'))|Set-Content -Encoding ascii $argsFile
javac "@$argsFile"
if($LASTEXITCODE -ne 0){throw 'javac failed'}
Copy-Item (Join-Path $PSScriptRoot 'plugin.yml') (Join-Path $classes 'plugin.yml')
jar --create --file (Join-Path $root 'plugins\changan-p3-adapter.jar') -C $classes .
if($LASTEXITCODE -ne 0){throw 'jar failed'}
Get-FileHash (Join-Path $root 'plugins\changan-p3-adapter.jar')
