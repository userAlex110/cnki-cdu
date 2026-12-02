# 给成都大学同学：从零开始的准备指引

这份文档面向第一次使用本技能的同学。全程大约 5 分钟。
请按下面的顺序做：**先装技能，再补浏览器后端，最后登录知网。**

## 你需要准备什么

- 一台能在本机执行命令的 AI 客户端：Claude Code、Cursor、Codex、Kimi Code 或 OpenCode（网页版纯聊天不行）
- Python 3
- 若要检索或下载论文：Edge 或 Chrome（推荐装 Kimi 扩展），或作为备选的 Playwright
- 成都大学统一身份认证账号（学号 + 密码）
- 校园网，或能访问学校 CARSI 的网络

只整理已经下载好的文件时，有 Python 3 和本技能就够了，不必装浏览器扩展。

---

## 第 1 步：安装本技能

在仓库根目录运行安装脚本（把本技能复制到本机客户端的技能目录）：

```bash
# macOS / Linux
git clone https://github.com/userAlex110/cnki-cdu.git
bash cnki-cdu/install.sh
```

```powershell
# Windows PowerShell
git clone https://github.com/userAlex110/cnki-cdu.git
.\cnki-cdu\install.ps1
```

脚本会自动识别本机客户端。常见安装位置：

| 客户端 | 技能目录 |
|---|---|
| Claude Code | `~/.claude/skills/cnki-cdu` |
| Cursor | `~/.cursor/skills/cnki-cdu`（两个界面都要用时，也会装到 `~/.agents/skills/cnki-cdu`） |
| Codex | `~/.agents/skills/cnki-cdu` |
| OpenCode | `~/.config/opencode/skills/cnki-cdu`（它也会读 `~/.claude/skills` 和 `~/.agents/skills`） |

Windows 把 `~` 写成 `%USERPROFILE%`。重新打开客户端后生效。
只想手动复制也可以：把 `cnki-cdu/` 文件夹放到上表中的对应目录。

下面命令里的 `<脚本>` 请换成实际路径，例如
`~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py`。
Windows 用 `python` 代替 `python3`。

## 第 2 步：自检，看还缺什么

```bash
python3 <脚本> doctor
```

怎么读结果：

- 若只想整理本地文件：到这里就可以开始用 `organize`。
- `[OK] Kimi 浏览器扩展：已连接`：检索/下载可以直接走日常浏览器。
- 扩展未连接，但 Playwright 可用：也可以检索/下载，只是要在 Playwright 窗口里单独登录。
- 两个后端都没有：先做第 3 步，再重跑 `doctor`。

想连知网登录态一起查：加 `--deep`。

