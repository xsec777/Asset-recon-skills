<#
.SYNOPSIS
  asset-recon 工具箱一键部署脚本（Windows / PowerShell 5.1+）。

.DESCRIPTION
  下载并解压「资产搜集 9 件套」到统一目录 <TOOLS_ROOT>：
    subfinder / httpx / naabu / crt.sh / EHole / dirsearch / ffuf（GitHub Releases 预编译包）
    OneForAll（git clone + pip 依赖）
    nmap（nmap.org 官方 zip）
   另外下载一个通用目录字典（SecLists common.txt）到 <TOOLS_ROOT>\dict\。

.PARAMETER Root
  安装根目录（即 <TOOLS_ROOT>）。默认取环境变量 ASSET_RECON_TOOLS，未设置则用 $HOME\asset-recon-tools。

.PARAMETER Only
  只安装指定工具（逗号分隔），如 -Only subfinder,httpx。默认全部。

.PARAMETER Force
  已存在时强制重新下载覆盖。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File install.ps1
  powershell -ExecutionPolicy Bypass -File install.ps1 -Root "D:\Tools\asset-recon"
  powershell -ExecutionPolicy Bypass -File install.ps1 -Only subfinder,httpx,nmap

.NOTES
  仅限授权范围内的安全测试使用。naabu 的 SYN 扫描需 Npcap + 管理员权限（无权限时自动降级 CONNECT）。
#>
param(
  [string]$Root = $(if ($env:ASSET_RECON_TOOLS) { $env:ASSET_RECON_TOOLS } else { Join-Path $HOME 'asset-recon-tools' }),
  [string[]]$Only = @(),
  [string]$PyPIMirror = '',
  [switch]$Force
)

$ErrorActionPreference = 'Stop'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

$Headers = @{ 'User-Agent' = 'asset-recon-installer' }

function Test-Wanted {
  param([string]$Name)
  if ($Only.Count -eq 0) { return $true }
  return ($Only -contains $Name)
}

function Get-LatestAssetUrl {
  param([string]$Repo, [string]$Pattern)
  $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/latest" -Headers $Headers
  $asset = $rel.assets | Where-Object { $_.name -match $Pattern } | Select-Object -First 1
  if (-not $asset) { throw "未找到匹配 '$Pattern' 的发布资产（$Repo, tag=$($rel.tag_name)）" }
  return $asset.browser_download_url
}

# 下载 zip 预编译包并解压到 <Root>\<Name>
function Install-Zip {
  param([string]$Name, [string]$Repo, [string]$Pattern)
  if (-not (Test-Wanted $Name)) { return }
  $dir = Join-Path $Root $Name
  if ((Test-Path $dir) -and -not $Force) { Write-Host "  [跳过] $Name 已存在（-Force 可覆盖）"; return }
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $url = Get-LatestAssetUrl -Repo $Repo -Pattern $Pattern
  $zip = Join-Path $env:TEMP ([IO.Path]::GetFileName($url))
  Write-Host "  [下载] $Name <- $url"
  Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
  Expand-Archive -Path $zip -DestinationPath $dir -Force
  Remove-Item $zip -Force -ErrorAction SilentlyContinue
  Write-Host "  [完成] $Name -> $dir"
}

# 下载单个 exe（dirsearch 独立二进制）
function Install-Exe {
  param([string]$Name, [string]$Repo, [string]$Pattern)
  if (-not (Test-Wanted $Name)) { return }
  $dir = Join-Path $Root $Name
  if ((Test-Path $dir) -and -not $Force) { Write-Host "  [跳过] $Name 已存在（-Force 可覆盖）"; return }
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $url = Get-LatestAssetUrl -Repo $Repo -Pattern $Pattern
  $exe = Join-Path $dir ([IO.Path]::GetFileName($url))
  Write-Host "  [下载] $Name <- $url"
  Invoke-WebRequest -Uri $url -OutFile $exe -UseBasicParsing
  Write-Host "  [完成] $Name -> $exe"
}

# OneForAll：git clone + pip 依赖
function Install-OneForAll {
  param([string]$Name = 'OneForAll')
  if (-not (Test-Wanted $Name)) { return }
  $dir = Join-Path $Root 'OneForAll'
  if ((Test-Path $dir) -and -not $Force) { Write-Host "  [跳过] OneForAll 已存在（-Force 可覆盖）"; return }
  if (Test-Path $dir) { Remove-Item $dir -Recurse -Force -ErrorAction SilentlyContinue }
  if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "未检测到 git，请先安装 Git 后再部署 OneForAll。"
  }
  Write-Host "  [克隆] OneForAll"
  git clone --depth 1 https://github.com/shmilylty/OneForAll.git $dir
  $py = if (Get-Command python -ErrorAction SilentlyContinue) { 'python' } else { 'python3' }
  Write-Host "  [依赖] pip install -r requirements.txt"
  $pipArgs = @('-m', 'pip', 'install', '-r', (Join-Path $dir 'requirements.txt'))
  if ($PyPIMirror) { $pipArgs += @('-i', $PyPIMirror) }
  & $py @pipArgs
  Write-Host "  [完成] OneForAll -> $dir"
}

