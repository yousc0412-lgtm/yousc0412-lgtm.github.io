#!/usr/bin/env python3
"""SeoulFinds — static site builder.

    tools/articles.json          metadata for the 10 guides
    tools/content/<slug>.html    article bodies (HTML fragments)
    tools/pages/<name>.html      about, contact, privacy, affiliate-disclosure bodies

Output: the site root (index.html, articles/*.html, pages, sitemap.xml, feed.xml).
Static assets (css, js, images) live in site/ untouched.

Run:  python3 tools/build.py
"""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote_plus

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
# works from the workspace layout (ROOT/site) or from the repo root itself
SITE = ROOT / "site" if (ROOT / "site").exists() else ROOT
CONTENT = TOOLS / "content"
PAGES = TOOLS / "pages"

SITE_URL = "https://yousc0412-lgtm.github.io"
SITE_NAME = "SeoulFinds"
EMAIL = "yousc0412@gmail.com"

CATEGORY_SLUGS = ["k-beauty", "buy-it-for-life", "tech-everyday"]

AMAZON_RE = re.compile(r"<a\b([^>]*?)data-amazon(?:-asin)?=\"([^\"]+)\"([^>]*)>", re.IGNORECASE)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def esc(value: str) -> str:
    return html.escape(value, quote=True)


def load_articles() -> list[dict]:
    raw = json.loads((TOOLS / "articles.json").read_text(encoding="utf-8"))
    articles = []
    for index, item in enumerate(raw):
        item["index"] = index
        item.setdefault("lead", False)
        item["url"] = f"{SITE_URL}/articles/{item['slug']}.html"
        item["path"] = f"articles/{item['slug']}.html"
        articles.append(item)
    return articles


def fmt_date(iso: str) -> str:
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def fmt_date_short(iso: str) -> str:
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def rfc822(iso: str) -> str:
    d = datetime.strptime(iso, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return format_datetime(d)


def strip_tags(value: str) -> str:
    value = re.sub(r"<[^>]+>", "", value)
    return html.unescape(value).strip()


def amazonify(body: str) -> str:
    """Give every <a data-amazon="…"> a clean, working search href (no tag).

    The front-end script (assets/js/affiliate.js) re-builds the href and appends
    ?tag=<AMAZON_TAG from config.js> at page load.
    """

    def repl(match: re.Match) -> str:
        before, query, after = match.group(1), match.group(2), match.group(3)
        attrs = before + after
        if "href=" not in attrs:
            href = f"https://www.amazon.com/s?k={quote_plus(query)}"
        else:
            href = re.search(r'href="([^"]*)"', attrs).group(1)
        extra = ""
        if "rel=" not in attrs:
            extra += ' rel="sponsored nofollow noopener"'
        if "target=" not in attrs:
            extra += ' target="_blank"'
        return f'<a{before}data-amazon="{query}"{after} href="{href}"{extra}>'

    return AMAZON_RE.sub(repl, body)


def extract_toc(body: str) -> list[tuple[str, str]]:
    toc = []
    for m in re.finditer(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', body, re.DOTALL):
        toc.append((m.group(1), strip_tags(m.group(2))))
    return toc


def extract_faq(body: str) -> list[tuple[str, str]]:
    faqs = []
    for m in re.finditer(
        r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>\s*<div class=\"faq-a\">(.*?)</div>\s*</details>",
        body,
        re.DOTALL,
    ):
        q = strip_tags(m.group(1))
        a = strip_tags(m.group(2))
        if q and a:
            faqs.append((q, a))
    return faqs


def jsonld(data) -> str:
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        + "</script>"
    )


# --------------------------------------------------------------------------
# shared chrome
# --------------------------------------------------------------------------
def head(
    *,
    title: str,
    description: str,
    canonical: str,
    root: str,
    og_image: str,
    og_type: str = "website",
    og_alt: str = "",
    extra_meta: str = "",
    jsonld_blocks: list[str] | None = None,
) -> str:
    og_image_abs = og_image if og_image.startswith("http") else f"{SITE_URL}{og_image}"
    blocks = "\n".join(jsonld_blocks or [])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta name="theme-color" content="#FBF9F4">
<meta name="author" content="SeoulFinds Editors">
<meta name="p:domain_verify" content="33e6a206c7af8d5902ea3a41d939f86f"/>

<!-- Open Graph (Facebook, Pinterest, LinkedIn) -->
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:locale" content="en_US">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image_abs)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt or title)}">

<!-- Twitter / X -->
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(og_image_abs)}">
{extra_meta}
<link rel="icon" type="image/png" sizes="64x64" href="{root}assets/img/favicon-64.png">
<link rel="icon" type="image/png" sizes="32x32" href="{root}assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="{root}assets/img/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="SeoulFinds — all guides" href="{SITE_URL}/feed.xml">

