# 给成都大学同学：从零开始的准备指引

这份文档面向第一次使用本技能的同学。全程大约 5 分钟。

## 你需要准备什么

- 一台装了 [Claude Code](https://claude.com/claude-code) 的电脑（macOS / Windows 均可）
- **Edge 或 Chrome 浏览器**（Kimi 扩展只支持 Chromium 内核浏览器）
- 成都大学统一身份认证账号（学号 + 密码）
- 校园网，或能访问学校 CARSI 的网络

---

## 第 1 步：安装 Kimi 浏览器扩展——让 AI 自动装

本技能通过 Kimi 浏览器扩展控制你**日常在用的** Edge / Chrome——
它直接用你浏览器里已登录的知网身份，不需要把账号密码交给任何脚本。

**不用自己找下载包**：让 Claude Code 运行下面这条命令，它会自动完成安装：

```bash
uvx --from cnki-mcp python ~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py install-extension
```

（Windows 路径：`%USERPROFILE%\.claude\skills\cnki-cdu\scripts\cnki_cdu.py`；
Windows 下也可以用 `python` 代替 `python3`。）

这条命令会：

1. **自动运行 Kimi 官方安装脚本**，装好本地桥接服务和 AI 技能：

   | 系统 | 官方安装命令 |
   |---|---|
   | macOS / Linux | `curl -fsSL https://cdn.kimi.com/webbridge/install.sh \| bash` |
   | Windows | `irm https://cdn.kimi.com/webbridge/install.ps1 \| iex` |

2. **检查连接状态**。如果浏览器扩展还没装，会按你的默认浏览器打开扩展商店：

   | 默认浏览器 | 会发生什么 | 说明 |
   |---|---|---|
   | **Edge** | 打开 Edge 加载项商店 | ✅ **优先推荐**：国内可直接访问，无需代理 |
   | **Chrome** | 打开 Chrome 应用商店 | 可能需要代理网络 |
   | Safari / Firefox / 其他 | 提示并建议换用 Edge | 换好后运行 `install-extension --browser edge` |

3. 在商店页面点「获取 / 添加到浏览器」完成安装，然后运行 `doctor`，
   看到「Kimi 浏览器扩展：已连接」就大功告成。

> 想先看看会执行什么命令、不实际安装：加 `--dry-run`。
> 本地服务已经装好、只差扩展：加 `--store-only`。

## 第 2 步：用成都大学身份登录知网

学校图书馆的知网入口页：
<https://lib.cdu.edu.cn/info/1055/1254.htm>

**校内（校园网 IP）**

1. 直接打开 <https://www.cnki.net/>。
2. 如果弹出登录窗口，点窗口下方的「**IP登录**」。
3. 页面顶部显示「成都大学」即成功。

**校外（宿舍/家里）**

1. 在入口页点「CARSI 点击登录」，跳到学校统一身份认证。
2. 用学号和密码登录，自动跳回知网。
3. 页面顶部显示「成都大学」即成功。

> 登录态保存在你自己的浏览器里。之后本技能检索、截图都会复用这个登录态。

## 第 3 步：安装本技能

本技能是 [ai-skills](https://github.com/userAlex110/ai-skills) 合集的一部分：

```bash
# macOS / Linux
git clone https://github.com/userAlex110/ai-skills.git
bash ai-skills/install.sh
```

```powershell
# Windows PowerShell
git clone https://github.com/userAlex110/ai-skills.git
.\ai-skills\install.ps1
```

脚本会把技能复制到 `~/.claude/skills/cnki-cdu`（Windows 为
`%USERPROFILE%\.claude\skills\cnki-cdu\`）。重新打开 Claude Code 即生效。

## 第 4 步：自检

```bash
uvx --from cnki-mcp python ~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py doctor
```

Windows 把路径换成
`%USERPROFILE%\.claude\skills\cnki-cdu\scripts\cnki_cdu.py` 即可。

期望看到：

- `[OK] Kimi 浏览器扩展：已连接`
- `[!!] 未找到 Playwright` 不影响使用——下载默认走真实浏览器，
  Playwright 只是扩展失效时的兜底
- 想连知网登录态一起查：加 `--deep`

> 没装 `uv` 的话，先装：[uv 安装说明](https://docs.astral.sh/uv/)。
> Windows：`powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`；
> macOS / Linux：`curl -LsSf https://astral.sh/uv/install.sh | sh`。

## 第 5 步：开始用

在 Claude Code 里直接说：

> 帮我检索“两轮自平衡 模糊控制”，下载前 3 篇 PDF，再按类别整理好。

文件会保存到当前目录新建的 `参考文献资料/` 文件夹，结构如下：

```
参考文献资料/
├── 01_图书类/     # 书籍封面
├── 02_中文论文/   # 中文论文 PDF
├── 03_外文论文/   # 外文论文 PDF
├── 04_摘要截图/   # 拿不到 PDF 时的摘要页截图
└── 资料清单.md
```

下载完成后，技能会顺手给你一些「文献怎么读、怎么引」的建议；
不需要的话直接忽略即可。

---

## 常见问题

**Q：扩展显示未连接？**
先确认浏览器装好了 Kimi 扩展，再运行 `kimi-webbridge start` 启动本地服务；
仍不行就重启浏览器，重跑 `kimi-webbridge status`。

**Q：`doctor` 说找不到 Playwright？**
正常使用不需要 Playwright：下载默认走你的真实浏览器（Kimi 扩展）。
只有扩展失效、需要兜底时才需要它，手动安装：

```bash
pip3 install playwright
python3 -m playwright install chromium
```

（Windows 把 `pip3` / `python3` 换成 `pip` / `python`。）

**Q：Windows 上命令跑不起来？**
确认用的是 PowerShell 或 cmd，路径写成 `%USERPROFILE%\...`；
中文字符显示成问号时，把终端编码改成 UTF-8（PowerShell：
`chcp 65001`）。脚本本身已按 UTF-8 输出。

**Q：Windows 上文件名太长/带特殊字符？**
脚本会自动清理 Windows 非法字符、保留名和结尾的点，并限制长度，
不会出现“文件名无效”的问题。

**Q：下载时提示“未找到 PDF 下载按钮”？**
① 先确认知网页面显示「成都大学」；② 校内用 IP 登录、校外走 CARSI；
③ 个别文献不在学校订购范围，属于付费内容，可以改用截图兜底。

**Q：下载的 PDF 存在哪？**
默认在当前工作目录的 `参考文献资料/02_中文论文/`；用 `--out` 可以改。
之后运行 `cnki_cdu.py organize` 会再统一整理并生成清单。

**Q：会把我的知网账号信息泄露吗？**
不会。登录态只保存在你本机的浏览器配置里；本技能只在本机运行，
不收集、不上传任何账号信息。

## 使用须知

- 学校订购资源仅供本人学习科研使用，请勿批量导出或公开传播。
- 不要高频抓取；单次批量建议不超过 10 篇，间隔 2 秒以上。
- 只使用学校订购、OA、作者/机构仓库等授权渠道，不要使用非授权下载站。
