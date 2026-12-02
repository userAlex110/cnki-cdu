#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CNKI-CDU: 用本机已登录成都大学账号的浏览器检索/下载知网论文，并整理参考文献资料。

命令：
  install-extension  自动安装 Kimi 浏览器扩展（运行官方脚本，AI 可直接执行）
  doctor    环境自检（Kimi 扩展 / Playwright / 知网登录态）
  login     打开浏览器登录知网（校外 CARSI 统一认证）
  search    检索知网，输出 JSON（题名/作者/来源/日期/URL）
  download  下载单篇 PDF
  batch     按关键词检索并批量下载
  cover     下载书籍封面（豆瓣为主，免登录）
  shot      打开页面截图（PDF 拿不到时的兜底）
  organize  把资料按类别归档（图书类/中文论文/外文论文/摘要截图）并生成清单

运行方式：
  python3 cnki_cdu.py <命令>                       # Kimi 主路径、封面、整理都够用
  uvx --with playwright python cnki_cdu.py <命令>  # 仅 Playwright 兜底时需要

不要使用 uvx --from cnki-mcp（那是另一个第三方项目）。
organize 和多数 cover 只依赖 Python 标准库。
search / download / shot 需要 Kimi 浏览器扩展或 Playwright：知网结果页是动态渲染的。
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

# ---------------------------------------------------------------- 常量

WB = "http://127.0.0.1:10086/command"
SESSION = "cnki-cdu"            # 检索
SESSION_COVER = "cnki-cdu-cover"  # 封面（单独 tab 组，避免串台）
SESSION_SHOT = "cnki-cdu-shot"    # 截图
SESSION_DL = "cnki-cdu-download"  # 下载
SESSION_DOCTOR = "cnki-cdu-doctor"  # 自检
PROFILE = Path.home() / ".cnki-cdu" / "profile"
SEARCH_URL = "https://kns.cnki.net/kns8s/defaultresult/index?kw="
CARSI_LOGIN = (
    "https://fsso.cnki.net/Shibboleth.sso/Login"
    "?entityID=https://idp.cdu.edu.cn/idp/shibboleth"
    "&target=https://fsso.cnki.net/secure/default.aspx"
)
LIB_ENTRY = "https://lib.cdu.edu.cn/info/1055/1254.htm"
EXTENSION_URL = "https://www.kimi.com/products/kimi-browser-extension"
STORE_EDGE = "https://microsoftedge.microsoft.com/addons/detail/kimi/bnlffdbcfnanfbknnlaflhlhkocccckg?hl=zh-CN"
STORE_CHROME = "https://chromewebstore.google.com/detail/kimi/fldmhceldgbpfpkbgopacenieobmligc"

# 参考文献资料目录结构
CAT_BOOK = "01_图书类"
CAT_CN = "02_中文论文"
CAT_EN = "03_外文论文"
CAT_SHOT = "04_摘要截图"
CATEGORIES = [CAT_BOOK, CAT_CN, CAT_EN, CAT_SHOT]
WORKSPACE = Path.cwd() / "参考文献资料"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

RESULT_JS = r"""
(() => {
  const sel = "#gridTable .result-table-list tbody tr, #gridTable table tbody tr, #gridTable dl.result-detail-list dd, .result-list .result-item, .result-item";
  const pick = (row, sels) => {
    for (const s of sels) {
      const e = row.querySelector(s);
      if (e) return (e.innerText || e.getAttribute("title") || "").trim();
    }
    return "";
  };
  const link = (row) => {
    const a = row.querySelector("td.name a[href*='/kcms2/article/abstract'], h6 a[href*='/kcms2/article/abstract'], a.title");
    return a ? a.href : "";
  };
  return JSON.stringify([...document.querySelectorAll(sel)].map(row => ({
    title: pick(row, ["td.name a[href*='/kcms2/article/abstract']", "td.name a.fz14", "h6 a[href*='/kcms2/article/abstract']", ".title", "a.title"]),
    authors: pick(row, ["td.author a", ".author a", ".author", ".authors"]),
    source: pick(row, ["td.source a", "td.source", ".source a", ".source", ".journal"]),
    date: pick(row, ["td.date", ".year", ".date"]),
    url: link(row)
  })).filter(x => x.title));
})()
"""

DOUBAN_SEARCH_JS = r"""
(() => {
  const d = window.__DATA__;
  if (!d || !d.items) return "[]";
  return JSON.stringify(d.items.map(x => ({
    title: x.title || "",
    author: ((x.abstract || "").split("/")[0] || "").trim(),
    url: x.url || "",
    cover: x.cover_url || "", source: "douban-search"
  })).filter(x => x.title));
})()
"""


# ---------------------------------------------------------------- 基础工具

def _log(msg):
    print(msg, flush=True)


_RESERVED = ({"CON", "PRN", "AUX", "NUL"}
             | {"COM%d" % i for i in range(1, 10)}
             | {"LPT%d" % i for i in range(1, 10)})


def _safe_name(s, limit=90):
    """跨平台安全文件名：去掉非法字符、Windows 保留名、结尾的点/空格。"""
    s = re.sub(r"[/\\:*?\"<>|\r\n\t]", "_", str(s)).strip().rstrip(".")
    if s.split(".")[0].strip().upper() in _RESERVED:
        s = "_" + s
    s = s[:limit].rstrip(" .")
    return s or "cnki_paper"


def _has_cjk(s):
    return bool(re.search(r"[一-鿿]", s))


def _http_get(url, headers=None, timeout=20):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ---------------------------------------------------------------- Kimi 浏览器扩展

