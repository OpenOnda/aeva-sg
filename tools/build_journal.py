#!/usr/bin/env python3
"""Journal build for AEVA.sg.

Netlify runs this on every deploy (see netlify.toml), so publishing an article
is just: upload a Markdown file into the journal/ folder on GitHub.

    journal/my-article.md      -> journal-my-article.html      (English)
    journal/my-article.zh.md   -> zh/journal-my-article.html   (Chinese, optional)

Files starting with "_" (like _example.md) are skipped. See journal/README.md.
It also writes journal.html, zh/journal.html and adds the articles to sitemap.xml.
Plain Python 3, no extra packages needed."""
import datetime, glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DOMAIN = "https://aeva.sg"
WA = "6580405577"
esc = lambda s: html.escape(str(s), quote=True)

UI = {
 "en": dict(journal="Articles", all="All articles", read="min read", home="Home",
            h1='Notes on home, <em>craft</em> and family.',
            lead="Ideas, guides and stories from our studio and workshop, for families planning a home that lasts.",
            empty="Our first stories are being written.", empty2="Check back soon, or come and talk to us at the showroom.",
            more="More articles", cta='Got a home <em>in mind?</em>', ctabtn="Book a free consultation",
            title="Articles | Interior Design Ideas & Renovation Guides | AEVA Singapore",
            desc="Interior design ideas, renovation guides and carpentry stories from AEVA, a Singapore studio that designs and builds warm homes for families.",
            months=["January","February","March","April","May","June","July","August","September","October","November","December"],
            wa="Hi AEVA, I just read your article \"{t}\" and I'd like to find out more..."),
 "zh": dict(journal="文章", all="全部文章", read="分钟阅读", home="首页",
            h1='关于家、<em>手艺</em>与家人的札记。',
            lead="来自我们设计室与木工坊的灵感、指南与故事，献给正在规划一个长久之家的家庭。",
            empty="我们的第一批文章正在撰写中。", empty2="敬请期待，或欢迎来展厅与我们聊聊。",
            more="更多文章", cta='心中有<em>理想的家？</em>', ctabtn="预约免费咨询",
            title="文章 | 室内设计灵感与装修指南 | AEVA 新加坡",
            desc="AEVA 分享室内设计灵感、装修指南与木工故事。我们是一家为家庭设计并打造温暖居所的新加坡工作室。",
            months=None,
            wa="你好 AEVA，我刚读了你们的文章「{t}」，想了解更多..."),
}

# ---------- Tiny Markdown converter ----------
def inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
    def link(m):
        href = html.unescape(m.group(2)).strip()
        ext = re.match(r"https?://", href) and "aeva.sg" not in href
        return f'<a class="inline-link" href="{esc(href)}"' + (' target="_blank" rel="noopener"' if ext else "") + f">{m.group(1)}</a>"
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)

def md_to_html(md, pre):
    out, para, lst, quote = [], [], None, []
    def flush():
        nonlocal para, lst, quote
        if para: out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
        if lst: out.append(f"<{lst[0]}>" + "".join(f"<li>{inline(x)}</li>" for x in lst[1]) + f"</{lst[0]}>"); lst = None
        if quote: out.append("<blockquote><p>" + inline(" ".join(quote)) + "</p></blockquote>"); quote = []
    for raw in md.splitlines():
        line = raw.rstrip()
        s = line.strip()
        if not s:
            flush(); continue
        m = re.match(r"^(#{1,4})\s+(.*)", s)
        if m:
            flush(); lvl = min(4, max(2, len(m.group(1)) + (1 if len(m.group(1)) == 1 else 0)))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>"); continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$', s)
        if m:
            flush(); src = m.group(2)
            if not re.match(r"https?://|/", src): src = pre + src
            cap = f"<figcaption>{inline(m.group(3))}</figcaption>" if m.group(3) else ""
            out.append(f'<figure class="post-img"><img src="{esc(src)}" alt="{esc(m.group(1))}" loading="lazy">{cap}</figure>'); continue
        if re.match(r"^(-{3,}|\*{3,})$", s):
            flush(); out.append('<hr>'); continue
        if s.startswith(">"):
            if para or lst: flush()
            quote.append(s.lstrip("> ").strip()); continue
        m = re.match(r"^([-*]|\d+[.)])\s+(.*)", s)
        if m:
            kind = "ol" if m.group(1)[0].isdigit() else "ul"
            if para or quote: flush()
            if lst and lst[0] != kind: flush()
            if not lst: lst = [kind, []]
            lst[1].append(m.group(2)); continue
        if lst and raw.startswith(("  ", "\t")):
            lst[1][-1] += " " + s; continue
        if lst or quote: flush()
        para.append(s)
    flush()
    return "\n".join(out)

