# 搜索引擎 Dork 速查（阶段 1 找资产的被动补充面）

> 来源：攻防演练实战复盘（神农Sec，2026-09 融入）。搜索引擎 dorking 是零发包的被动信息搜集面，
> 与三平台测绘互补——它索引的是"页面内容"而不是"端口/banner"，常能捞出测绘平台没有的后台、
> 文档、报错路径。示例统一用 `site:edu.cn`，实战替换为 `site:<目标域名>`。

## 1. 报错站救活（site: 反查，先做）

打开目标域名报错/空白/没信息时，**别人到此放弃，这里先救一把**：用 `site:xxx.com` 搜该域，
经常能搜到同一站点的其他存活路径（旧入口、未删页面、缓存页），从那里继续打该站资产。
搜到的每条 URL 都回填资产台账并进探活队列。

```
site:target.com
site:target.com -www          # 排除主站，专捞子域/旁站
```

## 2. 登录入口与后台

```
site:edu.cn intext:管理|后台|登陆|用户名|密码|验证码|系统|帐号|admin|login|sys|password|username
site:edu.cn inurl:login|admin|manage|manager|admin_login|login_admin|system|boss|master
```

## 3. 漏洞倾向参数（inurl 组合，命中即回填候选清单再逐个验证）

```
# 注入倾向
site:edu.cn inurl:id|aspx|jsp|php|asp
# SQL 注入倾向参数
inurl:id= | inurl:pid= | inurl:category= | inurl:cat= | inurl:action= | inurl:sid= | inurl:dir= site:edu.cn
# XSS 倾向参数
inurl:q= | inurl:s= | inurl:search= | inurl:query= | inurl:keyword= | inurl:lang= site:edu.cn
# 重定向倾向参数
inurl:url= | inurl:return= | inurl:next= | inurl:redirect= | inurl:redir= | inurl:ret= | inurl:r2= | inurl:page= site:edu.cn
# SSRF 倾向参数
inurl:http | inurl:url= | inurl:path= | inurl:dest= | inurl:html= | inurl:data= | inurl:domain= | inurl:page= site:edu.cn
# LFI 倾向参数
inurl:include | inurl:dir | inurl:detail= | inurl:file= | inurl:folder= | inurl:inc= | inurl:locate= | inurl:doc= | inurl:conf= site:edu.cn
# RCE 倾向参数
inurl:cmd | inurl:exec= | inurl:query= | inurl:code= | inurl:do= | inurl:run= | inurl:read= | inurl:ping= site:edu.cn
# 敏感参数
inurl:email= | inurl:phone= | inurl:password= | inurl:secret= site:edu.cn
```

> 倾向参数 ≠ 漏洞，产出的是**候选清单**；验证属下游渗透链路，本包只做搜集与入账。

## 4. 文件上传面

```
site:edu.cn inurl:file|load|editor|Files
site:edu.cn "choose file"
```

## 5. 敏感信息与敏感文件

```
# 敏感信息关键词（按目标类型换词：默认密码/学号/工号/内部/账号）
site:edu.cn ("默认密码" OR "学号" OR "工号")
# 后台接口与配置探测
site:edu.cn (inurl:login OR inurl:admin OR inurl:index OR inurl:登录) OR (inurl:config | inurl:env | inurl:setting | inurl:backup | inurl:php)
# 文档类型文件
site:edu.cn filetype:txt OR filetype:xls OR filetype:xlsx OR filetype:doc OR filetype:docx OR filetype:pdf
# 高危扩展名（备份/配置/脚本/版本控制）
site:edu.cn ext:log | ext:txt | ext:conf | ext:cnf | ext:ini | ext:env | ext:sh | ext:bak | ext:backup | ext:swp | ext:old | ext:~ | ext:git | ext:svn | ext:htpasswd | ext:htaccess
```

## 6. API 文档与第三方托管面

```
# API 文档
inurl:apidocs | inurl:api-docs | inurl:swagger | inurl:api-explorer site:edu.cn
# 代码片段泄露
site:pastebin.com edu.cn
# 云存储 / 构件库 / BaaS
site:s3.amazonaws.com edu.cn
site:jfrog.io edu.cn
site:firebaseio.com edu.cn
# 中间件状态页
site:*/server-status apache
# CMS 特征
inurl:/wp-admin/admin-ajax.php
```

## 7. 使用要点

- **零发包、不触发 WAF**，适合主动探测受限或想保持隐蔽的场景；与 crt.sh/三平台并列为被动三源。
- 搜索引擎只索引已收录页面——新站、内网系统、robots 屏蔽页搜不到，**搜不到 ≠ 不存在**，不能以此收口。
- Google 需代理时可换 Bing/DuckDuckGo 同语法；中文 intext 关键词在必应命中率往往更高。
- 命中结果统一回填台账（来源记 `googledork`），与被动 DNS、CT 日志交叉即影子资产信号（见 `03-expansion-methodology.md` §3）。