def wb(action, args, timeout=90, session=SESSION):
    """调用 Kimi 浏览器扩展本地服务，返回 data 字段。"""
    body = json.dumps({"action": action, "args": args, "session": session}).encode()
    req = urllib.request.Request(
        WB, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            res = json.loads(resp.read())
    except urllib.error.URLError as e:
        raise RuntimeError(
            "连不上 Kimi 浏览器扩展本地服务（%s）：%s\n"
            "  1) 按官网安装扩展：%s\n"
            "  2) 启动本地服务：kimi-webbridge start\n"
            "     （macOS/Linux 也可用 ~/.kimi-webbridge/bin/kimi-webbridge start）"
            % (WB, getattr(e, "reason", e), EXTENSION_URL)
        )
    if not isinstance(res, dict):
        raise RuntimeError("本地服务返回了无法识别的内容，请确认 10086 端口是 Kimi 浏览器扩展。")
    if res.get("ok") is False:
        err = res.get("error") or {}
        raise RuntimeError(
            "浏览器扩展未就绪：%s %s"
            % (err.get("code", ""), err.get("message", ""))
        )
    return res.get("data", res)


def wb_alive():
    try:
        wb("list_tabs", {}, timeout=6)
        return True
    except Exception:
        return False


def _playwright_missing(action):
    return RuntimeError(
        "%s 需要浏览器后端，当前既没有连上 Kimi 浏览器扩展，也没有可用的 Playwright。\n"
        "  推荐（复用日常 Edge/Chrome 里已登录的知网身份）：\n"
        "    python3 <脚本> install-extension\n"
        "    在商店装好扩展后运行 doctor，确认「已连接」\n"
        "  或者安装 Playwright 兜底（独立登录态，需再运行 login）：\n"
        "    uvx --with playwright python -m playwright install chromium"
        % action
    )


def _need_playwright(action="该操作"):
    try:
        return _playwright()
    except ImportError:
        raise _playwright_missing(action)


def eval_js(code, session=SESSION, timeout=90):
    res = wb("evaluate", {"code": code}, timeout=timeout, session=session)
    if isinstance(res, dict) and "value" in res:
        return res["value"]
    return res


def search_webridge(query, limit, wait=25):
    url = SEARCH_URL + urllib.parse.quote(query)
    wb("navigate", {"url": url, "newTab": False, "group_title": "CNKI 检索"})
    rows = []
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(3)
        try:
            val = eval_js(RESULT_JS)
            rows = json.loads(val or "[]")
        except Exception:
            rows = []
        if rows:
            break
    return rows[:limit]


# ---------------------------------------------------------------- Playwright 检索/下载

def _playwright():
    from playwright.sync_api import sync_playwright
    return sync_playwright()


def search_playwright(query, limit, headless=False):
    url = SEARCH_URL + urllib.parse.quote(query)
    with _playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=headless)
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)
        rows = json.loads(page.evaluate(RESULT_JS))
        ctx.close()
    return rows[:limit]


# ---------------------------------------------------------------- 下载（优先 Kimi 扩展 + 真实浏览器）

def _no_pdf_hint(body, via):
    if via == "webbridge":
        login_hint = (
            "  请在日常 Edge/Chrome 里登录知网后再试（扩展已连接时运行 login "
            "会打开日常浏览器，而不是 Playwright）。"
        )
    else:
        login_hint = (
            "  校外：先运行 login，在 Playwright 窗口里完成 CARSI 认证"
            "（这套登录态只保存在 ~/.cnki-cdu/profile）。"
        )
    return (
        "未找到 PDF 下载按钮：可能未登录或无权限。\n"
        "  校内：用校园网访问 https://www.cnki.net/，弹窗点“IP登录”后重试\n"
        "%s\n"
        "  入口页：%s\n"
        "  也可能该文献不在学校订购范围内（付费页）。\n"
        "  页面摘录：%s" % (login_hint, LIB_ENTRY, body)
    )


class NoPdfButton(RuntimeError):
    """文章页没有 PDF 按钮：未登录/无权限。不做 Playwright 兜底。"""


class DownloadTimeout(RuntimeError):
    """点击后没等到下载文件。"""


PDF_BTN_JS = r"""
(() => {
  const cands = [...document.querySelectorAll(
    '#pdfDown, a.cajDown, a[href*="bar.cnki.net/bar/download"], a[href*="download"]'
  )];
  const visible = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  const text = el => (el.innerText || '').trim();
  const pick =
    cands.find(el => visible(el) && /^PDF\s*下载$/.test(text(el))) ||
    cands.find(el => visible(el) && /PDF/.test(text(el)) && /下载/.test(text(el)));
  if (!pick) return "";
  pick.scrollIntoView({block: 'center'});
  const r = pick.getBoundingClientRect();
  return JSON.stringify({x: r.left + r.width / 2, y: r.top + r.height / 2, text: text(pick)});
})()
"""

DOWNLOAD_EXTS = (".pdf", ".caj", ".kdh", ".nh", ".zip")


def download_dirs():
    """Chrome / Edge 可能保存 PDF 的目录：默认 Downloads + 各配置文件自定义目录。"""
    home = Path.home()
    dirs = [home / "Downloads"]
    system = platform.system()
    bases = []
    if system == "Darwin":
        bases = [
            home / "Library/Application Support/Google/Chrome",
            home / "Library/Application Support/Microsoft Edge",
        ]
    elif system == "Windows":
        la = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
        bases = [la / "Google/Chrome/User Data", la / "Microsoft/Edge/User Data"]
    elif system == "Linux":
        bases = [
            home / ".config/google-chrome",
            home / ".config/chromium",
            home / ".config/microsoft-edge",
        ]
    for base in bases:
        if not base.is_dir():
            continue
        for pref in base.glob("*/Preferences"):
            try:
                data = json.loads(pref.read_text(encoding="utf-8", errors="replace"))
                dd = (data.get("download") or {}).get("default_directory")
                if dd:
                    dirs.append(Path(dd).expanduser())
            except Exception:
                continue
    out = []
    for d in dirs:
        try:
            if d.is_dir() and d not in out:
                out.append(d)
        except Exception:
            pass
    return out


def _iter_download_files(dirs):
    for d in dirs:
        try:
            for f in d.iterdir():
                if f.is_file():
                    yield f
        except Exception:
            continue


def _snapshot_downloads(dirs):
    return {str(f) for f in _iter_download_files(dirs)}


def _find_new_download(dirs, before, start_ts, timeout=90):
    """轮询下载目录，等新文件写完（大小稳定）后返回。"""
    deadline = time.time() + timeout
    stable = {}
    while time.time() < deadline:
        time.sleep(1.5)
        for f in _iter_download_files(dirs):
            if str(f) in before:
                continue
            if f.name.lower().endswith(".crdownload"):
                continue
            if f.suffix.lower() not in DOWNLOAD_EXTS:
                continue
            try:
                st = f.stat()
            except Exception:
                continue
            if st.st_mtime < start_ts - 5:
                continue
            key = str(f)
            if stable.get(key) == st.st_size and st.st_size > 0:
                return f
            stable[key] = st.st_size
    return None