def front_matter(text):
    meta = {}
    m = re.match(r"^﻿?---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m: return meta, text
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta, m.group(2)

# ---------- Load articles ----------
def load():
    arts = {"en": [], "zh": []}
    for f in sorted(glob.glob("journal/*.md")):
        name = os.path.basename(f)
        if name.startswith("_") or name.lower() == "readme.md": continue
        lang = "zh" if name.endswith(".zh.md") else "en"
        slug = re.sub(r"[^a-z0-9-]+", "-", name[:-6 if lang == "zh" else -3].lower()).strip("-")
        meta, body = front_matter(open(f, encoding="utf-8").read())
        if meta.get("draft", "").lower() in ("yes", "true"): continue
        if not meta.get("title"):
            print(f"  skipped {name}: no title"); continue
        try: d = datetime.date.fromisoformat(meta.get("date", ""))
        except ValueError: d = datetime.date.fromtimestamp(os.path.getmtime(f))
        words = len(re.findall(r"\w+", body)) if lang == "en" else len(re.sub(r"\s", "", body)) // 2
        arts[lang].append(dict(slug=slug, title=meta["title"], date=d, category=meta.get("category", ""),
                               summary=meta.get("summary", ""), cover=meta.get("cover", ""),
                               author=meta.get("author", "AEVA"), body=body, mins=max(1, round(words / 220))))
    for lang in arts: arts[lang].sort(key=lambda a: a["date"], reverse=True)
    return arts

def fmt_date(d, lang):
    return f"{d.day} {UI['en']['months'][d.month-1]} {d.year}" if lang == "en" else f"{d.year}年{d.month}月{d.day}日"

def page_url(lang, page): return f"{DOMAIN}/{'' if lang == 'en' else 'zh/'}{page}"

# ---------- Page shell ----------
def shell(lang, page, title, desc, body, img, ld, alt_page=None, noindex=False, og_type="website", body_attr=""):
    pre = "" if lang == "en" else "../"
    other = "zh" if lang == "en" else "en"
    fonts = "family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;1,300;1,400&family=Jost:wght@300;400;500" + \
            ("&family=Noto+Sans+SC:wght@300;400;500&family=Noto+Serif+SC:wght@300;400;500" if lang == "zh" else "")
    tags = [f'<meta name="description" content="{esc(desc)}">']
    if noindex:
        tags.append('<meta name="robots" content="noindex, follow">')
    else:
        tags.append(f'<link rel="canonical" href="{page_url(lang, page)}">')
        if alt_page:
            en_p, zh_p = (page, alt_page) if lang == "en" else (alt_page, page)
            tags += [f'<link rel="alternate" hreflang="en" href="{page_url("en", en_p)}">',
                     f'<link rel="alternate" hreflang="zh-Hans" href="{page_url("zh", zh_p)}">',
                     f'<link rel="alternate" hreflang="x-default" href="{page_url("en", en_p)}">']
        tags += [f'<meta property="og:type" content="{og_type}">', '<meta property="og:site_name" content="AEVA">',
                 f'<meta property="og:locale" content="{"en_SG" if lang == "en" else "zh_SG"}">',
                 f'<meta property="og:title" content="{esc(title)}">', f'<meta property="og:description" content="{esc(desc)}">',
                 f'<meta property="og:url" content="{page_url(lang, page)}">', f'<meta property="og:image" content="{img}">',
                 '<meta name="twitter:card" content="summary_large_image">']
    for block in ld:
        tags.append('<script type="application/ld+json">' + json.dumps(block, ensure_ascii=False) + "</script>")
    alt_attr = "" if alt_page == page else f' data-alt="{alt_page or "journal.html"}"'
    return f"""<!doctype html>
<html lang="{'en' if lang == 'en' else 'zh-Hans'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
{chr(10).join(tags)}
<link rel="apple-touch-icon" href="{pre}images/apple-touch-icon.png">
<meta name="theme-color" content="#13100d">
<link rel="icon" href="{pre}images/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{pre}images/favicon-32.png" sizes="32x32" type="image/png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{fonts}&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}styles.css">
</head>
<body{alt_attr}{body_attr}>

<main>
{body}
</main>

<footer id="site-footer"></footer>

<script src="{pre}vendor/lenis.min.js"></script>
<script src="{pre}vendor/gsap.min.js"></script>
<script src="{pre}vendor/ScrollTrigger.min.js"></script>
<script src="{pre}main.js"></script>
</body>
</html>
"""

def cover_url(a, pre):
    c = a["cover"] or "images/og-image.jpg"
    return c if re.match(r"https?://", c) else pre + c.lstrip("/")

def card(a, lang, pre):
    u = UI[lang]
    meta = " · ".join(x for x in [a["category"], fmt_date(a["date"], lang)] if x)
    return f"""
    <a class="jcard" href="journal-{a['slug']}.html" data-cursor="{'Read' if lang == 'en' else '阅读'}">
      <div class="ph" data-reveal><i style="--img:url('{esc(cover_url(a, pre))}')"></i></div>
      <span class="label">{esc(meta)}</span>
      <h3>{esc(a['title'])}</h3>
      <p>{esc(a['summary'])}</p>
    </a>"""

def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}

