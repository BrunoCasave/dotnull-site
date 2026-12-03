#!/usr/bin/env python3
"""調色クイズのページを作る。

    python3 apps/choshoku/_src/build.py

文章は apps/choshoku/_src/i18n/<言語>.py にあります。直したらこれを実行して、
できた HTML もいっしょにコミットしてください（_src は公開されません）。

ストアの URL が決まったら STORE_URLS に入れて実行すると、
「近日配信」の表示がストアのボタンに変わります。
スクリーンショットは img/<言語>/01.webp 〜 のように置くと、紹介ページに並びます
（説明文は _src/screenshot_alts.json。元はストア素材の captions.json）。
"""
from __future__ import annotations

import html
import json
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent  # apps/choshoku
BASE = "https://dotnull.co.jp/apps/choshoku"
LANGS = ["ja", "en", "es", "fr", "pt-BR", "de", "ko", "zh-Hans"]
MODULES = {"pt-BR": "pt_BR", "zh-Hans": "zh_Hans"}
HREFLANG = {l: l for l in LANGS}
VERSION = "20261203b"
# 書体（Google Fonts）。日本語は Noto Sans JP、韓国語・中国語はそれぞれの Noto Sans
FONTS = {
    "ja": "family=Noto+Sans+JP:wght@400;700;900",
    "ko": "family=Noto+Sans+JP:wght@400;700;900&family=Noto+Sans+KR:wght@400;700;900",
    "zh-Hans": "family=Noto+Sans+JP:wght@400;700;900&family=Noto+Sans+SC:wght@400;700;900",
}

# 公開後に入れる（例: "https://apps.apple.com/jp/app/id0000000000"）
STORE_URLS = {
    "ios": None,
    "android": None,  # "https://play.google.com/store/apps/details?id=com.brunocasave.choshoku_quiz"
}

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


def head(L: dict, page: str, title: str, desc: str, *, canonical: str, redirect: bool = False) -> str:
    alts = "".join(
        f'<link rel="alternate" hreflang="{HREFLANG[c]}" href="{url(page, c)}">' for c in LANGS
    )
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}/{page + "/" if page else ""}">'
    og_img = f"{BASE}/assets/app-icon.png"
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
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary">
<link rel="canonical" href="{canonical}">
{alts}
<link rel="icon" href="{BASE}/assets/favicon.png">
<link rel="apple-touch-icon" href="{BASE}/assets/icon-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{FONTS.get(L['code'], FONTS['ja'])}&display=swap">
<link rel="stylesheet" href="/apps/choshoku/style.css?v={VERSION}">
{redirect_js}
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


def store_buttons(L: dict, big: bool = False) -> str:
    u = L["ui"]
    c = L["code"]
    if STORE_URLS["ios"] or STORE_URLS["android"]:
        out = []
        if STORE_URLS["ios"]:
            out.append(
                f'<a class="badge" href="{STORE_URLS["ios"]}"><img src="/apps/choshoku/assets/store-badges/app-store-{c}.svg" alt="App Store" height="48"></a>'
            )
        if STORE_URLS["android"]:
            out.append(
                f'<a class="badge" href="{STORE_URLS["android"]}"><img src="/apps/choshoku/assets/store-badges/google-play-{c}.png" alt="Google Play" height="48" width="162"></a>'
            )
        return f'<div class="stores">{"".join(out)}</div>'
    return (
        f'<div class="stores"><p class="soon"><span class="soon-dot" aria-hidden="true"></span>'
        f'<b>{esc(u["coming_soon"])}</b><span>{esc(u["platforms"])}</span></p></div>'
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
    folder = ROOT / "img" / L["code"]
    shots = sorted(p for p in folder.glob("*") if p.suffix.lower() in {".webp", ".png", ".jpg", ".jpeg"}) if folder.exists() else []
    if not shots:
        return ""
    alts_file = ROOT / "_src" / "screenshot_alts.json"
    alts = json.loads(alts_file.read_text(encoding="utf-8")).get(L["code"], []) if alts_file.exists() else []
    imgs = "".join(
        f'<li><img src="/apps/choshoku/img/{L["code"]}/{p.name}" alt="{esc(alts[i]) if i < len(alts) else ""}" width="540" height="960" loading="lazy" decoding="async"></li>'
        for i, p in enumerate(shots)
    )
    return f'<section class="shots" aria-label="{esc(L["ui"]["app_name"])}"><ul class="shot-row" tabindex="0">{imgs}</ul></section>'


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
    return (
        head(L, "", x["title"], x["desc"], canonical=canonical, redirect=root)
        + header(L, "", all_L)
        + f"""<main id="main">
<section class="hero"><div class="wrap hero-in">
<div class="hero-copy">
<p class="eyebrow">{esc(x['eyebrow'])}</p>
<div class="hero-title"><img class="hero-icon" src="/apps/choshoku/assets/app-icon.png" alt="" width="88" height="88"><h1>{esc(u['app_name'])}</h1></div>
<p class="catch">{esc(x['catch'])}</p>
<p class="lead">{x['lead']}</p>
{store_buttons(L)}
<p class="free">{esc(x['free'])}</p>
</div>
{demo(L)}
</div></section>
{gallery(L)}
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
<p class="pro-note">{esc(pro['note'])}</p>
</div>
</div></section>
<section class="band band-alt"><div class="wrap two">
<div><h2>{esc(x['who_title'])}</h2><ul class="who">{who}</ul></div>
<div class="maker"><h2>{esc(x['maker_title'])}</h2><p>{esc(x['maker_body'])}</p><a class="more" href="/coating/">{esc(x['maker_link'])}{ICON_ARROW}</a></div>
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
{store_buttons(L)}
</div></section>
</main>
<script src="/apps/choshoku/demo.js?v={VERSION}" defer></script>
"""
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
        head(L, "support", title, x["desc"], canonical=url("support", c), redirect=root)
        + header(L, "support", all_L)
        + f"""<main id="main" class="wrap doc">
<p class="eyebrow">{esc(u['app_name'])}</p>
<h1>{esc(x['title'])}</h1>
<p>{esc(x['intro'])}</p>
<h2>{esc(x['faq_title'])}</h2>
<div class="faq">{faq}</div>
<h2 id="contact">{esc(x['contact_title'])}</h2>
<a class="mail" href="mailto:info@dotnull.co.jp?subject={esc(u['app_name'])}">info@dotnull.co.jp</a>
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
