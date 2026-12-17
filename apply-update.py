#!/usr/bin/env python3
"""外傘頂洲共和國官網更新包 v3：修復＋擴充一次套用。

用法（在 repo 根目錄，也就是 index.html 所在的那一層，
先把本更新包的檔案全部複製進來）：
    python3 apply-update.py          # 實際套用（會先備份被改的檔案）
    python3 apply-update.py --check  # 只檢查會改什麼，不寫檔、不備份

修復項目（依 2026-12-17 官網檢查報告）：
1. 地圖底圖換成免金鑰的 OpenStreetMap 圖磚（附 attribution），地圖 iframe 加 title
2. 天氣小工具修未關閉的引號，標籤誠實標示地點（口湖）
3. 全站補 <title> 與 meta description
4. 跑馬燈防橫向溢出（CSS）、字級 clamp、prefers-reduced-motion 停止動畫；
   跑馬燈拖曳程式改參照實際存在的 .marquee-track / .smooth-marquee
5. 導覽列：原本為空的補滿九個入口；已有導覽的補上政府／選舉／公報
6. NEWS／OTHERS 空殼頁填入有日期的消息與資源連結
7. 即時消息加日期、切換鈕加 aria-label、文字允許換行（CSS）
8. 頁尾補版權年份（© 2025–2026）、社群連結加 aria-label 與 X 連結
9. 把 style-additions.css 接到 style.css 最後面

特性：可重複執行不重複插入；執行前備份到 backup-YYYYMMDD-HHMMSS/；
每項 patch 都印出成功／略過／找不到目標；只改 repo 內檔案，不連網，
只用 Python 標準函式庫。不會刪除任何既有內容（NEWS／OTHERS 的
「施工中請注意安全」會被新內容區塊取代，原文保留在備份裡）。
"""
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd()
CHECK_ONLY = "--check" in sys.argv

PAGES = ["index.html", "about.html", "law.html", "news.html",
         "others.html", "map.html"]

TITLES = {
    "index.html": ("外傘頂洲共和國｜Republic of Caisancho",
                   "外傘頂洲共和國官網：臺灣海峽上的微國家，2021 年 3 月 3 日宣告獨立。疆域地圖、即時消息、政府與選舉資訊。"),
    "about.html": ("關於｜外傘頂洲共和國",
                   "外傘頂洲共和國的歷史、政治、旗幟與紋章、地理：由外傘頂洲、箔子寮汕與統汕洲組成的沙洲共和國。"),
    "law.html": ("法規｜外傘頂洲共和國",
                 "《外傘頂洲共和國憲章》五章十五條與《賤民解放區原則》全文。"),
    "news.html": ("最新消息｜外傘頂洲共和國",
                  "外傘頂洲共和國最新消息：洲代選結果、公投與政府公告。"),
    "others.html": ("其他｜外傘頂洲共和國",
                    "外傘頂洲共和國的外部連結與資源：Threads、MicroWiki、Facebook、X。"),
    "map.html": (None,  # 已有標題，只補 meta
                 "外傘頂洲疆域地圖：沙洲本體、塭港堆燈塔與領海基線。"),
}

NAV_ITEMS = [
    ("index.html", "HOME 首頁"),
    ("about.html", "ABOUT 關於"),
    ("government.html", "GOVERNMENT 政府"),
    ("elections.html", "ELECTIONS 選舉"),
    ("law.html", "LAW 法規"),
    ("news.html", "NEWS 最新消息"),
    ("gazette.html", "GAZETTE 公報"),
    ("others.html", "OTHERS 其他"),
    ("https://micronations.wiki/wiki/Republic_of_Caisancho", "MICROWIKI 微基"),
]

# 已有導覽列時，缺的入口插在哪個既有連結之後（沿用 v2 邏輯）
INSERTIONS = [
    ("about.html", [("government.html", "GOVERNMENT 政府"),
                    ("elections.html", "ELECTIONS 選舉")]),
    ("news.html", [("gazette.html", "GAZETTE 公報")]),
]

