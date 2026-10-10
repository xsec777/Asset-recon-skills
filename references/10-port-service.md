# 扫端口 / 摸服务（阶段 3）

> 目标：在授权范围内，对关键 IP / 域名做全端口扫描与服务版本探测，补全"开放面"。

## 1. 工具与命令

```bash
# 全端口快速探活（naabu，Go；安装见 00-tools-manual.md §2.6）
# SYN 需 Npcap + 管理员；离线环境加 -auth=false 关掉 PD 云；-rate 务必调低
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.4 -p - -rate 500 -o ports.txt
<TOOLS_ROOT>/naabu/naabu.exe -list targets.txt -top-ports 1000 -rate 500 -j -o naabu.jsonl
# 一段出服务版本（自动调 nmap）
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.4 -nmap-cli "<TOOLS_ROOT>/nmap/nmap.exe -sV -oX naabu_nmap.xml"
# 零发包被动枚举（Shodan internetdb，仅作补充线索）
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.4 -passive

# 大网段端口发现（naabu 支持 CIDR；无管理员时自动降级 CONNECT）
<TOOLS_ROOT>/naabu/naabu.exe -host 1.2.3.0/24 -p - -rate 500 -o ports.txt

# 服务与版本探测（nmap -sV，授权范围；-T3 避免漏端口/被封）
<TOOLS_ROOT>/nmap/nmap.exe -sV -Pn -T3 --top-ports 1000 1.2.3.4
<TOOLS_ROOT>/nmap/nmap.exe -sV -Pn -p 80,443,8080,8443 1.2.3.4
```

## 2. 落到报告

`端口服务` sheet：`ip / port / protocol / service / version / state / source`
- `state`：open / filtered / closed
- `service`：nmap 识别的服务名（http-alt / ssl/http / mysql ...）
- `version`：识别到的版本（识别不出留空，勿臆测）
- `source`：naabu / nmap

## 3. 注意事项

- 🔴 **仅限授权范围主动扫描**；未授权目标只做被动测绘（阶段 1）。
- 速率（`--rate` / `-T3`）与并发要克制，避免触发目标防御或造成可用性影响。
- SYN 扫描（`-sS`）通常需要 root/管理员权限；无权限时退化为 `-sT` 全连接扫描。
- 扫描发现的非常规端口（如 6379 Redis / 27017 Mongo / 9200 ES）应作为高价值线索写进 `备注` 并进入 MD「待深入」（本包只做资产发现，不验证其弱点）。
- 云资产注意安全组/ACL：探测到 open 不代表公网可达，需结合 `urls`/`ips` 来源交叉判断。
