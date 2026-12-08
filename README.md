# CreatorStackCost — $0 Hands-Free Email, Newsletter & Course Migration Calculator

Static, zero-dependency cost calculator comparing **Systeme.io, Kit (ConvertKit), Beehiiv, MailerLite, GetResponse, Mailchimp, and Kajabi** across subscriber curves and hidden transaction fees.

## 1. Deploy Free on Cloudflare Pages (5 Minutes)
1. Push this repo to a public GitHub repository (`creator-stack-cost`):
   ```powershell
   git remote add origin https://github.com/<your-username>/creator-stack-cost.git
   git push -u origin main
   ```
2. In [Cloudflare Dashboard](https://dash.cloudflare.com/) → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**:
   - **Build command**: `python3 build.py`
   - **Build output directory**: `dist`
   - **Optional env var**: `SITE_URL=https://creator-stack-cost.pages.dev`
   - **Optional env var**: `GOOGLE_SITE_VERIFICATION=<your-gsc-token>`
3. Enable **Cloudflare Web Analytics** (free, cookieless) and submit `https://creator-stack-cost.pages.dev/sitemap.xml` in Google Search Console.

## 2. Wire Recurring Affiliate Links (1 File)
Update `data/affiliates.json` (set `"isAffiliate": true`) after joining:
- **Systeme.io** (60% **lifetime** recurring, instant approval): `https://systeme.io/affiliate-program`
- **Kit (ConvertKit)** (50% recurring 12 mo): `https://kit.com/affiliate`
- **Beehiiv** (50% recurring 12 mo): `https://www.beehiiv.com/partners`
- **GetResponse** (33%–60% recurring): `https://www.getresponse.com/affiliate-programs`
- **MailerLite** (30% recurring): `https://www.mailerlite.com/affiliate`