def _trusted_click(x, y, session=SESSION_DL):
    """用 CDP 可信鼠标事件点击（普通 el.click() 会被 Chrome 的下载策略拦）。"""
    wb("cdp", {"method": "Emulation.setFocusEmulationEnabled",
               "params": {"enabled": True}}, session=session)
    try:
        for typ in ("mousePressed", "mouseReleased"):
            wb("cdp", {"method": "Input.dispatchMouseEvent",
                       "params": {"type": typ, "x": x, "y": y,
                                  "button": "left", "clickCount": 1}},
               session=session)
    finally:
        try:
            wb("cdp", {"method": "Emulation.setFocusEmulationEnabled",
                       "params": {"enabled": False}}, session=session)
        except Exception:
            pass


def download_via_webbridge(url, out_dir, name=None):
    """用 Kimi 扩展在用户日常浏览器里点击下载，再把文件移到资料目录。"""
    out_dir = Path(out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    dirs = download_dirs()
    before = _snapshot_downloads(dirs)
    start_ts = time.time()

    wb("navigate", {"url": url, "newTab": False, "group_title": "CNKI 下载"},
       session=SESSION_DL)
    deadline = time.time() + 25
    pos_raw = ""
    while time.time() < deadline:
        time.sleep(3)
        pos_raw = eval_js(PDF_BTN_JS, session=SESSION_DL) or ""
        if pos_raw:
            break
    if not pos_raw:
        body = eval_js("document.body.innerText.slice(0, 300)", session=SESSION_DL) or ""
        raise NoPdfButton(_no_pdf_hint(body, "webbridge"))

    pos = json.loads(pos_raw)
    _trusted_click(pos["x"], pos["y"])

    found = _find_new_download(dirs, before, start_ts)
    if not found:
        raise DownloadTimeout(
            "已点击「PDF下载」，但没在下载目录里发现新文件。\n"
            "  下载目录：%s\n"
            "  可能是 Chrome 拦截了下载（看右上角下载栏），或设置了“每次询问保存位置”。\n"
            "  处理后可把文件手动放进：%s" % ("、".join(str(d) for d in dirs), out_dir)
        )

    suffix = found.suffix if found.suffix.lower() in (".pdf", ".caj") else ".pdf"
    base = _safe_name(name if name else found.stem)
    if base.lower().endswith((".pdf", ".caj")):
        base = base.rsplit(".", 1)[0]
    dest = out_dir / (base + suffix)
    i = 1
    while dest.exists():
        dest = out_dir / ("%s_%d%s" % (base, i, suffix))
        i += 1
    shutil.move(str(found), str(dest))
    return str(dest)


def _playwright_pdf_button(page, wait=25):
    """返回可见的「PDF下载」按钮（期刊 #pdfDown，硕博 a.cajDown）；找不到则 (None, 页面摘录)。"""
    deadline = time.time() + wait
    selector = '#pdfDown, a.cajDown, a[href*="bar.cnki.net/bar/download"]'
    last_body = ""
    while time.time() < deadline:
        loc = page.locator(selector)
        try:
            n = loc.count()
        except Exception:
            n = 0
        for i in range(n):
            el = loc.nth(i)
            try:
                if not el.is_visible():
                    continue
                text = (el.inner_text() or "").strip()
            except Exception:
                continue
            if re.search(r"PDF\s*下载", text) or (
                re.search(r"PDF", text) and re.search(r"下载", text)
            ):
                return el, ""
        try:
            last_body = page.inner_text("body")[:300]
        except Exception:
            last_body = ""
        page.wait_for_timeout(1000)
    return None, last_body


def download_via_playwright(url, out_dir, name=None, headless=False):
    out_dir = Path(out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    with _need_playwright("下载 PDF") as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE), headless=headless, accept_downloads=True
        )
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1000)
        button, body = _playwright_pdf_button(page)
        if button is None:
            if not body:
                try:
                    body = page.inner_text("body")[:300]
                except Exception:
                    body = ""
            ctx.close()
            raise NoPdfButton(_no_pdf_hint(body, "playwright"))
        with page.expect_download(timeout=90000) as d:
            button.click()
        dl = d.value
        filename = name or dl.suggested_filename or "cnki_paper.pdf"
        filename = urllib.parse.unquote(filename)
        filename = _safe_name(filename)
        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"
        dest = out_dir / filename
        dl.save_as(str(dest))
        ctx.close()
    return str(dest)


def download(url, out_dir, name=None, headless=False):
    """默认用 Kimi 扩展（真实浏览器登录态）；扩展不可用时退回 Playwright。"""
    if wb_alive():
        try:
            return download_via_webbridge(url, out_dir, name)
        except NoPdfButton:
            raise
        except Exception as e:
            _log("[warn] Kimi 扩展下载失败：%s" % str(e).replace("\n", " ")[:160])
            _log("[warn] 尝试用 Playwright 兜底……")
    try:
        return download_via_playwright(url, out_dir, name, headless)
    except ImportError:
        raise RuntimeError(
            "Kimi 扩展没能完成下载，本机也没有 Playwright 兜底。\n"
            "  请先运行 doctor 查看扩展状态；或检查浏览器下载栏是否拦截了文件。"
        )


# ---------------------------------------------------------------- 默认浏览器 / 扩展安装

def detect_default_browser():
    """返回 'edge' / 'chrome' / 'safari' / 'firefox' / 'other' / None。"""
    system = platform.system()
    try:
        if system == "Darwin":
            import plistlib
            import subprocess
            raw = subprocess.check_output(
                ["defaults", "export",
                 "com.apple.LaunchServices/com.apple.launchservices.secure", "-"],
                timeout=10,
            )
            handlers = plistlib.loads(raw).get("LSHandlers", [])
            bid = None
            for h in handlers:
                if h.get("LSHandlerURLScheme") == "https":
                    bid = h.get("LSHandlerRoleAll") or h.get("LSHandlerRoleViewer")
            if not bid:
                return None
            bid = bid.lower()
            if "edgemac" in bid or "msedge" in bid or "microsoft.edge" in bid:
                return "edge"
            if "google.chrome" in bid:
                return "chrome"
            if "firefox" in bid:
                return "firefox"
            if "safari" in bid:
                return "safari"
            return "other"
        if system == "Windows":
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\Shell\Associations"
                r"\UrlAssociations\https\UserChoice",
            )
            progid = winreg.QueryValueEx(key, "ProgId")[0].lower()
            if "msedge" in progid:
                return "edge"
            if "chrome" in progid:
                return "chrome"
            if "firefox" in progid:
                return "firefox"
            return "other"
        if system == "Linux":
            import subprocess
            for cmd in (
                ["xdg-settings", "get", "default-web-browser"],
                ["xdg-mime", "query", "default", "x-scheme-handler/https"],
            ):
                try:
                    out = subprocess.check_output(cmd, text=True, timeout=5).strip().lower()
                except Exception:
                    continue
                if not out:
                    continue
                if "edge" in out:
                    return "edge"
                if "chrome" in out or "chromium" in out:
                    return "chrome"
                if "firefox" in out:
                    return "firefox"
                return "other"
            return None
    except Exception:
        return None
    return None


