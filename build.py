#!/usr/bin/env python3
"""
Zero-dependency Static Site Generator for CreatorStackCost.
Builds clean static HTML, sitemap.xml, robots.txt, 404.html, and Cloudflare _headers/_redirects into dist/.

Cloudflare Pages settings:
  Build command: python3 build.py
  Build output directory: dist
  Optional env var: SITE_URL (default: https://creator-stack-cost.pages.dev)
"""

from __future__ import annotations

import html
import itertools
import json
import os
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"

SITE_NAME = "CreatorStackCost"
SITE_URL = os.environ.get("SITE_URL", "https://creator-stack-cost.pages.dev").rstrip("/")
GOOGLE_SITE_VERIFICATION = os.environ.get(
    "GOOGLE_SITE_VERIFICATION", "aP_2zYNYJBff1dwqJyeQqQfZZq56hZFyhSS7xeX3CPY"
).strip()

BRAND_SVG = (
    '<svg width="15" height="15" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
    '<path d="M2.5 4.5L8 2l5.5 2.5L8 7 2.5 4.5z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>'
    '<path d="M2.5 8L8 10.5 13.5 8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M2.5 11.5L8 14l5.5-2.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

MENU_SVG = (
    '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">'
    '<path d="M3 5.5h14M3 10h14M3 14.5h14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'
    "</svg>"
)


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def json_ld(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>'


def breadcrumb_schema(items: list[tuple[str, str]]) -> str:
    return json_ld(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": name,
                    "item": f"{SITE_URL}{path}",
                }
                for idx, (name, path) in enumerate(items, start=1)
            ],
        }
    )


def faq_schema_block(faqs: list[tuple[str, str]]) -> str:
    return json_ld(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": ans},
                }
                for q, ans in faqs
            ],
        }
    )


def render_faq_section(faqs: list[tuple[str, str]]) -> str:
    items = "\n".join(
        f"""<div class="faq-item">
          <h3>{esc(q)}</h3>
          <p>{esc(ans)}</p>
        </div>"""
        for q, ans in faqs
    )
    return f"""
      <section class="faq-section">
        <h2 class="section-title" style="margin-bottom:12px;">Frequently Asked Questions</h2>
        <div class="faq-list">{items}</div>
      </section>
    """


def render_related_section(title: str, links: list[tuple[str, str, str]]) -> str:
    cards = "\n".join(
        f'<a class="related-card" href="{esc(href)}"><strong>{esc(label)}</strong><span>{esc(meta)}</span></a>'
        for label, meta, href in links
    )
    return f"""
      <section class="related-section">
        <h2 class="section-title">{esc(title)}</h2>
        <div class="related-grid">{cards}</div>
      </section>
    """


def load_data() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    providers = json.loads((DATA_DIR / "providers.json").read_text(encoding="utf-8"))
    tiers = json.loads((DATA_DIR / "tiers.json").read_text(encoding="utf-8"))
    affiliates = json.loads((DATA_DIR / "affiliates.json").read_text(encoding="utf-8"))
    changelog = json.loads((DATA_DIR / "changelog.json").read_text(encoding="utf-8"))
    return providers, tiers, affiliates, changelog


def render_layout(
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    last_verified: str,
    extra_head: str = "",
) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    og_image = f"{SITE_URL}/assets/og-card.png"
    gsc_meta = (
        f'<meta name="google-site-verification" content="{esc(GOOGLE_SITE_VERIFICATION)}" />'
        if GOOGLE_SITE_VERIFICATION
        else ""
    )

    def nav_attr(href: str) -> str:
        if href == "/#calculator" and canonical_path == "/":
            return ' aria-current="page"'
        if href == canonical_path:
            return ' aria-current="page"'
        return ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
  <meta property="og:site_name" content="{esc(SITE_NAME)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{esc(og_image)}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(og_image)}" />
  {gsc_meta}
  <link rel="stylesheet" href="/assets/styles.css" />
  {extra_head}
</head>
<body>
  <header class="site-header">
    <div class="container nav-row">
      <a class="brand" href="/">
        <span class="brand-mark">{BRAND_SVG}</span>
        <span>{SITE_NAME}</span>
      </a>
      <button type="button" class="nav-toggle" id="nav-toggle" aria-expanded="false" aria-controls="primary-nav" aria-label="Toggle navigation">
        {MENU_SVG}
      </button>
      <nav class="nav-links" id="primary-nav" aria-label="Primary">
        <a href="/#calculator"{nav_attr('/#calculator')}>Calculator</a>
        <a href="/#tiers">Subscriber Tiers</a>
        <a href="/#comparisons">Comparisons</a>
        <a href="/about/"{nav_attr('/about/')}>About</a>
        <a href="/updates/"{nav_attr('/updates/')}>Updates</a>
        <a href="/disclosure/"{nav_attr('/disclosure/')}>Disclosure</a>
      </nav>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container">
      <div class="footer-row">
        <div>
          <strong>{SITE_NAME}</strong> &middot; Independent Creator Email, Newsletter &amp; Course Cost Index &middot; Verified <span class="mono">{esc(last_verified)}</span><br />
          Prices and transaction fees are informational; always verify final billing terms on the provider's official checkout page.
        </div>
        <div class="footer-links">
          <a href="/about/">About &amp; Methodology</a>
          <a href="/contact/">Contact</a>
          <a href="/updates/">Changelog</a>
          <a href="/disclosure/">Affiliate Disclosure</a>
          <a href="/privacy/">Privacy (No Cookies)</a>
          <a href="/sitemap.xml">Sitemap</a>
        </div>
      </div>
      <div class="network-strip" aria-label="Sister Cost Calculators">
        <span class="network-label">Sister Calculators:</span>
        <a href="https://selfhost-cost.pages.dev/" target="_blank" rel="noopener">SelfHostCost (VPS &amp; Cloud)</a>
        <span class="network-current">CreatorStackCost (Email &amp; Courses)</span>
        <a href="https://voice-cost.pages.dev/" target="_blank" rel="noopener">VoiceCalc (AI Voice &amp; Video)</a>
      </div>
    </div>
  </footer>
  <script src="/assets/calculator.js" defer></script>
