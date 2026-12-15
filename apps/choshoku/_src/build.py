#!/usr/bin/env python3
"""調色クイズのページを作る。

    python3 apps/choshoku/_src/build.py

文章は apps/choshoku/_src/i18n/<言語>.py にあります。直したらこれを実行して、
できた HTML もいっしょにコミットしてください（_src は公開されません）。

ストアの URL が決まったら STORE_URLS に入れて実行すると、
「近日配信」の表示がストアのボタンに変わります。そのときは次も自動で有効になります。
  - ページ途中（スクショの下・プロモードの比較表の下）にもストアのボタン
  - スマホでは画面下に固定のダウンロードボタン（stores.js。iPhone なら App Store、
    Android なら Google Play だけを出し、2つ並ぶ場所では使っている端末のストアを先にする）
  - iPhone の Safari で上に出る「スマートアプリバナー」
  - ストアのリンクに、このページ経由のインストール数を数える印（ct / utm_campaign）
    App Store は APPSTORE_PROVIDER_TOKEN（App Store Connect のキャンペーンリンク作成画面の pt=）も
    入れないと数えられません。結果は App Store Connect の「アプリ分析」→「キャンペーン」、
    Google Play Console の「ユーザー獲得レポート」で見られます。
プレビュー動画は video/<言語>.mp4（とポスター画像 video/<言語>.webp）を置くと、スクショの先頭に並びます。
SNS で共有されたときの画像は assets/og/<言語>.jpg（Google Play のフィーチャーグラフィック）。
スクリーンショットは img/<言語>/01.webp 〜 のように置くと、紹介ページに並びます
（説明文は _src/screenshot_alts.json。元はストア素材の captions.json）。
"""
from __future__ import annotations

import html
import re
import urllib.parse
import json
import importlib.util
import pathlib
import sys

sys.dont_write_bytecode = True

ROOT = pathlib.Path(__file__).resolve().parent.parent  # apps/choshoku
BASE = "https://dotnull.co.jp/apps/choshoku"
LANGS = ["ja", "en", "es", "fr", "pt-BR", "de", "ko", "zh-Hans"]
MODULES = {"pt-BR": "pt_BR", "zh-Hans": "zh_Hans"}
HREFLANG = {l: l for l in LANGS}
VERSION = "20261207"
# 書体（Google Fonts）。日本語は Noto Sans JP、韓国語・中国語はそれぞれの Noto Sans
FONTS = {
    "ja": "family=Noto+Sans+JP:wght@400;700;900",
    "ko": "family=Noto+Sans+JP:wght@400;700;900&family=Noto+Sans+KR:wght@400;700;900",
    "zh-Hans": "family=Noto+Sans+JP:wght@400;700;900&family=Noto+Sans+SC:wght@400;700;900",
}

# 公開後に入れる（例: "https://apps.apple.com/jp/app/id0000000000"）
STORE_URLS = {
    "ios": "https://apps.apple.com/app/id6842189136",
    "android": "https://play.google.com/store/apps/details?id=com.brunocasave.choshoku_quiz",
}
# App Store のキャンペーン計測用のプロバイダトークン（数字。App Store Connect で確認）
APPSTORE_PROVIDER_TOKEN = None

ICON_ARROW = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg>'


def load(code: str) -> dict:
    name = MODULES.get(code, code)
    spec = importlib.util.spec_from_file_location(name, ROOT / "_src" / "i18n" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.L


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def url(page: str, code: str) -> str:
    """page: '' / 'privacy' / 'terms' / 'support'"""
    p = f"{page}/" if page else ""
    return f"{BASE}/{p}{code}/"


PUBLISHER = {
    "@type": "Organization",
    "@id": "https://dotnull.co.jp/#organization",
    "name": "株式会社どっとぬる",
    "alternateName": "DOTNULL Co.,Ltd.",
    "url": "https://dotnull.co.jp/",
}


def jsonld(data: dict) -> str:
    """AI や検索エンジンが内容を読み取るための構造化データ（JSON-LD）"""
    text = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False, indent=1)
    return '<script type="application/ld+json">\n' + text.replace("</", "<\\/") + "\n</script>"