BROWSER_LABEL = {
    "edge": "Microsoft Edge",
    "chrome": "Google Chrome",
    "safari": "Safari",
    "firefox": "Firefox",
    "other": "其他浏览器",
}


def bridge_bin():
    exe = "kimi-webbridge.exe" if platform.system() == "Windows" else "kimi-webbridge"
    p = Path.home() / ".kimi-webbridge" / "bin" / exe
    if p.exists():
        return str(p)
    return shutil.which("kimi-webbridge")


def _bridge_status():
    bin_path = bridge_bin()
    if not bin_path:
        return None
    try:
        out = subprocess.check_output(
            [bin_path, "status"], text=True, stderr=subprocess.STDOUT, timeout=30
        )
    except Exception:
        return None
    m = re.search(r"\{.*\}", out, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def _open_extension_store(target=None):
    """按默认浏览器打开 Kimi 扩展商店；非 Edge/Chrome 时给出建议。"""
    browser = target or detect_default_browser()
    _log("\n检测到默认浏览器：%s" % BROWSER_LABEL.get(browser, "未知"))
    if browser == "edge" or target == "edge":
        url, label = STORE_EDGE, "Edge 加载项商店"
    elif browser == "chrome" or target == "chrome":
        url, label = STORE_CHROME, "Chrome 应用商店"
    else:
        _log("[!] Kimi 浏览器扩展只支持 Edge / Chrome（Chromium 内核）。")
        _log("  建议优先换用 Edge：Edge 加载项商店在国内可直接访问，无需代理。")
        _log("")
        _log("  Edge 商店：%s" % STORE_EDGE)
        _log("  Chrome 商店：%s" % STORE_CHROME)
        _log("  换好 Edge 后运行：install-extension --browser edge")
        return 0
    _log("正在打开「%s」页面：" % label)
    _log("  %s" % url)
    try:
        webbrowser.open(url)
    except Exception as e:
        _log("[!] 自动打开失败（%s），请手动复制链接打开。" % e)
        return 1
    _log("")
    _log("在页面点击「获取 / 添加到浏览器」完成安装，然后运行 doctor 确认连接。")
    return 0


def cmd_install_extension(dry_run=False, store_only=False, target=None):
    """官方方式：AI 自动运行 Kimi 安装脚本（本地服务 + 技能），再处理浏览器扩展。"""
    if not store_only:
        _log("== 安装 Kimi 浏览器扩展（官方脚本）==\n")
        _log("该脚本会安装本地桥接服务和 AI 技能，随后可在本机浏览器上操作。\n")
        if platform.system() == "Windows":
            cmdline = "irm https://cdn.kimi.com/webbridge/install.ps1 | iex"
            argv = ["powershell", "-NoProfile", "-ExecutionPolicy", "ByPass",
                    "-Command", cmdline]
        else:
            cmdline = "curl -fsSL https://cdn.kimi.com/webbridge/install.sh | bash"
            argv = ["bash", "-lc", cmdline]
        _log("运行官方安装命令：")
        _log("  " + cmdline + "\n")

        if dry_run:
            _log("[dry-run] 未执行安装。去掉 --dry-run 即可自动安装。")
            return 0

        try:
            subprocess.run(argv, check=False)
        except Exception as e:
            _log("[!] 安装脚本执行失败：%s" % e)

        bin_path = bridge_bin()
        if bin_path:
            try:
                subprocess.run([bin_path, "start"], timeout=120,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            except Exception:
                pass
        st = _bridge_status()
        if st and st.get("extension_connected"):
            _log("\n[OK] Kimi 浏览器扩展已连接，可以开始检索/下载了。")
            return 0
        _log("\n本地服务已就绪，但浏览器扩展尚未连接。")

    # 浏览器扩展：按默认浏览器打开商店页（Edge 优先）
    return _open_extension_store(target)


# ---------------------------------------------------------------- 自检 / 登录

def cmd_doctor(deep=False):
    ok = True
    _log("== CNKI-CDU 自检 ==\n")

    # 1) Kimi 浏览器扩展（推荐，但不是唯一路径）
    kimi_ok = False
    try:
        wb("list_tabs", {}, timeout=6)
        kimi_ok = True
        _log("[OK] Kimi 浏览器扩展：已连接（检索 / 下载 / 截图可走日常浏览器）")
    except RuntimeError as e:
        msg = str(e)
        if "extension_not_connected" in msg:
            _log("[..] Kimi 浏览器扩展：本地服务正常，但浏览器扩展未连接")
            _log("     推荐：运行 `install-extension` 打开扩展商店（自动识别 Edge/Chrome）")
            _log("     或手动打开：%s" % EXTENSION_URL)
        else:
            _log("[..] Kimi 浏览器扩展：连不上本地服务（%s）" % WB)
            _log("     推荐：运行 `install-extension`，按提示在 Edge/Chrome 装扩展")
            _log("     官网：%s" % EXTENSION_URL)
            _log("     启动：kimi-webbridge start")
            _log("        macOS/Linux：~/.kimi-webbridge/bin/kimi-webbridge start")
            _log("        Windows：%USERPROFILE%\\.kimi-webbridge\\bin\\kimi-webbridge.exe start")

    # 2) Playwright（Kimi 不可用时的完整备选路径）
    pw_ok = False
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = Path(p.chromium.executable_path)
        if exe.exists():
            pw_ok = True
            _log("[OK] Playwright + Chromium：可用（扩展未连接时可走这条路径，需先 login）")
        else:
            _log("[..] Playwright 已装，但 Chromium 未安装（Kimi 主路径不需要它）")
            _log("     需要兜底时：uvx --with playwright python -m playwright install chromium")
    except ImportError:
        _log("[..] 未找到 Playwright（走 Kimi 主路径时不需要它）")
    except Exception as e:
        _log("[..] Playwright 检查失败：%s" % e)

    if not kimi_ok and not pw_ok:
        ok = False
        _log("[!!] 还没有可用的浏览器后端。检索/下载/截图前请先装 Kimi 扩展或 Playwright。")
        _log("     只做 organize 或多数 cover 可以现在就开始，不必装后端。")
    elif not kimi_ok and pw_ok:
        _log("[..] 未连接 Kimi 扩展，但 Playwright 可用：检索/下载将走独立配置，请先运行 login。")

    # 3) 下载专用浏览器配置
    cookies = PROFILE / "Default" / "Cookies"
    if PROFILE.exists() and cookies.exists():
        _log("[OK] 下载专用浏览器配置：存在（%s）" % PROFILE)
    else:
        _log("[..] 下载专用浏览器配置：未建立（第一次下载前运行 login；校内 IP 直连可先跳过）")

    # 5) 深度检查：知网登录态（优先用 Kimi 扩展，和实际下载走同一条路）
    if deep:
        _log("\n-- 深度检查：知网登录态 --")
        body, via = "", ""
        if wb_alive():
            try:
                wb("navigate", {"url": SEARCH_URL + urllib.parse.quote("测试"),
                                "newTab": True, "group_title": "CNKI-CDU 自检"},
                   session=SESSION_DOCTOR)
                time.sleep(7)
                body = eval_js("document.body.innerText.slice(0, 5000)",
                               session=SESSION_DOCTOR) or ""
                via = "Kimi 浏览器扩展"
            except Exception as e:
                _log("[warn] 扩展检查失败：%s" % e)
        if not body:
            try:
                with _need_playwright("深度自检") as p:
                    ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=True)
                    page = ctx.new_page()
                    page.goto(
                        SEARCH_URL + urllib.parse.quote("测试"),
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )
                    page.wait_for_timeout(5000)
                    body = page.inner_text("body")[:5000]
                    ctx.close()
                via = "Playwright"
            except Exception as e:
                ok = False
                _log("[!!] 登录态检查失败：%s" % e)
        if body:
            if "成都大学" in body:
                _log("[OK] 知网登录态（%s）：检测到“成都大学”机构标识" % via)
            else:
                ok = False
                _log("[!!] 知网登录态：未检测到“成都大学”")
                _log("     校内：用校园网访问 https://www.cnki.net/，弹窗点“IP登录”")
                _log("     校外：在当前后端使用的浏览器里走 CARSI；可运行 login")
                _log("     入口页：%s" % LIB_ENTRY)

    _log("\n结论：%s" % ("一切就绪，可以开始检索/下载了。" if ok else "还有项目需要处理，按上面的提示操作即可。"))
    return 0 if ok else 1


def cmd_login():
    if wb_alive():
        wb("navigate", {"url": CARSI_LOGIN, "newTab": True, "group_title": "CNKI 登录"})
        _log("已在日常浏览器中打开知网 CARSI 登录页。")
        _log("  · 校外：选择“成都大学”，用学校统一身份认证账号登录；")
        _log("  · 校内：也可改打开 https://www.cnki.net/，弹窗点“IP登录”。")
        _log("  登录态会留在你日常的 Edge/Chrome 里。页面顶部出现「成都大学」即可。")
        _log("  入口页：%s" % LIB_ENTRY)
        return
    PROFILE.mkdir(parents=True, exist_ok=True)
    with _need_playwright("login") as p:
        ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=False)
        page = ctx.new_page()
        page.goto(CARSI_LOGIN, wait_until="domcontentloaded", timeout=60000)
        _log("已打开 Playwright 登录窗口（这不是你日常的浏览器）：")
        _log("  · 校外：选择“成都大学”，用学校统一身份认证账号登录；")
        _log("  · 校内：也可直接打开 https://www.cnki.net/，弹窗点“IP登录”。")
        _log("登录成功后回到终端按回车。登录态只保存在：%s" % PROFILE)
        _log("这套登录态不会写回你日常的 Edge/Chrome。")
        input()
        ctx.close()