</body>
</html>
"""


def cheapest_plan_for(
    prov: dict[str, Any], subscribers: int, monthly_sales: float, courses: int, category: str
) -> tuple[dict[str, Any], float, float, float] | None:
    if category != "All" and prov["category"] != category:
        return None
    if courses > 0 and not prov.get("includesCourses"):
        return None
    qualifying = []
    for p in prov["plans"]:
        if p["maxSubs"] >= subscribers and p["maxCourses"] >= courses:
            base = float(p["priceMonthly"])
            tx = round(monthly_sales * float(prov.get("txFeePct", 0.0)), 2)
            qualifying.append((base + tx, base, tx, p))
    if not qualifying:
        return None
    qualifying.sort(key=lambda x: x[0])
    total, base, tx, plan = qualifying[0]
    return plan, base, tx, total


def build_index(
    providers_data: dict[str, Any],
    tiers_data: dict[str, Any],
    affiliates: dict[str, Any],
    changelog: dict[str, Any],
) -> str:
    providers = providers_data["providers"]
    tiers = tiers_data["tiers"]
    last_verified = providers_data["lastVerified"]

    catalog_json = json.dumps(
        {"providers": providers, "tiers": tiers, "affiliates": affiliates},
        separators=(",", ":"),
    ).replace("</", "<\\/")

    tier_items = "\n".join(
        f"""<a class="dir-item" href="/cost/{esc(t['slug'])}/" data-search="{esc((t['name'] + ' ' + t['summary'] + ' ' + t['category']).lower())}">
          <div>
            <div class="dir-item-title">{esc(t['name'])}</div>
            <div class="dir-item-desc">{esc(t['summary'])}</div>
          </div>
          <div class="dir-item-meta">{t['subscribers']:,} subs &middot; {esc(t['category'])}</div>
        </a>"""
        for t in tiers
    )

    pairs = list(itertools.combinations(providers, 2))
    compare_items = "\n".join(
        f"""<a class="dir-item" href="/compare/{esc(a['id'])}-vs-{esc(b['id'])}/" data-search="{esc((a['name'] + ' vs ' + b['name'] + ' ' + a['bestFor'] + ' ' + b['bestFor']).lower())}">
          <div>
            <div class="dir-item-title">{esc(a['name'])} vs {esc(b['name'])}</div>
            <div class="dir-item-desc">{esc(a['bestFor'])} vs {esc(b['bestFor'])}</div>
          </div>
          <div class="dir-item-meta">${min(p['priceMonthly'] for p in a['plans']):.0f} vs ${min(p['priceMonthly'] for p in b['plans']):.0f}/mo</div>
        </a>"""
        for a, b in pairs
    )

    recent_updates = "\n".join(
        f"""<li>
          <span class="updates-date">{esc(e['date'])}</span>
          <span><strong>{esc(e['title'])}</strong> &mdash; {esc(e['details'])}</span>
        </li>"""
        for e in changelog.get("entries", [])[:3]
    )

    # SSR default stack (10,000 subs, $1,500/mo sales, 1 course)
    ssr_matches = []
    for prov in providers:
        res = cheapest_plan_for(prov, 10000, 1500, 1, "All")
        if res:
            pl, base, tx, tot = res
            ssr_matches.append((tot, base, tx, prov, pl, affiliates.get(prov["id"], {"url": "#", "ctaLabel": "View Plan →"})))
    ssr_matches.sort(key=lambda x: x[0])
    ssr_low = ssr_matches[0] if ssr_matches else None
    ssr_high = ssr_matches[-1] if len(ssr_matches) > 1 else None
    ssr_save_yr = round((ssr_high[0] - ssr_low[0]) * 12) if (ssr_low and ssr_high and ssr_high[0] > ssr_low[0]) else 0
    ssr_banner = (
        f'<div><div class="summary-main"><strong>10,000 Subscribers</strong> + $1,500/mo sales + 1 course</div>'
        f'<div class="summary-sub">Switching from {esc(ssr_high[3]["name"])} (${ssr_high[0]:.0f}/mo) to {esc(ssr_low[3]["name"])} (${ssr_low[0]:.0f}/mo)</div></div>'
        f'<div class="savings-pill">Save ~${ssr_save_yr:,}/yr</div>'
        if ssr_low and ssr_high
        else "Calculating migration savings..."
    )
    ssr_mobile_jump = (
        f'<a class="mobile-jump" href="#results-anchor"><span>Cheapest at 10k: <strong>{esc(ssr_low[3]["name"])}</strong> ${ssr_low[0]:.0f}/mo</span><span class="mj-cta">Jump to Verdict &darr;</span></a>'
        if ssr_low
        else ""
    )
    ssr_rows_html = "\n".join(
        f"""<tr>
          <td class="col-prov">
            <div class="prov-cell">
              <span class="prov-badge" style="background:{esc(prov['accent'])}">{esc(prov['badge'])}</span>
              <div>
                <strong>{esc(prov['name'])}</strong>{'<span class="tag tag-best">Lowest All-In</span>' if i == 0 else ('<span class="tag tag-accent">0% Fee</span>' if prov.get('txFeePct', 0) == 0 else '')}
                <div class="prov-sub">{esc(prov['perk'])}</div>
                {f'<div class="prov-trap">Note: {esc(prov["billingTrap"])}</div>' if prov.get('billingTrap') else ''}
              </div>
            </div>
          </td>
          <td class="mono td-plan">{esc(pl['name'])}</td>
          <td class="num mono">{'Unlimited' if pl['maxSubs'] >= 200000 else f"{pl['maxSubs']:,}"}</td>
          <td class="num mono">${base:.0f}/mo</td>
          <td class="num mono">{f"+${tx:.0f}" if tx > 0 else "0%"}</td>
          <td class="price">${tot:.0f}<span class="price-unit">/mo</span></td>
          <td><a class="btn-row" href="/go/{esc(prov['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff['ctaLabel'])}</a></td>
        </tr>"""
        for i, (tot, base, tx, prov, pl, aff) in enumerate(ssr_matches)
    )

    home_faqs = [
        (
            "What is the cheapest email marketing platform for 10,000 subscribers?",
            f"Including $1,500/mo in digital product sales and 1 course, {ssr_low[3]['name']} ({ssr_low[4]['name']}) currently ranks lowest at ${ssr_low[0]:.0f}/mo all-in. Without courses, email-volume tools like Brevo can be cheaper if you send infrequently."
            if ssr_low
            else "All-in-one 0%-fee platforms like Systeme.io dramatically undercut subscriber-metered ESPs past 10k subscribers.",
        ),
        (
            "Which creator platforms charge 0% transaction fees on digital products?",
            "Systeme.io and Kajabi charge 0% platform sales fees (you only pay standard Stripe/PayPal processing). By contrast, Kit takes 3.5% on commerce sales and Substack takes 10% on paid subscriptions.",
        ),
        (
            "Why do email costs jump suddenly at 1,000, 5,000, and 10,000 subscribers?",
            "Most legacy ESPs (Mailchimp, Kit, Beehiiv, MailerLite) step you into the next bracket the instant you add 1 subscriber over the cap — and several bill for unsubscribed or duplicate contacts unless pruned.",
        ),
        (
            "How does Brevo email-volume pricing compare to subscriber-based plans?",
            "Brevo lets you store unlimited contacts and bills strictly per email sent. We normalize Brevo assuming a weekly newsletter cadence (~4 emails per subscriber per month) so comparisons stay apples-to-apples.",
        ),
    ]

    schema = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"{SITE_NAME} Email, Newsletter & Course Migration Calculator",
            "url": f"{SITE_URL}/",
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
    ) + faq_schema_block(home_faqs)

    body = f"""
    <section class="hero hero-compact">
      <div class="kicker">Updated {esc(last_verified)} &middot; {len(providers)} Platforms &middot; {len(tiers)} Tier Guides &middot; {len(pairs)} Comparisons</div>
      <h1>Creator Email, Newsletter &amp; Course Cost Calculator</h1>
      <p>Slide your subscriber count, digital product or paid-newsletter revenue, and courses to compare all-in monthly costs across <strong>Systeme.io, Kit, Beehiiv, MailerLite, Brevo, Substack, GetResponse, Mailchimp, and Kajabi</strong>.</p>
      {ssr_mobile_jump}
    </section>

    <section class="section" id="calculator">
      <div class="calc-layout">
        <aside class="calc-panel" aria-label="Creator stack configuration">
          <div class="panel-head">
            <h2 class="panel-title">1. Your Creator Stack</h2>
            <div class="panel-actions">
              <button type="button" class="reset-btn" id="copy-md">Copy MD</button>
              <button type="button" class="reset-btn" id="copy-calc-link">Copy Link</button>
              <button type="button" class="reset-btn" id="reset-calc">Reset</button>
            </div>
          </div>
          <p class="panel-sub">Pick a subscriber milestone or adjust sliders below.</p>
          <div class="chip-grid" id="tier-chips"></div>

          <div class="controls-stack">
            <div class="control">
              <label for="min-subs">Active Subscribers <span class="num-input-wrap"><input id="min-subs-num" class="num-input" type="number" min="250" max="100000" step="250" value="10000" aria-label="Exact active subscribers" /><span id="subs-val" style="display:none">10,000 subs</span><small style="color:var(--muted)">subs</small></span></label>
              <input id="min-subs" type="range" min="250" max="100000" step="250" value="10000" />
            </div>
            <div class="control">
              <label for="monthly-sales">Digital Product Sales <span id="sales-val">$1,500/mo</span></label>
              <input id="monthly-sales" type="range" min="0" max="10000" step="250" value="1500" />
            </div>
            <div class="control">
              <label for="min-courses">Courses Hosted <span id="courses-val">1 course</span></label>
              <input id="min-courses" type="range" min="0" max="15" step="1" value="1" />
            </div>
            <div class="control">
              <label for="provider-category">Platform Type</label>
              <select id="provider-category">
                <option value="All">All Platforms</option>
                <option value="All-in-One">All-in-One (Email + Funnels + Courses)</option>
                <option value="Creator Email">Creator Email Only</option>
                <option value="Newsletter">Newsletter-First</option>
              </select>
            </div>
            <div class="control">
              <label for="billing-cycle">Billing Cycle</label>
              <div class="segmented" role="group" aria-label="Billing Cycle">
                <button type="button" class="seg-btn active" data-billing-val="monthly">Monthly</button>
                <button type="button" class="seg-btn" data-billing-val="annual">Annual (Discounted)</button>
              </div>
              <select id="billing-cycle" hidden>
                <option value="monthly">Monthly Billing</option>
                <option value="annual">Annual Billing (Discounted)</option>
              </select>
            </div>
          </div>
        </aside>

        <div class="results-panel" id="results-anchor">
          <div class="summary-strip" id="savings-banner" aria-live="polite">{ssr_banner}</div>
          <div class="verdict-grid" id="verdict-cards"></div>

          <div class="curve-card" id="curve-card" aria-label="Subscriber scaling cost curve">
            <div class="curve-head">
              <div>
                <h2 class="section-title">Subscriber Scaling Cost Curve</h2>
                <span class="section-sub">All-in monthly cost from 1k to 50k subscribers at your current sales &amp; course settings</span>
              </div>
              <div class="curve-legend" id="curve-legend"></div>
            </div>
            <div class="curve-wrap" id="curve-svg-wrap"></div>
          </div>

          <div class="section-header">
            <h2 class="section-title">All-In Monthly Cost Matrix</h2>
            <span class="section-sub">Sorted strictly by Base Plan + Commerce Fees</span>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Platform</th>
                  <th>Plan</th>
                  <th class="num">Sub Cap</th>
                  <th class="num">Base Plan</th>
                  <th class="num">Sales Fee</th>
                  <th class="price">All-In Cost</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody id="results-body">{ssr_rows_html}</tbody>
            </table>
          </div>
          <p class="disclosure-note">
            <strong>Affiliate Disclosure:</strong> Some outbound links earn a commission at zero extra cost to you. Rankings are sorted strictly by total all-in monthly cost. <a href="/disclosure/">Read full disclosure</a>.
          </p>
        </div>
      </div>
    </section>

    <section class="dir-section" id="directory">
      <span id="tiers"></span>
      <span id="comparisons"></span>
      <div class="dir-toolbar">
        <div class="dir-tabs" role="tablist" aria-label="Browse tier guides and comparisons">
          <button type="button" class="dir-tab active" role="tab" aria-selected="true" data-dir-tab="tiers">Subscriber Tier Guides ({len(tiers)})</button>
          <button type="button" class="dir-tab" role="tab" aria-selected="false" data-dir-tab="comparisons">Platform Comparisons ({len(pairs)})</button>
        </div>
        <input type="search" class="dir-search" id="directory-filter" placeholder="Filter tiers or platforms..." aria-label="Filter guides and comparisons" />
      </div>

      <div id="dir-panel-tiers" role="tabpanel">
        <div class="dir-grid">{tier_items}</div>
      </div>
      <div id="dir-panel-comparisons" role="tabpanel" hidden>
        <div class="dir-grid">{compare_items}</div>
      </div>
      <div class="dir-empty" id="dir-empty" hidden>No matching guides or comparisons found.</div>
    </section>

    <section class="updates-strip">
      <div class="section-header">
        <h2 class="section-title">Latest Automated Pricing Checks</h2>
        <a href="/updates/" style="font-size:0.84rem;">View full changelog &rarr;</a>
      </div>
      <ul class="updates-list">{recent_updates}</ul>
    </section>

    {render_faq_section(home_faqs)}

    <script id="catalog-data" type="application/json">{catalog_json}</script>
    """
    return render_layout(
        title="Email Marketing Pricing Calculator: Save $1,000+/yr (2026)",
        description="Compare true subscriber-tier prices & hidden sales fees across Systeme.io, Kit, Beehiiv, MailerLite, Brevo, Substack, Mailchimp & Kajabi.",
        canonical_path="/",
        body_html=body,
        last_verified=last_verified,
        extra_head=schema,
    )


def build_tier_page(
    t: dict[str, Any],
    all_tiers: list[dict[str, Any]],
    providers: list[dict[str, Any]],
    affiliates: dict[str, Any],
    last_verified: str,
) -> str:
    rows = []
    for prov in providers:
        res = cheapest_plan_for(prov, t["subscribers"], t["monthlySales"], t["courses"], t["category"])
        if not res:
            continue
        plan, base, tx, total = res
        aff = affiliates.get(prov["id"], {"url": "#", "ctaLabel": "View Plan →"})
        rows.append((total, base, tx, prov, plan, aff))
    rows.sort(key=lambda x: x[0])

    annual_save = round((rows[-1][0] - rows[0][0]) * 12) if (len(rows) >= 2 and rows[-1][0] > rows[0][0]) else 0
    winner_name = rows[0][3]["name"] if rows else "a qualifying platform"
    winner_cost = rows[0][0] if rows else 0.0

    savings_html = ""
    if annual_save > 0:
        savings_html = f"""
        <div class="summary-strip">
          <div>
            <div class="summary-main"><strong>Annual Migration Savings at {t['subscribers']:,} Subscribers</strong></div>
            <div class="summary-sub">{esc(rows[-1][3]['name'])} (${rows[-1][0]:.0f}/mo) vs {esc(rows[0][3]['name'])} (${rows[0][0]:.0f}/mo).</div>
          </div>
          <div class="savings-pill">Save ~${annual_save:,}/yr</div>
        </div>
        """

    tr_html = "\n".join(
        f"""<tr>
          <td class="col-prov">
            <div class="prov-cell">
              <span class="prov-badge" style="background:{esc(prov['accent'])}">{esc(prov['badge'])}</span>
              <div>
                <strong>{esc(prov['name'])}</strong>{'<span class="tag tag-best">Lowest Cost</span>' if i == 0 else ('<span class="tag tag-accent">0% Fee</span>' if prov.get('txFeePct', 0) == 0 else '')}
                <div class="prov-sub">{esc(prov['perk'])}</div>
                {f'<div class="prov-trap">Note: {esc(prov["billingTrap"])}</div>' if prov.get('billingTrap') else ''}
              </div>
            </div>
          </td>
          <td class="mono td-plan">{esc(plan['name'])}</td>
          <td class="num mono">{'Unlimited' if plan['maxSubs'] >= 200000 else f"{plan['maxSubs']:,}"}</td>
          <td class="num mono">${base:.0f}/mo</td>
          <td class="num mono">{f"+${tx:.0f}" if tx > 0 else "0%"}</td>
          <td class="price">${total:.0f}<span class="price-unit">/mo</span></td>
          <td><a class="btn-row" href="/go/{esc(prov['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff['ctaLabel'])}</a></td>
        </tr>"""
        for i, (total, base, tx, prov, plan, aff) in enumerate(rows)
    )

    faqs = [
        (
            f"What is the cheapest creator platform for {t['name']}?",
            f"At {t['subscribers']:,} subscribers (${t['monthlySales']:,}/mo sales, {t['courses']} courses), {winner_name} currently ranks lowest at ${winner_cost:.0f}/mo all-in.",
        ),
        (
            f"How much can creators save by migrating at {t['subscribers']:,} subscribers?",
            f"Switching from the highest-cost qualifying platform to {winner_name} saves roughly ${annual_save:,}/year at this tier."
            if annual_save > 0
            else f"Compare monthly vs annual billing and commerce fees in the calculator to minimize lock-in at {t['subscribers']:,} subscribers.",
        ),
        (
            f"What should I watch out for when scaling to {t['subscribers']:,} subscribers?",
            t["migrationTip"],
        ),
    ]

    siblings = [x for x in all_tiers if x["slug"] != t["slug"]][:3]
    top_ids = [prov["id"] for _, _, _, prov, _, _ in rows[:3]]
    pair_links: list[tuple[str, str, str]] = []
    for p1, p2 in itertools.combinations(providers, 2):
        if p1["id"] in top_ids or p2["id"] in top_ids:
            pair_links.append((f"{p1['name']} vs {p2['name']}", "Head-to-head creator pricing", f"/compare/{p1['id']}-vs-{p2['id']}/"))
        if len(pair_links) >= 3:
            break
    related_links = [
        (s["name"], f"{s['subscribers']:,} subs · {s['category']}", f"/cost/{s['slug']}/")
        for s in siblings
    ] + pair_links

    calc_qs = urlencode({
        "subs": t["subscribers"],
        "sales": t["monthlySales"],
        "courses": t["courses"],
        "cat": t["category"],
    })
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <a href="/#tiers">Subscriber Tiers</a>
        <span>/</span>
        <span>{esc(t['name'])}</span>
      </nav>
      <div class="kicker">Updated {esc(last_verified)} &middot; {esc(t['category'])}</div>
      <h1>{esc(t['name'])} (2026)</h1>
      <p>{esc(t['summary'])}</p>
      <div class="hero-actions">
        <a class="btn-secondary" href="/?{esc(calc_qs)}#calculator">Customize this stack in Calculator &rarr;</a>
      </div>
      <div class="stat-strip">
        <div class="stat-cell"><span class="stat-label">Subscribers</span><span class="stat-val">{t['subscribers']:,}</span></div>
        <div class="stat-cell"><span class="stat-label">Monthly Sales</span><span class="stat-val">${t['monthlySales']:,}</span></div>
        <div class="stat-cell"><span class="stat-label">Courses</span><span class="stat-val">{esc(t['courses'])}</span></div>
        <div class="stat-cell"><span class="stat-label">Category</span><span class="stat-val">{esc(t['category'])}</span></div>
      </div>
    </section>

    <section class="section">
      {savings_html}
      <div class="card" style="margin-bottom:20px;">
        <h2 class="section-title" style="margin-bottom:6px;">Pricing Curve Notes &amp; Migration Tip</h2>
        <p style="margin:0 0 8px;color:var(--ink-secondary);font-size:0.9rem;">{esc(t['sizingNotes'])}</p>
        <p style="margin:0;color:var(--positive);font-size:0.88rem;"><strong>Migration Tip:</strong> {esc(t['migrationTip'])}</p>
      </div>

      <div class="section-header">
        <h2 class="section-title">Best Qualifying Platforms</h2>
        <span class="section-sub">Sorted by all-in monthly cost</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Platform</th>
              <th>Plan</th>
              <th class="num">Sub Cap</th>
              <th class="num">Base Plan</th>
              <th class="num">Sales Fee</th>
              <th class="price">All-In Cost</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>{tr_html}</tbody>
        </table>
      </div>
      {render_faq_section(faqs)}
      {render_related_section("Related Tier Guides & Comparisons", related_links)}
      <p class="disclosure-note">
        <strong>Affiliate Disclosure:</strong> Some outbound links earn a commission at zero extra cost to you. <a href="/disclosure/">Read full disclosure</a>.
      </p>
    </section>
    """
    extra = breadcrumb_schema([("Calculator", "/"), ("Subscriber Tiers", "/#tiers"), (t["name"], f"/cost/{t['slug']}/")]) + faq_schema_block(faqs)
    tier_title = f"{t['shortLabel']} Email Cost: From ${winner_cost:.0f}/mo (2026)"
    if len(tier_title) > 60:
        tier_title = f"{t['shortLabel']} Pricing (2026) — {SITE_NAME}"
    return render_layout(
        title=tier_title,
        description=f"{t['summary'][:150]}",
        canonical_path=f"/cost/{t['slug']}/",
        body_html=body,
        last_verified=last_verified,
        extra_head=extra,
    )


