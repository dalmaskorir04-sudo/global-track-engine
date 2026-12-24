import json
import os
from datetime import datetime, timezone

SUB = "global-track-engine.dalmaskorir04"
BASE_URL = f"https://{SUB}.workers.dev"



OUT_DIR = "public"
PAGES_DIR = os.path.join(OUT_DIR, "p")
os.makedirs(PAGES_DIR, exist_ok=True)

with open("data/fx_rates.json", "r", encoding="utf-8") as f:
    fx_data = json.load(f)

with open("data/engine_catalog.json", "r", encoding="utf-8") as f:
    catalog = json.load(f)

urls = [f"{BASE_URL}/", f"{BASE_URL}/directory.html"]
links_html = []

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} | GlobalTrack Engine</title>
  <meta name="description" content="{description}" />
  <link rel="canonical" href="{canonical}" />
  <link rel="stylesheet" href="/style.css" />
  <script type="application/ld+json">{schema}</script>
</head>
<body>
  <header class="site-header">
    <a href="/" class="brand">🌐 GlobalTrack Engine</a>
    <nav><a href="/">Live Dashboard</a> • <a href="/directory.html">All Indexes</a></nav>
  </header>
  <main class="container">
    <h1>{h1}</h1>
    <p class="subtitle">{description} • Updated {updated}</p>
    <div class="card">{body}</div>
    <div style="margin-top:2rem;">
      <a href="/" class="btn">Open Live Global Calculator →</a>
    </div>
  </main>
</body>
</html>"""

updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

def save_page(slug, title, h1, description, body_html):
    filename = f"{slug}.html"
    filepath = os.path.join(PAGES_DIR, filename)
    canonical = f"{BASE_URL}/p/{filename}"
    schema = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "description": description,
        "url": canonical
    })
    html = TEMPLATE.format(
        title=title,
        h1=h1,
        description=description,
        canonical=canonical,
        schema=schema,
        updated=updated_str,
        body=body_html
    )
    with open(filepath, "w", encoding="utf-8") as out:
        out.write(html)
    urls.append(canonical)
    links_html.append(f'<li><a href="/p/{filename}">{title}</a></li>')

# 1. FX Corridor Pages (USD -> All 25 Currencies)
rates = fx_data.get("rates", fx_data if isinstance(fx_data, dict) else {})
providers = fx_data.get("providers", [])

for code, rate in rates.items():
    if not isinstance(rate, (int, float)) or code == "USD":
        continue
    slug = f"usd-to-{code.lower()}-live-rate-fees"
    title = f"USD to {code} Live Exchange Rate & Transfer Fees"
    h1 = f"1 USD = {rate:,.4f} {code} — Live Rate & Remittance Comparison"
    desc = f"Compare real-time USD to {code} mid-market rates and transfer provider markups."

    provider_rows = ""
    if isinstance(providers, list) and providers:
        for p in providers:
            p_name = p.get("name", "Provider")
            fee = p.get("fee_pct", p.get("fee", 0))
            markup = p.get("markup_pct", p.get("markup", 0))
            eff_rate = rate * (1 - float(markup) / 100.0)
            provider_rows += f"<tr><td>{p_name}</td><td>{fee}%</td><td>{eff_rate:,.4f} {code}</td></tr>"
        table_html = f"<table><thead><tr><th>Provider</th><th>Est. Fee</th><th>Effective Rate</th></tr></thead><tbody>{provider_rows}</tbody></table>"
    else:
        table_html = f"<p>Live mid-market benchmark: <strong>1 USD = {rate:,.4f} {code}</strong>.</p>"

    body = f"<p><strong>Mid-Market Rate:</strong> 1 USD = {rate:,.4f} {code}</p>{table_html}"
    save_page(slug, title, h1, desc, body)

# 2. Catalog Pages (Import Duty, Used Tech, Nomad/eSIM, AI Token Pricing)
seen_slugs = set()
if isinstance(catalog, dict):
    for category, items in catalog.items():
        if not isinstance(items, list):
            continue
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            primary = (
                item.get("name")
                or item.get("model")
                or item.get("device")
                or item.get("country")
                or item.get("provider")
                or f"{category}-{idx + 1}"
            )
            sub_label = (
                item.get("category")
                or item.get("item")
                or item.get("type")
                or item.get("region")
                or item.get("plan")
                or ""
            )
            full_name = (
                f"{primary} — {sub_label}"
                if sub_label and str(sub_label).lower() not in str(primary).lower()
                else str(primary)
            )
            clean_slug = "".join(c.lower() if c.isalnum() else "-" for c in full_name)
            clean_slug = "-".join(filter(None, clean_slug.split("-")))
            slug = f"{category.lower().replace('_', '-')}-{clean_slug}"
            if slug in seen_slugs:
                slug = f"{slug}-{idx + 1}"
            seen_slugs.add(slug)

            cat_label = category.replace("_", " ").title()
            title = f"{full_name} — {cat_label} Live Index"
            h1 = f"{full_name} ({cat_label})"
            desc = f"Verified global cost, pricing, and value benchmark for {full_name}."
            details = "".join(
                f"<li><strong>{str(k).replace('_', ' ').title()}:</strong> {v}</li>"
                for k, v in item.items()
            )
            save_page(slug, title, h1, desc, f"<ul>{details}</ul>")

# 3. Master Directory Page
dir_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>All Global Indexes ({len(links_html)} Pages) | GlobalTrack Engine</title>
  <link rel="stylesheet" href="/style.css" />
  <style>a {{ color: #38bdf8; text-decoration: none; }} a:hover {{ text-decoration: underline; }}</style>
</head>
<body>
  <header class="site-header">
    <a href="/" class="brand">🌐 GlobalTrack Engine</a>
    <nav><a href="/">Live Dashboard</a></nav>
  </header>
  <main class="container">
    <h1>GlobalTrack Engine — Full Index Directory ({len(links_html)} Pages)</h1>
    <ul>{''.join(links_html)}</ul>
  </main>
</body>
</html>"""

with open(os.path.join(OUT_DIR, "directory.html"), "w", encoding="utf-8") as f:
    f.write(dir_html)

# 4. Sitemap & Robots.txt
SITEMAP_NS = "http://www.sitemaps" + ".org/schemas/sitemap/0.9"
sitemap_entries = "\n".join(
    f"  <url><loc>{u}</loc><lastmod>{today_str}</lastmod></url>" for u in urls
)
sitemap = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    f'<urlset xmlns="{SITEMAP_NS}">\n'
    f"{sitemap_entries}\n"
    "</urlset>\n"
)
with open(os.path.join(OUT_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write(sitemap)

robots = f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"
with open(os.path.join(OUT_DIR, "robots.txt"), "w", encoding="utf-8") as f:
    f.write(robots)

print(f"Successfully built {len(urls)} unique SEO URLs.")
