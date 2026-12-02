# CNKI-CDU

给**成都大学（CDU）同学**的 Agent Skill：用学校的知网（CNKI）权限，
把毕设/论文需要的引用资料下载下来，并按类别整理好。

- 检索、下载知网论文 PDF
- PDF 拿不到时，截取摘要页保存
- 书籍下载封面（豆瓣，免登录，通常不必开浏览器）
- 按参考文献分门别类归档，并生成 `资料清单.md`

默认只用**本地文件夹**管理资料；只有你明确说要用 Zotero 时，才会把文件挂到 Zotero 条目。

本技能托管于公开仓库 [userAlex110/cnki-cdu](https://github.com/userAlex110/cnki-cdu)（原名 `ai-skills`，旧链接自动跳转），协议为 MIT（见仓库根目录 `LICENSE`）。

## 它是怎么工作的

```
推荐路径：你日常的 Edge / Chrome（已登录知网）
        ▲
        │ Kimi 浏览器扩展（原 Kimi WebBridge）
        ▼
   本机 AI ──► cnki_cdu.py ──► 参考文献资料/

备选路径：Playwright 独立配置 ~/.cnki-cdu/profile
        （扩展不可用时；校外需先运行 login）
```

Kimi 扩展不是「装了技能就会自动出现」的东西，但它也不是唯一办法：

| 你要做的事 | 只装技能 + Python 3 | 还需要 Kimi 扩展或 Playwright |
|---|---|---|
| 整理已有文件 `organize` | 可以 | 不需要 |
| 下载豆瓣书封 `cover` | 通常可以 | 接口失败时才用扩展搜网页 |
| 检索 / 下载 PDF / 截图 | 不行 | 需要其一（推荐 Kimi） |

检索、截图、下载走 Kimi 时，会复用你日常浏览器里已登录的知网身份；
下载通过 CDP 可信点击触发真实浏览器下载，再由脚本归档。

## 快速开始

完整逐步说明见 [`references/onboarding.md`](references/onboarding.md)。顺序是：

1. 先安装本技能（见仓库根目录 `install.sh` / `install.ps1`，支持 Claude Code / Cursor / Codex / OpenCode）；
2. 跑一次 `doctor` 看缺什么；
3. 若要检索或下载：安装 Kimi 扩展（推荐）或 Playwright；
4. 在**同一套浏览器**里用成大身份登录知网；
5. 在 AI 里直接说需求，例如：「帮我检索“两轮自平衡 模糊控制”，下载前 3 篇，再整理好。」

学校入口页：<https://lib.cdu.edu.cn/info/1055/1254.htm>

- 校内：打开 <https://www.cnki.net/>，弹窗点「IP登录」
- 校外：入口页点「CARSI 点击登录」，或运行本技能的 `login`

页面显示「成都大学」即成功。

## 命令

脚本只需 Python 3 标准库即可启动。Kimi 主路径不必再装 Playwright，也不要使用 `uvx --from cnki-mcp`（那是另一个第三方项目）。

把 `<脚本>` 换成技能目录里的 `scripts/cnki_cdu.py`，例如
`~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py`、
`~/.cursor/skills/cnki-cdu/scripts/cnki_cdu.py` 或
`~/.agents/skills/cnki-cdu/scripts/cnki_cdu.py`。

```bash
python3 <脚本> doctor
python3 <脚本> install-extension          # 推荐的浏览器后端
python3 <脚本> login                      # 扩展已连接时打开日常浏览器；否则打开 Playwright 窗口
python3 <脚本> search "两轮自平衡 模糊控制" --limit 10
python3 <脚本> download "<知网文章URL>"
python3 <脚本> batch "两轮自平衡 模糊控制" --limit 3
python3 <脚本> cover "自动控制原理 胡寿松"
python3 <脚本> shot "<摘要页URL>" --name "作者_年份_题名"
python3 <脚本> organize
python3 <脚本> selftest
```

若走 Playwright 兜底，再使用 `uvx --with playwright python <脚本>`。
首次还需要：`uvx --with playwright python -m playwright install chromium`。

Windows 把 `python3` 写成 `python`，把 `~` 写成 `%USERPROFILE%`。

文件默认保存到当前目录：

```
参考文献资料/
├── 01_图书类/        # 封面_书名_作者.jpg
├── 02_中文论文/      # 中文 PDF
├── 03_外文论文/      # 外文 PDF
├── 04_摘要截图/      # 截图_*.png
└── 资料清单.md
```

登录、PDF 按钮和外文出版社的细节见 [`SKILL.md`](SKILL.md) 与 [`references/workflow.md`](references/workflow.md)。