def _douban_size(url, size="l"):
    """把豆瓣封面图升到指定尺寸：/view/subject/s/public/xxx.jpg -> /l/public/xxx.jpg"""
    m = re.search(r"/view/subject/[sml]/public/([^/]+?)\.(?:jpe?g|webp)$", url)
    if not m:
        return url
    return "https://img3.doubanio.com/view/subject/%s/public/%s.jpg" % (size, m.group(1))


def douban_suggest(query, limit=10):
    url = "https://book.douban.com/j/subject_suggest?q=" + urllib.parse.quote(query)
    raw = _http_get(url, {"User-Agent": UA, "Referer": "https://book.douban.com/"})
    data = json.loads(raw.decode("utf-8", "replace"))
    out = []
    for d in data:
        if d.get("type") != "b":  # 只要书
            continue
        out.append({
            "title": d.get("title", ""),
            "author": d.get("author_name", ""),
            "year": d.get("year", ""),
            "url": d.get("url", ""),
            "cover": d.get("pic", ""),
            "source": "douban",
        })
        if len(out) >= limit:
            break
    return out


def douban_suggest_multi(query, limit=10):
    """豆瓣 suggest 对“书名 作者”组合查询经常返回空，逐级降级重试并合并结果。"""
    parts = [p for p in re.split(r"[\s,，/]+", query) if p]
    # 像人名的词（2–4 个汉字，且不是“第5版/出版社/主编”这类词）优先当作者试
    author_like = [
        p for p in parts
        if 2 <= len(p) <= 4 and not re.search(r"版|出版社|大学|主编|著|编|译|第", p)
    ]
    variants = [query] + author_like
    if len(parts) > 1:
        variants += [" ".join(parts[:-1]), parts[0]] + parts

    seen_v, merged, seen_key = set(), [], set()
    for v in variants:
        v = v.strip()
        if not v or v in seen_v:
            continue
        seen_v.add(v)
        try:
            rows = douban_suggest(v, limit)
        except Exception:
            continue
        for row in rows:
            key = row.get("url") or (row.get("title"), row.get("author"))
            if key in seen_key:
                continue
            seen_key.add(key)
            merged.append(row)
        if len(merged) >= limit:
            break
    return merged[:limit]


def douban_search_webridge(query, limit=10):
    url = "https://search.douban.com/book/subject_search?search_text=" + urllib.parse.quote(query)
    wb("navigate", {"url": url, "newTab": True, "group_title": "CNKI-CDU 封面"},
       session=SESSION_COVER)
    time.sleep(6)
    val = eval_js(DOUBAN_SEARCH_JS, session=SESSION_COVER)
    rows = json.loads(val or "[]")
    return [r for r in rows if r.get("cover")][:limit]