def faq_jsonld(items: list) -> str:
    return jsonld({
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in items
        ],
    })


def app_jsonld(L: dict, canonical: str) -> str:
    x = L["landing"]
    data = {
        "@type": "MobileApplication",
        "name": L["ui"]["app_name"],
        "url": canonical,
        "description": x["desc"],
        "inLanguage": L["code"],
        "image": f"{BASE}/assets/app-icon.png",
        "applicationCategory": "GameApplication",
        "applicationSubCategory": "Puzzle",
        "operatingSystem": "iOS, Android",
        "availableLanguage": LANGS,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
        "publisher": PUBLISHER,
        "author": PUBLISHER,
    }
    if L["code"] != "ja":
        data["alternateName"] = "調色クイズ"
    stores = [u for u in (STORE_URLS["ios"], STORE_URLS["android"]) if u]
    if stores:
        data["sameAs"] = stores
    return jsonld(data)


def head(L: dict, page: str, title: str, desc: str, *, canonical: str, redirect: bool = False, extra: str = "") -> str:
    alts = "".join(
        f'<link rel="alternate" hreflang="{HREFLANG[c]}" href="{url(page, c)}">' for c in LANGS
    )
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}/{page + "/" if page else ""}">'
    og = ROOT / "assets" / "og" / f"{L['code']}.jpg"
    if og.exists():
        og_meta = (
            f'<meta property="og:image" content="{BASE}/assets/og/{L["code"]}.jpg">'
            '<meta property="og:image:width" content="1024"><meta property="og:image:height" content="500">'
            '\n<meta name="twitter:card" content="summary_large_image">'
        )
    else:
        og_meta = f'<meta property="og:image" content="{BASE}/assets/app-icon.png">\n<meta name="twitter:card" content="summary">'
    m = re.search(r"/id(\d+)", STORE_URLS["ios"] or "")
    if m:
        og_meta += f'\n<meta name="apple-itunes-app" content="app-id={m.group(1)}">'
    redirect_js = ""
    if redirect:
        # 言語の指定がないURL（/apps/choshoku/ など）に来た人を、端末の言語のページへ案内する
        langs = ",".join(f'"{c}"' for c in LANGS)
        redirect_js = (
            "<script>(function(){try{var s=[" + langs + "];var n=(navigator.languages||[navigator.language||'ja']);"
            "for(var i=0;i<n.length;i++){var v=(n[i]||'').toLowerCase();var m=null;"
            "if(v.indexOf('zh')===0){m='zh-Hans';}else if(v.indexOf('pt')===0){m='pt-BR';}else{for(var j=0;j<s.length;j++){if(v.indexOf(s[j].toLowerCase().slice(0,2))===0){m=s[j];break;}}}"
            "if(m){if(m!=='ja'){location.replace(m+'/'+location.hash);}return;}}"
            "location.replace('en/'+location.hash);}catch(e){}})();</script>"
        )
    return f"""<!doctype html>
<html lang="{L['code']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#1e1f21">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
{og_meta}
<link rel="canonical" href="{canonical}">
{alts}
<link rel="icon" href="{BASE}/assets/favicon.png">
<link rel="apple-touch-icon" href="{BASE}/assets/icon-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{FONTS.get(L['code'], FONTS['ja'])}&display=swap">
<link rel="stylesheet" href="/apps/choshoku/style.css?v={VERSION}">
{extra + chr(10) if extra else ""}{redirect_js}
</head>
"""


def lang_select(L: dict, page: str, all_L: dict) -> str:
    opts = "".join(
        f'<option value="{url(page, c)}"{" selected" if c == L["code"] else ""}>{esc(all_L[c]["label"])}</option>'
        for c in LANGS
    )
    return (
        f'<div class="lang"><label for="lang-select">{esc(L["ui"]["lang"])}</label>'
        f'<select id="lang-select" onchange="location.assign(this.value)">{opts}</select></div>'
    )