# nmap：从 nmap.org 官方 dist 列表取最新 win32 zip
function Install-Nmap {
  param([string]$Name = 'nmap')
  if (-not (Test-Wanted $Name)) { return }
  $dir = Join-Path $Root 'nmap'
  if ((Test-Path $dir) -and -not $Force) { Write-Host "  [跳过] nmap 已存在（-Force 可覆盖）"; return }
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $page = Invoke-WebRequest -Uri 'https://nmap.org/dist/' -UseBasicParsing -Headers $Headers
  $m = [regex]::Matches($page.Content, 'href="(nmap-([\d.]+)-win32\.zip)"') |
       ForEach-Object {
         [PSCustomObject]@{
           File = $_.Groups[1].Value
           Ver  = try { [version]$_.Groups[2].Value } catch { [version]'0.0' }
         }
       } | Sort-Object Ver, File -Unique
  if (-not $m) { Write-Warning "未能自动定位 nmap 压缩包，请手动到 https://nmap.org/download.html 下载 zip 版并解压到 $dir"; return }
  $file = $m[-1].File
  $url = "https://nmap.org/dist/$file"
  $zip = Join-Path $env:TEMP $file
  Write-Host "  [下载] nmap <- $url"
  Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
  Expand-Archive -Path $zip -DestinationPath $dir -Force
  Remove-Item $zip -Force -ErrorAction SilentlyContinue
  Write-Host "  [完成] nmap -> $dir"
}

# 通用目录字典：SecLists common.txt
function Install-Dict {
  param([string]$Name = 'dict')
  if (-not (Test-Wanted $Name)) { return }
  $dictDir = Join-Path $Root 'dict'
  New-Item -ItemType Directory -Force -Path $dictDir | Out-Null
  $dest = Join-Path $dictDir 'common.txt'
  if ((Test-Path $dest) -and -not $Force) { Write-Host "  [跳过] dict/common.txt 已存在"; return }
  $url = 'https://raw.githubusercontent.com/danielmiessler/SecLists/master/Discovery/Web-Content/common.txt'
  Write-Host "  [下载] dict/common.txt <- SecLists"
  try { Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing }
  catch { Write-Warning "字典下载失败（可稍后手动放置到 $dest）" }
}

Write-Host "asset-recon 工具箱部署"
Write-Host "安装根目录 <TOOLS_ROOT>: $Root"
New-Item -ItemType Directory -Force -Path $Root | Out-Null

$steps = @(
  @{ Name = 'subfinder'; Action = { Install-Zip -Name 'subfinder' -Repo 'projectdiscovery/subfinder' -Pattern 'windows_amd64\.zip$' } },
  @{ Name = 'httpx';     Action = { Install-Zip -Name 'httpx'     -Repo 'projectdiscovery/httpx'     -Pattern 'windows_amd64\.zip$' } },
  @{ Name = 'naabu';     Action = { Install-Zip -Name 'naabu'     -Repo 'projectdiscovery/naabu'     -Pattern 'windows_amd64\.zip$' } },
  @{ Name = 'crt.sh';    Action = { Install-Zip -Name 'crt.sh'    -Repo 'az7rb/crt.sh'               -Pattern 'windows_amd64\.zip$' } },
  @{ Name = 'EHole';     Action = { Install-Zip -Name 'EHole'     -Repo 'EdgeSecurityTeam/EHole'     -Pattern 'EHole_windows_amd64\.zip$' } },
  @{ Name = 'ffuf';      Action = { Install-Zip -Name 'ffuf'      -Repo 'ffuf/ffuf'                  -Pattern 'windows_amd64\.zip$' } },
  @{ Name = 'dirsearch'; Action = { Install-Exe -Name 'dirsearch' -Repo 'maurosoria/dirsearch'      -Pattern 'windows-x64\.exe$' } },
  @{ Name = 'OneForAll'; Action = { Install-OneForAll } },
  @{ Name = 'nmap';      Action = { Install-Nmap } },
  @{ Name = 'dict';      Action = { Install-Dict } }
)
$failures = @()
foreach ($s in $steps) {
  try { & $s.Action }
  catch {
    Write-Warning "[$($s.Name)] 部署失败: $($_.Exception.Message)"
    $failures += $s.Name
  }
}

Write-Host ""
Write-Host "==== 完成 ===="
if ($failures.Count -gt 0) {
  Write-Warning "以下组件未完成部署: $($failures -join ', ')（可单独使用 -Only 重试或手动配置）"
}
Write-Host "把 <TOOLS_ROOT> 记为：$Root"
Write-Host "后续命令中的 <TOOLS_ROOT> 替换为该路径即可（见 references/00-tools-manual.md §4）。"
