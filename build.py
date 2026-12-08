#!/usr/bin/env python3
"""
Zero-dependency Static Site Generator for CreatorStackCost.
Builds clean static HTML, sitemap.xml, robots.txt, and Cloudflare _headers into dist/.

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

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"

SITE_NAME = "CreatorStackCost"
SITE_URL = os.environ.get("SITE_URL", "https://creator-stack-cost.pages.dev").rstrip("/")
GOOGLE_SITE_VERIFICATION = os.environ.get(
    "GOOGLE_SITE_VERIFICATION", "aP_2zYNYJBff1dwqJyeQqQfZZq56hZFyhSS7xeX3CPY"
).strip()


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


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
    gsc_meta = (
        f'<meta name="google-site-verification" content="{esc(GOOGLE_SITE_VERIFICATION)}" />'
        if GOOGLE_SITE_VERIFICATION
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(canonical)}" />
  {gsc_meta}
  <link rel="stylesheet" href="/assets/styles.css" />
  {extra_head}
</head>
<body>
  <div class="disclosure-bar">
    <div class="container">
      <strong>Affiliate Disclosure:</strong> Some outbound links on {SITE_NAME} are affiliate links—if you sign up, we may earn a commission at zero extra cost to you. Rankings are sorted strictly by total all-in monthly cost. <a href="/disclosure/">Read full disclosure</a>.
    </div>
  </div>
  <header class="site-header">
    <div class="container nav-row">
      <a class="brand" href="/"><span class="brand-dot"></span>{SITE_NAME}</a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/#calculator">Calculator</a>
        <a href="/#tiers">Subscriber Tiers</a>
        <a href="/#comparisons">Comparisons</a>
        <a href="/updates/">Live Updates</a>
        <a href="/disclosure/">Disclosure</a>
      </nav>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container footer-row">
      <div>
        <strong>{SITE_NAME}</strong> &middot; Independent Creator Email, Newsletter &amp; Course Cost Index &middot; Last verified: <span class="mono">{esc(last_verified)}</span><br />
        Prices and transaction fees are informational; always verify final billing terms on the provider's official checkout page.
      </div>
      <div class="footer-links">
        <a href="/updates/">Changelog</a>
        <a href="/disclosure/">Affiliate Disclosure</a>
        <a href="/privacy/">Privacy (No Cookies)</a>
        <a href="/sitemap.xml">Sitemap</a>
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
    )

    tier_cards = "\n".join(
        f"""<a class="link-card" href="/cost/{esc(t['slug'])}/">
          <div>
            <h3>{esc(t['name'])}</h3>
            <p>{esc(t['summary'])}</p>
          </div>
          <div class="link-meta">{t['subscribers']:,} subs &middot; {esc(t['category'])}</div>
        </a>"""
        for t in tiers
    )

    pairs = list(itertools.combinations(providers, 2))
    compare_cards = "\n".join(
        f"""<a class="link-card" href="/compare/{esc(a['id'])}-vs-{esc(b['id'])}/">
          <div>
            <h3>{esc(a['name'])} vs {esc(b['name'])}</h3>
            <p>{esc(a['bestFor'])} vs {esc(b['bestFor'])}.</p>
          </div>
          <div class="link-meta">From ${min(p['priceMonthly'] for p in a['plans']):.0f}/mo vs ${min(p['priceMonthly'] for p in b['plans']):.0f}/mo</div>
        </a>"""
        for a, b in pairs[:12]
    )

    recent_updates = "\n".join(
        f"<li><span class='mono'>{esc(e['date'])}</span> &mdash; <strong>{esc(e['title'])}</strong>: {esc(e['details'])}</li>"
        for e in changelog.get("entries", [])[:5]
    )

    schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"{SITE_NAME} Email, Newsletter & Course Migration Calculator",
            "url": f"{SITE_URL}/",
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
    )

    body = f"""
    <section class="hero">
      <div class="eyebrow">&#9679; Verified 2026 Subscriber Curves &middot; {esc(last_verified)}</div>
      <h1>Stop Overpaying for Email Subscribers &amp; Hidden Creator Fees</h1>
      <p>Slide your subscriber count, digital product sales, and courses to compare true all-in monthly costs across <strong>Systeme.io, Kit (ConvertKit), Beehiiv, MailerLite, GetResponse, Mailchimp, and Kajabi</strong>.</p>
      <div class="meta-pills">
        <span class="pill">Platforms: <strong>{len(providers)}</strong></span>
        <span class="pill">Tier Guides: <strong>{len(tiers)}</strong></span>
        <span class="pill">Comparisons: <strong>{len(pairs)}</strong></span>
        <span class="pill">Zero Cookies</span>
      </div>
    </section>

    <section class="section" id="calculator">
      <div class="card calc-grid">
        <div>
          <h2 class="section-title" style="margin-bottom:4px;">1. Pick a Subscriber Milestone or Dial In Your Stack</h2>
          <div class="section-sub">Click a preset to see instant annual migration savings—including hidden digital-product transaction fees.</div>
          <div class="chip-grid" id="tier-chips"></div>
        </div>
        <div class="controls-row">
          <div class="control">
            <label for="min-subs">Active Subscribers <span id="subs-val">10,000 subs</span></label>
            <input id="min-subs" type="range" min="1000" max="100000" step="1000" value="10000" />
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
            <select id="billing-cycle">
              <option value="monthly">Monthly Billing</option>
              <option value="annual">Annual Billing (Discounted)</option>
            </select>
          </div>
        </div>
      </div>

      <div class="savings-banner" id="savings-banner">Calculating migration savings...</div>
      <div class="verdict-grid" id="verdict-cards"></div>

      <div class="section-header" style="margin-top:8px;">
        <h2 class="section-title">Full All-In Cost Matrix</h2>
        <span class="section-sub">Sorted strictly by lowest total monthly cost (Base Plan + Commerce Fees)</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Platform</th>
              <th>Plan</th>
              <th>Sub Cap</th>
              <th>Base Plan</th>
              <th>Sales Fee</th>
              <th>All-In Cost</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="results-body"></tbody>
        </table>
      </div>
    </section>

    <section class="section" id="tiers">
      <div class="section-header">
        <h2 class="section-title">Subscriber Tier &amp; Migration Cost Guides</h2>
        <span class="section-sub">Pre-calculated pricing from 1,000 to 100,000 subscribers</span>
      </div>
      <div class="grid-cards">{tier_cards}</div>
    </section>

    <section class="section" id="comparisons">
      <div class="section-header">
        <h2 class="section-title">Head-to-Head Platform Comparisons</h2>
        <span class="section-sub">Transparent subscriber curves, 0%-fee commerce &amp; course limits</span>
      </div>
      <div class="grid-cards">{compare_cards}</div>
    </section>

    <section class="section">
      <div class="card">
        <h2 class="section-title">Latest Automated Pricing Checks</h2>
        <ul style="margin:0;padding-left:18px;color:var(--muted);">{recent_updates}</ul>
        <p style="margin:12px 0 0;"><a href="/updates/">View full changelog &rarr;</a></p>
      </div>
    </section>

    <script id="catalog-data" type="application/json">{catalog_json}</script>
    """
    return render_layout(
        title=f"{SITE_NAME} — Creator Email, Newsletter & Course Pricing Calculator (Systeme.io, Kit, Beehiiv)",
        description="Compare true subscriber-tier pricing and hidden transaction fees across Systeme.io, Kit (ConvertKit), Beehiiv, MailerLite, GetResponse, Mailchimp, and Kajabi.",
        canonical_path="/",
        body_html=body,
        last_verified=last_verified,
        extra_head=f'<script type="application/ld+json">{schema}</script>',
    )


def build_tier_page(
    t: dict[str, Any],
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

    savings_html = ""
    if len(rows) >= 2 and rows[-1][0] > rows[0][0]:
        annual_save = round((rows[-1][0] - rows[0][0]) * 12)
        savings_html = f"""
        <div class="savings-banner">
          <div>
            <strong>Annual Migration Savings at {t['subscribers']:,} Subscribers</strong><br />
            <span style="font-size:0.86rem;color:var(--muted);">{esc(rows[-1][3]['name'])} (${rows[-1][0]:.0f}/mo) vs {esc(rows[0][3]['name'])} (${rows[0][0]:.0f}/mo).</span>
          </div>
          <div class="savings-amount">Save ~${annual_save:,}/year</div>
        </div>
        """

    tr_html = "\n".join(
        f"""<tr>
          <td>
            <div class="prov-cell">
              <span class="prov-badge" style="background:{esc(prov['accent'])}">{esc(prov['badge'])}</span>
              <div><strong>{esc(prov['name'])}</strong>{'<span class="tag tag-best">Lowest Cost</span>' if i == 0 else ('<span class="tag tag-easy">0% Fee</span>' if prov.get('txFeePct', 0) == 0 else '')}<div style="font-size:0.78rem;color:var(--muted)">{esc(prov['perk'])}</div></div>
            </div>
          </td>
          <td class="mono">{esc(plan['name'])}</td>
          <td class="mono">{'Unlimited' if plan['maxSubs'] >= 200000 else f"{plan['maxSubs']:,}"}</td>
          <td class="mono">${base:.0f}/mo</td>
          <td class="mono">{f"+${tx:.0f}" if tx > 0 else "0%"}</td>
          <td class="price">${total:.0f}/mo</td>
          <td><a class="cta-btn" href="{esc(aff['url'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff['ctaLabel'])}</a></td>
        </tr>"""
        for i, (total, base, tx, prov, plan, aff) in enumerate(rows)
    )

    body = f"""
    <section class="hero">
      <p style="margin:0 0 10px;"><a href="/">&larr; Back to CreatorStackCost Calculator</a></p>
      <div class="eyebrow">Verified {esc(last_verified)} &middot; {esc(t['category'])}</div>
      <h1>{esc(t['name'])} (2026)</h1>
      <p>{esc(t['summary'])}</p>
      <div class="meta-pills">
        <span class="pill">Subscribers: <strong>{t['subscribers']:,}</strong></span>
        <span class="pill">Monthly Sales: <strong>${t['monthlySales']:,}</strong></span>
        <span class="pill">Courses: <strong>{esc(t['courses'])}</strong></span>
      </div>
    </section>

    <section class="section">
      {savings_html}
      <div class="card" style="margin-bottom:22px;">
        <h2 class="section-title" style="margin-bottom:8px;">Pricing Curve Notes &amp; Migration Tip</h2>
        <p style="margin:0 0 10px;color:var(--muted);">{esc(t['sizingNotes'])}</p>
        <p style="margin:0;color:#6ee7b7;font-size:0.9rem;"><strong>Migration Tip:</strong> {esc(t['migrationTip'])}</p>
      </div>

      <h2 class="section-title">Best Qualifying Platforms</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Platform</th>
              <th>Plan</th>
              <th>Sub Cap</th>
              <th>Base Plan</th>
              <th>Sales Fee</th>
              <th>All-In Cost</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>{tr_html}</tbody>
        </table>
      </div>
    </section>
    """
    return render_layout(
        title=f"{t['name']} (2026) — {SITE_NAME}",
        description=t["summary"],
        canonical_path=f"/cost/{t['slug']}/",
        body_html=body,
        last_verified=last_verified,
    )


def build_compare_page(
    a: dict[str, Any],
    b: dict[str, Any],
    affiliates: dict[str, Any],
    last_verified: str,
) -> str:
    aff_a = affiliates.get(a["id"], {"url": "#", "ctaLabel": f"Visit {a['name']} →"})
    aff_b = affiliates.get(b["id"], {"url": "#", "ctaLabel": f"Visit {b['name']} →"})

    res_a10 = cheapest_plan_for(a, 10000, 0, 0, "All")
    res_b10 = cheapest_plan_for(b, 10000, 0, 0, "All")
    cost_a10 = res_a10[3] if res_a10 else 0.0
    cost_b10 = res_b10[3] if res_b10 else 0.0
    cheaper_10k = a["name"] if cost_a10 <= cost_b10 else b["name"]

    def plan_rows(prov: dict[str, Any]) -> str:
        rows_out = []
        for p in prov["plans"]:
            cap_str = "Unlimited" if p["maxSubs"] >= 200000 else f"{p['maxSubs']:,}"
            rows_out.append(
                f"<tr><td class='mono'>{esc(p['name'])}</td><td class='mono'>{cap_str}</td><td class='mono'>{esc(p.get('note', ''))}</td><td class='price'>${p['priceMonthly']:.0f}</td><td class='mono'>${p['priceAnnual']:.0f}</td></tr>"
            )
        return "\n".join(rows_out)

    body = f"""
    <section class="hero">
      <p style="margin:0 0 10px;"><a href="/">&larr; Back to CreatorStackCost Calculator</a></p>
      <div class="eyebrow">Head-to-Head Comparison &middot; Verified {esc(last_verified)}</div>
      <h1>{esc(a['name'])} vs {esc(b['name'])} Pricing (2026)</h1>
      <p>Side-by-side comparison of subscriber tiers, transaction fees, and course hosting. At 10,000 subscribers, <strong>{esc(cheaper_10k)}</strong> delivers the lower base monthly price.</p>
    </section>

    <section class="section">
      <div class="table-wrap" style="margin-bottom:22px;">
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
            <tr><td><strong>Digital Product Fee</strong></td><td class="mono">{(a.get('txFeePct', 0) * 100):.1f}%</td><td class="mono">{(b.get('txFeePct', 0) * 100):.1f}%</td></tr>
            <tr><td><strong>Native Courses</strong></td><td>{'Yes' if a.get('includesCourses') else 'No'}</td><td>{'Yes' if b.get('includesCourses') else 'No'}</td></tr>
            <tr><td><strong>10,000 Subscribers</strong></td><td class="price">${cost_a10:.0f}/mo</td><td class="price">${cost_b10:.0f}/mo</td></tr>
            <tr>
              <td><strong>Official Plans</strong></td>
              <td><a class="cta-btn" href="{esc(aff_a['url'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_a['ctaLabel'])}</a></td>
              <td><a class="cta-btn" href="{esc(aff_b['url'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_b['ctaLabel'])}</a></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="two-col">
        <div class="card">
          <h2 class="section-title">{esc(a['name'])} Tiers</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th>Max Subs</th><th>Note</th><th>Monthly</th><th>Annual</th></tr></thead>
              <tbody>{plan_rows(a)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.95rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in a['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.95rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in a['cons'])}</ul>
        </div>
        <div class="card">
          <h2 class="section-title">{esc(b['name'])} Tiers</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th>Max Subs</th><th>Note</th><th>Monthly</th><th>Annual</th></tr></thead>
              <tbody>{plan_rows(b)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.95rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in b['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.95rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in b['cons'])}</ul>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=f"{a['name']} vs {b['name']} Pricing & Fees (2026) — {SITE_NAME}",
        description=f"Compare {a['name']} (${cost_a10:.0f}/mo at 10k subs) vs {b['name']} (${cost_b10:.0f}/mo at 10k subs) across subscriber curves, transaction fees, and courses.",
        canonical_path=f"/compare/{a['id']}-vs-{b['id']}/",
        body_html=body,
        last_verified=last_verified,
    )


def build_updates_page(changelog: dict[str, Any], last_verified: str) -> str:
    items = "\n".join(
        f"""<div class="card" style="margin-bottom:12px;">
          <div class="mono" style="font-size:0.78rem;color:#a5b4fc;">{esc(e['date'])} &middot; {esc(e['type'].upper())}</div>
          <h2 style="margin:4px 0 6px;font-size:1.05rem;">{esc(e['title'])}</h2>
          <p style="margin:0;color:var(--muted);font-size:0.9rem;">{esc(e['details'])}</p>
        </div>"""
        for e in changelog.get("entries", [])
    )
    body = f"""
    <section class="hero">
      <p style="margin:0 0 8px;"><a href="/">&larr; Back to CreatorStackCost Calculator</a></p>
      <h1>Automated Pricing Verification Changelog</h1>
      <p>Our scheduled daily sync job checks official creator platform pricing pages and logs verified updates below.</p>
    </section>
    <section class="section">{items}</section>
    """
    return render_layout(
        title=f"Live Updates & Pricing Changelog — {SITE_NAME}",
        description=f"Automated log of email marketing and creator platform pricing updates tracked by {SITE_NAME}.",
        canonical_path="/updates/",
        body_html=body,
        last_verified=last_verified,
    )


def build_disclosure_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <p style="margin:0 0 8px;"><a href="/">&larr; Back to CreatorStackCost Calculator</a></p>
      <h1>Affiliate Disclosure &amp; Editorial Independence</h1>
    </section>
    <section class="section">
      <div class="prose-card">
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
    )


def build_privacy_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <p style="margin:0 0 8px;"><a href="/">&larr; Back to CreatorStackCost Calculator</a></p>
      <h1>Privacy Policy (Zero Cookies, Zero PII)</h1>
    </section>
    <section class="section">
      <div class="prose-card">
        <p><strong>{SITE_NAME}</strong> is a static website built for maximum privacy:</p>
        <ul>
          <li><strong>No accounts or forms:</strong> We never collect emails, names, or payment information.</li>
          <li><strong>Zero tracking cookies:</strong> All subscriber and revenue fee math runs 100% locally in your browser with zero advertising cookies.</li>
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
        write_page(f"cost/{t['slug']}/index.html", build_tier_page(t, providers, affiliates, last_verified))

    for a, b in itertools.combinations(providers, 2):
        path = f"/compare/{a['id']}-vs-{b['id']}/"
        urls.append(path)
        write_page(f"compare/{a['id']}-vs-{b['id']}/index.html", build_compare_page(a, b, affiliates, last_verified))

    for static_path, builder in [
        ("/updates/", build_updates_page(changelog, last_verified)),
        ("/disclosure/", build_disclosure_page(last_verified)),
        ("/privacy/", build_privacy_page(last_verified)),
    ]:
        urls.append(static_path)
        write_page(f"{static_path.strip('/')}/index.html", builder)

    sitemap_items = "\n".join(
        f"  <url><loc>{esc(SITE_URL + u)}</loc><lastmod>{esc(last_verified)}</lastmod></url>"
        for u in urls
    )
    write_page(
        "sitemap.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
    )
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
""",
    )

    print(f"Built {len(urls)} pages into {DIST_DIR} (SITE_URL={SITE_URL})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