<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..900;1,9..144,300..900&family=Inter:ital,opsz,wght@0,14..32,300..800;1,14..32,300..800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}assets/css/style.css?v=20261226">
<script src="{root}assets/js/config.js?v=20261226"></script>
<script src="{root}assets/js/affiliate.js?v=20261226" defer></script>
<script src="{root}assets/js/site.js?v=20261226" defer></script>
{blocks}
</head>"""


def header(root: str, current: str = "") -> str:
    def link(href: str, label: str, key: str) -> str:
        aria = ' aria-current="page"' if key == current else ""
        return f'<li><a href="{root}{href}"{aria}>{label}</a></li>'

    return f"""<body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{root}index.html" aria-label="SeoulFinds home">
      <span class="brand-mark" aria-hidden="true">S</span>
      <span class="brand-text">
        <span class="brand-name">SeoulFinds</span>
        <span class="brand-sub">K-Beauty &amp; Life-Long Guides</span>
      </span>
    </a>
    <nav class="nav" aria-label="Primary">
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Menu">
        <span></span><span></span><span></span>
      </button>
      <ul class="nav-links" id="site-nav">
        {link("index.html#k-beauty", "K-Beauty", "k-beauty")}
        {link("index.html#buy-it-for-life", "Buy It For Life", "buy-it-for-life")}
        {link("index.html#tech-everyday", "Tech &amp; Everyday", "tech-everyday")}
        {link("about.html", "About", "about")}
        {link("contact.html", "Contact", "contact")}
      </ul>
    </nav>
  </div>
</header>"""


def footer(root: str) -> str:
    return f"""<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <p class="footer-brand">SeoulFinds</p>
        <p class="footer-tagline">Independent, English-language shopping guides — K-beauty, buy-it-for-life gear and the everyday things worth owning. Researched, not sponsored.</p>
      </div>
      <div class="footer-col">
        <h2>Categories</h2>
        <ul>
          <li><a href="{root}index.html#k-beauty">K-Beauty</a></li>
          <li><a href="{root}index.html#buy-it-for-life">Buy It For Life</a></li>
          <li><a href="{root}index.html#tech-everyday">Tech &amp; Everyday</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2>Site</h2>
        <ul>
          <li><a href="{root}about.html">About</a></li>
          <li><a href="{root}contact.html">Contact</a></li>
          <li><a href="{root}privacy.html">Privacy Policy</a></li>
          <li><a href="{root}affiliate-disclosure.html">Affiliate Disclosure</a></li>
          <li><a href="{SITE_URL}/feed.xml">RSS feed</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2>Editorial standards</h2>
        <p>We read community threads, owner reviews, ingredient labels and expert tests — then say plainly who each pick is for and who should skip it.</p>
        <p>Questions or corrections: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
      </div>
    </div>
    <div class="footer-disclosure">
      <strong>As an Amazon Associate, I earn from qualifying purchases.</strong> SeoulFinds is a participant in the Amazon Services LLC Associates Program, an affiliate advertising program designed to provide a means for sites to earn advertising fees by advertising and linking to Amazon.com. Prices and availability are accurate as of the date/time indicated and are subject to change. Any price and availability information displayed on Amazon at the time of purchase will apply. Amazon and the Amazon logo are trademarks of Amazon.com, Inc. or its affiliates.
    </div>
    <div class="footer-bottom">
      <span>© <span data-current-year>2026</span> SeoulFinds. All rights reserved.</span>
      <span>Edited in Seoul, Korea · Built on GitHub Pages</span>
    </div>
  </div>
