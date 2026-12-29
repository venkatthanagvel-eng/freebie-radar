import html
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timezone

PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "https://freebie-radar.pages.dev").rstrip("/")
OUTPUT_DIR = "public"
DATA_PATH = "data/offers.json"


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    return re.sub(r"[\s-]+", "-", text).strip("-") or "offer"


def write_file(rel_path: str, content: str):
    full_path = os.path.join(OUTPUT_DIR, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)


def render_page(title: str, description: str, canonical: str, body_html: str, json_ld: dict) -> str:
    safe_title = html.escape(title)
    safe_desc = html.escape(description)
    safe_url = html.escape(canonical)
    ld_string = json.dumps(json_ld, indent=2)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <meta name="description" content="{safe_desc}" />
  <link rel="canonical" href="{safe_url}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{safe_title}" />
  <meta property="og:description" content="{safe_desc}" />
  <meta property="og:url" content="{safe_url}" />
  <script type="application/ld+json">
{ld_string}
  </script>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen flex flex-col">
  <header class="border-b border-slate-800 bg-slate-900/80">
    <div class="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
      <a href="/" class="text-xl font-black text-white">Freebie<span class="text-indigo-400">Radar</span></a>
      <a href="/" class="text-sm text-indigo-300 hover:text-indigo-200">All Verified Freebies</a>
    </div>
  </header>
  <main class="max-w-5xl mx-auto px-4 py-10 flex-1 w-full">
    {body_html}
  </main>
</body>
</html>"""


def build_seo():
    if not os.path.exists(DATA_PATH):
        return
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        offers = json.load(f)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sitemap_urls = [(f"{PUBLIC_BASE_URL}/", now_iso, "1.0")]
    by_category = defaultdict(list)

    for offer in offers:
        slug = f"{slugify(offer['title'])}-{offer['id'][:6]}"
        rel_dir = f"offers/{slug}"
        canonical = f"{PUBLIC_BASE_URL}/{rel_dir}/"
        verified_date = offer.get("verified_at", now_iso)[:10]
        by_category[offer["category"]].append((offer, canonical))

        json_ld = {
            "@context": "https://schema.org",
            "@type": "Offer",
            "name": offer["title"],
            "price": "0",
            "priceCurrency": "USD",
            "availability": "https://schema.org/InStock",
            "category": offer["category"],
            "url": canonical,
        }
        body_html = f"""
        <article class="bg-slate-900 border border-slate-800 rounded-2xl p-8 max-w-2xl mx-auto">
          <div class="text-xs font-bold text-emerald-400 mb-2">VERIFIED {html.escape(offer['type'].upper())}</div>
          <h1 class="text-3xl font-extrabold text-white mb-4">{html.escape(offer['title'])}</h1>
          <p class="text-slate-300 mb-6">Verified on {verified_date} from {html.escape(offer.get('source', 'Source'))}.</p>
          <a href="{html.escape(offer['url'])}" target="_blank" rel="noopener noreferrer nofollow"
             class="inline-block bg-indigo-600 hover:bg-indigo-500 text-white font-bold py-3 px-6 rounded-xl">
            Claim Free Offer
          </a>
        </article>
        """
        write_file(
            f"{rel_dir}/index.html",
            render_page(f"{offer['title']} | FreebieRadar", offer["title"], canonical, body_html, json_ld),
        )
        sitemap_urls.append((canonical, verified_date, "0.8"))

    for category, items in by_category.items():
        rel_dir = f"categories/{slugify(category)}"
        canonical = f"{PUBLIC_BASE_URL}/{rel_dir}/"
        cards = "\n".join(
            f'<a href="{html.escape(u)}" class="block bg-slate-900 border border-slate-800 rounded-xl p-5"><h2 class="font-bold text-white">{html.escape(o["title"])}</h2></a>'
            for o, u in items
        )
        json_ld = {"@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(items)}
        body_html = f'<h1 class="text-3xl font-black text-white mb-6">Free {html.escape(category)}</h1><div class="grid gap-4 sm:grid-cols-2">{cards}</div>'
        write_file(
            f"{rel_dir}/index.html",
            render_page(f"Free {category} | FreebieRadar", f"Verified {category} freebies", canonical, body_html, json_ld),
        )
        sitemap_urls.append((canonical, now_iso, "0.9"))

    xml_entries = "\n".join(
        f"  <url><loc>{html.escape(loc)}</loc><lastmod>{mod}</lastmod><priority>{prio}</priority></url>"
        for loc, mod, prio in sitemap_urls
    )
    write_file("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{xml_entries}\n</urlset>')
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {PUBLIC_BASE_URL}/sitemap.xml\n")


if __name__ == "__main__":
    build_seo()
