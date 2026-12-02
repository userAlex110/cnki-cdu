# CNKI-CDU 工作流与踩坑记录

## 1. 检索

知网检索页：
```
https://kns.cnki.net/kns8s/defaultresult/index?kw=<URL编码的关键词>
```

结果行选择器（与 `cnki-mcp` 的 `search_parser.py` 一致）：
```
#gridTable .result-table-list tbody tr
#gridTable table tbody tr
#gridTable dl.result-detail-list dd
.result-list .result-item
.result-item
```
字段：
- 题名/链接：`td.name a[href*='/kcms2/article/abstract']`
- 作者：`td.author a`
- 期刊：`td.source a`
- 日期：`td.date`

检索优先走 **Kimi 浏览器扩展**（日常 Edge/Chrome 已登录成都大学），页面是动态
渲染的，导航后轮询结果（最多约 25 秒）。扩展没连上时自动退回 Playwright 持久化配置。
两个后端都不可用时，脚本应明确提示安装扩展或 Playwright，而不是只报导入错误。
检索不能只靠 Python 标准库：知网结果页是动态渲染的。

## 2. 下载（默认：Kimi 扩展 + 真实浏览器）

知网文章页（`/kcms2/article/abstract?v=...`）底部的下载按钮有两种：

```html
<!-- 期刊论文 -->
<a id="pdfDown" href="https://bar.cnki.net/bar/download/order?id=...">PDF下载</a>

<!-- 硕博论文：两个 a.cajDown，分别对应 CAJ / PDF -->
<a id="cajDown" href="https://bar.cnki.net/bar/download/order?id=...">PDF下载</a>
```

**首选做法（无需 Playwright）**：

1. 用 Kimi 扩展 `navigate` 到文章页，轮询找到**可见**的「PDF下载」锚点：
   `#pdfDown`、`a.cajDown`、`a[href*="bar.cnki.net/bar/download"]`，
   文字匹配 `PDF下载`（不要点 CAJ）。
2. 普通 `click`（`el.click()`）在 Chrome 里**不会触发下载**（合成点击被
   自动下载策略忽略，网络里也看不到请求）。
3. 用 CDP 可信点击：`Emulation.setFocusEmulationEnabled` →
   `Input.dispatchMouseEvent`（mousePressed/mouseReleased）→ 关闭焦点模拟。
   这一步会真正触发浏览器下载。
4. `Page.setDownloadBehavior` / `Browser.setDownloadBehavior` 在当前扩展里
   不可用（报 “Cannot not access browser-level commands”），所以下载会进入
   浏览器**默认下载目录**。脚本会扫描：
   - `~/Downloads`
   - macOS：Chrome/Edge 各 Profile `Preferences` 里的 `download.default_directory`
   - Windows：`%LOCALAPPDATA%\Google\Chrome\User Data\*\Preferences` 与 Edge 同理
   - Linux：`~/.config/google-chrome|chromium|microsoft-edge/*/Preferences`
   等文件大小稳定后，移动到资料目录。
5. 若 90 秒内没出现新文件：可能是 Chrome 拦截了下载（看右上角下载栏）或
   设置了“每次询问保存位置”，脚本会给出提示。

**兜底做法（Playwright）**：扩展不可用时才用，代码见
`cnki_cdu.py` 的 `download_via_playwright()`。要点击可见的「PDF下载」
（期刊页 `#pdfDown`，硕博论文页是 `a.cajDown` 里的「PDF下载」），不要只点 `#pdfDown`，也不要点 CAJ。

注意：
- 直接 `fetch(按钮.href)` 会因跨域/CORS 失败。
- 直接导航到 `bar.cnki.net` 会报“来源应用不正确(01)”，必须由页面点击触发。
- Playwright 需要独立浏览器配置 `~/.cnki-cdu/profile`，且部分网络环境下
  `Page.goto` 会超时——所以它只作兜底，不作为同学的主路径。