</footer>"""


# --------------------------------------------------------------------------
# cards
# --------------------------------------------------------------------------
def card_html(a: dict, root: str, *, big: bool = False, heading: str = "h3") -> str:
    tag = a["category"]
    if big:
        return f"""<article class="featured" data-category="{tag}">
  <a class="featured-media" href="{a["path"]}" tabindex="-1" aria-hidden="true">
    <img src="assets/img/og/{a["slug"]}.jpg" alt="" width="1200" height="630" fetchpriority="high">
  </a>
  <div class="featured-body">
    <div class="meta" style="justify-content:space-between;align-items:center">
      <span class="tag tag--{tag}">{esc(a["categoryLabel"])}</span>
      <span>{fmt_date(a["published"])} · {a["read"]} min read</span>
    </div>
    <h3 class="card-title"><a href="{a["path"]}">{esc(a["title"])}</a></h3>
    <p class="card-dek">{esc(a["excerpt"])}</p>
    <a class="read-link" href="{a["path"]}">Read the guide</a>
  </div>
</article>"""

    return f"""<article class="card" data-category="{tag}">
  <a class="card-media" href="{root}{a["path"]}" tabindex="-1" aria-hidden="true">
    <img src="{root}assets/img/og/{a["slug"]}.jpg" alt="" width="1200" height="630" loading="lazy">
  </a>
  <span class="tag tag--{tag}">{esc(a["categoryLabel"])}</span>
  <{heading} class="card-title"><a href="{root}{a["path"]}">{esc(a["title"])}</a></{heading}>
  <p class="card-dek">{esc(a["excerpt"])}</p>
  <div class="meta"><span>{fmt_date_short(a["published"])}</span><span class="sep">·</span><span>{a["read"]} min read</span></div>