def build_compare_page(
    a: dict[str, Any],
    b: dict[str, Any],
    providers: list[dict[str, Any]],
    tiers: list[dict[str, Any]],
    affiliates: dict[str, Any],
    last_verified: str,
) -> str:
    aff_a = affiliates.get(a["id"], {"url": "#", "ctaLabel": f"Visit {a['name']} →"})
    aff_b = affiliates.get(b["id"], {"url": "#", "ctaLabel": f"Visit {b['name']} →"})

    def tier_cost(prov: dict[str, Any], subs: int) -> float | None:
        res = cheapest_plan_for(prov, subs, 0, 0, "All")
        return res[3] if res else None

    cost_a1 = tier_cost(a, 1000)
    cost_b1 = tier_cost(b, 1000)
    cost_a10 = tier_cost(a, 10000)
    cost_b10 = tier_cost(b, 10000)
    cost_a50 = tier_cost(a, 50000)
    cost_b50 = tier_cost(b, 50000)

    def fmt_price(val: float | None) -> str:
        return f"${val:.0f}/mo" if val is not None else "Custom"

    def winner_label(va: float | None, vb: float | None) -> str:
        if va is None and vb is None:
            return "Contact sales"
        if va is None:
            return f"{b['name']} ({fmt_price(vb)})"
        if vb is None:
            return f"{a['name']} ({fmt_price(va)})"
        if va < vb:
            return f"{a['name']} saves ${(vb - va) * 12:,.0f}/yr"
        if vb < va:
            return f"{b['name']} saves ${(va - vb) * 12:,.0f}/yr"
        return f"Tie ({fmt_price(va)})"

    cheaper_10k = a["name"] if (cost_a10 or 999999) <= (cost_b10 or 999999) else b["name"]
    fee_a_pct = a.get("txFeePct", 0.0) * 100
    fee_b_pct = b.get("txFeePct", 0.0) * 100

    faqs = [
        (
            f"Is {a['name']} or {b['name']} cheaper at 10,000 subscribers?",
            f"At 10,000 subscribers (base monthly billing), {a['name']} starts at {fmt_price(cost_a10)} and {b['name']} starts at {fmt_price(cost_b10)}. {winner_label(cost_a10, cost_b10)} before commerce transaction fees.",
        ),
        (
            f"Do {a['name']} or {b['name']} charge transaction fees on digital products or paid subscriptions?",
            f"{a['name']} charges a {fee_a_pct:.1f}% platform fee and {b['name']} charges a {fee_b_pct:.1f}% platform fee on top of standard Stripe/PayPal processing.",
        ),
        (
            f"What are the main billing gotchas to watch for with {a['name']} vs {b['name']}?",
            f"For {a['name']}: {a.get('billingTrap', a['billingModel'])}. For {b['name']}: {b.get('billingTrap', b['billingModel'])}.",
        ),
    ]

    def plan_rows(prov: dict[str, Any]) -> str:
        rows_out = []
        for p in prov["plans"]:
            cap_str = "Unlimited" if p["maxSubs"] >= 200000 else f"{p['maxSubs']:,}"
            rows_out.append(
                f"<tr><td class='mono'>{esc(p['name'])}</td><td class='num mono'>{cap_str}</td><td class='mono'>{esc(p.get('note', ''))}</td><td class='price'>${p['priceMonthly']:.0f}</td><td class='num mono'>${p['priceAnnual']:.0f}</td></tr>"
            )
        return "\n".join(rows_out)

    other_pairs: list[tuple[str, str, str]] = []
    for p1, p2 in itertools.combinations(providers, 2):
        if {p1["id"], p2["id"]} == {a["id"], b["id"]}:
            continue
        if a["id"] in (p1["id"], p2["id"]) or b["id"] in (p1["id"], p2["id"]):
            other_pairs.append((f"{p1['name']} vs {p2['name']}", "Platform pricing comparison", f"/compare/{p1['id']}-vs-{p2['id']}/"))
        if len(other_pairs) >= 4:
            break
    guide_links = [
        (tr["name"], f"{tr['subscribers']:,} subs · {tr['category']}", f"/cost/{tr['slug']}/")
        for tr in tiers[:2]
    ]

    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <a href="/#comparisons">Comparisons</a>
        <span>/</span>
        <span>{esc(a['name'])} vs {esc(b['name'])}</span>
      </nav>
      <div class="kicker">Head-to-Head Comparison &middot; Updated {esc(last_verified)}</div>
      <h1>{esc(a['name'])} vs {esc(b['name'])} Pricing (2026)</h1>
      <p>Side-by-side comparison of subscriber tiers, hidden billing traps, transaction fees, and course hosting. At 10,000 subscribers, <strong>{esc(cheaper_10k)}</strong> delivers the lower base monthly price.</p>
      <div class="compare-verdict">
        <div class="cv-card{' winner' if (cost_a10 or 999999) <= (cost_b10 or 999999) else ''}">
          <div>
            <div class="cv-head"><strong>{esc(a['name'])}{' <span class="tag tag-best">Cheaper @ 10k</span>' if (cost_a10 or 999999) <= (cost_b10 or 999999) else ''}</strong><span class="cv-price">{esc(fmt_price(cost_a10))}</span></div>
            <div class="cv-meta">10k subs base &middot; {fee_a_pct:.1f}% sales fee</div>
          </div>
          <a class="{'btn-primary' if (cost_a10 or 999999) <= (cost_b10 or 999999) else 'btn-secondary'}" href="/go/{esc(a['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_a['ctaLabel'])}</a>
        </div>
        <div class="cv-card{' winner' if (cost_b10 or 999999) < (cost_a10 or 999999) else ''}">
          <div>
            <div class="cv-head"><strong>{esc(b['name'])}{' <span class="tag tag-best">Cheaper @ 10k</span>' if (cost_b10 or 999999) < (cost_a10 or 999999) else ''}</strong><span class="cv-price">{esc(fmt_price(cost_b10))}</span></div>
            <div class="cv-meta">10k subs base &middot; {fee_b_pct:.1f}% sales fee</div>
          </div>
          <a class="{'btn-primary' if (cost_b10 or 999999) < (cost_a10 or 999999) else 'btn-secondary'}" href="/go/{esc(b['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_b['ctaLabel'])}</a>
        </div>
      </div>
      <div class="stat-strip">
        <div class="stat-cell"><span class="stat-label">At 1,000 Subs</span><span class="stat-val">{esc(winner_label(cost_a1, cost_b1))}</span></div>
        <div class="stat-cell"><span class="stat-label">At 10,000 Subs</span><span class="stat-val">{esc(winner_label(cost_a10, cost_b10))}</span></div>
        <div class="stat-cell"><span class="stat-label">At 50,000 Subs</span><span class="stat-val">{esc(winner_label(cost_a50, cost_b50))}</span></div>
      </div>
      <div class="hero-actions">
        <a class="btn-secondary" href="/?subs=10000&amp;sales=1000&amp;courses=0#calculator">Test your exact list size in Calculator &rarr;</a>
      </div>
    </section>

    <section class="section">
      <div class="table-wrap" style="margin-bottom:20px;">
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>{esc(a['name'])}</th>
              <th>{esc(b['name'])}</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Category</strong></td><td>{esc(a['category'])}</td><td>{esc(b['category'])}</td></tr>
            <tr><td><strong>Best For</strong></td><td>{esc(a['bestFor'])}</td><td>{esc(b['bestFor'])}</td></tr>
            <tr><td><strong>Billing Model</strong></td><td>{esc(a['billingModel'])}</td><td>{esc(b['billingModel'])}</td></tr>
            <tr><td><strong>Billing Trap / Watch-Out</strong></td><td>{esc(a.get('billingTrap', 'None noted'))}</td><td>{esc(b.get('billingTrap', 'None noted'))}</td></tr>
            <tr><td><strong>Digital Product / Sub Fee</strong></td><td class="mono">{fee_a_pct:.1f}%</td><td class="mono">{fee_b_pct:.1f}%</td></tr>
            <tr><td><strong>Native Courses</strong></td><td>{'Yes' if a.get('includesCourses') else 'No'}</td><td>{'Yes' if b.get('includesCourses') else 'No'}</td></tr>
            <tr><td><strong>1,000 Subscribers</strong></td><td class="mono">{fmt_price(cost_a1)}</td><td class="mono">{fmt_price(cost_b1)}</td></tr>
            <tr><td><strong>10,000 Subscribers</strong></td><td class="mono"><strong>{fmt_price(cost_a10)}</strong></td><td class="mono"><strong>{fmt_price(cost_b10)}</strong></td></tr>
            <tr><td><strong>50,000 Subscribers</strong></td><td class="mono">{fmt_price(cost_a50)}</td><td class="mono">{fmt_price(cost_b50)}</td></tr>
            <tr>
              <td><strong>Official Plans</strong></td>
              <td><a class="btn-row" href="/go/{esc(a['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_a['ctaLabel'])}</a></td>
              <td><a class="btn-row" href="/go/{esc(b['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_b['ctaLabel'])}</a></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="two-col">
        <div class="card">
          <h2 class="section-title" style="margin-bottom:12px;">{esc(a['name'])} Tiers</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th class="num">Max Subs</th><th>Note</th><th class="price">Monthly</th><th class="num">Annual</th></tr></thead>
              <tbody>{plan_rows(a)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.9rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in a['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.9rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in a['cons'])}</ul>
        </div>
        <div class="card">
          <h2 class="section-title" style="margin-bottom:12px;">{esc(b['name'])} Tiers</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th class="num">Max Subs</th><th>Note</th><th class="price">Monthly</th><th class="num">Annual</th></tr></thead>
              <tbody>{plan_rows(b)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.9rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in b['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.9rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in b['cons'])}</ul>
        </div>
      </div>

      {render_faq_section(faqs)}
      {render_related_section("Related Comparisons & Tier Guides", other_pairs + guide_links)}

      <p class="disclosure-note">
        <strong>Affiliate Disclosure:</strong> Some outbound links earn a commission at zero extra cost to you. <a href="/disclosure/">Read full disclosure</a>.
      </p>
    </section>
    """
    extra = breadcrumb_schema([("Calculator", "/"), ("Comparisons", "/#comparisons"), (f"{a['name']} vs {b['name']}", f"/compare/{a['id']}-vs-{b['id']}/")]) + faq_schema_block(faqs)
    return render_layout(
        title=f"{a['name']} vs {b['name']} Pricing (2026): 10k Subs",
        description=f"{a['name']} ({fmt_price(cost_a10)}, {fee_a_pct:.1f}% fee) vs {b['name']} ({fmt_price(cost_b10)}, {fee_b_pct:.1f}% fee) at 1k–50k subs. Winner: {cheaper_10k}.",
        canonical_path=f"/compare/{a['id']}-vs-{b['id']}/",
        body_html=body,
        last_verified=last_verified,
        extra_head=extra,
    )


def build_updates_page(changelog: dict[str, Any], last_verified: str) -> str:
    items = "\n".join(
        f"""<div class="timeline-item">
          <div class="timeline-meta">{esc(e['date'])} &middot; {esc(e['type'].upper())}</div>
          <h2>{esc(e['title'])}</h2>
          <p>{esc(e['details'])}</p>
        </div>"""
        for e in changelog.get("entries", [])
    )
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Updates</span>
      </nav>
      <h1>Automated Pricing Verification Changelog</h1>
      <p>Official creator platform pricing pages are checked regularly; changes are logged below.</p>
    </section>
    <section class="section">
      <div class="timeline">{items}</div>
    </section>
    """
    return render_layout(
        title=f"Pricing Changelog — {SITE_NAME}",
        description=f"Automated log of email marketing and creator platform pricing updates tracked by {SITE_NAME}.",
        canonical_path="/updates/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Updates", "/updates/")]),
    )


def build_disclosure_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Affiliate Disclosure</span>
      </nav>
      <h1>Affiliate Disclosure &amp; Editorial Independence</h1>
    </section>
    <section class="section">
      <div class="prose">
        <p><strong>{SITE_NAME}</strong> is an independent, free cost calculator funded through affiliate partnerships. In accordance with U.S. FTC 16 CFR Part 255 guidelines:</p>
        <ul>
          <li>Some outbound links to email and creator platforms are affiliate or referral links. If you subscribe through our links, we may earn a recurring commission at <strong>zero extra cost to you</strong>.</li>
          <li>All outbound provider links carry <code>rel="nofollow sponsored noopener noreferrer"</code>.</li>
          <li><strong>No pay-to-rank:</strong> Tables are sorted strictly by total all-in monthly cost (subscription + platform transaction fees). We intentionally include legacy benchmarks (such as Mailchimp) so comparisons remain honest and complete.</li>
          <li><strong>Pricing accuracy:</strong> Subscriber brackets and promotional discounts change frequently. Always confirm final terms on the provider's official checkout page.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"Affiliate Disclosure — {SITE_NAME}",
        description=f"FTC-compliant affiliate disclosure and editorial independence policy for {SITE_NAME}.",
        canonical_path="/disclosure/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Affiliate Disclosure", "/disclosure/")]),
    )