- 登录态必须发生在当前后端使用的浏览器里：
  - Kimi 路径：在日常 Edge/Chrome 登录；`login` 在扩展已连接时应打开日常浏览器。
  - Playwright 路径：必须运行 `login`，登录态只保存在 `~/.cnki-cdu/profile`，
    不会写回日常浏览器。
  - 校内走 IP 登录；校外走 CARSI 统一认证：
  `https://fsso.cnki.net/Shibboleth.sso/Login?entityID=https://idp.cdu.edu.cn/idp/shibboleth&target=https://fsso.cnki.net/secure/default.aspx`
  入口页：`https://lib.cdu.edu.cn/info/1055/1254.htm`
- 知网建议文件名有时是 URL 编码的，Playwright 兜底下载后要
  `urllib.parse.unquote`。
- 不要用 `uvx --from cnki-mcp` 跑本脚本。需要 Playwright 时用
  `uvx --with playwright python cnki_cdu.py ...`。

## 3. 书籍封面（豆瓣）

中国网络访问不了 Google Books / Open Library（超时），封面以豆瓣为主：

1. **免登录 JSON 接口**（首选）：
   ```
   https://book.douban.com/j/subject_suggest?q=<书名或ISBN>
   ```
   需要 `User-Agent` + `Referer: https://book.douban.com/`；返回
   `title / author_name / year / url / pic`（`pic` 是小图）。
2. **尺寸升级**：把
   `https://img3.doubanio.com/view/subject/s/public/<id>.jpg`
   改成 `/l/public/<id>.jpg`（大图约 355×500），
   下载图片时带 `Referer: https://book.douban.com/`，否则返回
   `cdn error 001`（HTTP 418）。
3. **网页搜索兜底**：`https://search.douban.com/book/subject_search?search_text=<q>`
   在真实浏览器里打开，页面有 `window.__DATA__.items[].cover_url`；
   本技能通过 Kimi 扩展的 `evaluate` 取。豆瓣网页搜索可能要求登录，
   所以默认先试 JSON 接口。
4. **外文书籍兜底**：`cover --isbn` 会尝试 Open Library
   （`https://openlibrary.org/search.json?isbn=...` +
   `https://covers.openlibrary.org/b/id/<cover_i>-l.jpg`），
   国内网络通常不可达，失败即跳过。

## 4. 截图兜底（PDF 拿不到时）

1. 优先用 Kimi 扩展：`shot` 会导航到页面、等 8 秒、按视口截图，
   文件直接写入 `参考文献资料/04_摘要截图/截图_<页面标题>.png`。
   扩展控制的是**日常浏览器**，所以出版社/知网的登录态都在。
2. 扩展不可用时退回 Playwright：`page.screenshot(full_page=True)`。
3. 付费英文文献的截图建议包含：题名、作者、DOI、摘要、期刊名。
   页面被 CAPTCHA 拦住时，改开 Semantic Scholar：
   `https://api.semanticscholar.org/graph/v1/paper/DOI:<doi>?fields=title,url`
   取 `url` 截图。
4. 截图命名建议 `作者_年份_题名`，和参考文献条目对应。

## 5. 归档整理（organize）

`organize` 扫描资料根目录（默认 `./参考文献资料`），按规则移动：

| 文件 | 判定 | 目标 |
|---|---|---|
| `.pdf` 文件名含中文 | 中文论文 | `02_中文论文/` |
| `.pdf` 纯英文文件名 | 外文论文 | `03_外文论文/` |
| 图片名含「封面/cover/书封」 | 书籍封面 | `01_图书类/` |
| 其他图片 | 摘要截图 | `04_摘要截图/` |
| 其他后缀 | 不移动，报告列出 | 原位 |

- 重名文件自动加 `_1` 后缀，不覆盖。
- 每次整理后重写 `资料清单.md`（按类别列出文件名/大小/修改时间）。
- `--dry-run` 只预览不移动。

## 6. Zotero 附件（仅当用户明确要求时）

> 默认不使用：用户没提 Zotero 时，只用本地 `参考文献资料/` 文件夹管理。
> 只有用户明确说「挂到 Zotero / 用 Zotero 管理」时才执行本节。

Zotero 7+ 的本地 API 可写，但需要两步头：
```
Zotero-Server-ID: <从任意响应头 Zotero-Server-ID 取>
Zotero-API-Key: <POST /api/local/authorize 获取>
```
授权：
```bash
curl -s -X POST http://127.0.0.1:23119/api/local/authorize \
  -H 'Content-Type: application/json' \
  -H 'Zotero-Server-ID: <SID>' \
  -d '{"appName":"cnki-cdu"}'
# -> {"key":"...","remember":true}
```