</article>"""


# --------------------------------------------------------------------------
# home
# --------------------------------------------------------------------------
def build_home(articles: list[dict]) -> None:
    lead = next(a for a in articles if a["lead"])
    rest = [a for a in articles if a is not lead]
    latest = max(a["updated"] for a in articles)
    counts = {c: sum(1 for a in articles if a["category"] == c) for c in CATEGORY_SLUGS}

    filter_buttons = "\n".join(
        [
            f'<button class="chip" type="button" data-filter="all" aria-pressed="true">All <span class="count">{len(articles)}</span></button>',
            f'<button class="chip" type="button" data-filter="k-beauty" aria-pressed="false">K-Beauty <span class="count">{counts["k-beauty"]}</span></button>',
            f'<button class="chip" type="button" data-filter="buy-it-for-life" aria-pressed="false">Buy It For Life <span class="count">{counts["buy-it-for-life"]}</span></button>',
            f'<button class="chip" type="button" data-filter="tech-everyday" aria-pressed="false">Tech &amp; Everyday <span class="count">{counts["tech-everyday"]}</span></button>',
        ]
    )
    cards = "\n".join(card_html(a, "") for a in rest)

    list_items = []
    for pos, a in enumerate([lead] + rest, start=1):
        list_items.append(
            {
                "@type": "ListItem",
                "position": pos,
                "url": a["url"],
                "name": a["title"],
            }
        )

    blocks = [
        jsonld(
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "WebSite",
                        "@id": f"{SITE_URL}/#website",
                        "url": f"{SITE_URL}/",
                        "name": SITE_NAME,
                        "description": "Independent English-language shopping guides for K-beauty, buy-it-for-life gear and everyday Amazon finds.",
                        "inLanguage": "en-US",
                        "publisher": {"@id": f"{SITE_URL}/#organization"},
                    },
                    {
                        "@type": "Organization",
                        "@id": f"{SITE_URL}/#organization",
                        "name": SITE_NAME,
                        "url": f"{SITE_URL}/",
                        "logo": f"{SITE_URL}/assets/img/icon-512.png",
                        "email": EMAIL,
                    },
                    {
                        "@type": "ItemList",
                        "name": "SeoulFinds — Issue 01, December 2026",
                        "itemListElement": list_items,
                    },
                ],
            }
        )
    ]

    page = f"""{head(
        title="SeoulFinds — K-Beauty, Buy-It-For-Life & Everyday Amazon Guides",
        description="Honest, research-backed shopping guides for K-beauty skincare, buy-it-for-life kitchen and outdoor gear, and the Amazon finds Reddit keeps recommending.",
        canonical=f"{SITE_URL}/",
        root="",
        og_image="/assets/img/og/og-default.jpg",
        og_alt="SeoulFinds — what the internet's toughest critics actually recommend",
        jsonld_blocks=blocks,
    )}
{header("")}
<main id="main">
  <section class="wrap home-hero">
    <div>
      <p class="eyebrow">Issue 01 · December 2026</p>
      <h1>What the internet’s toughest critics <em>actually</em> recommend.</h1>
      <p class="hero-sub">SeoulFinds reads the threads, the ingredient labels and the one-star reviews so you don’t have to — then tells you who each pick is for, and who should skip it.</p>
    </div>
    <aside class="issue-card" aria-label="About this issue">
      <p class="issue-label">The Seoul Issue</p>
      <p class="issue-no">Vol. 01 — December 2026</p>
      <ul class="issue-list">
        <li><span>Original guides</span><span>{len(articles)}</span></li>
        <li><span>Categories</span><span>3</span></li>
        <li><span>Sponsored posts</span><span>0</span></li>
        <li><span>Affiliate links</span><span>Disclosed</span></li>
      </ul>
    </aside>
  </section>

  <section class="wrap" aria-labelledby="guides-title">
    <div class="list-head">
      <h2 id="guides-title">The guides</h2>
      <span class="list-count">{len(articles)} stories · updated {fmt_date(latest)}</span>
    </div>
    <div class="filter-bar" data-filter-bar role="group" aria-label="Filter guides by category">
      {filter_buttons}
    </div>

    <div id="guide-list">
      {card_html(lead, "", big=True)}
      <div class="card-grid" style="margin-top:56px">
        {cards}
      </div>
      <p class="filter-empty" data-filter-empty hidden>No guides in this category yet. <a href="index.html">Show all guides</a>.</p>
    </div>
  </section>

  <section class="wrap method" aria-labelledby="method-title">
    <div>
      <p class="eyebrow">How we pick</p>
      <h2 id="method-title">Researched like a skeptic. Written like a friend.</h2>
      <p style="margin-top:16px">We are not a lab, and we don’t pretend to have tested every product for a year. We read widely — community threads, owner reviews, ingredient labels and expert tests — and tell you where the evidence is strong and where it isn’t. <a href="about.html">Read our editorial standards →</a></p>
    </div>
    <div class="method-grid">
      <div class="method-item">
        <span class="num">01</span>
        <h3>Read the threads</h3>
        <p>We start with communities that punish bad advice: r/BuyItForLife, r/SkincareAddiction, r/Coffee, r/CleaningTips and r/AsianBeauty.</p>
      </div>
      <div class="method-item">
        <span class="num">02</span>
        <h3>Check the label</h3>
        <p>Ingredients, filters, warranties, materials, weights and prices — verified on brand pages, official labels and live listings in December 2026.</p>
      </div>
      <div class="method-item">
        <span class="num">03</span>
        <h3>Name the catch</h3>
        <p>Every guide says who should skip the product and why. If we can’t find a catch, we keep looking — no product is perfect for everyone.</p>
      </div>
    </div>
  </section>