# ---------- Build ----------
def build():
    arts = load()
    made = []
    for lang in ("en", "zh"):
        u, pre, base = UI[lang], ("" if lang == "en" else "../"), ("" if lang == "en" else "zh/")
        other = "zh" if lang == "en" else "en"
        other_slugs = {a["slug"] for a in arts[other]}
        A = arts[lang]
        # article pages
        for i, a in enumerate(A):
            page = f"journal-{a['slug']}.html"
            alt = page if a["slug"] in other_slugs else None
            more = [x for x in A if x is not a][:2]
            waq = __import__("urllib.parse").parse.quote(u["wa"].format(t=a["title"]))
            body = f"""  <article class="post">
    <header class="phero post-hero">
      <div class="top"><a href="journal.html" class="link">{u['all']} <span class="arr"></span></a><span class="label">{esc(" · ".join(x for x in [a['category'], f"{a['mins']} {u['read']}"] if x))}</span></div>
      <h1 data-split="hero">{esc(a['title'])}</h1>
      {f'<p class="lead" data-fade>{esc(a["summary"])}</p>' if a['summary'] else ''}
      <span class="label post-date">{fmt_date(a['date'], lang)} · {esc(a['author'])}</span>
    </header>
    <figure class="full post-cover"><div class="ph" data-reveal><i role="img" aria-label="{esc(a['title'])}" style="--img:url('{esc(cover_url(a, pre))}')"></i></div></figure>
    <div class="post-body">
{md_to_html(a['body'], pre)}
    </div>
  </article>

  <section class="contact">
    <h2 data-split>{u['cta']}</h2>
    <a href="https://wa.me/{WA}?text={waq}" target="_blank" rel="noopener" class="btn solid">{u['ctabtn']}</a>
  </section>
""" + (f"""
  <section class="sec" style="padding-top:0">
    <div class="sec-head"><span class="label">{u['journal']}</span><h2>{u['more']}</h2></div>
    <div class="journal">{''.join(card(x, lang, pre) for x in more)}
    </div>
  </section>""" if more else "")
            img = cover_url(a, DOMAIN + "/")
            ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": a["title"],
                   "description": a["summary"], "image": [img], "datePublished": a["date"].isoformat(),
                   "inLanguage": "en" if lang == "en" else "zh-Hans",
                   "author": {"@type": "Organization" if a["author"] == "AEVA" else "Person", "name": a["author"]},
                   "publisher": {"@type": "Organization", "name": "AEVA", "logo": {"@type": "ImageObject", "url": DOMAIN + "/images/logo.svg"}},
                   "mainEntityOfPage": page_url(lang, page)},
                  crumbs([(u["home"], page_url(lang, "index.html")), (u["journal"], page_url(lang, "journal.html")), (a["title"], page_url(lang, page))])]
            title = f"{a['title']} | AEVA Articles" if lang == "en" else f"{a['title']} | AEVA 文章"
            open(base + page, "w", encoding="utf-8").write(
                shell(lang, page, title, a["summary"] or a["title"], body, img, ld, alt, og_type="article"))
            made.append((lang, page, alt, a["date"]))
        # listing page
        grid = (f'<div class="journal">{"".join(card(a, lang, pre) for a in A)}\n    </div>' if A else
                f'<div class="journal-empty"><p class="big">{u["empty"]}</p><p>{u["empty2"]}</p><a href="contact.html" class="btn">{UI[lang]["ctabtn"]}</a></div>')
        body = f"""  <section class="phero">
    <div class="top"><span class="label">{u['journal']}</span><span class="label">{'Built for generations' if lang == 'en' else '传承之家'}</span></div>
    <h1 data-split="hero">{u['h1']}</h1>
    <p class="lead" data-fade>{u['lead']}</p>
  </section>
  <section class="sec" style="padding-top:2vh">
    {grid}
  </section>"""
        ld = [crumbs([(u["home"], page_url(lang, "index.html")), (u["journal"], page_url(lang, "journal.html"))])]
        open(base + "journal.html", "w", encoding="utf-8").write(
            shell(lang, "journal.html", u["title"], u["desc"], body, DOMAIN + "/images/og-image.jpg", ld,
                  alt_page="journal.html", noindex=not A))
        if A: made.append((lang, "journal.html", "journal.html", A[0]["date"]))
    return arts, made