上传 PDF 为存储附件（`imported_file`）三步：
1. 创建附件条目：
   ```json
   {"itemType":"attachment","linkMode":"imported_file","parentItem":"<父条目key>",
    "title":"Full Text PDF","filename":"xxx.pdf","contentType":"application/pdf"}
   ```
2. 授权上传（`application/x-www-form-urlencoded`，`If-None-Match: *`）：
   `md5=...&filename=...&filesize=...&mtime=<毫秒>&contentType=application/pdf`
   → 返回 `{url, uploadKey}`。
3. POST 字节到 `url`（`Content-Type: application/pdf`），再 POST
   `/items/<附件key>/file`，body `upload=<uploadKey>`，同样带 `If-None-Match: *`。

图片同理，`contentType` 改 `image/png` 或 `image/jpeg`。

## 7. 外文出版社（不归知网管）

| 出版社 | 尝试 | 结果/做法 |
|---|---|---|
| Wiley (Hindawi) | 真实浏览器过 Cloudflare 后 `fetch('/doi/pdfdirect/<doi>')` | 可拿到 PDF；Chrome 下载会被拦，用本地接收端口 |
| Taylor & Francis | `/doi/pdf/<doi>?needAccess=true` | 同上，CC-BY 可拿 |
| KoreaScience / IJFIS | `https://www.ijfis.org/journal/download_pdf.php?doi=...` | 直接导航会触发下载到 ~/Downloads |
| Springer | `/content/pdf/<doi>.pdf` | 无权限时返回 204/空；页面显示 “Log in via an institution” |
| Elsevier / ScienceDirect | `/pii/<PII>/pdfft?...` | 机器人验证/CAPTCHA，脚本拿不到 |
| IEEE Xplore | `stamp.jsp?arnumber=...` | 返回 HTML，需订阅 |

### 本地接收端口（绕过 Chrome 下载限制）

在 `127.0.0.1:8765` 起一个只收 POST 的小服务，浏览器页面里：
```js
const r = await fetch(pdfUrl, {credentials:"include"});
const buf = await r.arrayBuffer();
const b = new Blob([buf], {type:"text/plain"}); // 避免 CORS 预检
await fetch("http://127.0.0.1:8765/?name=xxx.pdf", {method:"POST", body:b, mode:"no-cors"});
```
HTTPS 页面访问 `http://127.0.0.1` 一般被视为可信来源；`text/plain` 是 CORS 安全类型，
可避免预检。端口服务把原始字节写成文件。

### 截图兜底

实在拿不到 PDF 时：
1. 打开出版社摘要页，等 8–10 秒。
2. 用 Kimi 扩展 `screenshot`（即本技能的 `shot` 命令）保存 PNG。
3. 若页面是 “Are you a robot?”/CAPTCHA，改开 Semantic Scholar：
   `https://api.semanticscholar.org/graph/v1/paper/DOI:<doi>?fields=title,url`
   取 `url`，截图该页（含题名、作者、DOI、TLDR）。
4. （仅当用户要求 Zotero 时）把 PNG 作为 `image/png` 附件挂到条目，
   标题写“摘要页截图（付费未下载）”。

## 8. 复用清单

- 装扩展：`install-extension`（自动运行官方 install.sh / install.ps1，
  没连上再打开商店）。
- 自检：`doctor [--deep]`。
- 检索：`search` → 拿到 `url`。
- 下载：`download` / `batch` → PDF（默认 `参考文献资料/02_中文论文/`），
  走 Kimi 扩展 + 真实浏览器可信点击。
- 书封：`cover "书名 作者"` → `01_图书类/`。
- 兜底：`shot <摘要页URL>` → `04_摘要截图/`。
- 整理：`organize` → 分类 + `资料清单.md`。
- Zotero：仅当用户明确要求。
- 外文 OA：真实浏览器 + `pdfdirect`/出版社 PDF + 本地接收端口。
- 付费外文：DOI 链接保留；截图兜底。
- 不要用 Sci-Hub 等非授权渠道；只走学校订阅、OA、作者/机构仓库。