</main>
{footer("")}
</body>
</html>
"""
    (SITE / "index.html").write_text(page, encoding="utf-8")


# --------------------------------------------------------------------------
# article pages
# --------------------------------------------------------------------------
def build_article(a: dict, articles: list[dict]) -> None:
    body = amazonify((CONTENT / f"{a['slug']}.html").read_text(encoding="utf-8").strip())
    toc = extract_toc(body)
    faqs = extract_faq(body)

    toc_html = "\n".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc)
    related_pool = [x for x in articles if x["slug"] != a["slug"]]
    related_pool.sort(key=lambda x: (x["category"] != a["category"], not x["lead"], x["order"]))
    related = related_pool[:3]
    related_html = "\n".join(card_html(r, "../") for r in related)

    kicker_tail = a["cover"]["kicker"].split("·")[-1].strip()
    og_alt = a["cover"]["headline"]

    extra_meta = "\n".join(
        [
            f'<meta property="article:published_time" content="{a["published"]}T09:00:00+09:00">',
            f'<meta property="article:modified_time" content="{a["updated"]}T09:00:00+09:00">',
            '<meta property="article:author" content="SeoulFinds Editors">',
            f'<meta property="article:section" content="{esc(a["categoryLabel"])}">',
            *[f'<meta property="article:tag" content="{esc(t)}">' for t in a["tags"]],
            f'<meta name="pinterest-rich-pin" content="true">',
        ]
    )

    graph = [
        {
            "@type": "Article",
            "@id": f"{a['url']}#article",
            "headline": a["title"],
            "description": a["description"],
            "image": [f"{SITE_URL}/assets/img/og/{a['slug']}.jpg", f"{SITE_URL}/assets/img/pins/{a['slug']}.jpg"],
            "datePublished": f"{a['published']}T09:00:00+09:00",
            "dateModified": f"{a['updated']}T09:00:00+09:00",
            "inLanguage": "en-US",
            "articleSection": a["categoryLabel"],
            "keywords": ", ".join(a["tags"]),
            "wordCount": len(strip_tags(body).split()),
            "isAccessibleForFree": True,
            "author": {"@type": "Organization", "name": "SeoulFinds Editors", "url": f"{SITE_URL}/about.html"},
            "publisher": {
                "@type": "Organization",
                "name": SITE_NAME,
                "url": f"{SITE_URL}/",
                "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/img/icon-512.png"},
            },
            "mainEntityOfPage": {"@type": "WebPage", "@id": a["url"]},
            "isPartOf": {"@id": f"{SITE_URL}/#website"},
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": a["categoryLabel"], "item": f"{SITE_URL}/#{a['category']}"},
                {"@type": "ListItem", "position": 3, "name": a["title"], "item": a["url"]},
            ],
        },
    ]
    if faqs:
        graph.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
                    for q, ans in faqs
                ],
            }
        )
    blocks = [jsonld({"@context": "https://schema.org", "@graph": graph})]

    tags_html = "".join(f"<span>{esc(t)}</span>" for t in a["tags"])

    page = f"""{head(
        title=f"{a['title']} | SeoulFinds",
        description=a["description"],
        canonical=a["url"],
        root="../",
        og_image=f"/assets/img/og/{a['slug']}.jpg",
        og_type="article",
        og_alt=og_alt,
        extra_meta=extra_meta,
        jsonld_blocks=blocks,
    )}
<div class="read-progress" aria-hidden="true"></div>
{header("../", a["category"])}
<main id="main">
<article>
  <div class="wrap">
    <nav class="breadcrumb" aria-label="Breadcrumb">
      <ol>
        <li><a href="../index.html">Home</a></li>
        <li><a href="../index.html#{a["category"]}">{esc(a["categoryLabel"])}</a></li>
        <li aria-current="page">{esc(a["title"])}</li>
      </ol>
    </nav>

    <header class="article-head">
      <p class="article-kicker">
        <span class="kicker-cat">{esc(a["categoryLabel"])}</span>
        <span>·</span>
        <span>{esc(kicker_tail)}</span>
      </p>
      <h1 class="article-title">{esc(a["title"])}</h1>
      <p class="article-dek">{esc(a["dek"])}</p>
      <div class="article-meta">
        <span class="byline">By SeoulFinds Editors</span>
        <span class="dot" aria-hidden="true"></span>
        <span>Published {fmt_date(a["published"])}</span>
        <span class="dot" aria-hidden="true"></span>
        <span>{a["read"]} min read</span>
        <span class="dot" aria-hidden="true"></span>
        <a href="#disclosure" style="color:inherit">Affiliate disclosure</a>
      </div>
    </header>

    <figure class="article-hero" style="margin-left:0;margin-right:0">
      <img src="../assets/img/og/{a["slug"]}.jpg" width="1200" height="630" alt="{esc(og_alt)}" data-pin-media="{SITE_URL}/assets/img/pins/{a["slug"]}.jpg">
    </figure>
  </div>

  <div class="wrap article-layout">
    <div class="article-main">
      <aside class="disclosure" id="disclosure" aria-label="Affiliate disclosure">
        <span class="disc-mark" aria-hidden="true">i</span>
        <p><strong>Affiliate disclosure:</strong> As an Amazon Associate, I earn from qualifying purchases. Some links on this page are affiliate links, which means we may earn a commission if you buy through them — at no extra cost to you. Prices and availability are accurate as of the date shown and are subject to change. <a href="../affiliate-disclosure.html">How SeoulFinds makes money →</a></p>
      </aside>

      <div class="prose">
{body}
      </div>

      <div class="article-tags" aria-label="Topics">{tags_html}</div>

      <div class="author-box">
        <div class="author-avatar" aria-hidden="true">SF</div>
        <div>
          <h3>SeoulFinds Editors</h3>
          <p>SeoulFinds publishes independent English-language shopping guides built from community research, ingredient labels and owner reviews. We don’t accept payment for coverage, and every affiliate link on the page is disclosed.</p>
          <p><a href="../about.html">How we research →</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></p>
        </div>
      </div>
    </div>

    <aside class="toc" aria-label="In this guide">
      <p class="toc-title">In this guide</p>
      <ol>
{toc_html}
      </ol>
      <p class="toc-note"><strong>Affiliate disclosure:</strong> As an Amazon Associate, I earn from qualifying purchases.</p>
    </aside>
  </div>

  <div class="wrap related">
    <div class="section-head">
      <h2>Keep reading</h2>
      <a href="../index.html">All guides →</a>
    </div>
    <div class="card-grid">
{related_html}
    </div>
  </div>