def build_about_page(last_verified: str, provider_count: int) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>About &amp; Methodology</span>
      </nav>
      <h1>About {SITE_NAME} &amp; Pricing Methodology</h1>
      <p>How we model all-in creator software costs across {provider_count} email, newsletter, and course platforms without pay-to-rank bias.</p>
    </section>
    <section class="section">
      <div class="prose">
        <h2>Why We Built This Index</h2>
        <p>Most email marketing comparison posts quote entry-level "$9/mo" teaser rates while hiding what actually happens at 5,000, 10,000, or 50,000 subscribers&mdash;or how a 3.5% to 10% platform commerce cut quietly exceeds the software subscription itself. <strong>{SITE_NAME}</strong> is an independent, static pricing index built to make those curves transparent in seconds.</p>

        <h2>All-In Monthly Cost Formula</h2>
        <p>Every platform row in the calculator and tier guides is computed deterministically using:</p>
        <ul>
          <li><strong>All-In Monthly Cost</strong> = <code>Lowest Qualifying Base Plan</code> + <code>(Monthly Sales &times; Platform Transaction Fee %)</code>.</li>
          <li><strong>Qualifying Plan Filter:</strong> A plan only qualifies if its subscriber cap is &ge; your active subscriber count and its course limit is &ge; your hosted course count.</li>
          <li><strong>Volume-Based Normalization (Brevo):</strong> For email-volume platforms that charge per email sent rather than per stored contact, we map subscriber counts assuming a standard weekly newsletter cadence (~4 emails per subscriber per month).</li>
          <li><strong>Stripe / PayPal Processing:</strong> Standard payment processor fees (~2.9% + $0.30) apply across all platforms and are excluded so platform-specific markups (0% vs 3.5% vs 10%) stand out cleanly.</li>
        </ul>

        <h2>Verification &amp; Editorial Independence</h2>
        <ul>
          <li><strong>Regular Pricing Checks:</strong> Official public pricing pages are monitored for tier changes and logged on the <a href="/updates/">Changelog</a>.</li>
          <li><strong>Strict Cost Ordering:</strong> Rankings are sorted strictly by total all-in monthly cost. We include non-affiliate editorial benchmarks (such as Mailchimp, Substack, and GetResponse) so comparisons remain complete and honest.</li>
          <li><strong>Spot an Outdated Tier?</strong> Reach out via our <a href="/contact/">Contact &amp; Corrections</a> page and we will audit and update the bracket.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"About & Methodology — {SITE_NAME}",
        description=f"Independent pricing methodology, volume normalization rules, and editorial standards behind {SITE_NAME}.",
        canonical_path="/about/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("About & Methodology", "/about/")]),
    )