NEWS_BLOCK = """<!-- caisancho-update-v3: news -->
<section class="main-text">
  <h1 class="gov-title">最新消息</h1>
  <ul class="gazette-list">
    <li><time datetime="2026-11-13">2026-11-13</time>　核電民意調查結果：是否支持政府使用核電振興經濟以廢除非核家園能源政策——同意 31%、不同意 52%、無明確意見 17%，共 52 票。<a href="https://www.threads.com/@caisancho/post/DfrTIDxAZKh">Threads 原始投票</a></li>
    <li><time datetime="2026-10-28">2026-10-28</time>　第二屆洲代選結果公布：總票數 334，社會民主黨 41.5%／5 席、外傘頂洲獨立黨 41%／4 席、傘連 10%／1 席、洲民自救會 8%／1 席；任期一年，無單一政黨過半。<a href="https://www.threads.com/@caisancho/post/DfAQ5nTE2lB">Threads 結果貼文</a></li>
    <li>日期待補　政治／洲民代表會無異議通過「中華民國還未死透決議文」。（日期與全文待補，見<a href="gazette.html">政府公報</a>）</li>
  </ul>
  <p class="gov-note">更即時的消息在 <a href="https://www.threads.com/@caisancho" aria-label="Threads @caisancho">Threads @caisancho</a>。</p>
</section>
<!-- /caisancho-update-v3: news -->"""

OTHERS_BLOCK = """<!-- caisancho-update-v3: others -->
<section class="main-text">
  <h1 class="gov-title">其他</h1>
  <p>共和國在其他地方的據點。沙洲只有一塊，帳號可以有很多個。</p>
  <ul class="gazette-list">
    <li><a href="https://www.threads.com/@caisancho" aria-label="Threads @caisancho">THREADS 串串</a>——@caisancho，外傘頂洲共和國 Caisancho.gov，選舉投票與即時消息都在這裡。</li>
    <li><a href="https://micronations.wiki/wiki/Republic_of_Caisancho" aria-label="MicroWiki：Republic of Caisancho">MICROWIKI 微基</a>——微國家百科上的共和國條目。</li>
    <li><a href="https://www.facebook.com/Caisancho.gov" aria-label="Facebook：外傘頂洲共和國">FACEBOOK 面冊</a>——未登入時可能看不到內容，屬正常現象，不是被消失。</li>
    <li><a href="https://x.com/caisancho_gov" aria-label="X @caisancho_gov">X 推特</a>——@caisancho_gov。</li>
  </ul>
  <p class="gov-note">首都、元首、貨幣：待補。問就是還在沙洲上找。</p>
</section>
<!-- /caisancho-update-v3: others -->"""

NEWS_LIST_JS = """const newsList = [
"2026-11-13 核電／核電民意調查結果：同意 31%、不同意 52%、無明確意見 17%，共 52 票。",
"2026-10-28 政治／第二屆洲代選結果公布：社民黨 5 席、獨立黨 4 席、傘連 1 席、自救會 1 席，無單一政黨過半。",
"日期待補 政治／洲民代表會無異議通過「中華民國還未死透決議文」。",
"日期待補 國防／洲公所指我全程掌握臺海巡五月份於外傘頂洲外海實彈射擊訓練。",
"日期待補 交通／洲公所公布新規，將不會敷設道路以華據時期威權象徵命名。",
"日期待補 國際／我駐臺辦事處宣告不紀念10/25，正式稱作「臺灣再殖民日」。",
"日期待補 國內／中央政府籲國人向國際社會表達重視外傘頂洲沙源問題之訴求。",
"日期待補 外交／中央政府正式將「宇宙是一片披撒」原則納入政策參考。"
];"""

ANCHOR_RE = re.compile(r'<a\b[^>]*\bhref="(?P<href>[^"]+)"[^>]*>.*?</a>', re.S)
CLASS_RE = re.compile(r'\bclass="([^"]*)"')

report = []          # (檔案, 項目, 結果)
backup_dir = None
backed_up = set()


def log(fname, item, result):
    report.append((fname, item, result))