def update_sitemap(made):
    if not os.path.exists("sitemap.xml"): return
    s = open("sitemap.xml", encoding="utf-8").read()
    s = re.sub(r"\s*<url>\s*<loc>[^<]*/journal[^<]*</loc>.*?</url>", "", s, flags=re.S)  # drop old journal entries
    entries = []
    for lang, page, alt, d in made:
        links = ""
        if alt:
            en_p, zh_p = (page, alt) if lang == "en" else (alt, page)
            links = (f'\n    <xhtml:link rel="alternate" hreflang="en" href="{page_url("en", en_p)}"/>'
                     f'\n    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{page_url("zh", zh_p)}"/>')
        entries.append(f"  <url>\n    <loc>{page_url(lang, page)}</loc>\n    <lastmod>{d.isoformat()}</lastmod>{links}\n  </url>")
    s = s.replace("</urlset>", ("\n".join(entries) + "\n" if entries else "") + "</urlset>")
    open("sitemap.xml", "w", encoding="utf-8").write(s)

if __name__ == "__main__":
    arts, made = build()
    update_sitemap(made)
    if os.path.exists("robots.txt"):
        r = open("robots.txt").read()
        if "/journal/" not in r:
            open("robots.txt", "w").write(r.replace("Disallow: /tools/", "Disallow: /tools/\nDisallow: /journal/\nDisallow: /netlify/"))
    print(f"Journal built: {len(arts['en'])} English, {len(arts['zh'])} Chinese articles")