def build_contact_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Contact</span>
      </nav>
      <h1>Contact &amp; Pricing Corrections</h1>
      <p>Report a pricing bracket change, request a new creator platform, or inquire about affiliate partnerships.</p>
    </section>
    <section class="section">
      <div class="prose">
        <h2>Pricing Updates &amp; Bug Reports</h2>
        <p>Creator platforms frequently adjust subscriber caps, annual discount rates, and commerce fees. If you spot a discrepancy on any tier guide or comparison page, please include:</p>
        <ul>
          <li>The platform name and specific plan tier (e.g., 10,000 subscribers, monthly vs. annual).</li>
          <li>A link to the official public pricing page or announcement.</li>
        </ul>
        <h2>How to Reach Us</h2>
        <ul>
          <li><strong>Email:</strong> <a href="mailto:tan.vincentchristian@gmail.com">tan.vincentchristian@gmail.com</a> (Pricing corrections, platform additions, and SaaS partnership inquiries).</li>
          <li><strong>Response Window:</strong> Pricing corrections are typically verified and published within 48 hours and logged on the <a href="/updates/">Updates Changelog</a>.</li>
          <li><strong>Editorial Policy:</strong> We do not accept paid placements, sponsored rankings, or link exchanges. Read our full <a href="/disclosure/">Affiliate Disclosure</a>.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"Contact & Corrections — {SITE_NAME}",
        description=f"Contact {SITE_NAME} for pricing bracket corrections, platform requests, or SaaS affiliate partnerships.",
        canonical_path="/contact/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Contact", "/contact/")]),
    )