def header(L: dict, page: str, all_L: dict) -> str:
    u = L["ui"]
    c = L["code"]
    nav = [("", u["home"]), ("support", u["support"])]
    links = "".join(
        f'<a href="{url(p, c)}"{" aria-current=\"page\"" if p == page else ""}>{esc(t)}</a>' for p, t in nav
    )
    return f"""<body>
<a class="skip" href="#main">{esc(u['skip'])}</a>
<header class="top"><div class="wrap top-in">
<a class="brand" href="{url('', c)}"><img src="/apps/choshoku/assets/icon-180.png" alt="" width="36" height="36"><span>{esc(u['app_name'])}</span></a>
<nav class="top-nav" aria-label="{esc(u['app_name'])}">{links}</nav>
{lang_select(L, page, all_L)}
</div></header>
"""


def footer(L: dict) -> str:
    u = L["ui"]
    c = L["code"]
    return f"""<footer class="foot"><div class="wrap foot-in">
<nav class="foot-links" aria-label="{esc(u['app_name'])}">
<a href="{url('support', c)}">{esc(u['support'])}</a>
<a href="{url('privacy', c)}">{esc(u['privacy'])}</a>
<a href="{url('terms', c)}">{esc(u['terms'])}</a>
<a href="/legal/tokushoho/" lang="ja">特定商取引法に基づく表記</a>
<a href="/company/">{esc(u['company'])}</a>
</nav>
<p class="copy">© 2026 <a href="https://dotnull.co.jp/">{esc(u['operator'])}</a></p>
</div></footer>
</body>
</html>
"""


def store_link(store: str, code: str, place: str) -> str:
    """ストアのURLに、このページ経由のインストールを数える印を付ける。"""
    base = STORE_URLS[store]
    campaign = f"lp-{code}-{place}"  # App Store の ct は40文字まで
    sep = "&" if "?" in base else "?"
    if store == "ios":
        q = {"ct": campaign, "mt": "8"}
        if APPSTORE_PROVIDER_TOKEN:
            q = {"pt": str(APPSTORE_PROVIDER_TOKEN), **q}
        return base + sep + urllib.parse.urlencode(q)
    ref = urllib.parse.urlencode({"utm_source": "dotnull.co.jp", "utm_medium": "lp", "utm_campaign": campaign})
    return base + sep + urllib.parse.urlencode({"referrer": ref})


def store_buttons(L: dict, place: str) -> str:
    """place: hero / shots / plans / cta / bar。ストアURLがまだ無いときは、hero と cta だけ「近日配信」を出す。"""
    u = L["ui"]
    c = L["code"]
    if STORE_URLS["ios"] or STORE_URLS["android"]:
        out = []
        if STORE_URLS["ios"]:
            out.append(
                f'<a class="badge" data-store="ios" href="{esc(store_link("ios", c, place))}"><img src="/apps/choshoku/assets/store-badges/app-store-{c}.svg" alt="App Store" height="48"></a>'
            )
        if STORE_URLS["android"]:
            out.append(
                f'<a class="badge" data-store="android" href="{esc(store_link("android", c, place))}"><img src="/apps/choshoku/assets/store-badges/google-play-{c}.png" alt="Google Play" height="48" width="162"></a>'
            )
        return f'<div class="stores stores-{place}">{"".join(out)}</div>'
    if place not in ("hero", "cta"):
        return ""
    return (
        f'<div class="stores"><p class="soon"><span class="soon-dot" aria-hidden="true"></span>'
        f'<b>{esc(u["coming_soon"])}</b><span>{esc(u["platforms"])}</span></p></div>'
    )