def backup(path):
    global backup_dir
    if CHECK_ONLY or path.name in backed_up:
        return
    if backup_dir is None:
        backup_dir = ROOT / ("backup-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        backup_dir.mkdir(exist_ok=True)
    shutil.copy2(path, backup_dir / path.name)
    backed_up.add(path.name)


def nav_anchor(href, label, template_anchor=None, active=False):
    cls = "nav-btn"
    if template_anchor:
        m = CLASS_RE.search(template_anchor)
        if m:
            classes = [c for c in m.group(1).split() if c != "active"]
            if classes:
                cls = " ".join(classes)
    if active:
        cls += " active"
    return '<a href="%s" class="%s">%s</a>' % (href, cls, label)


def patch_title_meta(name, text):
    title, desc = TITLES[name]
    changed = False
    if title:
        if re.search(r"<title>.*?</title>", text, re.S):
            log(name, "頁面標題", "略過（已有 title）")
        elif "</head>" in text:
            text = text.replace("</head>",
                                "<title>%s</title>\n</head>" % title, 1)
            log(name, "頁面標題", "成功（補上 title）")
            changed = True
        else:
            log(name, "頁面標題", "找不到目標（無 </head>）")
    if 'name="description"' in text:
        log(name, "meta description", "略過（已有）")
    elif "</head>" in text:
        meta = '<meta name="description" content="%s">\n' % desc
        text = text.replace("</head>", meta + "</head>", 1)
        log(name, "meta description", "成功（補上）")
        changed = True
    else:
        log(name, "meta description", "找不到目標（無 </head>）")
    return text, changed


def patch_nav(name, text):
    m = re.search(r'<nav class="page-nav">(.*?)</nav>', text, re.S)
    if not m:
        if name == "map.html":
            log(name, "導覽列", "略過（地圖頁無導覽列）")
        else:
            log(name, "導覽列", "找不到目標（無 page-nav）")
        return text, False
    inner = m.group(1)
    if "<a" not in inner:
        # 原始碼中導覽列為空（首頁有兩處）：每一處都補滿九個入口
        links = "\n".join(
            "  " + nav_anchor(h, label, active=(h == name))
            for h, label in NAV_ITEMS)
        text, n = re.subn(r'<nav class="page-nav">\s*</nav>',
                          '<nav class="page-nav">\n' + links + '\n</nav>',
                          text)
        log(name, "導覽列", "成功（原本為空，補滿九個入口，共 %d 處）" % n)
        return text, True
    changed = False
    for after_href, items in INSERTIONS:
        missing = [(h, label) for h, label in items
                   if 'href="%s"' % h not in text]
        if not missing:
            log(name, "導覽列補 " + "、".join(h for h, _ in items),
                "略過（已存在）")
            continue
        anchor = None
        for am in ANCHOR_RE.finditer(text):
            if am.group("href").endswith(after_href):
                anchor = am
                break
        if anchor is None:
            log(name, "導覽列補 " + "、".join(h for h, _ in missing),
                "找不到目標（無 %s 連結）" % after_href)
            continue
        addition = "".join("\n  " + nav_anchor(h, label, anchor.group(0))
                           for h, label in missing)
        text = text[:anchor.end()] + addition + text[anchor.end():]
        log(name, "導覽列補 " + "、".join(h for h, _ in missing), "成功")
        changed = True
    return text, changed


def patch_weather(name, text):
    changed = False
    fixed, n = re.subn(r'(data-basecolor="rgba\([^"]*?\))\s+(data-accent=)',
                       r'\1" \2', text)
    if n:
        text = fixed
        log(name, "天氣小工具引號", "成功（補上結束引號）")
        changed = True
    elif "data-basecolor" in text:
        log(name, "天氣小工具引號", "略過（引號已正常）")
    if 'data-label_1="外傘頂洲即時天氣（口湖）"' in text:
        log(name, "天氣標籤地點", "略過（已標示口湖）")
    elif 'data-label_1="外傘頂洲即時天氣"' in text:
        text = text.replace('data-label_1="外傘頂洲即時天氣"',
                            'data-label_1="外傘頂洲即時天氣（口湖）"')
        text = text.replace(">外傘頂洲即時天氣 未來五日預報<",
                            ">外傘頂洲即時天氣（口湖） 未來五日預報<")
        log(name, "天氣標籤地點", "成功（標示為口湖）")
        changed = True
    elif name == "index.html":
        log(name, "天氣標籤地點", "找不到目標（無 data-label_1）")
    return text, changed


def patch_map(name, text):
    changed = False
    # 圖磚 URL：CARTO（需金鑰）→ OpenStreetMap（免金鑰）
    fixed, n = re.subn(
        r"https?://\{s\}\.basemaps\.cartocdn\.com/[^'\"]+",
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png", text)
    if n:
        text = fixed
        # subdomains 選項對 OSM 無用但無害；補 attribution
        if "attribution" not in text:
            text, m = re.subn(
                r"(maxZoom:\s*19)(\s*\n?\s*\})",
                r"\1,\nattribution: '© <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a> contributors'\2",
                text, count=1)
            if not m:
                log(name, "地圖 attribution", "找不到目標（tileLayer 選項格式不同，請手動補）")
        log(name, "地圖底圖圖磚", "成功（CARTO → OpenStreetMap）")
        changed = True
    elif "tile.openstreetmap.org" in text:
        log(name, "地圖底圖圖磚", "略過（已是 OpenStreetMap）")
    elif name == "map.html":
        log(name, "地圖底圖圖磚", "找不到目標（無 CARTO 圖磚 URL）")
    # 地圖 iframe title
    def iframe_title(m):
        tag = m.group(0)
        if "title=" in tag:
            return tag
        return tag.replace("<iframe", '<iframe title="外傘頂洲疆域地圖"', 1)
    fixed, n = re.subn(r'<iframe[^>]*src="[^"]*map\.html[^"]*"[^>]*>',
                       iframe_title, text)
    if n and fixed != text:
        text = fixed
        log(name, "地圖 iframe title", "成功")
        changed = True
    elif n:
        log(name, "地圖 iframe title", "略過（已有 title）")
    return text, changed


def patch_marquee_script(name, text):
    changed = False
    if 'document.getElementById("track")' in text:
        text = text.replace('document.getElementById("track")',
                            'document.querySelector(".marquee-track")')
        log(name, "跑馬燈程式 track 參照", "成功（改指 .marquee-track）")
        changed = True
    if 'document.getElementById("marquee")' in text:
        text = text.replace('document.getElementById("marquee")',
                            'document.querySelector(".smooth-marquee")')
        log(name, "跑馬燈程式 marquee 參照", "成功（改指 .smooth-marquee）")
        changed = True
    if not changed and "marquee-track" in text and name != "map.html":
        log(name, "跑馬燈程式參照", "略過（已修正或無此程式）")
    return text, changed


def patch_news_others(name, text):
    if name == "news.html":
        block, marker = NEWS_BLOCK, "caisancho-update-v3: news"
    elif name == "others.html":
        block, marker = OTHERS_BLOCK, "caisancho-update-v3: others"
    else:
        return text, False
    if marker in text:
        log(name, "空殼頁內容", "略過（v3 內容已存在）")
        return text, False
    if "施工中請注意安全" in text:
        text = text.replace("施工中請注意安全", block, 1)
        log(name, "空殼頁內容", "成功（取代「施工中」段落，原文在備份）")
        return text, True
    log(name, "空殼頁內容", "找不到目標（無「施工中請注意安全」，請手動貼上 README 的內容區塊）")
    return text, False


def patch_instant_news(name, text):
    if name != "index.html":
        return text, False
    changed = False
    if "2026-11-13 核電／" in text:
        log(name, "即時消息日期", "略過（已有日期版清單）")
    else:
        fixed, n = re.subn(r"const newsList = \[.*?\];", NEWS_LIST_JS,
                           text, count=1, flags=re.S)
        if n:
            text = fixed
            # 初始顯示文字同步為第一則
            text = re.sub(
                r'(<div class="simple-news-text[^"]*" id="simple-news-text">).*?(</div>)',
                r"\g<1>\n2026-11-13 核電／核電民意調查結果：同意 31%、不同意 52%、無明確意見 17%，共 52 票。\n\g<2>",
                text, count=1, flags=re.S)
            log(name, "即時消息日期", "成功（清單加日期，未知日期標待補）")
            changed = True
        else:
            log(name, "即時消息日期", "找不到目標（無 newsList）")
    for fn, label in [("prevNews", "上一則即時消息"),
                      ("nextNews", "下一則即時消息")]:
        if 'aria-label="%s"' % label in text:
            log(name, "即時消息按鈕 aria-label（%s）" % fn, "略過（已有）")
        elif 'onclick="%s()"' % fn in text:
            text = text.replace('onclick="%s()"' % fn,
                                'onclick="%s()" aria-label="%s"' % (fn, label))
            log(name, "即時消息按鈕 aria-label（%s）" % fn, "成功")
            changed = True
        else:
            log(name, "即時消息按鈕 aria-label（%s）" % fn, "找不到目標")
    return text, changed


SOCIAL_ARIA = [
    ("https://micronations.wiki/wiki/Republic_of_Caisancho",
     "MicroWiki：Republic of Caisancho"),
    ("https://www.facebook.com/Caisancho.gov", "Facebook：外傘頂洲共和國"),
    ("https://www.threads.com/@caisancho", "Threads @caisancho"),
    ("https://x.com/caisancho_gov", "X @caisancho_gov"),
]


def patch_footer(name, text):
    if name == "map.html":
        return text, False
    changed = False
    if "caisancho-footer" not in text:
        log(name, "頁尾", "找不到目標（無 caisancho-footer）")
        return text, False
    if "Copyright" in text:
        fixed, n = re.subn(r"Copyright © 2025(?![–\-])",
                           "Copyright © 2025–2026", text)
        if n:
            text = fixed
            log(name, "版權年份", "成功（© 2025–2026）")
            changed = True
        else:
            log(name, "版權年份", "略過（已更新）")
    else:
        text = text.replace(
            '<div class="footer-links">',
            '<p class="copyright">Copyright © 2025–2026 '
            'Gôa-Sòaⁿ-Téng-Chiu kióng-hô-kok</p>\n'
            '  <div class="footer-links">', 1)
        log(name, "版權年份", "成功（補上版權行 © 2025–2026）")
        changed = True
    for href, label in SOCIAL_ARIA:
        # 只加在還沒有 aria-label 的連結上，避免重複屬性
        text, n = re.subn(r'<a href="%s"(?![^>]*aria-label)' % re.escape(href),
                          '<a href="%s" aria-label="%s"' % (href, label),
                          text)
        if n:
            log(name, "社群連結 aria-label（%s）" % label, "成功")
            changed = True
    if "x.com/caisancho_gov" not in text and 'class="footer-links"' in text:
        text = re.sub(r'(<div class="footer-links">.*?)(\s*</div>)',
                      r'\1 |\n    <a href="https://x.com/caisancho_gov" '
                      r'aria-label="X @caisancho_gov">X 推特</a>\2',
                      text, count=1, flags=re.S)
        log(name, "頁尾 X 連結", "成功（補上）")
        changed = True
    elif "x.com/caisancho_gov" in text:
        log(name, "頁尾 X 連結", "略過（已存在）")
    return text, changed


def patch_page(path):
    name = path.name
    text = path.read_text(encoding="utf-8")
    original = text
    for fn in (patch_title_meta, patch_nav, patch_weather, patch_map,
               patch_marquee_script, patch_news_others,
               patch_instant_news, patch_footer):
        text, _ = fn(name, text)
    if text != original:
        if not CHECK_ONLY:
            backup(path)
            path.write_text(text, encoding="utf-8")
        return True
    return False


def patch_css():
    style = ROOT / "style.css"
    additions = ROOT / "style-additions.css"
    if not style.exists():
        log("style.css", "樣式追加", "找不到目標（無 style.css）")
        return False
    if not additions.exists():
        log("style.css", "樣式追加",
            "找不到目標（無 style-additions.css，請確認更新包檔案已複製進來）")
        return False
    css = style.read_text(encoding="utf-8")
    if "caisancho-update-v3" in css:
        log("style.css", "樣式追加", "略過（v3 樣式已存在）")
        return False
    if not CHECK_ONLY:
        backup(style)
        style.write_text(css.rstrip("\n") + "\n\n"
                         + additions.read_text(encoding="utf-8"),
                         encoding="utf-8")
    log("style.css", "樣式追加",
        "成功（跑馬燈防溢出、導覽手機版、即時消息換行、政府頁樣式）")
    return True


def main():
    if not (ROOT / "index.html").exists():
        print("這裡沒有 index.html，請在 repo 根目錄執行。")
        return 1
    for extra in ("government.html", "elections.html", "gazette.html",
                  "data/government.json"):
        if not (ROOT / extra).exists():
            log(extra, "擴充檔案", "找不到（請確認更新包檔案已複製到 repo 根目錄）")
    any_changed = False
    for name in PAGES:
        path = ROOT / name
        if not path.exists():
            log(name, "頁面", "找不到檔案，跳過")
            continue
        if patch_page(path):
            any_changed = True
    if patch_css():
        any_changed = True

    print("=== 外傘頂洲共和國官網更新包 v3 套用結果 ===")
    for fname, item, result in report:
        print("[%s] %s：%s" % (fname, item, result))
    if backup_dir:
        print("備份在：%s" % backup_dir.name)
    if CHECK_ONLY:
        print("（--check 模式，未寫入任何檔案）")
    elif any_changed:
        print("完成。請用 git diff 檢查後再 commit。")
    else:
        print("沒有需要改的地方（可能已經套用過了）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