def build_privacy_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Privacy Policy</span>
      </nav>
      <h1>Privacy Policy</h1>
    </section>
    <section class="section">
      <div class="prose">
        <p><strong>{SITE_NAME}</strong> is a static website built for maximum privacy:</p>
        <ul>
          <li><strong>No accounts or forms:</strong> We never collect emails, names, or payment information.</li>
          <li><strong>Zero tracking cookies:</strong> No tracking or advertising cookies are used.</li>
          <li><strong>Cookieless aggregate analytics:</strong> We use Cloudflare Web Analytics solely to count aggregate pageviews without cross-site tracking.</li>
          <li><strong>Third-party links:</strong> Clicking an outbound provider link subjects you to that provider's privacy policy.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"Privacy Policy — {SITE_NAME}",
        description=f"Zero-cookie, zero-PII privacy policy for {SITE_NAME}.",
        canonical_path="/privacy/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Privacy Policy", "/privacy/")]),
    )


def build_404_page(last_verified: str) -> str:
    body = """
    <section class="error-page">
      <div class="kicker">404 &middot; Page Not Found</div>
      <h1>That pricing tier or comparison moved</h1>
      <p>Use the interactive calculator to compare subscriber brackets and commerce fees across all 9 creator platforms.</p>
      <div class="hero-actions">
        <a class="btn-primary" style="width:auto;" href="/#calculator">Open Calculator</a>
        <a class="btn-secondary" href="/#tiers">Subscriber Tiers</a>
        <a class="btn-secondary" href="/#comparisons">Comparisons</a>
      </div>
    </section>
    """
    return render_layout(
        title=f"Page Not Found — {SITE_NAME}",
        description=f"The requested page could not be found on {SITE_NAME}.",
        canonical_path="/404.html",
        body_html=body,
        last_verified=last_verified,
        extra_head='<meta name="robots" content="noindex" />',
    )