def store_bar(L: dict) -> str:
    """スマホの画面下に固定するダウンロードボタン（ストアURLがあるときだけ）。"""
    if not (STORE_URLS["ios"] or STORE_URLS["android"]):
        return ""
    u = L["ui"]
    return (
        f'<div class="store-bar" hidden><div class="store-bar-in">'
        f'<img src="/apps/choshoku/assets/icon-180.png" alt="" width="40" height="40">'
        f'<p><b>{esc(u["app_name"])}</b><span>{esc(u["get_free"])}</span></p>'
        f'{store_buttons(L, "bar")}</div></div>'
    )


def demo(L: dict) -> str:
    d = L["landing"]["demo"]

    def plate(key: str, label: str) -> str:
        return (
            f'<div class="plate plate-{key}"><span class="plate-name">{esc(label)}</span>'
            f'<div class="chip"><i class="t"></i><i class="c"></i></div>'
            f'<div class="chip-labels"><span>{esc(d["target"])}</span><span>{esc(d["current"])}</span></div>'
            f'<b class="de" data-de>ΔE <span>3.01</span></b></div>'
        )

    moves = "|".join(d["moves"])
    adds = "|".join(d["adds"])
    return f"""<figure class="demo" data-step="0" aria-label="{esc(d['aria'])}" data-moves="{esc(moves)}" data-adds="{esc(adds)}" data-pass="{esc(d['pass'])}">
<div class="plates">{plate('face', d['face'])}{plate('flop', d['flop'])}{plate('shade', d['shade'])}</div>
<div class="demo-bar"><span class="demo-log" aria-hidden="true">&nbsp;</span><span class="demo-btn" aria-hidden="true">{esc(d['spray'])}</span></div>
<span class="demo-pass" aria-hidden="true">{esc(d['pass'])}</span>
</figure>"""


def gallery(L: dict) -> str:
    c = L["code"]
    folder = ROOT / "img" / c
    shots = sorted(p for p in folder.glob("*") if p.suffix.lower() in {".webp", ".png", ".jpg", ".jpeg"}) if folder.exists() else []
    alts_file = ROOT / "_src" / "screenshot_alts.json"
    alts = json.loads(alts_file.read_text(encoding="utf-8")).get(c, []) if alts_file.exists() else []
    items = []
    if (ROOT / "video" / f"{c}.mp4").exists():
        # 押したときだけ読み込む（preload="none"）。ポスターは動画の2秒目
        items.append(
            f'<li class="shot-video"><video controls playsinline preload="none" width="480" height="1040" '
            f'poster="/apps/choshoku/video/{c}.webp" aria-label="{esc(L["landing"]["video"])}">'
            f'<source src="/apps/choshoku/video/{c}.mp4" type="video/mp4"></video></li>'
        )
    items += [
        f'<li><img src="/apps/choshoku/img/{c}/{p.name}" alt="{esc(alts[i]) if i < len(alts) else ""}" width="540" height="960" loading="lazy" decoding="async"></li>'
        for i, p in enumerate(shots)
    ]
    if not items:
        return ""
    return f'<section class="shots" aria-label="{esc(L["ui"]["app_name"])}"><ul class="shot-row" tabindex="0">{"".join(items)}</ul>{store_buttons(L, "shots")}</section>'


def plans_table(L: dict) -> str:
    p = L["landing"]["plans"]
    head_cells = "".join(
        f'<th scope="col"{" class=\"pro-col\"" if i == 2 else ""}>{esc(t)}</th>' for i, t in enumerate(p["cols"])
    )

    def cell(v: str, i: int) -> str:
        cls = ' class="pro-col"' if i == 2 else ""
        if v == "✓":
            return f'<td{cls}><span class="yes" aria-label="✓">✓</span></td>'
        return f"<td{cls}>{esc(v)}</td>"

    rows = "".join(
        f'<tr><th scope="row">{esc(label)}</th>{"".join(cell(v, i) for i, v in enumerate(vals))}</tr>'
        for label, vals in p["rows"]
    )
    return (
        f'<h3 class="plans-title">{esc(p["title"])}</h3>'
        f'<div class="table-wrap plans-wrap"><table class="plans"><thead><tr><td></td>{head_cells}</tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
    )