还没有 `uv` 也不要紧。Kimi 主路径不需要它。若后面要装 Playwright 兜底，再安装
[uv](https://docs.astral.sh/uv/) 会方便一些。

## 第 3 步：补上浏览器后端（检索/下载时才需要）

### 推荐：Kimi 浏览器扩展

它控制你**日常在用的** Edge / Chrome，直接用浏览器里已经登录的知网身份，
不必把账号密码交给脚本。

```bash
python3 <脚本> install-extension
```

这条命令会：

1. 自动运行 Kimi 官方安装脚本，装好本地桥接服务：

   | 系统 | 官方安装命令 |
   |---|---|
   | macOS / Linux | `curl -fsSL https://cdn.kimi.com/webbridge/install.sh \| bash` |
   | Windows | `irm https://cdn.kimi.com/webbridge/install.ps1 \| iex` |

2. 若扩展还没装上，按默认浏览器打开扩展商店（**优先 Edge**，国内可直接访问；Chrome 商店可能需要代理）。默认浏览器不是 Edge/Chrome 时，换用 Edge 后再运行 `install-extension --browser edge`。
3. 在商店点「获取 / 添加到浏览器」，然后重跑 `doctor`，看到「Kimi 浏览器扩展：已连接」即可。

想先看命令、不实际安装：加 `--dry-run`。本地服务已经装好、只差扩展：加 `--store-only`。

### 备选：Playwright（不装扩展时）

```bash
uvx --with playwright python -m playwright install chromium
```

不要使用 `uvx --from cnki-mcp`：那是另一个第三方知网项目，不是本技能的依赖。

## 第 4 步：用成都大学身份登录知网

登录必须发生在**当前后端正在使用的那套浏览器**里。

学校图书馆的知网入口页：
<https://lib.cdu.edu.cn/info/1055/1254.htm>

**如果走 Kimi 扩展（日常浏览器）**

- 校内：打开 <https://www.cnki.net/>，弹出登录窗时点「**IP登录**」，顶部显示「成都大学」即成功。
- 校外：在入口页点「CARSI 点击登录」，用学号和密码认证。也可以运行 `python3 <脚本> login`——扩展已连接时，它会在日常浏览器里打开登录页，而不是另开一套 Playwright。

**如果走 Playwright 兜底**

必须运行 `python3 <脚本> login`（没有 Playwright 时改用 `uvx --with playwright python <脚本> login`），在弹出的窗口里完成 CARSI 或 IP 登录。
这套登录态只保存在 `~/.cnki-cdu/profile`，不会出现在你日常的 Edge/Chrome 里。

登录态始终只留在你自己的电脑上，本技能不收集、不上传账号信息。

## 第 5 步：开始用

在 AI 里直接说：

> 帮我检索“两轮自平衡 模糊控制”，下载前 3 篇 PDF，再按类别整理好。

文件会保存到当前目录新建的 `参考文献资料/` 文件夹：

```
参考文献资料/
├── 01_图书类/     # 书籍封面
├── 02_中文论文/   # 中文论文 PDF
├── 03_外文论文/   # 外文论文 PDF
├── 04_摘要截图/   # 拿不到 PDF 时的摘要页截图
└── 资料清单.md
```

下载完成后，技能会顺手给你一些「文献怎么读、怎么引」的建议；不需要的话直接忽略即可。

---

## 常见问题

**Q：只安装技能，不装 Kimi 插件，可以吗？**
可以，但能力不同。整理本地文件、多数书封下载：可以。检索、下载 PDF、摘要截图：必须再选一个浏览器后端（Kimi 扩展或 Playwright）。Kimi 扩展不是技能的一部分，安装技能不会自动把它装上。

**Q：Cursor 或 Claude Code 已经能打开网页了，还要扩展吗？**
本技能的脚本不会调用这些客户端的内置浏览器。Cursor 内置浏览器使用工作区隔离的 Cookie，默认也没有你日常浏览器里的知网登录态。所以请用本技能对接的 Kimi 扩展或 Playwright，不要指望只装技能就能下论文。

**Q：扩展显示未连接？**
先确认浏览器装好了 Kimi 扩展，再运行 `kimi-webbridge start`；仍不行就重启浏览器，重跑 `kimi-webbridge status`。

**Q：`doctor` 说找不到 Playwright？**
走 Kimi 主路径时可以忽略。只有扩展不可用、需要兜底时才安装 Playwright（见第 3 步）。

**Q：Windows 上命令跑不起来？**
用 PowerShell 或 cmd，路径写成 `%USERPROFILE%\...`；中文显示成问号时执行 `chcp 65001`。脚本本身按 UTF-8 输出。

**Q：下载时提示“未找到 PDF 下载按钮”？**
① 先确认知网页面显示「成都大学」；② 登录发生在当前后端使用的浏览器里；③ 个别文献不在学校订购范围，改用截图兜底。

**Q：下载的 PDF 存在哪？**
默认在当前工作目录的 `参考文献资料/02_中文论文/`；用 `--out` 可以改。之后运行 `organize` 会再统一整理并生成清单。

## 使用须知

- 学校订购资源仅供本人学习科研使用，请勿批量导出或公开传播。
- 不要高频抓取；单次批量建议不超过 10 篇，间隔 2 秒以上。
- 只使用学校订购、OA、作者/机构仓库等授权渠道，不要使用非授权下载站。