def douban_isbn_webridge(isbn):
    """豆瓣 ISBN 直达页：/isbn/<isbn>/ 会跳到图书详情页，取 #mainpic 封面。"""
    url = "https://book.douban.com/isbn/%s/" % urllib.parse.quote(isbn)
    wb("navigate", {"url": url, "newTab": True, "group_title": "CNKI-CDU 封面"},
       session=SESSION_COVER)
    js = r"""
    (() => {
      const img = document.querySelector('#mainpic') ||
                  document.querySelector('meta[property="og:image"]');
      const cover = img ? (img.src || img.content || '') : '';
      const h = document.querySelector('h1 span[property="v:itemreviewed"]') ||
                document.querySelector('h1');
      const title = h ? h.innerText.trim() : document.title.replace(/\s*\|.*$/, '').trim();
      const digits = (document.body.innerText || '').replace(/[^0-9X]/gi, '');
      return JSON.stringify({title: title, cover: cover, url: location.href, digits: digits});
    })()
    """
    want = re.sub(r"[^0-9X]", "", str(isbn).upper())
    deadline = time.time() + 20
    while time.time() < deadline:
        time.sleep(3)
        try:
            d = json.loads(eval_js(js, session=SESSION_COVER) or "{}")
        except Exception:
            continue
        # 校验页面确实有这本书的 ISBN，避免豆瓣把无效 ISBN 跳到别的书
        if d.get("cover") and want and want in (d.get("digits") or ""):
            return [{
                "title": d.get("title", ""), "author": "", "year": "",
                "url": d.get("url", ""), "cover": d["cover"], "source": "douban-isbn",
            }]
    return []


def openlibrary_by_isbn(isbn):
    """外文书兜底（国内网络通常不可达，失败即返回空）。"""
    try:
        raw = _http_get(
            "https://openlibrary.org/search.json?isbn=%s&limit=3" % urllib.parse.quote(isbn),
            {"User-Agent": UA},
            timeout=8,
        )
        docs = json.loads(raw.decode("utf-8", "replace")).get("docs", [])
        out = []
        for d in docs:
            if d.get("cover_i"):
                out.append({
                    "title": d.get("title", ""),
                    "author": ", ".join(d.get("author_name", [])[:2]),
                    "year": str(d.get("first_publish_year", "")),
                    "url": "",
                    "cover": "https://covers.openlibrary.org/b/id/%s-l.jpg" % d["cover_i"],
                    "source": "openlibrary",
                })
        return out
    except Exception:
        return []


def pick_best_cover(candidates, query):
    """从候选里挑最匹配 query 的一本（标题 / 作者 / 关键词加权）。"""
    def norm(s):
        return re.sub(r"[\s·・,，。:：;；/\\()（）\[\]【】《》<>\"'“”‘’\-—_]+",
                      "", str(s or "")).lower()

    q = norm(query)
    parts = [p for p in re.split(r"[\s,，/]+", str(query or "")) if p]
    if q.isdigit():  # ISBN 查询：接口已经按 ISBN 返回，取第一条带封面的即可
        return next((c for c in candidates if c.get("cover")), None)

    best, best_score = None, -1.0
    for c in candidates:
        if not c.get("cover"):
            continue
        title, author = norm(c.get("title")), norm(c.get("author"))
        score = 0.0
        if q and title:
            if q == title:
                score += 100
            elif q in title or title in q:
                score += 40
            if q:
                score += 25.0 * len(set(q) & set(title)) / len(set(q))
        for p in parts:
            np = norm(p)
            if len(np) >= 2 and np in author:
                score += 60
        try:
            score += min(float(c.get("year") or 0), 2100) / 10000.0
        except (TypeError, ValueError):
            pass
        if score > best_score:
            best, best_score = c, score
    return best


def fetch_cover_image(cover_url, dest_stem):
    """下载封面；豆瓣图自动升级到最大尺寸并带防盗链 Referer。"""
    headers = {"User-Agent": UA, "Referer": "https://book.douban.com/"}
    urls = [_douban_size(cover_url, s) for s in ("l", "m", "s")] if "doubanio.com" in cover_url else [cover_url]
    last_err = None
    for u in urls:
        try:
            data = _http_get(u, headers)
        except Exception as e:
            last_err = e
            continue
        if len(data) < 3000:
            last_err = RuntimeError("返回内容过小（可能被限流）")
            continue
        if data[:2] != b"\xff\xd8" and b"WEBP" not in data[:16] and not data.startswith(b"\x89PNG"):
            last_err = RuntimeError("返回的不是图片")
            continue
        suffix = ".png" if data.startswith(b"\x89PNG") else (".webp" if b"WEBP" in data[:16] else ".jpg")
        dest = dest_stem.with_suffix(suffix)
        dest.write_bytes(data)
        return str(dest), u
    raise RuntimeError("封面图下载失败：%s" % last_err)


def cmd_cover(query=None, isbn=None, out=None):
    q = isbn or query
    if not q:
        raise RuntimeError("请提供书名：cover \"自动控制原理\" 或 --isbn 9787…")
    out_dir = Path(out).expanduser() if out else WORKSPACE / CAT_BOOK
    out_dir.mkdir(parents=True, exist_ok=True)

    candidates = []
    try:
        candidates = douban_suggest_multi(q)
    except Exception as e:
        _log("[warn] 豆瓣直连接口失败：%s" % e)
    if not candidates and wb_alive():
        try:
            candidates = douban_search_webridge(q)
        except Exception as e:
            _log("[warn] 豆瓣网页搜索失败：%s" % e)
    if not candidates and isbn:
        try:
            candidates = douban_isbn_webridge(isbn)
        except Exception as e:
            _log("[warn] 豆瓣 ISBN 页面失败：%s" % e)
    if not candidates and isbn:
        candidates = openlibrary_by_isbn(isbn)
    if not candidates:
        raise RuntimeError(
            "没有找到候选封面。可换关键词重试（书名 + 作者），"
            "或直接给豆瓣图书页 URL 用 shot 截图兜底。"
        )

    best = pick_best_cover(candidates, query or isbn)
    if not best or not best.get("cover"):
        raise RuntimeError("候选结果里没有可用封面。")

    stem = out_dir / _safe_name("封面_%s_%s" % (best["title"], best.get("author", "")))
    saved, used = fetch_cover_image(best["cover"], stem)
    print(json.dumps({
        "saved": saved,
        "source": best.get("source", ""),
        "title": best.get("title", ""),
        "author": best.get("author", ""),
        "year": best.get("year", ""),
        "page": best.get("url", ""),
        "image": used,
    }, ensure_ascii=False, indent=2))
    return saved