def landing(L: dict, all_L: dict, *, root: bool = False) -> str:
    x = L["landing"]
    u = L["ui"]
    c = L["code"]
    steps = "".join(
        f'<li><span class="num">{i}</span><h3>{esc(t)}</h3><p>{b}</p></li>' for i, (t, b) in enumerate(x["steps"], 1)
    )
    feats = "".join(f'<li><h3>{esc(t)}</h3><p>{b}</p></li>' for t, b in x["features"])
    pro = x["pro"]
    pro_items = "".join(f'<li><h3>{esc(t)}</h3><p>{b}</p></li>' for t, b in pro["items"])
    who = "".join(f"<li>{esc(w)}</li>" for w in x["who"])
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{a}</p></details>" for q, a in x["faq"])
    canonical = url("", c)
    has_store = bool(STORE_URLS["ios"] or STORE_URLS["android"])
    script = f'<script src="/apps/choshoku/stores.js?v={VERSION}" defer></script>\n' if has_store else ""
    return (
        head(L, "", x["title"], x["desc"], canonical=canonical, redirect=root,
             extra=app_jsonld(L, canonical) + "\n" + faq_jsonld(x["faq"]))
        + header(L, "", all_L)
        + f"""<main id="main">
<section class="hero"><div class="wrap hero-in">
<div class="hero-copy">
<p class="eyebrow">{esc(x['eyebrow'])}</p>
<div class="hero-title"><img class="hero-icon" src="/apps/choshoku/assets/app-icon.png" alt="" width="88" height="88"><h1>{esc(u['app_name'])}</h1></div>
<p class="catch">{esc(x['catch'])}</p>
<p class="lead">{x['lead']}</p>
{store_buttons(L, "hero")}
<p class="free">{esc(x['free'])}</p>
<p class="made-by">{esc(x['made_by'])}</p>
</div>
{demo(L)}
</div></section>
{gallery(L)}
<section class="band band-alt"><div class="wrap">
<h2>{esc(x['who_title'])}</h2>
<ul class="who">{who}</ul>
</div></section>
<section class="band"><div class="wrap">
<h2>{esc(x['how_title'])}</h2>
<ol class="steps">{steps}</ol>
</div></section>
<section class="band band-alt"><div class="wrap">
<h2>{esc(x['feat_title'])}</h2>
<ul class="feats">{feats}</ul>
</div></section>
<section class="band"><div class="wrap">
<div class="pro">
<div class="pro-head"><span class="pro-badge">{esc(pro['badge'])}</span><h2>{esc(pro['title'])}</h2><p>{esc(pro['lead'])}</p></div>
<ul class="pro-list">{pro_items}</ul>
</div>
{plans_table(L)}
<p class="pro-note">{esc(pro['note'])}</p>
{store_buttons(L, "plans")}
</div></section>
<section class="band band-alt"><div class="wrap narrow maker">
<h2>{esc(x['maker_title'])}</h2>
<p>{esc(x['maker_body'])}</p>
</div></section>
<section class="band"><div class="wrap narrow">
<h2>{esc(x['faq_title'])}</h2>
<div class="faq">{faq}</div>
<p class="faq-more"><a class="more" href="{url('support', c)}">{esc(u['support'])}{ICON_ARROW}</a></p>
</div></section>
<section class="cta"><div class="wrap cta-in">
<img src="/apps/choshoku/assets/app-icon.png" alt="" width="72" height="72">
<h2>{esc(x['cta_title'])}</h2>
<p>{esc(x['cta_body'])}</p>
{store_buttons(L, "cta")}
</div></section>
</main>
{store_bar(L)}
<script src="/apps/choshoku/demo.js?v={VERSION}" defer></script>
{script}"""
        + footer(L)
    )


