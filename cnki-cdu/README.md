# CNKI-CDU

给**成都大学（CDU）同学的 Claude Code 技能**：用学校的知网（CNKI）权限，
把你毕设/论文需要的引用资料下载下来，并按类别整理好。

- 📄 检索、下载知网论文 PDF
- 🖼️ PDF 拿不到时，自动截取摘要页保存
- 📚 书籍下载封面（豆瓣，免登录）
- 🗂️ 按参考文献分门别类归档：`图书类 / 中文论文 / 外文论文 / 摘要截图`，并生成 `资料清单.md`
- 🧭 下载后附上「文献怎么读、怎么引」的实用建议

> 默认只用**本地文件夹**管理资料；只有你明确说要用 Zotero 时，才会把文件挂到
> Zotero 条目。

## 它是怎么工作的

```
你日常的 Edge / Chrome（已登录知网）
        ▲
        │ Kimi 浏览器扩展（原 Kimi WebBridge）—— AI 自动安装
        ▼
   Claude Code ──► cnki_cdu.py ──► 参考文献资料/
                     │
                     └─ 下载 = 真实浏览器点击「PDF下载」
                        → 自动从下载目录移动到资料文件夹
                        （Playwright 仅作扩展失效时的兜底）
```

检索、截图、下载都复用你浏览器里已登录的知网身份；下载通过 CDP 可信点击
触发真实浏览器下载，绕过自动下载拦截，再由脚本归档到资料文件夹。
**同学正常使用不需要安装 Playwright。**

## 快速开始

### 0. 前置条件

- [Claude Code](https://claude.com/claude-code)（macOS / Windows / Linux）
- Edge 或 Chrome 浏览器
- 成都大学统一身份认证账号
- [uv](https://docs.astral.sh/uv/)（推荐，用 `uvx` 免安装运行脚本）

### 1. 安装 Kimi 浏览器扩展（AI 自动完成）

让 Claude Code 运行：

```bash
uvx --from cnki-mcp python ~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py install-extension
```

它会自动运行 Kimi 官方安装脚本（macOS/Linux：
`curl -fsSL https://cdn.kimi.com/webbridge/install.sh | bash`；
Windows：`irm https://cdn.kimi.com/webbridge/install.ps1 | iex`），装好本地
桥接服务和 AI 技能；如果浏览器扩展还没装，会按默认浏览器打开扩展商店，
**优先 Edge**（国内可直接访问，无需代理），其次 Chrome。
在商店点「获取 / 添加到浏览器」后，用 `kimi-webbridge status` 确认
`"extension_connected": true`。

### 2. 登录知网（成都大学）

学校入口页：<https://lib.cdu.edu.cn/info/1055/1254.htm>

- 校内：打开 <https://www.cnki.net/>，弹窗点「IP登录」
- 校外：入口页点「CARSI 点击登录」，用学号密码认证

页面显示「成都大学」即成功。详细步骤见
[`references/onboarding.md`](references/onboarding.md)。

### 3. 安装本技能

本技能是 [ai-skills](https://github.com/userAlex110/ai-skills) 合集的一部分：

```bash
git clone https://github.com/userAlex110/ai-skills.git
bash ai-skills/install.sh          # macOS / Linux
```

```powershell
# Windows PowerShell
git clone https://github.com/userAlex110/ai-skills.git
.\ai-skills\install.ps1
```

（也可以只把 `cnki-cdu/` 文件夹复制到 `~/.claude/skills/cnki-cdu/`，
Windows 对应 `%USERPROFILE%\.claude\skills\`。）重新打开 Claude Code 即可加载。

### 4. 自检

```bash
uvx --from cnki-mcp python ~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py doctor
```

Windows 路径换成 `%USERPROFILE%\.claude\skills\cnki-cdu\scripts\cnki_cdu.py`，
`python3` 可直接用 `python`。

## 使用

在 Claude Code 里直接说：

> 帮我检索“两轮自平衡 模糊控制”，下载前 3 篇 PDF，再按类别整理好。

也可以直接用脚本：

```bash
S=~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py
uvx --from cnki-mcp python $S search "两轮自平衡 模糊控制" --limit 10
uvx --from cnki-mcp python $S batch "两轮自平衡 模糊控制" --limit 3
uvx --from cnki-mcp python $S cover "自动控制原理 胡寿松"
uvx --from cnki-mcp python $S shot "<摘要页URL>" --name "作者_年份_题名"
uvx --from cnki-mcp python $S organize
```

文件默认保存到当前目录新建的：

```
参考文献资料/
├── 01_图书类/
├── 02_中文论文/
├── 03_外文论文/
├── 04_摘要截图/
└── 资料清单.md
```

> **Windows / Linux**：脚本已适配三大平台——默认浏览器检测（macOS 用
> LaunchServices、Windows 用注册表、Linux 用 xdg-settings）、Windows 安全
> 文件名（保留名/结尾点/长度）、UTF-8 控制台输出。Windows 的 `~` 请写成
> `%USERPROFILE%`，命令里的 `python3` 用 `python` 代替即可。

完整命令与工作流见 [`SKILL.md`](SKILL.md)；
技术细节与踩坑记录见 [`references/workflow.md`](references/workflow.md)。

## 常见问题

| 问题 | 处理 |
|---|---|
| 扩展显示未连接 | 确认浏览器已装 Kimi 扩展，运行 `kimi-webbridge start`，重试 `doctor` |
| 提示找不到 Playwright | 正常使用不需要它；仅扩展失效时会兜底，安装方式 `pip3 install playwright && python3 -m playwright install chromium` |
| 下载提示“未找到 PDF 下载按钮” | 确认知网显示「成都大学」；校内 IP 登录 / 校外 CARSI；不在订购范围的文献用 `shot` 截图兜底 |
| 封面找不到 | 换个关键词（书名 + 作者），或给豆瓣图书页 URL 用 `shot` 截图 |
| 资料放哪了 | 默认 `./参考文献资料/`；`--out` 可改，`organize` 可重新整理 |

## 使用须知

- 学校订购资源仅供本人学习科研使用，账号请勿共享，请勿批量导出或公开传播。
- 只走学校订购、OA、作者/机构仓库等授权渠道；不要使用 Sci-Hub 等非授权来源。
- 不要高频抓取：单次批量建议 ≤10 篇，间隔 2 秒以上。

## 目录结构

```
cnki-cdu/
├── SKILL.md                  # Claude Code 技能主文件（工作流）
├── README.md                 # 本文件
├── references/
│   ├── onboarding.md         # 同学版准备指引
│   ├── workflow.md           # 技术细节、封面/截图策略、Zotero 格式
│   └── usage-guide.md        # 文献到手之后：怎么读、怎么引
└── scripts/
    ├── cnki_cdu.py           # 检索/下载/封面/截图/归档
    └── zotero_attach.py      # 挂 Zotero 附件（仅用户明确要求时使用）
```

## License

建议以 MIT 协议开源（本仓库未附 License 文件，发布前按需添加）。
