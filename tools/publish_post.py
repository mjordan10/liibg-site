#!/usr/bin/env python3
"""Publish one LIIBG blog post from a JSON draft.

Usage: python3 -I tools/publish_post.py content/<slug>.json [--date YYYY-MM-DD]

Draft JSON keys: slug, title, description (<=160 chars), summary (one line for the
Insights card), topic_id (from content/topics.md), body_html (only <h2>, <h3>, <p>,
<ul>, <ol>, <li>, <strong>, <em>, <a> tags).

It refuses to publish when: the slug, title or topic was used before, the body
breaks a compliance rule, or any page would lose the GA4 tag.
"""
import datetime, difflib, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GA_ID = "G-128ZSGT0ZC"
SITE = "https://longislandinvestmentbanking.com"

# Phrases that would turn an educational post into an offering, a recommendation,
# or a performance claim. Keep posts educational.
BANNED = [
    r"\bbuy (this|the|our) (stock|shares)\b", r"\binvest (now|today)\b", r"\bguaranteed?\b",
    r"\brisk[- ]free\b", r"\bsure thing\b", r"\bwill (double|soar|skyrocket)\b",
    r"\bticker\b", r"\b(NASDAQ|NYSE):\s?[A-Z]{1,5}\b", r"\bprice target\b",
    r"\bhot (ipo|deal)s?\b", r"\bget in (early|before)\b", r"\bwe recommend (buying|investing)\b",
    r"\b(room|dinner|dinners|brokers) raised\b", r"\btestimonial\b", r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b",
]
ALLOWED_TAGS = {"h2", "h3", "p", "ul", "ol", "li", "strong", "em", "a"}

def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()

def write(p, s):
    with open(os.path.join(ROOT, p), "w", encoding="utf-8") as f:
        f.write(s)

def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()

def existing_posts():
    out = []
    for fn in sorted(os.listdir(os.path.join(ROOT, "blog"))):
        if fn.endswith(".html") and fn != "index.html":
            m = re.search(r"<h1>(.*?)</h1>", read("blog/" + fn), re.S)
            out.append((fn[:-5], html.unescape(m.group(1)) if m else ""))
    return out

def fail(msg):
    print("REFUSED:", msg)
    sys.exit(1)

def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(2)
    date = datetime.date.today().isoformat()
    if "--date" in args:
        date = args[args.index("--date") + 1]
    d = json.load(open(args[0], encoding="utf-8"))
    for k in ("slug", "title", "description", "summary", "topic_id", "body_html"):
        if not d.get(k):
            fail(f"missing {k}")
    slug = d["slug"]
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        fail("slug must be lowercase words joined by hyphens")
    if len(d["description"]) > 160:
        fail("description over 160 characters")

    # No duplicates: slug, near-identical title, or topic already used.
    posts = existing_posts()
    for s, t in posts:
        if s == slug:
            fail(f"slug {slug} already published")
        if difflib.SequenceMatcher(None, norm(t), norm(d["title"])).ratio() > 0.8:
            fail(f"title too close to existing post: {t}")
    log_path = "content/published.tsv"
    log = read(log_path) if os.path.exists(os.path.join(ROOT, log_path)) else ""
    if re.search(rf"^{re.escape(d['topic_id'])}\t", log, re.M):
        fail(f"topic {d['topic_id']} already used")

    body = d["body_html"].strip()
    tags = set(t.lower() for t in re.findall(r"</?([a-zA-Z0-9]+)", body))
    if tags - ALLOWED_TAGS:
        fail(f"tags not allowed in body: {sorted(tags - ALLOWED_TAGS)}")
    text = re.sub(r"<[^>]+>", " ", body)
    for pat in BANNED:
        m = re.search(pat, text, re.I)
        if m:
            fail(f"compliance rule hit: '{m.group(0)}'")
    words = len(text.split())
    if words < 450:
        fail(f"body has {words} words; write at least 450")
    if "<h2>" not in body:
        fail("body needs section headings")

    # Build the page from an existing post so header, tag and footer match exactly.
    tpl = read("blog/long-island-due-diligence-dinner.html")
    head_end = tpl.index("</head>")
    head = tpl[:head_end]
    head = re.sub(r"<title>.*?</title>", f"<title>{html.escape(d['title'])} | LIIBG</title>", head, flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">',
                  f'<meta name="description" content="{html.escape(d["description"], quote=True)}">', head)
    head = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{SITE}/blog/{slug}.html">', head)
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": d["title"],
          "description": d["description"], "datePublished": date, "dateModified": date,
          "publisher": {"@type": "Organization", "name": "Long Island Investment Banking Group"},
          "mainEntityOfPage": f"{SITE}/blog/{slug}.html"}
    head += f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    pretty_date = datetime.date.fromisoformat(date).strftime("%B %-d, %Y")
    header = tpl[head_end:tpl.index("<article>")]
    footer = tpl[tpl.index("</article>"):]
    cta = '<p><a class="btn" href="../index.html#sponsor" data-cta="post_end">Request 2027 dinner dates</a></p>'
    page = (head + header + "<article>\n" + f"<h1>{html.escape(d['title'])}</h1>\n"
            + f'<p class="meta"><a href="index.html">LIIBG insights</a> · {pretty_date}</p>\n'
            + body + "\n" + cta + "\n" + footer)
    if GA_ID not in page or "liibg_notrack" not in page:
        fail("GA4 tag or no-tracking switch missing from built page")
    write(f"blog/{slug}.html", page)

    # Insights index: newest first.
    idx = read("blog/index.html")
    card = (f'<a class="post" href="{slug}.html"><h3>{html.escape(d["title"])}</h3>'
            f'<small>{html.escape(d["summary"])}</small></a>\n')
    idx = idx.replace('<div class="posts">\n', '<div class="posts">\n' + card, 1)
    write("blog/index.html", idx)

    # Sitemap.
    sm = read("sitemap.xml")
    sm = sm.replace("</urlset>", f"<url><loc>{SITE}/blog/{slug}.html</loc><lastmod>{date}</lastmod></url>\n</urlset>")
    write("sitemap.xml", sm)

    # llms.txt.
    write("llms.txt", read("llms.txt").rstrip("\n") + f"\n- [{d['title']}]({SITE}/blog/{slug}.html)\n")

    # Log the topic so it is never reused.
    write(log_path, log + f"{d['topic_id']}\t{date}\t{slug}\t{d['title']}\n")

    # Final check: every page still carries the tag.
    missing = []
    for dirpath, _, files in os.walk(ROOT):
        if "/.git" in dirpath:
            continue
        for fn in files:
            if fn.endswith(".html"):
                if GA_ID not in read(os.path.relpath(os.path.join(dirpath, fn), ROOT)):
                    missing.append(fn)
    if missing:
        fail(f"GA4 tag missing on: {missing}")
    print(f"OK published blog/{slug}.html ({words} words); index, sitemap, llms.txt and log updated")
    print(f"URL {SITE}/blog/{slug}.html")

if __name__ == "__main__":
    main()