def doc(L: dict, all_L: dict, page: str, *, root: bool = False) -> str:
    x = L[page]
    u = L["ui"]
    c = L["code"]
    secs = x["sections"]
    toc = "".join(f'<li><a href="#s{i}">{esc(h)}</a></li>' for i, (h, _) in enumerate(secs, 1))
    body = "".join(
        f'<h2 id="s{i}">{esc(h)}</h2>' + "".join(p if p.startswith("<") else f"<p>{p}</p>" for p in ps)
        for i, (h, ps) in enumerate(secs, 1)
    )
    prevail = f'<p class="note">{u["prevail"]}</p>' if u.get("prevail") else ""
    title = f"{x['title']} | {u['app_name']}"
    return (
        head(L, page, title, x["desc"], canonical=url(page, c), redirect=root)
        + header(L, page, all_L)
        + f"""<main id="main" class="wrap doc">
<p class="eyebrow">{esc(u['app_name'])}</p>
<h1>{esc(x['title'])}</h1>
<p class="date">{esc(u['updated'])}: {esc(x['date'])}</p>
{prevail}
<p>{x['intro']}</p>
<nav class="toc" aria-label="{esc(u['toc'])}"><b>{esc(u['toc'])}</b><ol>{toc}</ol></nav>
{body}
</main>
"""
        + footer(L)
    )


def support(L: dict, all_L: dict, *, root: bool = False) -> str:
    x = L["support"]
    u = L["ui"]
    c = L["code"]
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{a}</p></details>" for q, a in x["faq"])
    inc = "".join(f"<li>{esc(i)}</li>" for i in x["include"])
    reply = f"<p>{esc(x['reply'])}</p>" if x.get("reply") else ""
    title = f"{x['title']} | {u['app_name']}"
    return (
        head(L, "support", title, x["desc"], canonical=url("support", c), redirect=root,
             extra=faq_jsonld(x["faq"]))
        + header(L, "support", all_L)
        + f"""<main id="main" class="wrap doc">
<p class="eyebrow">{esc(u['app_name'])}</p>
<h1>{esc(x['title'])}</h1>
<p>{esc(x['intro'])}</p>
<h2>{esc(x['faq_title'])}</h2>
<div class="faq">{faq}</div>
<h2 id="contact">{esc(x['contact_title'])}</h2>
<a class="mail" href="mailto:choshoku@dotnull.co.jp?subject={esc(u['app_name'])}">choshoku@dotnull.co.jp</a>
<p>{esc(x['contact_body'])}</p>
<ul>{inc}</ul>
<p class="note">{esc(x['dont'])}</p>
{reply}
<p class="doc-links"><a href="{url('privacy', c)}">{esc(u['privacy'])}</a> · <a href="{url('terms', c)}">{esc(u['terms'])}</a> · <a href="/legal/tokushoho/" lang="ja">特定商取引法に基づく表記</a></p>
</main>
"""
        + footer(L)
    )


def write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    all_L = {c: load(c) for c in LANGS}
    for c, L in all_L.items():
        write(ROOT / c / "index.html", landing(L, all_L))
        write(ROOT / "privacy" / c / "index.html", doc(L, all_L, "privacy"))
        write(ROOT / "terms" / c / "index.html", doc(L, all_L, "terms"))
        write(ROOT / "support" / c / "index.html", support(L, all_L))
    ja = all_L["ja"]
    # 言語なしの URL は日本語の内容を出し、日本語以外の端末は各言語へ移動する
    write(ROOT / "index.html", landing(ja, all_L, root=True).replace('href="/apps/choshoku/', 'href="/apps/choshoku/'))
    write(ROOT / "privacy" / "index.html", doc(ja, all_L, "privacy", root=True))
    write(ROOT / "terms" / "index.html", doc(ja, all_L, "terms", root=True))
    write(ROOT / "support" / "index.html", support(ja, all_L, root=True))
    print("built", len(LANGS) * 4 + 4, "pages")


if __name__ == "__main__":
    main()