</article>
</main>
{footer("../")}
</body>
</html>
"""
    out = SITE / "articles" / f"{a['slug']}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")


# --------------------------------------------------------------------------
# static pages
# --------------------------------------------------------------------------
STATIC_PAGES = {
    "about": {
        "title": "About SeoulFinds — How we research and who we’re for",
        "description": "SeoulFinds is an independent, English-language shopping guide for K-beauty, buy-it-for-life gear and everyday Amazon finds. Here is how we research and what we won’t do.",
        "heading": "About SeoulFinds",
        "dek": "An independent, English-language shopping guide for K-beauty, buy-it-for-life gear and the small everyday things worth owning — written for readers in the US and around the world.",
        "eyebrow": "About",
        "jsonld": "AboutPage",
    },
    "contact": {
        "title": "Contact SeoulFinds — Corrections, tips and questions",
        "description": "Email SeoulFinds at yousc0412@gmail.com for corrections, product tips, partnership questions or privacy requests.",
        "heading": "Contact",
        "dek": "Corrections, product tips, or a question about a guide — email is the fastest way to reach us.",
        "eyebrow": "Contact",
        "jsonld": "ContactPage",
    },
    "privacy": {
        "title": "Privacy Policy — SeoulFinds",
        "description": "How SeoulFinds handles information: no analytics, no tracking cookies of our own, GitHub Pages hosting and Amazon Associates affiliate links.",
        "heading": "Privacy Policy",
        "dek": "What we collect (very little), why, and the choices you have.",
        "eyebrow": "Legal",
        "jsonld": "WebPage",
    },
    "affiliate-disclosure": {
        "title": "Affiliate Disclosure — SeoulFinds",
        "description": "SeoulFinds is a participant in the Amazon Services LLC Associates Program. As an Amazon Associate, I earn from qualifying purchases.",
        "heading": "Affiliate Disclosure",
        "dek": "How this site makes money, and why it never changes what we recommend.",
        "eyebrow": "Legal",
        "jsonld": "WebPage",
    },
}


def build_static_page(name: str, meta: dict) -> None:
    body = amazonify((PAGES / f"{name}.html").read_text(encoding="utf-8").strip())
    canonical = f"{SITE_URL}/{name}.html"
    blocks = [
        jsonld(
            {
                "@context": "https://schema.org",
                "@type": meta["jsonld"],
                "name": meta["heading"],
                "url": canonical,
                "description": meta["description"],
                "isPartOf": {"@id": f"{SITE_URL}/#website"},
                "publisher": {"@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/"},
            }
        )
    ]
    page = f"""{head(
        title=meta["title"],
        description=meta["description"],
        canonical=canonical,
        root="",
        og_image="/assets/img/og/og-default.jpg",
        og_alt="SeoulFinds — independent shopping guides",
        jsonld_blocks=blocks,
    )}
{header("", name)}
<main id="main">
  <div class="wrap page">
    <header class="page-head">
      <p class="eyebrow">{esc(meta["eyebrow"])}</p>
      <h1>{esc(meta["heading"])}</h1>
      <p class="page-dek">{esc(meta["dek"])}</p>
    </header>
    <div class="page-body prose">
{body}
    </div>
  </div>