def write_page(rel_path: str, content: str) -> None:
    target = DIST_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main() -> int:
    providers_data, tiers_data, affiliates, changelog = load_data()
    providers = providers_data["providers"]
    tiers = tiers_data["tiers"]
    last_verified = providers_data["lastVerified"]

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")

    urls: list[str] = ["/"]
    write_page("index.html", build_index(providers_data, tiers_data, affiliates, changelog))

    for t in tiers:
        path = f"/cost/{t['slug']}/"
        urls.append(path)
        write_page(f"cost/{t['slug']}/index.html", build_tier_page(t, tiers, providers, affiliates, last_verified))

    for a, b in itertools.combinations(providers, 2):
        path = f"/compare/{a['id']}-vs-{b['id']}/"
        urls.append(path)
        write_page(f"compare/{a['id']}-vs-{b['id']}/index.html", build_compare_page(a, b, providers, tiers, affiliates, last_verified))

    for static_path, builder in [
        ("/about/", build_about_page(last_verified, len(providers))),
        ("/contact/", build_contact_page(last_verified)),
        ("/updates/", build_updates_page(changelog, last_verified)),
        ("/disclosure/", build_disclosure_page(last_verified)),
        ("/privacy/", build_privacy_page(last_verified)),
    ]:
        urls.append(static_path)
        write_page(f"{static_path.strip('/')}/index.html", builder)

    write_page("404.html", build_404_page(last_verified))

    sitemap_items = "\n".join(
        f"  <url><loc>{esc(SITE_URL + u)}</loc><lastmod>{esc(last_verified)}</lastmod></url>"
        for u in urls
    )
    write_page(
        "sitemap.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
    )
    write_page("025dd537fd5b2146a26c76c8871eb854.txt", "025dd537fd5b2146a26c76c8871eb854")
    write_page("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    write_page(
        "_headers",
        """/*
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
/assets/*
  Cache-Control: public, max-age=86400
/go/*
  X-Robots-Tag: noindex, nofollow
""",
    )
    redirect_lines = [
        f"/go/{k} {v['url']} 302"
        for k, v in affiliates.items()
        if not k.startswith("_") and isinstance(v, dict) and v.get("url")
    ]
    if redirect_lines:
        write_page("_redirects", "\n".join(redirect_lines) + "\n")

    print(f"Built {len(urls)} pages into {DIST_DIR} (SITE_URL={SITE_URL})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