# ---------------------------------------------------------------- 截图兜底

def cmd_shot(url, out=None, name=None, full=False, selector=None, wait=8, headless=False):
    out_dir = Path(out).expanduser() if out else WORKSPACE / CAT_SHOT
    out_dir.mkdir(parents=True, exist_ok=True)

    if wb_alive():
        wb("navigate", {"url": url, "newTab": True, "group_title": "CNKI-CDU 截图"},
           session=SESSION_SHOT)
        time.sleep(max(1, wait))
        try:
            title = eval_js("document.title", session=SESSION_SHOT) or ""
        except Exception:
            title = ""
        stem = _safe_name(name or title or "页面截图")
        dest = out_dir / ("截图_%s.png" % stem)
        args = {"format": "png", "path": str(dest)}
        if selector:
            args["selector"] = selector
        wb("screenshot", args, session=SESSION_SHOT)
        print(json.dumps({"saved": str(dest), "via": "webbridge",
                          "title": title, "url": url}, ensure_ascii=False, indent=2))
        return str(dest)

    args = {"headless": headless}
    with _need_playwright("截图") as p:
        ctx = p.chromium.launch_persistent_context(str(PROFILE), **args)
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(max(1000, wait * 1000))
        title = page.title()
        stem = _safe_name(name or title or "页面截图")
        dest = out_dir / ("截图_%s.png" % stem)
        page.screenshot(path=str(dest), full_page=full)
        ctx.close()
    print(json.dumps({"saved": str(dest), "via": "playwright",
                      "title": title, "url": url}, ensure_ascii=False, indent=2))
    return str(dest)


# ---------------------------------------------------------------- 归档整理

def classify_file(path):
    """按后缀和文件名判断类别；返回 None 表示不移动。"""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return CAT_CN if _has_cjk(path.name) else CAT_EN
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
        if re.search(r"封面|cover|书封", path.name, re.I):
            return CAT_BOOK
        return CAT_SHOT
    return None


def cmd_organize(root=None, dry=False):
    root = Path(root).expanduser() if root else WORKSPACE
    root.mkdir(parents=True, exist_ok=True)
    for c in CATEGORIES:
        (root / c).mkdir(exist_ok=True)

    moved, skipped = [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in CATEGORIES for part in p.relative_to(root).parts[:-1]):
            continue
        if p.name.startswith("资料清单"):
            continue
        cat = classify_file(p)
        if not cat:
            skipped.append(str(p))
            continue
        dest = root / cat / p.name
        if dest.exists():
            stem, suffix = p.stem, p.suffix
            i = 1
            while dest.exists():
                dest = root / cat / ("%s_%d%s" % (stem, i, suffix))
                i += 1
        if not dry:
            shutil.move(str(p), str(dest))
        moved.append((p, dest))

    lines = [
        "# 参考文献资料清单",
        "",
        "> 自动生成于 %s；把本清单对照论文参考文献，缺哪条补哪条。" % time.strftime("%Y-%m-%d %H:%M"),
        "",
    ]
    for c in CATEGORIES:
        files = sorted([q for q in (root / c).glob("*") if q.is_file()])
        lines.append("## %s（%d 个）" % (c, len(files)))
        lines.append("")
        if files:
            lines.append("| 文件 | 大小 | 修改时间 |")
            lines.append("|---|---|---|")
            for q in files:
                st = q.stat()
                lines.append("| %s | %.0f KB | %s |" % (
                    q.name, st.st_size / 1024.0,
                    time.strftime("%Y-%m-%d", time.localtime(st.st_mtime)),
                ))
        else:
            lines.append("_（暂无）_")
        lines.append("")

    lines += [
        "## 小贴士",
        "",
        "- 图书类只放封面；论文正文 PDF 在 02/03；付费拿不到的摘要截图在 04。",
        "- 重跑 `organize` 会重新整理并刷新本清单，不会重复移动已归档文件。",
        "- 仅当需要时，再把这些文件按条目挂到 Zotero（见 references/workflow.md）。",
        "",
    ]

    manifest = root / "资料清单.md"
    if not dry:
        manifest.write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({
        "root": str(root),
        "moved": len(moved),
        "dry_run": bool(dry),
        "manifest": None if dry else str(manifest),
        "skipped": skipped,
    }, ensure_ascii=False, indent=2))
    for src, dst in moved:
        print("  %s -> %s/" % (src.name, dst.parent.name))
    return str(manifest)


# ---------------------------------------------------------------- 离线自检

def cmd_selftest():
    """不访问网络、不启动浏览器，验证文件名、分类和归档逻辑。"""
    import tempfile

    failed = []

    def check(name, cond, detail=""):
        if cond:
            _log("[OK] %s" % name)
        else:
            failed.append(name)
            _log("[FAIL] %s %s" % (name, detail))

    check("safe_name 非法字符", _safe_name('a/b:c*d?.pdf') == "a_b_c_d_.pdf")
    check("safe_name 保留名", _safe_name("CON.txt") == "_CON.txt")
    check("safe_name 结尾点", _safe_name("论文.") == "论文")
    check("has_cjk 中文", _has_cjk("模糊控制.pdf") is True)
    check("has_cjk 英文", _has_cjk("control.pdf") is False)
    check("classify 中文 PDF", classify_file(Path("模糊控制_张三.pdf")) == CAT_CN)
    check("classify 英文 PDF", classify_file(Path("fuzzy_control.pdf")) == CAT_EN)
    check("classify 封面", classify_file(Path("封面_自动控制原理.jpg")) == CAT_BOOK)
    check("classify 截图", classify_file(Path("截图_摘要.png")) == CAT_SHOT)
    check("classify 其他", classify_file(Path("notes.md")) is None)
    check(
        "douban 尺寸升级",
        _douban_size("https://img3.doubanio.com/view/subject/s/public/s123.jpg")
        == "https://img3.doubanio.com/view/subject/l/public/s123.jpg",
    )

    tmp = Path(tempfile.mkdtemp(prefix="cnki-cdu-selftest-"))
    try:
        (tmp / "模糊控制.pdf").write_bytes(b"%PDF-1.4 test")
        (tmp / "fuzzy.pdf").write_bytes(b"%PDF-1.4 test")
        (tmp / "封面_教材.jpg").write_bytes(b"\xff\xd8\xff")
        (tmp / "摘要.png").write_bytes(b"\x89PNG")
        (tmp / "readme.txt").write_text("x", encoding="utf-8")
        cmd_organize(str(tmp), dry=False)
        check("organize 中文论文", (tmp / CAT_CN / "模糊控制.pdf").exists())
        check("organize 外文论文", (tmp / CAT_EN / "fuzzy.pdf").exists())
        check("organize 书封", (tmp / CAT_BOOK / "封面_教材.jpg").exists())
        check("organize 截图", (tmp / CAT_SHOT / "摘要.png").exists())
        check("organize 清单", (tmp / "资料清单.md").exists())
        check("organize 跳过 txt", (tmp / "readme.txt").exists())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failed:
        raise RuntimeError("selftest 失败：%s" % ", ".join(failed))
    _log("\n结论：离线自检全部通过。")
    return 0