</main>
{footer("")}
</body>
</html>
"""
    (SITE / f"{name}.html").write_text(page, encoding="utf-8")


def build_404(count: int) -> None:
    page = f"""{head(
        title="Page not found — SeoulFinds",
        description="That page does not exist on SeoulFinds. Browse our guides instead.",
        canonical=f"{SITE_URL}/404.html",
        root="/",
        og_image="/assets/img/og/og-default.jpg",
    )}
{header("/")}
<main id="main">
  <div class="wrap not-found">
    <p class="code">404</p>
    <h1>This page went out for groceries.</h1>
    <p>The link may be old, or the guide may have moved. Head back to the issue and pick a category — there are {count} guides waiting.</p>
    <a class="btn" href="/index.html">Browse all guides</a>
  </div>
</main>
{footer("/")}
</body>
</html>
"""
    (SITE / "404.html").write_text(page, encoding="utf-8")


# --------------------------------------------------------------------------
# sitemap, feed, robots
# --------------------------------------------------------------------------
def build_sitemap(articles: list[dict]) -> None:
    latest = max(a["updated"] for a in articles)
    urls = [
        (f"{SITE_URL}/", latest, None),
        (f"{SITE_URL}/about.html", "2026-12-26", None),
        (f"{SITE_URL}/contact.html", "2026-12-26", None),
        (f"{SITE_URL}/privacy.html", "2026-12-26", None),
        (f"{SITE_URL}/affiliate-disclosure.html", "2026-12-26", None),
    ]
    for a in articles:
        urls.append((a["url"], a["updated"], f"{SITE_URL}/assets/img/og/{a['slug']}.jpg"))

    items = []
    for loc, lastmod, image in urls:
        entry = [f"  <url>", f"    <loc>{esc(loc)}</loc>", f"    <lastmod>{lastmod}</lastmod>"]
        if image:
            entry.append("    <image:image><image:loc>" + esc(image) + "</image:loc></image:image>")
        entry.append("  </url>")
        items.append("\n".join(entry))

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        + "\n".join(items)
        + "\n</urlset>\n"
    )
    (SITE / "sitemap.xml").write_text(xml, encoding="utf-8")


def build_feed(articles: list[dict]) -> None:
    latest = max(a["updated"] for a in articles)
    ordered = sorted(articles, key=lambda a: a["order"])
    items = []
    for a in ordered:
        items.append(
            "\n".join(
                [
                    "    <item>",
                    f"      <title>{esc(a['title'])}</title>",
                    f"      <link>{esc(a['url'])}</link>",
                    f'      <guid isPermaLink="true">{esc(a["url"])}</guid>',
                    f"      <pubDate>{rfc822(a['published'])}</pubDate>",
                    f"      <category>{esc(a['categoryLabel'])}</category>",
                    f"      <description>{esc(a['excerpt'])}</description>",
                    "    </item>",
                ]
            )
        )
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>SeoulFinds — K-Beauty, Buy-It-For-Life &amp; Everyday Guides</title>
    <link>{SITE_URL}/</link>
    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>Independent, English-language shopping guides researched from community threads, labels and owner reviews.</description>
    <language>en-us</language>
    <lastBuildDate>{rfc822(latest)}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""
    (SITE / "feed.xml").write_text(xml, encoding="utf-8")


def build_robots() -> None:
    (SITE / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + SITE_URL + "/sitemap.xml\n", encoding="utf-8"
    )


# --------------------------------------------------------------------------
def main() -> None:
    articles = load_articles()
    build_home(articles)
    for a in articles:
        build_article(a, articles)
    for name, meta in STATIC_PAGES.items():
        build_static_page(name, meta)
    build_404(len(articles))
    build_sitemap(articles)
    build_feed(articles)
    build_robots()
    print(f"built {len(articles)} articles + home + {len(STATIC_PAGES)} pages")


if __name__ == "__main__":
    main()