# ---------------------------------------------------------------- CLI

def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    ap = argparse.ArgumentParser(
        prog="cnki_cdu.py",
        description="CNKI-CDU：知网检索/下载 + 书籍封面 + 截图兜底 + 资料归档（成都大学）",
        epilog="第一次使用先运行 doctor 自检；检索/下载需要 Kimi 扩展或 Playwright。",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser("doctor", help="环境自检（扩展 / Playwright / 登录态）")
    p_doc.add_argument("--deep", action="store_true",
                       help="额外检查知网登录态（优先走已连接的 Kimi 扩展，约 10 秒；否则才启动无头 Playwright）")

    p_ext = sub.add_parser("install-extension",
                           help="自动安装 Kimi 浏览器扩展（运行官方安装脚本）")
    p_ext.add_argument("--dry-run", action="store_true", help="只打印官方安装命令，不执行")
    p_ext.add_argument("--store-only", action="store_true",
                       help="跳过安装脚本，只打开扩展商店（本地服务已装好时）")
    p_ext.add_argument("--browser", choices=["edge", "chrome"], default=None,
                       help="打开指定商店（默认跟随系统默认浏览器）")

    sub.add_parser("login", help="打开浏览器登录知网（校外 CARSI）")

    p_search = sub.add_parser("search", help="检索知网并输出 JSON")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--playwright", action="store_true", help="不用 Kimi 扩展，直接用 Playwright")

    p_dl = sub.add_parser("download", help="下载单篇 PDF")
    p_dl.add_argument("url")
    p_dl.add_argument("--out", default=None, help="输出目录（默认 参考文献资料/02_中文论文）")
    p_dl.add_argument("--name", default=None)
    p_dl.add_argument("--headless", action="store_true")

    p_batch = sub.add_parser("batch", help="检索并批量下载")
    p_batch.add_argument("query")
    p_batch.add_argument("--limit", type=int, default=5)
    p_batch.add_argument("--out", default=None, help="输出目录（默认 参考文献资料/02_中文论文）")
    p_batch.add_argument("--headless", action="store_true")
    p_batch.add_argument("--playwright", action="store_true", help="不用 Kimi 扩展，直接用 Playwright 检索")

    p_cover = sub.add_parser("cover", help="下载书籍封面（豆瓣）")
    p_cover.add_argument("query", nargs="?", default=None, help="书名（可加作者）")
    p_cover.add_argument("--isbn", default=None, help="ISBN（外文书籍兜底用）")
    p_cover.add_argument("--out", default=None, help="输出目录（默认 参考文献资料/01_图书类）")

    p_shot = sub.add_parser("shot", help="打开页面截图（PDF 拿不到时兜底）")
    p_shot.add_argument("url")
    p_shot.add_argument("--out", default=None, help="输出目录（默认 参考文献资料/04_摘要截图）")
    p_shot.add_argument("--name", default=None)
    p_shot.add_argument("--full", action="store_true", help="整页截图（仅 Playwright 模式支持）")
    p_shot.add_argument("--selector", default=None, help="只截某个元素（CSS 选择器）")
    p_shot.add_argument("--wait", type=int, default=8, help="打开页面后等待秒数")
    p_shot.add_argument("--headless", action="store_true")

    p_org = sub.add_parser("organize", help="按类别归档并生成资料清单")
    p_org.add_argument("--root", default=None, help="资料根目录（默认 ./参考文献资料）")
    p_org.add_argument("--dry-run", action="store_true", help="只预览，不移动文件")

    sub.add_parser("selftest", help="不连网、不启动浏览器的脚本自检")

    a = ap.parse_args(argv)

    try:
        if a.cmd == "doctor":
            sys.exit(cmd_doctor(deep=a.deep))
        if a.cmd == "install-extension":
            sys.exit(cmd_install_extension(a.dry_run, a.store_only, a.browser))
        if a.cmd == "login":
            cmd_login()
        elif a.cmd == "selftest":
            cmd_selftest()
        elif a.cmd == "search":
            use_pw = a.playwright or not wb_alive()
            if use_pw:
                _need_playwright("检索")
                rows = search_playwright(a.query, a.limit)
            else:
                rows = search_webridge(a.query, a.limit)
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        elif a.cmd == "download":
            print(download(a.url, a.out or (WORKSPACE / CAT_CN), a.name, a.headless))
        elif a.cmd == "batch":
            use_pw = a.playwright or not wb_alive()
            if use_pw:
                _need_playwright("批量下载")
                rows = search_playwright(a.query, a.limit)
            else:
                rows = search_webridge(a.query, a.limit)
            out = a.out or (WORKSPACE / CAT_CN)
            done, failed = 0, 0
            for i, r in enumerate(rows, 1):
                if not r.get("url"):
                    continue
                try:
                    dest = download(r["url"], out,
                                    "%02d_%s" % (i, _safe_name(r["title"])), a.headless)
                    _log("OK   %s" % dest)
                    done += 1
                except Exception as e:
                    _log("FAIL %s | %s" % (r.get("title", "")[:40], str(e).replace("\n", " ")[:160]))
                    failed += 1
                time.sleep(2)
            _log("\n完成 %d 篇，失败 %d 篇。失败的可改用 shot 截图兜底，然后运行 organize 整理。" % (done, failed))
        elif a.cmd == "cover":
            cmd_cover(a.query, a.isbn, a.out)
        elif a.cmd == "shot":
            cmd_shot(a.url, a.out, a.name, a.full, a.selector, a.wait, a.headless)
        elif a.cmd == "organize":
            cmd_organize(a.root, a.dry_run)
    except RuntimeError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
