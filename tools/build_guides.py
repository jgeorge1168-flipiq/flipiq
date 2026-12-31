#!/usr/bin/env python3
"""Generate the guide pages for reflipiq.com. Usage: guides.py <repo dir>"""
import json, sys, os

REPO = sys.argv[1]
TODAY_ISO = '2026-11-30'
TODAY_TXT = 'November 30, 2026'

# ── The one worked example used across all three guides ─────────────────────
EX = dict(purchase=180000, rehab=45000, arv=290000, months=6, ltv=0.80, rate=11.0, points=2.0,
          buy_close_pct=2.5, sell_pct=7.0, carry_month=600)
EX['loan'] = round(EX['purchase'] * EX['ltv'])
EX['down'] = EX['purchase'] - EX['loan']
EX['pay'] = round(EX['loan'] * EX['rate'] / 100 / 12)
EX['interest'] = EX['pay'] * EX['months']
EX['points_cost'] = round(EX['loan'] * EX['points'] / 100)
EX['buy_close'] = round(EX['purchase'] * EX['buy_close_pct'] / 100)
EX['sell_cost'] = round(EX['arv'] * EX['sell_pct'] / 100)
EX['carry'] = EX['carry_month'] * EX['months']
EX['gross'] = EX['arv'] - EX['purchase']
EX['gross_roi'] = EX['gross'] / EX['purchase'] * 100
EX['costs_beyond_price'] = (EX['rehab'] + EX['buy_close'] + EX['sell_cost'] + EX['interest']
                            + EX['points_cost'] + EX['carry'])
EX['total_cost'] = EX['purchase'] + EX['costs_beyond_price']
EX['net'] = EX['arv'] - EX['total_cost']
EX['cash_in'] = (EX['down'] + EX['rehab'] + EX['buy_close'] + EX['points_cost']
                 + EX['interest'] + EX['carry'])
EX['cash_roi'] = EX['net'] / EX['cash_in'] * 100
EX['finance_total'] = EX['interest'] + EX['points_cost']

def usd(n): return '${:,.0f}'.format(n)
def pct(n, d=1): return ('{:.%df}%%' % d).format(n)

ANALYZE_EX = ('/analyze?src=calc&from={from_}&p=%d&v=%d&r-other=%d&m=%d&l=%d&r=%g&cb=%g&cs=%g&t=350&i=250&pts=%g'
              % (EX['purchase'], EX['arv'], EX['rehab'], EX['months'], EX['loan'], EX['rate'],
                 EX['buy_close_pct'], EX['sell_pct'], EX['points']))
assert EX['carry_month'] == 350 + 250
ANALYZER_NOTE = ''

SRC = {
    'attom': ('ATTOM, Q2 2026 U.S. Home Flipping Report (published October 1, 2026)',
              'https://www.attomdata.com/news/market-trends/flipping/home-flipping-profits-continue-gradual-two-year-decline/'),
    'angi': ('Angi, cost to renovate a house (2025 data)',
             'https://www.angi.com/articles/how-compare-remodeling-bids.htm'),
    'nerd': ('NerdWallet, cost to renovate a house',
             'https://www.nerdwallet.com/home-ownership/home-improvement/learn/cost-renovate-house'),
    'newsilver': ('New Silver, average interest rate on a hard money loan (August 12, 2026)',
                  'https://newsilver.com/the-lender/what-is-the-average-interest-rate-on-a-hard-money-loan/'),
    'redfin': ('Redfin, closing costs for sellers',
               'https://www.redfin.com/blog/closing-costs/'),
    'opendoor': ('Opendoor, how much it costs to sell a house (updated April 20, 2026)',
                 'https://www.opendoor.com/articles/heres-how-much-it-costs-to-sell-a-house'),
    'pub334': ('IRS Publication 334, Tax Guide for Small Business (real estate dealer definition; self-employment tax)',
               'https://www.irs.gov/publications/p334'),
    'tc409': ('IRS Topic no. 409, Capital gains and losses',
              'https://www.irs.gov/taxtopics/tc409'),
    'pub544': ('IRS Publication 544, Sales and Other Dispositions of Assets',
               'https://www.irs.gov/pub/irs-pdf/p544.pdf'),
    'kiplinger': ('Kiplinger, IRS capital gains tax thresholds for 2026',
                  'https://www.kiplinger.com/taxes/irs-updates-capital-gains-tax-thresholds'),
    'trwage': ('Thomson Reuters, 2026 tax rates and inflation-adjusted amounts (Social Security wage base)',
               'https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/processing/tax-projection-wrksheets'),
    'illinois': ('University of Illinois Tax School, House Flipping: Business or Investment?',
                 'https://taxschool.illinois.edu/post/house-flipping-business-or-investment/'),
    'hrblock': ('H&R Block, Flipping houses and taxes',
                'https://www.hrblock.com/tax-center/income/real-estate/flipping-houses-taxes/'),
    'tamu': ('Texas Real Estate Research Center (Texas A&M), tax treatment of flipping: dealer vs. investor',
             'https://trerc.tamu.edu/wp-content/uploads/files/PDFs/Articles/2085.pdf'),
    'fannie': ('Fannie Mae Selling Guide B4-1.3-08, Comparable Sales',
               'https://selling-guide.fanniemae.com/sel/b4-1.3-08/comparable-sales'),
    'bankrate': ('Bankrate, closing costs for sellers',
                 'https://www.bankrate.com/mortgages/closing-costs-for-sellers'),
}
def cite(k): return '<a href="%s" target="_blank" rel="noopener nofollow">%s</a>' % (SRC[k][1], SRC[k][0].split(',')[0])

CSS = """
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    :root { --bg: #ffffff; --surface: #f8fafc; --border: #e2e8f0; --text: #0f172a; --muted: #475569; --accent: #1e3a5f; --accent-light: #1d4ed8; --green: #047857; }
    body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }
    a { color: var(--accent-light); text-decoration: none; }
    a:hover { text-decoration: underline; }
    nav { background: #ffffff; border-bottom: 1px solid var(--border); padding: 0 24px; display: flex; align-items: center; justify-content: space-between; height: 56px; position: sticky; top: 0; z-index: 50; }
    .nav-logo { font-size: 1.2rem; font-weight: 800; color: var(--text); letter-spacing: -0.5px; }
    .nav-logo span { color: var(--accent-light); }
    .nav-links { display: flex; gap: 24px; align-items: center; }
    .nav-links a { font-size: 0.875rem; color: var(--muted); font-weight: 500; }
    .nav-links a:hover { color: var(--text); text-decoration: none; }
    .nav-cta { background: var(--accent); color: #fff !important; padding: 7px 16px; border-radius: 6px; font-weight: 600 !important; }
    .nav-cta:hover { background: var(--accent-light); }
    @media (max-width: 640px) { .nav-links a:not(.nav-cta) { display: none; } }
    .hero { max-width: 800px; margin: 0 auto; padding: 56px 24px 24px; }
    .hero-badge { display: inline-block; background: rgba(37,99,235,0.15); color: var(--accent-light); border: 1px solid rgba(37,99,235,0.3); border-radius: 20px; padding: 4px 14px; font-size: 0.78rem; font-weight: 600; letter-spacing: 0.5px; text-transform: uppercase; margin-bottom: 18px; }
    .hero h1 { font-size: clamp(1.9rem, 5vw, 2.7rem); font-weight: 800; line-height: 1.15; letter-spacing: -1px; margin-bottom: 14px; }
    .hero p.lede { font-size: 1.08rem; color: #334155; }
    .hero p.meta { font-size: 0.82rem; color: var(--muted); margin-top: 14px; }
    .content { max-width: 800px; margin: 0 auto; padding: 0 24px 64px; }
    .content h2 { font-size: 1.45rem; font-weight: 700; margin: 40px 0 14px; letter-spacing: -0.3px; }
    .content h3 { font-size: 1.08rem; font-weight: 700; margin: 26px 0 10px; color: var(--accent-light); }
    .content p, .content li { color: #334155; font-size: 0.975rem; }
    .content p { margin-bottom: 14px; }
    .content ul, .content ol { margin: 0 0 14px 22px; }
    .content li { margin-bottom: 6px; }
    .answer { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--green); border-radius: 8px; padding: 18px 20px; margin: 8px 0 8px; }
    .answer p { margin: 0; color: var(--text); font-size: 1rem; }
    .formula-box { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--accent); border-radius: 8px; padding: 16px 20px; margin: 16px 0; font-family: monospace; font-size: 0.9rem; color: #1e3a5f; line-height: 1.8; overflow-x: auto; }
    .table-wrap { overflow-x: auto; margin: 16px 0; }
    .example-table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
    .example-table th { text-align: left; padding: 10px 14px; background: var(--surface); color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.4px; border-bottom: 1px solid var(--border); }
    .example-table td { padding: 10px 14px; border-bottom: 1px solid #e2e8f0; color: #334155; }
    .example-table td.num, .example-table th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .example-table tr.total td { font-weight: 700; color: var(--text); border-top: 1px solid var(--border); }
    .calc-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin: 20px 0; }
    .calc-card h3 { margin-top: 0; color: var(--text); }
    .calc-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 14px 0; }
    .form-group { display: flex; flex-direction: column; gap: 6px; }
    .form-group label { font-size: 0.74rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.4px; }
    .form-group input, .form-group select { background: #ffffff; border: 1px solid var(--border); border-radius: 6px; padding: 10px 12px; color: var(--text); font-size: 0.95rem; font-family: inherit; outline: none; width: 100%; }
    .form-group input:focus, .form-group select:focus { border-color: var(--accent); }
    .calc-out { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-top: 14px; }
    .tile { background: #ffffff; border: 1px solid var(--border); border-radius: 8px; padding: 14px; }
    .tile .k { font-size: 0.72rem; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.4px; }
    .tile .v { font-size: 1.35rem; font-weight: 800; margin-top: 4px; font-variant-numeric: tabular-nums; }
    .tile .v.good { color: #047857; } .tile .v.bad { color: #b91c1c; }
    .cta { display: inline-block; background: var(--accent); color: #fff; padding: 12px 22px; border-radius: 8px; font-weight: 700; font-size: 0.95rem; margin-top: 16px; }
    .cta:hover { background: var(--accent-light); text-decoration: none; }
    .faq-item { border-bottom: 1px solid var(--border); padding: 18px 0; }
    .faq-item:last-child { border-bottom: none; }
    .faq-q { font-weight: 700; margin-bottom: 8px; font-size: 0.975rem; color: var(--text); }
    .faq-a { color: #334155; font-size: 0.93rem; }
    .sources { font-size: 0.85rem; }
    .sources li { font-size: 0.85rem; color: var(--muted); }
    .related { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 12px; }
    .related a { display: block; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px 16px; color: var(--text); font-weight: 600; font-size: 0.92rem; }
    .related a span { display: block; color: var(--muted); font-weight: 400; font-size: 0.82rem; margin-top: 4px; }
    .related a:hover { border-color: var(--accent); text-decoration: none; }
    .note { font-size: 0.85rem; color: var(--muted); }
    footer { border-top: 1px solid var(--border); padding: 32px 24px; text-align: center; color: var(--muted); font-size: 0.85rem; }
    footer a { color: var(--muted); }
    footer a:hover { color: var(--text); }
    .footer-links { display: flex; justify-content: center; gap: 24px; margin-bottom: 12px; flex-wrap: wrap; }
"""

GUIDES = [
    ('how-much-do-house-flippers-make', 'How much flippers make', 'What the national numbers say, and what is left after costs'),
    ('cost-to-flip-a-house', 'Cost to flip a house', 'Every cost category, with a worked budget'),
    ('hard-money-loan-payments', 'Hard money loan payments', 'How to work out the monthly payment and total cost'),    ('house-flipping-taxes', 'House flipping taxes', 'How flip profits are taxed, with an estimate'),
    ('how-to-calculate-arv', 'How to calculate ARV', 'Pick comps and work out after-repair value'),
    ('fix-and-flip-loans', 'How fix and flip loans work', 'Loan-to-cost, rehab draws, rates and points'),
    ('brrrr-method', 'The BRRRR method', 'Buy, rehab, rent, refinance: the steps and the math'),
    ('house-flipping-holding-costs', 'Holding costs on a flip', 'What they are and how to estimate them per month'),
    ('house-flipping-formula', 'House flipping formulas', '70% rule, max offer, profit and ROI, worked through'),
    ('flipiq-vs-dealcheck', 'FlipIQ vs DealCheck', 'An honest comparison: features, data, apps and price'),
]
CALCS = [
    ('house-flipping-profit-calculator', 'Profit calculator', 'Net profit and ROI on one deal'),
    ('house-flipping-cost-estimator', 'Rehab cost estimator', 'Build a rehab budget line by line'),
    ('hard-money-loan-calculator', 'Hard money loan calculator', 'Payments, points and total carry'),
    ('70-rule-calculator', '70% rule calculator', 'Quick max offer from ARV and rehab'),
    ('arv-calculator', 'ARV calculator', 'After-repair value from your comps'),
]

def page(slug, title, desc, badge, h1, lede, body, faqs, sources, script, related_calcs, updated=None):
    # updated: (ISO date, written date) for a page added or revised after the others; defaults to TODAY
    today_iso, today_txt = updated or (TODAY_ISO, TODAY_TXT)
    url = 'https://reflipiq.com/' + slug
    faq_html = ''.join('<div class="faq-item"><div class="faq-q">%s</div><div class="faq-a">%s</div></div>' % (q, a) for q, a in faqs)
    import re
    strip = lambda s: re.sub(r'<[^>]+>', '', s)
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": h1, "description": desc,
         "datePublished": today_iso, "dateModified": today_iso, "mainEntityOfPage": url,
         "author": {"@type": "Organization", "name": "FlipIQ", "url": "https://reflipiq.com/"},
         "publisher": {"@type": "Organization", "name": "FlipIQ", "url": "https://reflipiq.com/"}},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": strip(q), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in faqs]},
    ]
    src_html = ''.join('<li><a href="%s" target="_blank" rel="noopener nofollow">%s</a></li>' % (SRC[k][1], SRC[k][0]) for k in sources)
    rel = [g for g in GUIDES if g[0] != slug] + [c for c in CALCS if c[0] in related_calcs]
    rel_html = ''.join('<a href="/%s">%s<span>%s</span></a>' % r for r in rel)
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>%(title)s</title>
  <meta name="description" content="%(desc)s" />
  <link rel="canonical" href="%(url)s" />
  <link rel="manifest" href="/manifest.json" />
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <meta name="theme-color" content="#1e3a5f" />
  <meta property="og:title" content="%(h1)s" />
  <meta property="og:description" content="%(desc)s" />
  <meta property="og:url" content="%(url)s" />
  <meta property="og:type" content="article" />
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-7TY5V5RCS9"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', 'G-7TY5V5RCS9');
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <script type="application/ld+json">%(ld)s</script>
  <style>%(css)s  </style>
</head>
<body>

<nav>
  <a href="/" class="nav-logo">Flip<span>IQ</span></a>
  <div class="nav-links">
    <a href="/analyze">Analyzer</a>
    <a href="/house-flipping-profit-calculator">Profit Calc</a>
    <a href="/house-flipping-cost-estimator">Cost Estimator</a>
    <a href="/analyze" class="nav-cta">Try Free →</a>
  </div>
</nav>

<header class="hero">
  <div class="hero-badge">%(badge)s</div>
  <h1>%(h1)s</h1>
  <p class="lede">%(lede)s</p>
  <p class="meta">Updated %(today)s · Figures are sourced and dated below</p>
</header>

<main class="content">
%(body)s

  <h2>Frequently asked questions</h2>
  %(faq)s

  <h2>Related guides and calculators</h2>
  <div class="related">%(rel)s</div>

  <h2>Sources</h2>
  <ul class="sources">%(src)s</ul>
  <p class="note">The worked example on this page is an illustration, not data. This page is general information for real estate investors, not financial, tax or legal advice. Costs, rates and prices vary by market and change over time.</p>
</main>

<footer>
  <div class="footer-links">
    <a href="/">Home</a>
    <a href="/analyze">Deal Analyzer</a>
    <a href="/how-much-do-house-flippers-make">How Much Flippers Make</a>
    <a href="/cost-to-flip-a-house">Cost to Flip a House</a>
    <a href="/hard-money-loan-payments">Hard Money Payments</a>
    <a href="/house-flipping-taxes">Flipping Taxes</a>
    <a href="/how-to-calculate-arv">How to Calculate ARV</a>
    <a href="mailto:support@reflipiq.com">support@reflipiq.com</a>
  </div>
  <p>© 2026 FlipIQ · reflipiq.com · For informational purposes only.</p>
  <div style="flex-basis:100%%;width:100%%;text-align:center;font-size:12px;margin-top:8px;color:inherit;"><a href="/about" style="color:inherit;">About</a> · <a href="/privacy" style="color:inherit;">Privacy Policy</a> · <a href="/terms" style="color:inherit;">Terms of Service</a> · <a href="https://billing.stripe.com/p/login/eVq5kCa42crE2sM92R4AU00" target="_blank" rel="noopener" style="color:inherit;">Manage subscription</a></div>
</footer>

<script>
function $(id) { return document.getElementById(id); }
function num(id) { var v = parseFloat($(id).value); return isNaN(v) ? 0 : v; }
function usd(n) { return (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US'); }
%(script)s
</script>
</body>
</html>
""" % dict(title=title, desc=desc, url=url, h1=h1, lede=lede, badge=badge, body=body, faq=faq_html,
           rel=rel_html, src=src_html, script=script, css=CSS, today=today_txt, ld=json.dumps(ld))

def row(label, val, cls=''):
    return '<tr%s><td>%s</td><td class="num">%s</td></tr>' % (' class="%s"' % cls if cls else '', label, val)

# ═════════════ 1. How much do house flippers make ═════════════
implied_purchase = 60526 / 0.215
implied_resale = implied_purchase + 60526
body1 = """
  <div class="answer"><p><strong>Short answer:</strong> the typical U.S. flip in the second quarter of 2026 sold for <strong>$60,526</strong> more than it was bought for, a <strong>21.5%%</strong> gross return, according to %(attom)s. That is before rehab, financing, holding and selling costs. What a flipper keeps after those is much less, and on a thin deal it can be nothing.</p></div>

  <h2>The national numbers</h2>
  <p>ATTOM publishes the most widely quoted figures, built from recorded sales deeds. It counts a flip as a home sold within 12 months of its previous sale.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Measure</th><th class="num">Q2 2026</th><th class="num">Q1 2026</th><th class="num">Q2 2025</th></tr></thead>
    <tbody>
      <tr><td>Typical gross profit per flip</td><td class="num">$60,526</td><td class="num">$66,932</td><td class="num">$71,000</td></tr>
      <tr><td>Typical gross return on purchase price</td><td class="num">21.5%%</td><td class="num">25.7%%</td><td class="num">27.6%%</td></tr>
      <tr><td>Homes flipped</td><td class="num">77,991</td><td class="num">64,760</td><td class="num">80,477</td></tr>
      <tr><td>Average days from purchase to resale</td><td class="num">161</td><td class="num">165</td><td class="num">166</td></tr>
    </tbody>
  </table></div>
  <p>Returns have been sliding for about two years. ATTOM's earlier reports put the gross return near 25%% for 2025 as a whole, already the weakest year since 2008.</p>

  <h2>Why gross profit is not what a flipper makes</h2>
  <p>ATTOM's gross profit is simply resale price minus purchase price. The report says so directly: it leaves out rehab and every other expense, and it cites experienced flippers who put those costs at roughly <strong>20%% to 33%% of the after-repair value</strong>.</p>
  <p>Put those two facts side by side. A 21.5%% gross return on a $60,526 gain implies a purchase near %(ip)s and a resale near %(ir)s. Twenty percent of that resale price is about %(c20)s, which is already more than the entire gross profit. So a flip sitting right at the national midpoint, with a full rehab and normal costs, would not have made money. The deals that pay are the ones bought well below the midpoint.</p>

  <h3>Returns by purchase price (Q2 2026)</h3>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Purchase price</th><th class="num">Typical gross return</th></tr></thead>
    <tbody>
      <tr><td>$50,000 or less</td><td class="num">-38%% (a typical loss of about $15,000)</td></tr>
      <tr><td>$100,000 to $200,000</td><td class="num">28%%</td></tr>
      <tr><td>$200,000 to $300,000</td><td class="num">26%%</td></tr>
      <tr><td>$300,000 to $400,000</td><td class="num">20%%</td></tr>
    </tbody>
  </table></div>

  <h2>A worked example: from gross to net</h2>
  <p>Here is an illustrative deal, the same one used across our guides: buy at %(purchase)s, spend %(rehab)s on rehab, sell at %(arv)s after %(months)s months, financed with a hard money loan for %(ltvp)s of the purchase price at %(rate)s%% and %(points)s points.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Line</th><th class="num">Amount</th></tr></thead>
    <tbody>
      %(rows)s
    </tbody>
  </table></div>
  <p>The gross figure, the one that would show up in a report like ATTOM's, is %(gross)s (%(gross_roi)s). The flipper's actual profit is <strong>%(net)s</strong>, about %(share)s of the gross. On the %(cash_in)s of cash put into the deal, that is a <strong>%(cash_roi)s</strong> return in %(months)s months.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>
  %(anote)s

  <div class="calc-card">
    <h3>Try your own numbers</h3>
    <p class="note">Costs other than rehab are entered as one figure here. The <a href="/house-flipping-profit-calculator">profit calculator</a> breaks them out.</p>
    <div class="calc-grid">
      <div class="form-group"><label for="g-purchase">Purchase price ($)</label><input id="g-purchase" type="number" inputmode="decimal" value="%(purchase_raw)s" /></div>
      <div class="form-group"><label for="g-resale">Resale price ($)</label><input id="g-resale" type="number" inputmode="decimal" value="%(arv_raw)s" /></div>
      <div class="form-group"><label for="g-rehab">Rehab ($)</label><input id="g-rehab" type="number" inputmode="decimal" value="%(rehab_raw)s" /></div>
      <div class="form-group"><label for="g-other">Buying, holding, financing and selling ($)</label><input id="g-other" type="number" inputmode="decimal" value="%(other_raw)s" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Gross profit</div><div class="v" id="g-gross"></div></div>
      <div class="tile"><div class="k">Gross return</div><div class="v" id="g-groi"></div></div>
      <div class="tile"><div class="k">Net profit</div><div class="v" id="g-net"></div></div>
      <div class="tile"><div class="k">Net as share of gross</div><div class="v" id="g-share"></div></div>
    </div>
  </div>

  <h2>How much do flippers make per year?</h2>
  <p>There is no reliable published figure for a flipper's annual income, because it is profit per deal times deals completed, and both vary enormously. ATTOM's average of 161 days from purchase to resale means one crew working one house at a time finishes roughly two flips a year. At the example's %(net)s per deal that is about %(two)s a year before income tax. An investor running several projects at once with reliable contractors can do more; a part-timer doing one a year will do less.</p>

  <h2>What moves the number most</h2>
  <ul>
    <li><strong>Purchase price.</strong> Every dollar off the purchase goes straight to profit. This is why most investors set a ceiling with the <a href="/70-rule-calculator">70%% rule</a> before making an offer.</li>
    <li><strong>Rehab overruns.</strong> In the example, a 20%% overrun on rehab (%(over)s) cuts the profit by about %(overpct)s.</li>
    <li><strong>Time.</strong> Each extra month in the example costs %(permonth)s in interest and carrying costs.</li>
    <li><strong>Sale price.</strong> Selling 5%% below the expected price removes %(drop)s of sale proceeds, more than half the profit in the example.</li>
  </ul>
""" % dict(
    attom=cite('attom'), ip=usd(round(implied_purchase, -3)), ir=usd(round(implied_resale, -3)),
    c20=usd(round(implied_resale * 0.20, -3)),
    purchase=usd(EX['purchase']), rehab=usd(EX['rehab']), arv=usd(EX['arv']), months=EX['months'],
    ltvp=pct(EX['ltv'] * 100, 0), rate='%g' % EX['rate'], points='%g' % EX['points'],
    rows=''.join([
        row('Resale price', usd(EX['arv'])),
        row('Purchase price', '-' + usd(EX['purchase'])),
        row('<strong>Gross profit (resale minus purchase)</strong>', '<strong>%s</strong>' % usd(EX['gross'])),
        row('Rehab', '-' + usd(EX['rehab'])),
        row('Buying closing costs (%g%% of purchase)' % EX['buy_close_pct'], '-' + usd(EX['buy_close'])),
        row('Loan interest (%s a month for %d months)' % (usd(EX['pay']), EX['months']), '-' + usd(EX['interest'])),
        row('Loan points (%g%% of %s)' % (EX['points'], usd(EX['loan'])), '-' + usd(EX['points_cost'])),
        row('Taxes, insurance and utilities (%s a month)' % usd(EX['carry_month']), '-' + usd(EX['carry'])),
        row('Selling costs (%g%% of resale)' % EX['sell_pct'], '-' + usd(EX['sell_cost'])),
        row('Net profit', usd(EX['net']), 'total'),
    ]),
    gross=usd(EX['gross']), gross_roi=pct(EX['gross_roi']), net=usd(EX['net']),
    share=pct(EX['net'] / EX['gross'] * 100, 0),
    cash_in=usd(EX['cash_in']), cash_roi=pct(EX['cash_roi']),
    analyze=ANALYZE_EX.format(from_='guide-profit'), anote=ANALYZER_NOTE,
    purchase_raw=EX['purchase'], arv_raw=EX['arv'], rehab_raw=EX['rehab'],
    other_raw=EX['costs_beyond_price'] - EX['rehab'],
    two=usd(EX['net'] * 2),
    over=usd(EX['rehab'] * 0.2), overpct=pct(EX['rehab'] * 0.2 / EX['net'] * 100, 0),
    permonth=usd(EX['pay'] + EX['carry_month']), drop=usd(EX['arv'] * 0.05 * (1 - EX['sell_pct'] / 100)),
)
faqs1 = [
    ('What is the average profit on a house flip?',
     'ATTOM reported a typical gross profit of $60,526 per flip for the second quarter of 2026, a 21.5% return on the purchase price. Gross profit is resale price minus purchase price and does not subtract rehab, financing, holding or selling costs.'),
    ('How much do house flippers make per house after expenses?',
     'It depends on the deal. ATTOM cites experienced flippers who estimate rehab and other expenses at 20%% to 33%% of the after-repair value. In the worked example on this page, a %s gross profit becomes a %s net profit after all costs.' % (usd(EX['gross']), usd(EX['net']))),
    ('Is house flipping still profitable in 2026?',
     'Gross returns have fallen for about two years and are at their lowest level since 2008, according to ATTOM. Individual deals bought at a large enough discount still make money, but the margin for error on purchase price, rehab budget and timeline is smaller than it was.'),
    ('What is a good profit margin on a flip?',
     'Many investors look for a net profit of at least 10%% to 15%% of the after-repair value so that an overrun or a slower sale does not wipe out the deal. In the worked example the net profit is %s of the resale price, a little under that target.' % pct(EX['net'] / EX['arv'] * 100)),
    ('How long does a flip take?',
     'ATTOM measured an average of 161 days between purchase and resale in the second quarter of 2026.'),
]
script1 = """
function upd() {
  var p = num('g-purchase'), s = num('g-resale'), gross = s - p, net = gross - num('g-rehab') - num('g-other');
  $('g-gross').textContent = usd(gross);
  $('g-groi').textContent = p > 0 ? (gross / p * 100).toFixed(1) + '%' : '—';
  $('g-net').textContent = usd(net);
  $('g-net').className = 'v ' + (net >= 0 ? 'good' : 'bad');
  $('g-share').textContent = gross > 0 ? Math.round(net / gross * 100) + '%' : '—';
}
['g-purchase','g-resale','g-rehab','g-other'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
"""

# ═════════════ 2. Cost to flip a house ═════════════
SQFT = 1500
body2 = """
  <div class="answer"><p><strong>Short answer:</strong> beyond the purchase price, a flip usually costs somewhere between <strong>20%% and 33%% of the home's after-repair value</strong>, according to the experienced flippers cited in %(attom)s. Rehab is the biggest piece. The rest is buying costs, financing, holding costs and selling costs. In the worked example below, a %(purchase)s house costs another <strong>%(beyond)s</strong> to flip.</p></div>

  <h2>The five cost categories</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Category</th><th>Typical range</th><th>What it covers</th></tr></thead>
    <tbody>
      <tr><td><strong>Rehab</strong></td><td>$15 to $60 per sq ft; up to $150 for high-end or gut work</td><td>Labor and materials, permits, dumpsters, contingency</td></tr>
      <tr><td><strong>Buying costs</strong></td><td>About 2%% to 3%% of purchase price</td><td>Title, escrow, recording, inspection, lender fees other than points</td></tr>
      <tr><td><strong>Financing</strong></td><td>10%% to 12%% interest plus 1.5 to 2.5 points on a standard fix-and-flip loan</td><td>Monthly interest and the upfront origination fee</td></tr>
      <tr><td><strong>Holding costs</strong></td><td>Varies by property; a few hundred dollars a month and up</td><td>Property taxes, insurance, utilities, lawn and HOA while you own it</td></tr>
      <tr><td><strong>Selling costs</strong></td><td>Roughly 6%% to 10%% of sale price</td><td>Agent commissions, seller closing costs, transfer taxes, concessions</td></tr>
    </tbody>
  </table></div>
  <p class="note">Rehab range: %(angi)s and %(nerd)s. Financing: %(newsilver)s. Selling: %(redfin)s, %(opendoor)s and %(bankrate)s. The buying-cost and holding-cost rows are rules of thumb; get actual quotes for your property.</p>

  <h2>Rehab: the cost that decides the deal</h2>
  <p>Angi's project data puts a typical house renovation at $15 to $60 per square foot, rising to about $150 for high-end finishes. The low end is paint, flooring and fixtures. The middle is new kitchen and baths with mid-grade materials. The top is a gut job or structural work.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Scope</th><th class="num">Per sq ft</th><th class="num">%(sqft)s sq ft house</th></tr></thead>
    <tbody>
      <tr><td>Cosmetic (paint, flooring, fixtures)</td><td class="num">$15</td><td class="num">%(r15)s</td></tr>
      <tr><td>Moderate (kitchen, baths, some systems)</td><td class="num">$30 to $60</td><td class="num">%(r30)s to %(r60)s</td></tr>
      <tr><td>Heavy or gut renovation</td><td class="num">$60 to $150</td><td class="num">%(r60)s to %(r150)s</td></tr>
    </tbody>
  </table></div>
  <p>Add a contingency on top. Most investors carry 10%% to 15%% of the rehab budget for what turns up once walls are open.</p>

  <div class="calc-card">
    <h3>Quick rehab estimate</h3>
    <div class="calc-grid">
      <div class="form-group"><label for="c-sqft">Square feet</label><input id="c-sqft" type="number" inputmode="decimal" value="%(sqft_raw)s" /></div>
      <div class="form-group"><label for="c-level">Scope</label><select id="c-level"><option value="15">Cosmetic — $15/sq ft</option><option value="30" selected>Moderate — $30/sq ft</option><option value="60">Heavy — $60/sq ft</option><option value="100">Gut — $100/sq ft</option></select></div>
      <div class="form-group"><label for="c-cont">Contingency (%%)</label><input id="c-cont" type="number" inputmode="decimal" value="10" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Rehab</div><div class="v" id="c-base"></div></div>
      <div class="tile"><div class="k">Contingency</div><div class="v" id="c-contv"></div></div>
      <div class="tile"><div class="k">Budget to carry</div><div class="v" id="c-total"></div></div>
    </div>
    <p class="note" style="margin-top:12px">For a line-by-line budget (kitchen, baths, roof, HVAC and so on), use the <a href="/house-flipping-cost-estimator">rehab cost estimator</a>.</p>
  </div>

  <h2>Worked example: the full cost of one flip</h2>
  <p>An illustrative deal: a %(purchase)s purchase, %(rehab)s of rehab, and a sale at %(arv)s after %(months)s months, financed with a hard money loan for %(ltvp)s of the purchase price at %(rate)s%% and %(points)s points.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Cost</th><th class="num">Amount</th><th class="num">Share of ARV</th></tr></thead>
    <tbody>
      %(rows)s
    </tbody>
  </table></div>
  <p>Costs beyond the purchase price come to %(beyond)s, or %(beyondpct)s of the after-repair value, inside the 20%% to 33%% range flippers describe. Against a %(arv)s sale that leaves a net profit of %(net)s.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>
  %(anote)s

  <h2>How much cash you need</h2>
  <p>The total cost of the project is not the cash you bring. With the loan in the example covering %(loan)s of the purchase, the cash required is:</p>
  <div class="table-wrap"><table class="example-table">
    <tbody>
      %(cashrows)s
    </tbody>
  </table></div>
  <p>Some lenders also fund part of the rehab and release it in draws as work is completed, which lowers the cash needed up front and raises the interest bill. The <a href="/hard-money-loan-payments">hard money payments guide</a> shows how that changes the numbers.</p>

  <h2>Costs people leave out</h2>
  <ul>
    <li><strong>Points and lender fees.</strong> They are paid at closing, before any work starts.</li>
    <li><strong>The months after the rehab is finished.</strong> Listing, contract and the buyer's closing commonly add one to three months of interest, taxes and insurance.</li>
    <li><strong>Buyer concessions.</strong> Redfin notes concessions, when negotiated, often run 3%% to 6%% of the sale price.</li>
    <li><strong>Income tax.</strong> Profit on a flip is taxable. How it is taxed depends on your situation, so ask a tax professional before you count your net.</li>
  </ul>
""" % dict(
    attom=cite('attom'), angi=cite('angi'), nerd=cite('nerd'), newsilver=cite('newsilver'),
    redfin=cite('redfin'), opendoor=cite('opendoor'), bankrate=cite('bankrate'),
    purchase=usd(EX['purchase']), rehab=usd(EX['rehab']), arv=usd(EX['arv']), months=EX['months'],
    ltvp=pct(EX['ltv'] * 100, 0), rate='%g' % EX['rate'], points='%g' % EX['points'],
    beyond=usd(EX['costs_beyond_price']),
    beyondpct=pct(EX['costs_beyond_price'] / EX['arv'] * 100),
    sqft='{:,}'.format(SQFT), sqft_raw=SQFT,
    r15=usd(SQFT * 15), r30=usd(SQFT * 30), r60=usd(SQFT * 60), r150=usd(SQFT * 150),
    rows=''.join('<tr%s><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        ' class="total"' if tot else '', lab, usd(v), pct(v / EX['arv'] * 100)) for lab, v, tot in [
        ('Rehab', EX['rehab'], 0),
        ('Buying closing costs (%g%% of purchase)' % EX['buy_close_pct'], EX['buy_close'], 0),
        ('Loan interest (%s a month for %d months)' % (usd(EX['pay']), EX['months']), EX['interest'], 0),
        ('Loan points (%g%% of %s)' % (EX['points'], usd(EX['loan'])), EX['points_cost'], 0),
        ('Taxes, insurance and utilities (%s a month)' % usd(EX['carry_month']), EX['carry'], 0),
        ('Selling costs (%g%% of sale price)' % EX['sell_pct'], EX['sell_cost'], 0),
        ('Total beyond the purchase price', EX['costs_beyond_price'], 1),
    ]),
    net=usd(EX['net']), loan=usd(EX['loan']),
    analyze=ANALYZE_EX.format(from_='guide-cost'), anote=ANALYZER_NOTE,
    cashrows=''.join([
        row('Down payment', usd(EX['down'])),
        row('Rehab', usd(EX['rehab'])),
        row('Buying closing costs and points', usd(EX['buy_close'] + EX['points_cost'])),
        row('Interest and holding costs for %d months' % EX['months'], usd(EX['interest'] + EX['carry'])),
        row('Cash needed', usd(EX['cash_in']), 'total'),
    ]),
)
faqs2 = [
    ('How much does it cost to flip a house?',
     'Beyond the purchase price, experienced flippers cited by ATTOM estimate rehab and other expenses at roughly 20%% to 33%% of the after-repair value. In the worked example on this page, flipping a %s house costs another %s.' % (usd(EX['purchase']), usd(EX['costs_beyond_price']))),
    ('What is the average rehab cost on a flip?',
     'There is no single average because scope varies so much. Angi puts a typical house renovation at $15 to $60 per square foot, and up to about $150 for high-end work. For a 1,500 square foot house that is %s to %s, or more for a gut renovation.' % (usd(SQFT * 15), usd(SQFT * 60))),
    ('How much money do you need to start flipping houses?',
     'With a loan, you typically need the down payment, the rehab budget if the lender does not fund it, closing costs and points, and enough to cover interest and holding costs until the sale. In the worked example that is %s of cash on a %s purchase.' % (usd(EX['cash_in']), usd(EX['purchase']))),
    ('What are holding costs on a flip?',
     'Holding costs are what you pay each month you own the property: loan interest, property taxes, insurance, utilities and any HOA dues. In the worked example they total %s a month.' % usd(EX['pay'] + EX['carry_month'])),
    ('How much are selling costs when you flip a house?',
     'Redfin puts seller closing costs at 1% to 3% of the sale price before agent compensation, and Opendoor reports combined agent commissions of 5% to 5.5% in most 2026 transactions. Together that is roughly 6% to 10% depending on your market and what you negotiate.'),
]
script2 = """
function upd() {
  var base = num('c-sqft') * parseFloat($('c-level').value), cont = base * num('c-cont') / 100;
  $('c-base').textContent = usd(base);
  $('c-contv').textContent = usd(cont);
  $('c-total').textContent = usd(base + cont);
}
['c-sqft','c-level','c-cont'].forEach(function(id){ $(id).addEventListener('input', upd); $(id).addEventListener('change', upd); });
upd();
"""

# ═════════════ 3. Hard money loan payments ═════════════
def pay_per_100k(rate): return 100000 * rate / 100 / 12
rate_rows = ''.join('<tr><td>%g%%</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
    r, usd(pay_per_100k(r)), usd(pay_per_100k(r) * 6), usd(pay_per_100k(r) * 12)) for r in (9, 10, 11, 12, 13, 14))
REHAB_DRAW = EX['rehab']
draw_full = (EX['loan'] + REHAB_DRAW) * EX['rate'] / 100 / 12 * EX['months']
draw_avg = (EX['loan'] + REHAB_DRAW / 2) * EX['rate'] / 100 / 12 * EX['months']
apr_like = EX['finance_total'] / EX['loan'] / (EX['months'] / 12) * 100
body3 = """
  <div class="answer"><p><strong>Short answer:</strong> most hard money loans are interest-only, so the monthly payment is the loan amount times the annual rate, divided by 12. A %(loan)s loan at %(rate)s%% costs <strong>%(pay)s a month</strong>. Points are paid separately at closing, and the full loan balance is due at the end of the term.</p></div>

  <h2>The formula</h2>
  <div class="formula-box">Monthly payment = Loan amount × Annual rate ÷ 12<br>Points = Loan amount × Points %%<br>Total financing cost = (Monthly payment × Months held) + Points + Lender fees</div>
  <p>Because the payment is interest only, none of it reduces what you owe. You repay the whole principal when you sell or refinance.</p>

  <h2>Worked example</h2>
  <p>An illustrative loan: %(loan)s (%(ltvp)s of a %(purchase)s purchase) at %(rate)s%% with %(points)s points, held for %(months)s months.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Step</th><th>Working</th><th class="num">Result</th></tr></thead>
    <tbody>
      <tr><td>Monthly payment</td><td>%(loan)s × %(rate)s%% ÷ 12</td><td class="num">%(pay)s</td></tr>
      <tr><td>Interest over the hold</td><td>%(pay)s × %(months)s</td><td class="num">%(interest)s</td></tr>
      <tr><td>Points at closing</td><td>%(loan)s × %(points)s%%</td><td class="num">%(pointscost)s</td></tr>
      <tr class="total"><td>Total financing cost</td><td>Interest + points</td><td class="num">%(fin)s</td></tr>
    </tbody>
  </table></div>
  <p>Spread over the six months, the points add the equivalent of about %(pointsadd)s percentage points to the annual rate, so this loan really costs about <strong>%(apr)s a year</strong>, not %(rate)s%%. The shorter the hold, the more the points weigh.</p>
  <a class="cta" href="%(analyze)s">See this loan inside a full deal →</a>

  <div class="calc-card">
    <h3>Payment calculator</h3>
    <div class="calc-grid">
      <div class="form-group"><label for="h-loan">Loan amount ($)</label><input id="h-loan" type="number" inputmode="decimal" value="%(loan_raw)s" /></div>
      <div class="form-group"><label for="h-rate">Annual rate (%%)</label><input id="h-rate" type="number" inputmode="decimal" step="0.25" value="%(rate)s" /></div>
      <div class="form-group"><label for="h-points">Points (%%)</label><input id="h-points" type="number" inputmode="decimal" step="0.25" value="%(points)s" /></div>
      <div class="form-group"><label for="h-months">Months held</label><input id="h-months" type="number" inputmode="decimal" value="%(months)s" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Monthly payment</div><div class="v" id="h-pay"></div></div>
      <div class="tile"><div class="k">Total interest</div><div class="v" id="h-int"></div></div>
      <div class="tile"><div class="k">Points</div><div class="v" id="h-pts"></div></div>
      <div class="tile"><div class="k">Total financing cost</div><div class="v" id="h-tot"></div></div>
      <div class="tile"><div class="k">Effective annual cost</div><div class="v" id="h-apr"></div></div>
    </div>
    <p class="note" style="margin-top:12px">The <a href="/hard-money-loan-calculator">hard money loan calculator</a> adds taxes, insurance and loan-to-value.</p>
  </div>

  <h2>Monthly payment per $100,000 borrowed</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Rate</th><th class="num">Per month</th><th class="num">Over 6 months</th><th class="num">Over 12 months</th></tr></thead>
    <tbody>%(raterows)s</tbody>
  </table></div>
  <p>Scale it to your loan: at 11%%, a $250,000 loan is 2.5 × %(p11)s = %(p11x)s a month.</p>

  <h2>What rates and points look like in 2026</h2>
  <p>%(newsilver)s reports most hard money loans in 2026 at <strong>8.5%% to 14%%</strong> interest with <strong>1.5 to 3 points</strong>. For a standard first-position fix-and-flip loan it gives 10%% to 12%% with 1.5 to 2.5 points, typically lending 65%% to 75%% of value. Strong borrowers on low-risk deals see 8.5%% to 10.5%%. Treat these as ranges to compare quotes against, not as an offer.</p>

  <h2>When the lender also funds the rehab</h2>
  <p>Many fix-and-flip loans include a rehab holdback that is released in draws as work is finished. How interest is charged on that money changes your payment:</p>
  <ul>
    <li><strong>Interest on the full loan from day one.</strong> You pay on the whole committed amount, including rehab funds you have not drawn yet.</li>
    <li><strong>Interest only on what you have drawn.</strong> Your payment starts lower and rises with each draw.</li>
  </ul>
  <p>Add a %(draw)s rehab holdback to the example. Charged on the full amount, interest over %(months)s months is %(drawfull)s. Charged only as drawn, and assuming the draws are spread evenly so that half is outstanding on average, it is about %(drawavg)s. Ask every lender which method they use.</p>

  <h2>Other costs to ask about</h2>
  <ul>
    <li><strong>Extension fees</strong> if the project runs past the loan term.</li>
    <li><strong>Minimum interest.</strong> Some loans charge a set number of months of interest even if you pay off early.</li>
    <li><strong>Draw and inspection fees</strong> each time rehab funds are released.</li>
    <li><strong>Processing, underwriting and document fees</strong> on top of points.</li>
  </ul>
""" % dict(
    loan=usd(EX['loan']), loan_raw=EX['loan'], purchase=usd(EX['purchase']), months=EX['months'],
    ltvp=pct(EX['ltv'] * 100, 0), rate='%g' % EX['rate'], points='%g' % EX['points'],
    pay=usd(EX['pay']), interest=usd(EX['interest']), pointscost=usd(EX['points_cost']),
    fin=usd(EX['finance_total']), apr=pct(apr_like),
    pointsadd='%g' % round(apr_like - EX['rate'], 1),
    analyze=ANALYZE_EX.format(from_='guide-hard-money'),
    raterows=rate_rows, p11=usd(pay_per_100k(11)), p11x=usd(pay_per_100k(11) * 2.5),
    newsilver=cite('newsilver'),
    draw=usd(REHAB_DRAW), drawfull=usd(draw_full), drawavg=usd(draw_avg),
)
faqs3 = [
    ('How do you calculate hard money loan payments?',
     'For an interest-only loan, multiply the loan amount by the annual interest rate and divide by 12. A %s loan at %g%% is %s a month.' % (usd(EX['loan']), EX['rate'], usd(EX['pay']))),
    ('Are hard money loans interest only?',
     'Most are. You pay interest each month and repay the full principal in one payment when you sell or refinance. Some lenders offer amortizing or deferred-interest structures, so confirm the terms in writing.'),
    ('What are points on a hard money loan?',
     'A point is 1%% of the loan amount, paid to the lender at closing. Two points on a %s loan is %s. New Silver reports 1.5 to 3 points as typical in 2026.' % (usd(EX['loan']), usd(EX['points_cost']))),
    ('What is the monthly payment on a $100,000 hard money loan?',
     'Interest only: %s a month at 10%%, %s at 11%% and %s at 12%%.' % (usd(pay_per_100k(10)), usd(pay_per_100k(11)), usd(pay_per_100k(12)))),
    ('What is a typical hard money interest rate in 2026?',
     'New Silver reports most hard money loans between 8.5% and 14%, with standard first-position fix-and-flip loans at 10% to 12%.'),
]
script3 = """
function upd() {
  var L = num('h-loan'), r = num('h-rate'), m = num('h-months'), pay = L * r / 100 / 12, pts = L * num('h-points') / 100;
  $('h-pay').textContent = usd(pay);
  $('h-int').textContent = usd(pay * m);
  $('h-pts').textContent = usd(pts);
  $('h-tot').textContent = usd(pay * m + pts);
  $('h-apr').textContent = (L > 0 && m > 0) ? ((pay * m + pts) / L / (m / 12) * 100).toFixed(1) + '%' : '—';
}
['h-loan','h-rate','h-points','h-months'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
"""

# ═════════════ 4. House flipping taxes ═════════════
TAX_RATE = 22
SE_BASE, SE_RATE = 0.9235, 0.153
P = EX['net']
se_tax = P * SE_BASE * SE_RATE
dealer_inc = (P - se_tax / 2) * TAX_RATE / 100
dealer_total = se_tax + dealer_inc
st_tax = P * TAX_RATE / 100
lt_tax = P * 0.15
body4 = """
  <div class="answer"><p><strong>Short answer:</strong> profit from flipping a house is taxable. If flipping is your business, the IRS generally treats you as a real estate <strong>dealer</strong>: the profit is ordinary income and is also subject to the <strong>15.3%% self-employment tax</strong>, however long you held the house. Only someone treated as an <strong>investor</strong> gets capital-gains treatment. Which one you are depends on your facts, so confirm it with a tax professional.</p></div>

  <h2>Dealer or investor: the question that sets the tax</h2>
  <p>%(pub334)s defines a real estate dealer as someone engaged in the business of selling real estate to customers with the purpose of making a profit from those sales. A dealer's houses are inventory, not investments. %(pub544)s draws the same line: property held for sale to customers is a separate category from capital assets.</p>
  <p>Tax educators are blunt about what that means for flippers. The %(illinois)s puts it simply: for a dealer, the gain on sale is ordinary income. %(hrblock)s says the same and adds that it is subject to self-employment tax.</p>
  <p>There is no single test. The IRS and the courts look at the whole picture, including how often you buy and sell, how long you hold, why you bought the property, and how much of your time and income the activity represents. One flip does not automatically make you a dealer, and calling yourself an investor does not make you one.</p>

  <div class="table-wrap"><table class="example-table">
    <thead><tr><th></th><th>Dealer (flipping as a business)</th><th>Investor</th></tr></thead>
    <tbody>
      <tr><td><strong>Type of income</strong></td><td>Ordinary business income</td><td>Capital gain</td></tr>
      <tr><td><strong>Federal income tax rate</strong></td><td>Your ordinary rate, 10%% to 37%%</td><td>Held one year or less: your ordinary rate. Held more than one year: 0%%, 15%% or 20%%</td></tr>
      <tr><td><strong>Self-employment tax</strong></td><td>Yes, 15.3%% on 92.35%% of net earnings</td><td>No</td></tr>
      <tr><td><strong>Does the holding period matter?</strong></td><td>No</td><td>Yes</td></tr>
      <tr><td><strong>1031 exchange</strong></td><td>Not available for property held primarily for sale</td><td>May be available</td></tr>
    </tbody>
  </table></div>
  <p class="note">Dealer and self-employment tax rows: %(pub334)s. Holding period: %(tc409)s. 1031 and investor comparison: %(tamu)s.</p>

  <h2>If you are treated as a dealer</h2>
  <p>You pay two federal taxes on the profit:</p>
  <ul>
    <li><strong>Income tax</strong> at your ordinary rate. The 2026 brackets run from 10%% to 37%%.</li>
    <li><strong>Self-employment tax</strong> of 15.3%%: 12.4%% for Social Security and 2.9%% for Medicare, figured on 92.35%% of your net earnings. The Social Security part stops once your combined wages and self-employment earnings pass $184,500 in 2026. The Medicare part has no cap.</li>
  </ul>
  <p>Half of the self-employment tax is deductible when you figure your income tax, which softens the total slightly.</p>

  <h2>If you are treated as an investor</h2>
  <p>The profit is a capital gain and there is no self-employment tax. Per %(tc409)s, the gain is long-term only if you held the property for <strong>more than one year</strong>. Hold it a year or less and the gain is short-term, taxed at your ordinary rate.</p>
  <p>For 2026, %(kiplinger)s lists the long-term rates as:</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Long-term rate</th><th class="num">Single: taxable income</th><th class="num">Married filing jointly</th></tr></thead>
    <tbody>
      <tr><td>0%%</td><td class="num">Up to $49,450</td><td class="num">Up to $98,900</td></tr>
      <tr><td>15%%</td><td class="num">$49,451 to $545,500</td><td class="num">$98,901 to $613,700</td></tr>
      <tr><td>20%%</td><td class="num">Over $545,500</td><td class="num">Over $613,700</td></tr>
    </tbody>
  </table></div>
  <p>Higher earners may also owe the 3.8%% net investment income tax on investment gains. With the typical flip taking about five months, most flips would be short-term even with investor treatment.</p>

  <h2>Worked example: the same %(profit)s profit, three ways</h2>
  <p>Take the %(profit)s net profit from the deal in our <a href="/how-much-do-house-flippers-make">profit guide</a>. Assume your other income already puts you in the %(rate)s%% federal bracket and below the Social Security cap. State tax is left out.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th></th><th class="num">Dealer</th><th class="num">Investor, held 1 year or less</th><th class="num">Investor, held over 1 year</th></tr></thead>
    <tbody>
      <tr><td>Self-employment tax (%(profit)s × 92.35%% × 15.3%%)</td><td class="num">%(se)s</td><td class="num">$0</td><td class="num">$0</td></tr>
      <tr><td>Federal income tax</td><td class="num">%(dinc)s</td><td class="num">%(st)s</td><td class="num">%(lt)s</td></tr>
      <tr><td>How it is figured</td><td class="num">%(rate)s%% after deducting half the SE tax</td><td class="num">%(rate)s%% of the gain</td><td class="num">15%% of the gain</td></tr>
      <tr class="total"><td>Total federal tax</td><td class="num">%(dtot)s</td><td class="num">%(st)s</td><td class="num">%(lt)s</td></tr>
      <tr class="total"><td>Profit after federal tax</td><td class="num">%(dkeep)s</td><td class="num">%(stkeep)s</td><td class="num">%(ltkeep)s</td></tr>
    </tbody>
  </table></div>
  <p>Dealer treatment costs %(diff)s more than short-term investor treatment on this deal, all of it self-employment tax. It takes about %(dpct)s of the profit in federal tax.</p>

  <div class="calc-card">
    <h3>Federal tax estimate</h3>
    <div class="calc-grid">
      <div class="form-group"><label for="t-profit">Net profit on the flip ($)</label><input id="t-profit" type="number" inputmode="decimal" value="%(profit_raw)s" /></div>
      <div class="form-group"><label for="t-type">Treatment</label><select id="t-type"><option value="dealer" selected>Dealer (business)</option><option value="st">Investor, held 1 year or less</option><option value="lt">Investor, held over 1 year</option></select></div>
      <div class="form-group"><label for="t-rate">Your federal bracket</label><select id="t-rate"><option>10</option><option>12</option><option selected>22</option><option>24</option><option>32</option><option>35</option><option>37</option></select></div>
      <div class="form-group"><label for="t-lt">Long-term rate</label><select id="t-lt"><option>0</option><option selected>15</option><option>20</option></select></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Self-employment tax</div><div class="v" id="t-se"></div></div>
      <div class="tile"><div class="k">Income tax</div><div class="v" id="t-inc"></div></div>
      <div class="tile"><div class="k">Total federal tax</div><div class="v" id="t-tot"></div></div>
      <div class="tile"><div class="k">Profit after tax</div><div class="v good" id="t-keep"></div></div>
    </div>
    <p class="note" style="margin-top:12px">A rough estimate. It applies one bracket to the whole profit and ignores the Social Security cap, the Additional Medicare Tax, the net investment income tax, deductions, credits and state tax.</p>
  </div>

  <h2>What reduces the taxable profit</h2>
  <p>You are taxed on profit, not on the sale price. The purchase price, the rehab, closing costs on both ends, loan interest and points, property taxes, insurance and utilities during the project all come off before tax. Exactly how and when each one is deducted differs between dealers and investors, so keep every receipt and closing statement and let your preparer sort them.</p>

  <h2>Practical points</h2>
  <ul>
    <li><strong>Set the tax aside at closing.</strong> Nothing is normally withheld from a sale, and self-employed people are generally expected to pay estimated tax during the year.</li>
    <li><strong>State income tax is extra</strong> in most states.</li>
    <li><strong>An LLC by itself does not change this.</strong> A single-member LLC is normally taxed the same way as its owner. Other structures can change the picture and are worth a conversation with a CPA once you flip regularly.</li>
    <li><strong>Losses.</strong> Dealer losses are ordinary losses; investor losses are capital losses with tighter limits.</li>
  </ul>
""" % dict(
    pub334=cite('pub334'), pub544=cite('pub544'), tc409=cite('tc409'), illinois=cite('illinois'),
    hrblock=cite('hrblock'), tamu=cite('tamu'), kiplinger=cite('kiplinger'),
    profit=usd(P), profit_raw=P, rate=TAX_RATE,
    se=usd(se_tax), dinc=usd(dealer_inc), dtot=usd(dealer_total), dkeep=usd(P - dealer_total),
    st=usd(st_tax), stkeep=usd(P - st_tax), lt=usd(lt_tax), ltkeep=usd(P - lt_tax),
    diff=usd(dealer_total - st_tax), dpct=pct(dealer_total / P * 100, 0),
)
faqs4 = [
    ('How are house flipping profits taxed?',
     'It depends on whether the IRS treats you as a dealer or an investor. A dealer, someone in the business of selling real estate to customers, pays ordinary income tax plus 15.3%% self-employment tax on the profit. An investor pays capital gains tax, short-term or long-term depending on whether the property was held more than one year.' % ()),
    ('Do you pay capital gains tax on a house flip?',
     'Only if you are treated as an investor. For someone flipping as a business, the houses are inventory and the profit is ordinary business income, not a capital gain, however long the house was held.'),
    ('Do house flippers pay self-employment tax?',
     'Dealers do. IRS Publication 334 sets the rate at 15.3%% (12.4%% Social Security plus 2.9%% Medicare) on 92.35%% of net earnings. Investors reporting a capital gain do not pay it.' % ()),
    ('How much tax would I pay on a %s flip profit?' % usd(P),
     'In the worked example, at a %d%%%% federal bracket: about %s as a dealer, %s as an investor who held one year or less, and %s as an investor who held more than a year. State tax is extra.' % (TAX_RATE, usd(dealer_total), usd(st_tax), usd(lt_tax)) % ()),
    ('Can I avoid tax on a flip by living in the house?',
     'There is a separate exclusion for the sale of a main home that has its own ownership and use tests. Whether a particular live-in flip qualifies is a question for a tax professional.'),
    ('Can I use a 1031 exchange on a flip?',
     'Generally not. Like-kind exchange treatment is not available for property held primarily for sale, which is how a dealer holds a flip.'),
]
script4 = """
function upd() {
  var p = num('t-profit'), type = $('t-type').value, r = parseFloat($('t-rate').value) / 100, lt = parseFloat($('t-lt').value) / 100;
  var se = 0, inc = 0;
  if (p > 0) {
    if (type === 'dealer') { se = p * 0.9235 * 0.153; inc = (p - se / 2) * r; }
    else if (type === 'st') { inc = p * r; }
    else { inc = p * lt; }
  }
  $('t-se').textContent = usd(se);
  $('t-inc').textContent = usd(inc);
  $('t-tot').textContent = usd(se + inc);
  $('t-keep').textContent = usd(p - se - inc);
  $('t-lt').disabled = type !== 'lt';
  $('t-rate').disabled = type === 'lt';
}
['t-profit','t-type','t-rate','t-lt'].forEach(function(id){ $(id).addEventListener('input', upd); $(id).addEventListener('change', upd); });
upd();
"""

# ═════════════ 5. How to calculate ARV ═════════════
COMPS = [('Comp A', 285000, 1450), ('Comp B', 304000, 1600), ('Comp C', 298000, 1520)]
SUBJ = 1500
ppsf = [round(p / s, 2) for _, p, s in COMPS]
avg_ppsf = round(sum(ppsf) / len(ppsf), 2)
arv_est = avg_ppsf * SUBJ
arv_low, arv_high = min(ppsf) * SUBJ, max(ppsf) * SUBJ
ADJ = 8000
mao = arv_est * 0.70 - EX['rehab']
body5 = """
  <div class="answer"><p><strong>Short answer:</strong> ARV (after-repair value) is what a house should sell for once the renovation is done. You estimate it from recent sales of similar, already-renovated homes nearby: find at least three, work out what each sold for per square foot, average them, multiply by your house's square footage, then adjust for differences.</p></div>

  <h2>The formula</h2>
  <div class="formula-box">Price per sq ft of each comp = Sale price ÷ Square feet<br>ARV = Average comp price per sq ft × Your property's square feet<br>then adjust up or down for features the comps have and yours will not (or the reverse)</div>

  <h2>Step 1: choose the right comps</h2>
  <p>The estimate is only as good as the comparable sales behind it. Appraisers working to %(fannie)s must report at least three closed sales and should use sales that closed within the last 12 months. Investors usually hold themselves to a tighter standard, because a flip is sold into the market a few months from now, not last year's:</p>
  <ul>
    <li><strong>Closed sales, not listings.</strong> Asking prices are what sellers hope for.</li>
    <li><strong>Recent.</strong> The last three to six months if the market gives you enough sales.</li>
    <li><strong>Close by.</strong> Same neighborhood or subdivision where possible, and the same side of any major road or school boundary.</li>
    <li><strong>Similar house.</strong> Same type, roughly the same size (within about 20%%), similar age, lot, bedroom and bathroom count.</li>
    <li><strong>Renovated condition.</strong> You are estimating the value after repairs, so the comps must be finished homes, not other fixer-uppers.</li>
  </ul>

  <h2>Step 2: work out price per square foot</h2>
  <p>An illustrative example for a %(subj)s sq ft house, using three renovated sales nearby:</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Comp</th><th class="num">Sale price</th><th class="num">Sq ft</th><th class="num">Price per sq ft</th></tr></thead>
    <tbody>
      %(comprows)s
      <tr class="total"><td>Average</td><td class="num"></td><td class="num"></td><td class="num">%(avg)s</td></tr>
    </tbody>
  </table></div>

  <h2>Step 3: apply it to your property</h2>
  <div class="formula-box">%(avg)s × %(subj)s sq ft = %(arv)s</div>
  <p>The three comps individually imply a range of %(low)s to %(high)s. When the range is this tight you can be fairly confident. When it is wide, your comps are not really comparable, and you need better ones before trusting any average.</p>

  <h2>Step 4: adjust for differences</h2>
  <p>Price per square foot assumes the houses are otherwise alike. Where they are not, adjust. If all three comps have a garage and yours will not, and garages in that neighborhood add about %(adj)s, your estimate becomes %(arv)s − %(adj)s = %(arvadj)s. Common adjustments are garages, an extra bathroom or bedroom, a finished basement, lot size, a busy street and a pool. Base each adjustment on what local sales show, not on what the feature cost to build.</p>

  <div class="calc-card">
    <h3>ARV from three comps</h3>
    <div class="calc-grid">
      %(inputs)s
      <div class="form-group"><label for="a-sqft">Your property sq ft</label><input id="a-sqft" type="number" inputmode="decimal" value="%(subj_raw)s" /></div>
      <div class="form-group"><label for="a-adj">Adjustment ($, + or −)</label><input id="a-adj" type="number" inputmode="decimal" value="0" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Average price per sq ft</div><div class="v" id="a-ppsf"></div></div>
      <div class="tile"><div class="k">Estimated ARV</div><div class="v good" id="a-arv"></div></div>
      <div class="tile"><div class="k">Range from comps</div><div class="v" id="a-range" style="font-size:1.05rem"></div></div>
    </div>
    <p class="note" style="margin-top:12px">For more than three comps and a per-comp breakdown, use the <a href="/arv-calculator">ARV calculator</a>.</p>
  </div>

  <h2>Step 5: use the ARV to set your offer</h2>
  <p>ARV is the number every other calculation hangs from. With an ARV of %(arv)s and a %(rehab)s rehab, the <a href="/70-rule-calculator">70%% rule</a> gives a maximum offer of %(arv)s × 70%% − %(rehab)s = <strong>%(mao)s</strong>.</p>
  <p>Because the whole deal depends on it, test it. If the house sells for 5%% less than your ARV, that is %(five)s off the sale price, which on many flips is half the profit or more.</p>
  <a class="cta" href="%(analyze)s">Run a deal with this ARV →</a>

  <h2>Common ways ARV goes wrong</h2>
  <ul>
    <li><strong>Using the best sale on the street.</strong> One outlier is not the market. Lean toward the middle or low end of your comps.</li>
    <li><strong>Comparing across a boundary.</strong> A school district line or a main road can change value more than a new kitchen does.</li>
    <li><strong>Trusting an online estimate.</strong> Automated values describe the house as it is today and can be far off for a property that is about to be renovated.</li>
    <li><strong>Over-improving.</strong> Finishes better than the neighborhood's best sales rarely raise the price above them.</li>
    <li><strong>Ignoring where the market is heading.</strong> If prices nearby are falling, a comp from six months ago overstates what you will get.</li>
  </ul>
  <p>For a second opinion before you buy, ask a local agent for a comparative market analysis or pay for an appraisal with an as-repaired value. Hard money lenders usually order their own.</p>
""" % dict(
    fannie=cite('fannie'), subj='{:,}'.format(SUBJ), subj_raw=SUBJ,
    comprows=''.join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">$%.2f</td></tr>' % (n, usd(p), '{:,}'.format(sq), p / sq) for n, p, sq in COMPS),
    avg='$%.2f' % avg_ppsf, arv=usd(arv_est), low=usd(arv_low), high=usd(arv_high),
    adj=usd(ADJ), arvadj=usd(arv_est - ADJ), rehab=usd(EX['rehab']), mao=usd(mao), five=usd(arv_est * 0.05),
    inputs=''.join('<div class="form-group"><label for="a-p%d">%s sale price ($)</label><input id="a-p%d" type="number" inputmode="decimal" value="%d" /></div><div class="form-group"><label for="a-s%d">%s sq ft</label><input id="a-s%d" type="number" inputmode="decimal" value="%d" /></div>' % (i, n, i, p, i, n, i, sq) for i, (n, p, sq) in enumerate(COMPS, 1)),
    analyze='/analyze?src=calc&from=guide-arv&v=%d&r-other=%d' % (round(arv_est), EX['rehab']),
)
faqs5 = [
    ('What does ARV mean in real estate?',
     'ARV stands for after-repair value: the price a property is expected to sell for once the planned renovation is complete.'),
    ('How do you calculate ARV?',
     'Find at least three recent closed sales of similar renovated homes nearby, divide each sale price by its square footage, average the results, and multiply by your property&#39;s square footage. Then adjust for differences such as a garage or an extra bathroom. In the example on this page that gives %s for a %s sq ft house.' % (usd(arv_est), '{:,}'.format(SUBJ))),
    ('How many comps do I need for ARV?',
     'At least three. Fannie Mae requires appraisers to report a minimum of three closed comparable sales, and more is better when the sales are truly similar.'),
    ('How recent should comps be?',
     'Fannie Mae says comparable sales that closed within the last 12 months should be used. Many investors prefer the last three to six months when enough sales are available, because the flip will be sold into the current market.'),
    ('What is the difference between ARV and as-is value?',
     'As-is value is what the property is worth today in its current condition. ARV is what it should be worth after the repairs. The gap between them has to cover the rehab, all other costs and your profit.'),
    ('How do I use ARV with the 70% rule?',
     'Multiply the ARV by 70%% and subtract the rehab cost to get a maximum offer. With an ARV of %s and a %s rehab that is %s.' % (usd(arv_est), usd(EX['rehab']), usd(mao))),
]
script5 = """
function upd() {
  var pp = [];
  for (var i = 1; i <= 3; i++) { var p = num('a-p' + i), s = num('a-s' + i); if (p > 0 && s > 0) pp.push(Math.round(p / s * 100) / 100); }
  var sq = num('a-sqft');
  if (!pp.length || !(sq > 0)) { $('a-ppsf').textContent = '—'; $('a-arv').textContent = '—'; $('a-range').textContent = '—'; return; }
  var avg = Math.round(pp.reduce(function(a, b) { return a + b; }, 0) / pp.length * 100) / 100, adj = num('a-adj');
  $('a-ppsf').textContent = '$' + avg.toFixed(2);
  $('a-arv').textContent = usd(avg * sq + adj);
  $('a-range').textContent = usd(Math.min.apply(null, pp) * sq + adj) + ' – ' + usd(Math.max.apply(null, pp) * sq + adj);
}
['a-p1','a-s1','a-p2','a-s2','a-p3','a-s3','a-sqft','a-adj'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
"""

# ═════════════ 6. Fix and flip loans ═════════════
import math
def usd_u(n): return usd(math.floor(n + 0.5))   # round halves up, as the page calculator's Math.round does
def grade(margin): return 'A' if margin >= 20 else 'B' if margin >= 15 else 'C' if margin >= 10 else 'D' if margin >= 5 else 'F'
GRADE_WORD = {'A': 'excellent', 'B': 'good', 'C': 'fair', 'D': 'thin', 'F': 'poor'}
FL = dict(pp=80, rp=100, cap=75)                 # % of purchase, % of rehab, cap as % of ARV
FL['adv'] = EX['purchase'] * FL['pp'] / 100      # funded at closing
FL['hold'] = EX['rehab'] * FL['rp'] / 100        # rehab holdback, released in draws
FL['loan'] = FL['adv'] + FL['hold']
FL['cap_amt'] = EX['arv'] * FL['cap'] / 100
assert FL['loan'] <= FL['cap_amt'] and FL['adv'] == EX['loan']
FL['cost'] = EX['purchase'] + EX['rehab']
FL['ltc'] = FL['loan'] / FL['cost'] * 100
FL['ltarv'] = FL['loan'] / EX['arv'] * 100
FL['down'] = EX['purchase'] - FL['adv']
FL['points'] = FL['loan'] * EX['points'] / 100
FL['pay_start'] = FL['adv'] * EX['rate'] / 100 / 12
FL['pay_full'] = FL['loan'] * EX['rate'] / 100 / 12
FL['int_full'] = FL['pay_full'] * EX['months']
FL['int_drawn'] = (FL['adv'] + FL['hold'] / 2) * EX['rate'] / 100 / 12 * EX['months']
FL['fin'] = FL['int_full'] + FL['points']
FL['net'] = EX['arv'] - (FL['cost'] + EX['buy_close'] + FL['points'] + FL['int_full'] + EX['carry'] + EX['sell_cost'])
FL['margin'] = FL['net'] / EX['arv'] * 100
FL['cash'] = FL['down'] + (EX['rehab'] - FL['hold']) + EX['buy_close'] + FL['points'] + FL['int_full'] + EX['carry']
FL['cash_roi'] = FL['net'] / FL['cash'] * 100
FL['grade'] = grade(FL['margin'])
EX_MARGIN = EX['net'] / EX['arv'] * 100
ANALYZE_FL = ('/analyze?src=calc&from=guide-loans&p=%d&v=%d&r-other=%d&m=%d&l=%d&r=%g&cb=%g&cs=%g&t=350&i=250&pts=%g'
              % (EX['purchase'], EX['arv'], EX['rehab'], EX['months'], FL['loan'], EX['rate'],
                 EX['buy_close_pct'], EX['sell_pct'], EX['points']))
SRC['kiavi'] = ('Kiavi, fix-and-flip loan terms as advertised on its own site (checked December 3, 2026)',
                'https://www.kiavi.com/loans/fix-and-flip')
SRC['kiavidraw'] = ('Kiavi blog, how the fix-and-flip draw process works (updated October 27, 2026)',
                    'https://www.kiavi.com/blog/how-fix-and-flip-draw-process-works')
SRC['rcn'] = ('RCN Capital, Fix and Flip Loans for Brokers: How to Structure Deals Right (April 22, 2026)',
              'https://rcncapital.com/blog/fix-and-flip-loans-for-brokers-how-to-structure-deals-right')
body6 = """
  <div class="answer"><p><strong>Short answer:</strong> a fix and flip loan is a short-term, interest-only loan that funds part of the purchase and, usually, most or all of the rehab. The lender sizes it two ways, as a share of your cost (loan-to-cost) and as a share of the after-repair value, and lends the smaller amount. The purchase portion is funded at closing; the rehab portion is held back and paid out in draws as work is finished. You pay points up front, interest monthly, and the balance when you sell.</p></div>

  <h2>How the loan amount is set</h2>
  <p>Three numbers decide how much you can borrow:</p>
  <ul>
    <li><strong>Share of the purchase price</strong> the lender will fund at closing.</li>
    <li><strong>Share of the rehab budget</strong> the lender will fund through draws.</li>
    <li><strong>A cap as a share of after-repair value (ARV)</strong> that the whole loan cannot exceed.</li>
  </ul>
  <div class="formula-box">Loan = the smaller of:<br>&nbsp;&nbsp;(Purchase price × purchase %%) + (Rehab budget × rehab %%)<br>&nbsp;&nbsp;ARV × ARV cap %%<br>Loan-to-cost (LTC) = Loan ÷ (Purchase price + Rehab budget)</div>
  <p>%(rcn)s, a private lender, defines loan-to-cost as the loan amount divided by the overall cost of the project, purchase plus renovation. It describes a typical 2026 structure as <strong>80%% of the purchase price, up to 100%% of rehab costs, with the total loan capped at 70%% to 75%% of ARV</strong>. It also says experience moves the numbers: around 75%% loan-to-cost for a first-time flipper, and up to 90%% of the purchase price for experienced investors.</p>
  <p>Advertised maximums run higher than that. %(kiavi)s advertises up to 100%% of the purchase price and 100%% of rehab cost, capped at 80%% of ARV, on loans from $100,000 to $5 million. %(newsilver)s puts a standard first-position fix-and-flip loan at 65%% to 75%% of value. Treat a lender's headline figure as a ceiling, not as what you will be offered.</p>
  <p>The ARV cap matters most on deals bought close to their finished value. If the cap is the smaller number, the lender trims the loan and you bring the difference in cash. That is also why your ARV has to hold up: the lender will check it against its own valuation. See <a href="/how-to-calculate-arv">how to calculate ARV</a>.</p>

  <h2>The rehab holdback and draws</h2>
  <p>The rehab money is not handed over at closing. It sits in a holdback and is released in stages. The %(kiavidraw)s describes the usual sequence:</p>
  <ol>
    <li>You finish a phase of the work, and generally pay for it. Each draw is a reimbursement, not an advance.</li>
    <li>You submit a draw request.</li>
    <li>The work is inspected, by a third-party inspector or, on some loans, from photos you submit.</li>
    <li>The lender's draw team reviews the inspection.</li>
    <li>The funds are wired to you, less a per-draw processing fee.</li>
  </ol>
  <p>Three details from the same article are worth planning around. Most lenders release no more than 90%% of the holdback before the final draw and keep the last 10%% until the project is complete. Your monthly interest payments typically have to be current before a draw is paid. And a cap on the number of draws is common, often 20 per project.</p>
  <p>The practical consequence: even with 100%% of the rehab financed, you need working cash to pay contractors for the first phase and to cover the gap before each draw arrives. Kiavi's article calls a contingency of 10%% to 20%% of the renovation budget a widely used practice.</p>

  <h2>Rates, points and terms in 2026</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Term</th><th>What the sources report</th></tr></thead>
    <tbody>
      <tr><td><strong>Interest rate</strong></td><td>10%% to 12%% on a standard first-position fix-and-flip loan; 8.5%% to 10.5%% for a strong borrower on a low-risk deal (New Silver, August 2026). Kiavi advertises rates "as low as 8.25%%".</td></tr>
      <tr><td><strong>Points</strong></td><td>1.5 to 2.5 points on a standard fix-and-flip loan; 1.5 to 3 across hard money loans generally (New Silver). One point is 1%% of the loan amount, paid at closing.</td></tr>
      <tr><td><strong>Length</strong></td><td>Standard agreements last 6 to 18 months and may require only interest payments during that time (RCN Capital). Kiavi offers 12, 18 and 24-month terms.</td></tr>
      <tr><td><strong>Speed</strong></td><td>Closings in as little as 5 to 10 business days (New Silver); in as few as 7 days (Kiavi).</td></tr>
    </tbody>
  </table></div>
  <p>These are ranges to compare quotes against, not offers. Your rate depends on your experience, credit, the leverage you ask for and the property. For the payment arithmetic on its own, see <a href="/hard-money-loan-payments">how to calculate hard money loan payments</a>.</p>

  <h2>Worked example</h2>
  <p>An illustration, using the same deal as our other guides: buy at %(purchase)s, spend %(rehab)s on rehab, sell at %(arv)s after %(months)s months. The loan funds %(pp)s%% of the purchase and %(rp)s%% of the rehab, capped at %(cap)s%% of ARV, at %(rate)s%% with %(pts)s points.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Step</th><th>Working</th><th class="num">Result</th></tr></thead>
    <tbody>
      <tr><td>Funded at closing</td><td>%(purchase)s × %(pp)s%%</td><td class="num">%(adv)s</td></tr>
      <tr><td>Rehab holdback</td><td>%(rehab)s × %(rp)s%%</td><td class="num">%(hold)s</td></tr>
      <tr class="total"><td>Total loan</td><td>%(adv)s + %(hold)s</td><td class="num">%(loan)s</td></tr>
      <tr><td>ARV cap check</td><td>%(arv)s × %(cap)s%% = %(capamt)s, above the loan, so no trim</td><td class="num">OK</td></tr>
      <tr><td>Loan-to-cost</td><td>%(loan)s ÷ %(cost)s</td><td class="num">%(ltc)s</td></tr>
      <tr><td>Loan-to-ARV</td><td>%(loan)s ÷ %(arv)s</td><td class="num">%(ltarv)s</td></tr>
      <tr><td>Down payment</td><td>%(purchase)s − %(adv)s</td><td class="num">%(down)s</td></tr>
      <tr><td>Points at closing</td><td>%(loan)s × %(pts)s%%</td><td class="num">%(points)s</td></tr>
      <tr><td>Monthly interest, before any draw</td><td>%(adv)s × %(rate)s%% ÷ 12</td><td class="num">%(paystart)s</td></tr>
      <tr><td>Monthly interest, fully drawn</td><td>%(loan)s × %(rate)s%% ÷ 12</td><td class="num">%(payfull)s</td></tr>
    </tbody>
  </table></div>

  <h3>Interest: full balance or only what you have drawn</h3>
  <p>Lenders charge interest on the holdback in one of two ways, and none of the lender pages cited here says which it uses, so ask. Charged on the full %(loan)s from day one, interest over %(months)s months is <strong>%(intfull)s</strong>. Charged only on what has been drawn, and assuming the draws are spread evenly so that half the holdback is outstanding on average, it is about <strong>%(intdrawn)s</strong>.</p>
  <p>With interest on the full balance, the deal nets <strong>%(net)s</strong>, which is %(margin)s of ARV. FlipIQ's analyzer grades that %(grade)s (%(gradeword)s): profitable on paper, with little room for a rehab overrun or a slow sale. The analyzer charges interest on the full loan amount for the whole hold, so it shows the same figure.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>

  <div class="calc-card">
    <h3>Fix and flip loan calculator</h3>
    <div class="calc-grid">
      <div class="form-group"><label for="l-purchase">Purchase price ($)</label><input id="l-purchase" type="number" inputmode="decimal" value="%(purchase_raw)s" /></div>
      <div class="form-group"><label for="l-rehab">Rehab budget ($)</label><input id="l-rehab" type="number" inputmode="decimal" value="%(rehab_raw)s" /></div>
      <div class="form-group"><label for="l-arv">After-repair value ($)</label><input id="l-arv" type="number" inputmode="decimal" value="%(arv_raw)s" /></div>
      <div class="form-group"><label for="l-pp">Purchase financed (%%)</label><input id="l-pp" type="number" inputmode="decimal" value="%(pp)s" /></div>
      <div class="form-group"><label for="l-rp">Rehab financed (%%)</label><input id="l-rp" type="number" inputmode="decimal" value="%(rp)s" /></div>
      <div class="form-group"><label for="l-cap">ARV cap (%%)</label><input id="l-cap" type="number" inputmode="decimal" value="%(cap)s" /></div>
      <div class="form-group"><label for="l-rate">Annual rate (%%)</label><input id="l-rate" type="number" inputmode="decimal" step="0.25" value="%(rate)s" /></div>
      <div class="form-group"><label for="l-points">Points (%%)</label><input id="l-points" type="number" inputmode="decimal" step="0.25" value="%(pts)s" /></div>
      <div class="form-group"><label for="l-months">Months held</label><input id="l-months" type="number" inputmode="decimal" value="%(months)s" /></div>
      <div class="form-group"><label for="l-method">Interest charged on</label><select id="l-method"><option value="full" selected>Full loan from day one</option><option value="drawn">Only what is drawn</option></select></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Total loan</div><div class="v" id="l-loan"></div></div>
      <div class="tile"><div class="k">Loan-to-cost</div><div class="v" id="l-ltc"></div></div>
      <div class="tile"><div class="k">Loan-to-ARV</div><div class="v" id="l-ltarv"></div></div>
      <div class="tile"><div class="k">Down payment</div><div class="v" id="l-down"></div></div>
      <div class="tile"><div class="k">Points</div><div class="v" id="l-pts"></div></div>
      <div class="tile"><div class="k">Monthly interest, fully drawn</div><div class="v" id="l-pay"></div></div>
      <div class="tile"><div class="k">Interest over the hold</div><div class="v" id="l-int"></div></div>
      <div class="tile"><div class="k">Total financing cost</div><div class="v" id="l-tot"></div></div>
    </div>
    <p class="note" id="l-note" style="margin-top:12px"></p>
    <p class="note">"Only what is drawn" assumes even draws, so half the holdback is outstanding on average. Down payment excludes closing costs and any rehab the loan does not cover. The <a href="/hard-money-loan-calculator">hard money loan calculator</a> adds taxes and insurance.</p>
  </div>

  <h2>Financing the rehab: less cash in, less profit out</h2>
  <p>Here is the same illustrative deal with two loans at the same rate and points. One funds %(pp)s%% of the purchase only, as in our <a href="/cost-to-flip-a-house">cost guide</a>. The other also funds the rehab, with interest on the full balance.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th></th><th class="num">Purchase only</th><th class="num">Purchase + rehab</th></tr></thead>
    <tbody>
      %(cmprows)s
    </tbody>
  </table></div>
  <p>Borrowing the rehab costs %(extra)s more in interest and points, and it cuts the cash you need by %(saved)s. The return on your cash goes up while the profit, and the margin for error, go down. The cash figure for the second loan still does not include the working cash needed to pay for each phase before its draw arrives.</p>

  <h2>What to ask every lender</h2>
  <ul>
    <li><strong>How is the loan sized?</strong> Share of purchase, share of rehab, and the ARV cap, and whose ARV is used.</li>
    <li><strong>Is interest charged on the full loan or only on drawn funds?</strong></li>
    <li><strong>How do draws work?</strong> Fee per draw, who inspects, how much is held until completion, and how long funds take to arrive.</li>
    <li><strong>What does it cost if the project runs long?</strong> Extension fees, and any minimum interest if you pay off early.</li>
    <li><strong>What other fees are there</strong> besides points: processing, underwriting, documents, valuation?</li>
    <li><strong>What cash reserves do you need to show?</strong> RCN Capital advises borrowers to keep at least six months of carrying costs on hand.</li>
  </ul>
  <p>Loan terms vary by lender, borrower and deal. Get the terms in writing, and have an attorney or another qualified professional review the loan documents before you sign.</p>

  <h2>Showing a lender your numbers</h2>
  <p>A lender wants the purchase price, rehab budget, ARV, timeline and projected profit in one place. FlipIQ's analyzer works those out from your inputs for free, and FlipIQ Pro turns a deal into a lender-ready PDF report. The <a href="/for-lenders">page for lenders</a> explains what the report shows and what FlipIQ does and does not verify. Lenders and brokers who want a flip calculator on their own site can <a href="/embed">embed FlipIQ's</a>. FlipIQ is not a lender or a broker and has no affiliation with the lenders cited on this page.</p>
""" % dict(
    rcn=cite('rcn'), kiavi=cite('kiavi'), kiavidraw=cite('kiavidraw'), newsilver=cite('newsilver'),
    purchase=usd(EX['purchase']), rehab=usd(EX['rehab']), arv=usd(EX['arv']), months=EX['months'],
    purchase_raw=EX['purchase'], rehab_raw=EX['rehab'], arv_raw=EX['arv'],
    pp=FL['pp'], rp=FL['rp'], cap=FL['cap'], rate='%g' % EX['rate'], pts='%g' % EX['points'],
    adv=usd_u(FL['adv']), hold=usd_u(FL['hold']), loan=usd_u(FL['loan']), capamt=usd_u(FL['cap_amt']),
    cost=usd(FL['cost']), ltc=pct(FL['ltc']), ltarv=pct(FL['ltarv']), down=usd_u(FL['down']),
    points=usd_u(FL['points']), paystart=usd_u(FL['pay_start']), payfull=usd_u(FL['pay_full']),
    intfull=usd_u(FL['int_full']), intdrawn=usd_u(FL['int_drawn']),
    net=usd_u(FL['net']), margin=pct(FL['margin']), grade=FL['grade'], gradeword=GRADE_WORD[FL['grade']],
    analyze=ANALYZE_FL,
    cmprows=''.join('<tr%s><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        ' class="total"' if tot else '', lab, a, b) for lab, a, b, tot in [
        ('Loan amount', usd(EX['loan']), usd_u(FL['loan']), 0),
        ('Loan-to-cost', pct(EX['loan'] / FL['cost'] * 100), pct(FL['ltc']), 0),
        ('Down payment', usd(EX['down']), usd_u(FL['down']), 0),
        ('Rehab paid from your own cash', usd(EX['rehab']), usd_u(EX['rehab'] - FL['hold']), 0),
        ('Points', usd(EX['points_cost']), usd_u(FL['points']), 0),
        ('Interest over %d months' % EX['months'], usd(EX['interest']), usd_u(FL['int_full']), 0),
        ('Cash needed, including closing, interest and holding costs', usd(EX['cash_in']), usd_u(FL['cash']), 0),
        ('Net profit', usd(EX['net']), usd_u(FL['net']), 1),
        ('Profit as a share of ARV (FlipIQ grade)', '%s (%s)' % (pct(EX_MARGIN), grade(EX_MARGIN)), '%s (%s)' % (pct(FL['margin']), FL['grade']), 0),
        ('Return on cash needed', pct(EX['cash_roi']), pct(FL['cash_roi']), 0),
    ]),
    extra=usd_u(FL['fin'] - EX['finance_total']), saved=usd_u(EX['cash_in'] - FL['cash']),
)
faqs6 = [
    ('What is a fix and flip loan?',
     'A short-term, interest-only loan for buying and renovating a property to resell. It funds part of the purchase at closing and usually part or all of the rehab through draws, and it is repaid in full when the property sells. RCN Capital says standard agreements last 6 to 18 months.'),
    ('How much do you have to put down on a fix and flip loan?',
     'It depends on the share of the purchase the lender funds. RCN Capital describes 80%% of the purchase price as a typical 2026 structure, which leaves 20%% down plus closing costs and points. In the example on this page that is a %s down payment on a %s purchase.' % (usd_u(FL['down']), usd(EX['purchase']))),
    ('What is loan-to-cost on a fix and flip loan?',
     'Loan-to-cost is the loan amount divided by the total project cost, purchase price plus rehab budget. In the example on this page a %s loan against %s of cost is %s loan-to-cost.' % (usd_u(FL['loan']), usd(FL['cost']), pct(FL['ltc']))),
    ('How do rehab draws work?',
     'The rehab part of the loan is held back at closing. After you complete a phase of work, you request a draw, the work is inspected, and the lender reimburses you, less a per-draw fee. Kiavi says most lenders keep the last 10% of the holdback until the project is complete.'),
    ('What are fix and flip loan rates in 2026?',
     'New Silver reported in August 2026 that a standard first-position fix-and-flip loan runs 10% to 12% with 1.5 to 2.5 points, and 8.5% to 10.5% for strong borrowers on low-risk deals. Your own quote depends on experience, credit, leverage and the property.'),
    ('Can you get 100% financing on a fix and flip?',
     'Some lenders advertise it. Kiavi advertises up to 100% of the purchase price and 100% of rehab cost, capped at 80% of after-repair value. An advertised maximum is a ceiling, not what every borrower is offered. The ARV cap can reduce the loan, and you still pay closing costs, points, interest and holding costs in cash.'),
]
script6 = """
function upd() {
  var p = num('l-purchase'), rh = num('l-rehab'), arv = num('l-arv'), r = num('l-rate') / 100 / 12, m = num('l-months');
  var hold = rh * num('l-rp') / 100, loan = p * num('l-pp') / 100 + hold, cap = arv * num('l-cap') / 100, capped = cap > 0 && loan > cap;
  if (capped) loan = cap;
  hold = Math.min(hold, loan);
  var adv = loan - hold, pts = loan * num('l-points') / 100;
  var interest = ($('l-method').value === 'drawn' ? adv + hold / 2 : loan) * r * m;
  $('l-loan').textContent = usd(loan);
  $('l-ltc').textContent = (p + rh) > 0 ? (loan / (p + rh) * 100).toFixed(1) + '%' : '—';
  $('l-ltarv').textContent = arv > 0 ? (loan / arv * 100).toFixed(1) + '%' : '—';
  $('l-down').textContent = usd(p - adv);
  $('l-pts').textContent = usd(pts);
  $('l-pay').textContent = usd(loan * r);
  $('l-int').textContent = usd(interest);
  $('l-tot').textContent = usd(interest + pts);
  $('l-note').textContent = capped ? 'The ARV cap is the smaller number here, so the loan is trimmed to ' + usd(cap) + ' and the difference comes from your cash.' : '';
}
['l-purchase','l-rehab','l-arv','l-pp','l-rp','l-cap','l-rate','l-points','l-months','l-method'].forEach(function(id){ $(id).addEventListener('input', upd); $(id).addEventListener('change', upd); });
upd();
"""

# ═════════════ 7. The BRRRR method ═════════════
def mortgage(principal, annual_pct, years=30):
    r, n = annual_pct / 100 / 12, years * 12
    return principal / n if r == 0 else principal * r / (1 - (1 + r) ** -n)
def usd_s(n):                                    # signed, rounded like the page calculator
    v = math.floor(abs(n) + 0.5)
    return ('-' if n < 0 and v else '') + usd(v)
# Rent is an assumption for the illustration; the other rental inputs are the analyzer's defaults.
BR = dict(rent=2900, ltv=75, rate=7.5, vac=5, mgmt=8, maint=1, capex=1)
BR['pre'] = EX['buy_close'] + EX['points_cost'] + EX['interest'] + EX['carry']   # costs before the refinance, besides price and rehab
BR['in'] = EX['purchase'] + EX['rehab'] + BR['pre']                              # all-in cost
assert BR['in'] == EX['total_cost'] - EX['sell_cost']
def brrrr(ltv, rent=None, rate=None):
    rent = BR['rent'] if rent is None else rent
    rate = BR['rate'] if rate is None else rate
    d = dict(loan=EX['arv'] * ltv / 100)
    d['pay'] = mortgage(d['loan'], rate)
    d['left'] = BR['in'] - d['loan']
    d['egi'] = rent * (1 - BR['vac'] / 100)
    d['mgmt'] = d['egi'] * BR['mgmt'] / 100
    d['upkeep'] = EX['arv'] * (BR['maint'] + BR['capex']) / 100 / 12
    d['noi'] = d['egi'] - d['mgmt'] - EX['carry_month'] - d['upkeep']
    d['cf'] = d['noi'] - d['pay']
    d['coc'] = d['cf'] * 12 / d['left'] * 100 if d['left'] > 0 else None
    d['dscr'] = rent / (d['pay'] + EX['carry_month'])          # the lender's version: rent over PITIA
    d['dscr_noi'] = d['noi'] / d['pay']                         # the analyzer's version
    return d
B75 = brrrr(BR['ltv'])
BR['back'] = B75['loan'] - EX['loan']                           # refinance proceeds after paying off the first loan
assert abs((EX['cash_in'] - BR['back']) - B75['left']) < 0.01   # two routes to the same cash left in
BR['breakeven_rent'] = (B75['pay'] + EX['carry_month'] + B75['upkeep']) / ((1 - BR['vac'] / 100) * (1 - BR['mgmt'] / 100))
BR['equity'] = EX['arv'] - B75['loan']
ANALYZE_BR = ANALYZE_EX.format(from_='guide-brrrr') + '&rent=%d' % BR['rent']
SRC['fanniecash'] = ('Fannie Mae Selling Guide B2-1.3-03, Cash-Out Refinance Transactions (version dated December 10, 2025; checked December 10, 2026)',
                     'https://selling-guide.fanniemae.com/sel/b2-1.3-03/cash-out-refinance-transactions')
SRC['fanniematrix'] = ('Fannie Mae Eligibility Matrix, August 5, 2026',
                       'https://singlefamily.fanniemae.com/media/20786/display')
SRC['kiavidscr'] = ('Kiavi, DSCR rental loan terms as advertised on its own site (checked December 10, 2026)',
                    'https://www.kiavi.com/loans/dscr')
SRC['kiavibrrrr'] = ('Kiavi blog, DSCR loan for BRRRR: how the refinance step works (May 11, 2026)',
                     'https://www.kiavi.com/blog/dscr-loan-for-brrrr-how-the-refinance-step-works')
SRC['rcndscr'] = ('RCN Capital, When DSCR Loans Make Sense for Repeat Investors (December 23, 2025)',
                  'https://rcncapital.com/blog/when-dscr-loans-make-sense-for-repeat-investors')
SRC['pmms'] = ('Freddie Mac, Primary Mortgage Market Survey (week of December 3, 2026)',
               'https://www.freddiemac.com/pmms')
def ltv_row(l):
    d = brrrr(l)
    return '<tr><td>%d%%</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        l, usd_u(d['loan']), usd_s(d['left']), usd_u(d['pay']), usd_s(d['cf']),
        pct(d['coc']) if d['coc'] is not None else 'n/a')
body7 = """
  <div class="answer"><p><strong>Short answer:</strong> BRRRR stands for Buy, Rehab, Rent, Refinance, Repeat. You buy a property that needs work, renovate it, rent it out, then replace the short-term purchase loan with a long-term mortgage sized on the new, higher value. If that mortgage is large enough it returns most or all of the cash you put in, and you use the cash for the next property. The deal works only if two numbers hold at once: the refinance has to cover most of your all-in cost, and the rent has to cover the new payment and the running costs.</p></div>

  <h2>The five steps</h2>
  <ol>
    <li><strong>Buy</strong> below finished value, usually with cash or a short-term loan. The discount is what the refinance later turns back into cash. See <a href="/fix-and-flip-loans">how fix and flip loans work</a> for the short-term loan.</li>
    <li><strong>Rehab</strong> to rentable condition. The work is what raises the appraised value, so the after-repair value (ARV) has to be supported by sold comparables. See <a href="/how-to-calculate-arv">how to calculate ARV</a>.</li>
    <li><strong>Rent</strong> it. The rent, and often a signed lease, is what the long-term lender underwrites.</li>
    <li><strong>Refinance</strong> into a long-term mortgage based on the appraised value. The new loan pays off the first one, and what is left over comes back to you.</li>
    <li><strong>Repeat</strong> with the cash you recovered.</li>
  </ol>

  <h2>The math</h2>
  <div class="formula-box">All-in cost = Purchase price + Rehab + Buying costs + Loan points + Interest and holding costs until the refinance<br>Refinance loan = Appraised value × Refinance loan-to-value %%<br>Cash left in = All-in cost − Refinance loan<br>Monthly cash flow = Rent − vacancy − management − taxes − insurance − maintenance and reserves − new mortgage payment<br>Cash-on-cash return = Annual cash flow ÷ Cash left in</div>
  <p>If cash left in is zero or negative, the refinance returned everything you put in. That is the outcome the method is known for, and it needs a purchase far enough below ARV. It is not the normal result of an average deal.</p>

  <h2>Worked example</h2>
  <p>An illustration, using the same deal as our other guides: buy at %(purchase)s with a %(loan)s short-term loan at %(rate)s%% and %(pts)s points, spend %(rehab)s on rehab, and reach an appraised value of %(arv)s after %(months)s months. Instead of selling, you rent it for an assumed %(rent)s a month and refinance at %(ltv)s%% of value into a 30-year loan at %(rrate)s%%. The rent is an assumption for the example, not market data.</p>
  <h3>Step 1: what you have in the deal</h3>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Line</th><th class="num">Amount</th></tr></thead>
    <tbody>%(inrows)s</tbody>
  </table></div>
  <h3>Step 2: the refinance</h3>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Step</th><th>Working</th><th class="num">Result</th></tr></thead>
    <tbody>
      <tr><td>Refinance loan</td><td>%(arv)s × %(ltv)s%%</td><td class="num">%(rloan)s</td></tr>
      <tr><td>Cash left in</td><td>%(allin)s − %(rloan)s</td><td class="num">%(left)s</td></tr>
      <tr><td>Share of all-in cost recovered</td><td>%(rloan)s ÷ %(allin)s</td><td class="num">%(recov)s</td></tr>
      <tr><td>Equity after the refinance</td><td>%(arv)s − %(rloan)s</td><td class="num">%(equity)s</td></tr>
    </tbody>
  </table></div>
  <p>The same answer from the cash side: the new loan pays off the %(loan)s short-term loan and returns %(back)s to you. You had put in %(cashin)s of your own cash (down payment, rehab, closing costs, points, interest and holding costs), so %(cashin)s − %(back)s = <strong>%(left)s</strong> stays in the property. The refinance has its own closing costs, which are not included here; ask the lender for an estimate and add them to the cash left in.</p>
  <h3>Step 3: the rent against the new payment</h3>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Per month</th><th class="num">Amount</th></tr></thead>
    <tbody>%(cfrows)s</tbody>
  </table></div>
  <p>So at %(ltv)s%% this deal gets %(recov)s of its cost back and then <strong>loses about %(cfabs)s a month</strong>. Rent would have to be about %(berent)s a month to break even. The deal is not broken; it is over-borrowed for its rent. That is the central trade-off in BRRRR: every dollar you pull out raises the payment.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>
  <p class="note" style="margin-top:10px">The link loads the deal with the %(rent)s rent. Open the BRRRR tab to see the same cash left in and monthly cash flow. The analyzer's rental defaults (5%% vacancy, 8%% management, 1%% of value a year each for maintenance and reserves, a 30-year loan at 7.5%% for 75%% of ARV) are the ones used here, and you can change them. See <a href="/how-flipiq-calculates">how FlipIQ calculates</a>.</p>

  <h2>Pull out more cash, or keep more cash flow</h2>
  <p>The same illustrative deal refinanced at four loan-to-value levels, everything else unchanged:</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Refinance LTV</th><th class="num">New loan</th><th class="num">Cash left in</th><th class="num">Payment</th><th class="num">Monthly cash flow</th><th class="num">Cash-on-cash</th></tr></thead>
    <tbody>%(ltvrows)s</tbody>
  </table></div>
  <p>At %(lowltv)s%% the property pays its way, and %(lowleft)s of your cash stays in it. Neither end is wrong. Decide before you buy which you need more, the cash back or the monthly income, and check that the deal can deliver it at the rate and loan-to-value a lender will actually give you.</p>

  <div class="calc-card">
    <h3>BRRRR calculator</h3>
    <div class="calc-grid">
      <div class="form-group"><label for="b-purchase">Purchase price ($)</label><input id="b-purchase" type="number" inputmode="decimal" value="%(purchase_raw)s" /></div>
      <div class="form-group"><label for="b-rehab">Rehab ($)</label><input id="b-rehab" type="number" inputmode="decimal" value="%(rehab_raw)s" /></div>
      <div class="form-group"><label for="b-other">Closing, points, interest and holding ($)</label><input id="b-other" type="number" inputmode="decimal" value="%(pre_raw)s" /></div>
      <div class="form-group"><label for="b-arv">Appraised value after rehab ($)</label><input id="b-arv" type="number" inputmode="decimal" value="%(arv_raw)s" /></div>
      <div class="form-group"><label for="b-ltv">Refinance LTV (%%)</label><input id="b-ltv" type="number" inputmode="decimal" value="%(ltv)s" /></div>
      <div class="form-group"><label for="b-rate">Refinance rate (%%)</label><input id="b-rate" type="number" inputmode="decimal" step="0.125" value="%(rrate)s" /></div>
      <div class="form-group"><label for="b-rent">Monthly rent ($)</label><input id="b-rent" type="number" inputmode="decimal" value="%(rent_raw)s" /></div>
      <div class="form-group"><label for="b-ti">Taxes and insurance ($/mo)</label><input id="b-ti" type="number" inputmode="decimal" value="%(ti_raw)s" /></div>
      <div class="form-group"><label for="b-vac">Vacancy (%%)</label><input id="b-vac" type="number" inputmode="decimal" value="%(vac)s" /></div>
      <div class="form-group"><label for="b-mgmt">Management (%% of rent)</label><input id="b-mgmt" type="number" inputmode="decimal" value="%(mgmt)s" /></div>
      <div class="form-group"><label for="b-upkeep">Maintenance and reserves (%% of value a year)</label><input id="b-upkeep" type="number" inputmode="decimal" step="0.25" value="%(upkeep)s" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">All-in cost</div><div class="v" id="b-in"></div></div>
      <div class="tile"><div class="k">Refinance loan</div><div class="v" id="b-loan"></div></div>
      <div class="tile"><div class="k">Cash left in</div><div class="v" id="b-left"></div></div>
      <div class="tile"><div class="k">New payment</div><div class="v" id="b-pay"></div></div>
      <div class="tile"><div class="k">Monthly cash flow</div><div class="v" id="b-cf"></div></div>
      <div class="tile"><div class="k">Cash-on-cash</div><div class="v" id="b-coc"></div></div>
      <div class="tile"><div class="k">DSCR (rent ÷ payment, taxes, insurance)</div><div class="v" id="b-dscr"></div></div>
    </div>
    <p class="note" id="b-note" style="margin-top:12px"></p>
    <p class="note">Assumes a 30-year fixed-rate loan with principal and interest, and no HOA dues or refinance closing costs. The <a href="/brrrr-calculator">BRRRR calculator</a> and the <a href="/rental-cash-flow-calculator">rental cash flow calculator</a> break the inputs out further.</p>
  </div>

  <h2>What the refinance lender will check</h2>
  <p>Step four is where most BRRRR plans meet their limits. These are the rules as the sources below state them; each lender sets its own.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Check</th><th>What the sources say</th></tr></thead>
    <tbody>
      <tr><td><strong>Loan-to-value</strong></td><td>For a conventional cash-out refinance of an investment property, the %(fanniematrix)s allows up to 75%% for one unit and 70%% for two to four units (loans underwritten through its automated system). %(rcndscr)s lists up to 75%% for cash-out on its one-to-four-unit DSCR loans. The %(kiavibrrrr)s says cash-out is typically 70%% to 75%% of appraised value; Kiavi's product page advertises up to 80%%.</td></tr>
      <tr><td><strong>Waiting period ("seasoning")</strong></td><td>Under %(fanniecash)s, at least one borrower must have been on title for six months before the new loan is disbursed, and a first mortgage being paid off must be at least 12 months old, measured from note date to note date. Private lenders can be shorter: %(kiavidscr)s says cash-out is available after 90 days of ownership.</td></tr>
      <tr><td><strong>If you bought with cash</strong></td><td>Fannie Mae's "delayed financing" exception allows a cash-out refinance within six months of a purchase made with no mortgage financing. The new loan cannot exceed your documented initial investment plus financed closing costs, prepaid fees and points, so it returns what you paid, not a share of the new value.</td></tr>
      <tr><td><strong>Rent coverage (DSCR)</strong></td><td>Lenders that qualify the property instead of your income use the debt service coverage ratio. Kiavi defines it as the qualifying monthly rent divided by the monthly payment including principal, interest, taxes, insurance and association dues, and uses the lower of the lease rent and 110%% of the appraiser's market rent. RCN Capital says most lenders prefer 1.1 or greater; Kiavi advertises ratios as low as 0.8 and says many lenders consider 1.25 or higher healthy.</td></tr>
      <tr><td><strong>Rate</strong></td><td>%(pmms)s put the average 30-year fixed-rate mortgage at 7.21%% for the week of December 3, 2026. Kiavi advertises DSCR rates "as low as 6.375%%" and RCN Capital 30-year terms "starting at 5.50%%"; those are floors, not typical quotes. The example uses 7.5%%, the analyzer's default, as an assumption.</td></tr>
      <tr><td><strong>Prepayment</strong></td><td>Some DSCR loans carry a prepayment penalty. Kiavi advertises no prepayment penalty after year three; ask any lender what applies before then if you may sell or refinance again early.</td></tr>
    </tbody>
  </table></div>
  <p>One thing to notice in the example: a lender's DSCR is not your cash flow. The example's rent of %(rent)s against a payment, taxes and insurance of %(pitia)s is a DSCR of <strong>%(dscr)s</strong>, which clears every threshold above. The property still loses money each month once vacancy, management, maintenance and reserves are counted. Passing the lender's test does not mean the rental pays.</p>
  <p>Lending rules change and vary by lender, loan type and borrower. Confirm the terms with the lender in writing, and have an attorney or another qualified professional review loan documents before you sign.</p>

  <h2>Refinance and keep, or sell?</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th></th><th class="num">Sell (flip)</th><th class="num">Keep (BRRRR at %(ltv)s%%)</th></tr></thead>
    <tbody>
      <tr><td>Cash result (the flip is after %(sellp)s%% selling costs)</td><td class="num">%(net)s net profit</td><td class="num">%(left)s still in the deal</td></tr>
      <tr><td>What you hold afterwards</td><td class="num">Nothing</td><td class="num">%(equity)s of equity</td></tr>
      <tr><td>Monthly</td><td class="num">None</td><td class="num">%(cf)s at the assumed rent</td></tr>
    </tbody>
  </table></div>
  <p>Sold, the example nets %(net)s, which is %(margin)s of ARV. FlipIQ's analyzer grades that %(grade)s (%(gradeword)s). Kept, it leaves you with equity on paper and a small monthly loss. Equity is not profit until you sell or borrow against it, and it moves with the market. The two exits are also taxed differently, and a refinance has costs of its own, so talk to a tax professional before choosing on the numbers alone. Our guide to <a href="/house-flipping-taxes">how flip profits are taxed</a> covers the sale side.</p>

  <h2>Where BRRRR deals go wrong</h2>
  <ul>
    <li><strong>The appraisal comes in low.</strong> In the example, each $10,000 off the appraised value is %(per10k)s less loan at %(ltv)s%% and %(per10k)s more of your cash left in.</li>
    <li><strong>The rehab runs over or runs long.</strong> Every extra dollar and every extra month goes into the all-in cost, and the refinance does not grow to match. Each extra month in the example costs %(permonth)s. Build the budget with the <a href="/house-flipping-cost-estimator">rehab cost estimator</a>.</li>
    <li><strong>The rent does not carry the new loan.</strong> Check cash flow at the refinance payment, not at today's payment.</li>
    <li><strong>The waiting period is longer than the short-term loan.</strong> If the refinance lender wants six or twelve months and your first loan is due sooner, you pay extension fees or refinance on worse terms.</li>
    <li><strong>Rates move between purchase and refinance.</strong> In the example, each 0.5 percentage point on the refinance rate changes the payment by about %(perhalf)s a month.</li>
  </ul>

  <h2>Running a BRRRR deal in FlipIQ</h2>
  <p>FlipIQ's analyzer is built around the flip, and it also has Hold &amp; Rent and BRRRR tabs, on the free plan and on Pro. Enter a monthly rent and it shows cash left in, the refinance loan, equity, monthly cash flow and cash-on-cash return next to the flip result for the same property, with the vacancy, management, maintenance, reserve, refinance loan-to-value and rate assumptions open to edit. The free plan covers 5 analyses a month. The rent and the ARV are figures you enter, so the result is only as good as they are. FlipIQ is not a lender or a broker and has no affiliation with the lenders cited on this page.</p>
""" % dict(
    purchase=usd(EX['purchase']), loan=usd(EX['loan']), rate='%g' % EX['rate'], pts='%g' % EX['points'],
    rehab=usd(EX['rehab']), arv=usd(EX['arv']), months=EX['months'], rent=usd(BR['rent']),
    ltv=BR['ltv'], rrate='%g' % BR['rate'],
    inrows=''.join([
        row('Purchase price', usd(EX['purchase'])),
        row('Rehab', usd(EX['rehab'])),
        row('Buying closing costs (%g%% of purchase)' % EX['buy_close_pct'], usd(EX['buy_close'])),
        row('Loan points (%g%% of %s)' % (EX['points'], usd(EX['loan'])), usd(EX['points_cost'])),
        row('Loan interest (%s a month for %d months)' % (usd(EX['pay']), EX['months']), usd(EX['interest'])),
        row('Taxes, insurance and utilities (%s a month)' % usd(EX['carry_month']), usd(EX['carry'])),
        row('All-in cost', usd(BR['in']), 'total'),
    ]),
    allin=usd(BR['in']), rloan=usd_u(B75['loan']), left=usd_s(B75['left']),
    recov=pct(B75['loan'] / BR['in'] * 100), equity=usd_u(BR['equity']),
    back=usd_u(BR['back']), cashin=usd(EX['cash_in']),
    cfrows=''.join([
        row('Rent', usd(BR['rent'])),
        row('Vacancy (%g%%)' % BR['vac'], '-' + usd_u(BR['rent'] - B75['egi'])),
        row('Management (%g%% of collected rent)' % BR['mgmt'], '-' + usd_u(B75['mgmt'])),
        row('Property taxes and insurance', '-' + usd(EX['carry_month'])),
        row('Maintenance and reserves (%g%% of value a year)' % (BR['maint'] + BR['capex']), '-' + usd_u(B75['upkeep'])),
        row('New mortgage payment (%s at %g%% over 30 years)' % (usd_u(B75['loan']), BR['rate']), '-' + usd_u(B75['pay'])),
        row('Monthly cash flow', usd_s(B75['cf']), 'total'),
    ]),
    cfabs=usd_u(abs(B75['cf'])), cf=usd_s(B75['cf']), berent=usd(round(BR['breakeven_rent'], -1)),
    analyze=ANALYZE_BR,
    ltvrows=''.join(ltv_row(l) for l in (75, 70, 65, 60)),
    lowltv=60, lowleft=usd_s(brrrr(60)['left']),
    purchase_raw=EX['purchase'], rehab_raw=EX['rehab'], pre_raw=BR['pre'], arv_raw=EX['arv'],
    rent_raw=BR['rent'], ti_raw=EX['carry_month'], vac=BR['vac'], mgmt=BR['mgmt'], upkeep=BR['maint'] + BR['capex'],
    fanniematrix=cite('fanniematrix'), fanniecash=cite('fanniecash'), rcndscr=cite('rcndscr'),
    kiavibrrrr=cite('kiavibrrrr'), kiavidscr=cite('kiavidscr'), pmms=cite('pmms'),
    pitia=usd_u(B75['pay'] + EX['carry_month']), dscr='%.2f' % B75['dscr'],
    net=usd(EX['net']), sellp='%g' % EX['sell_pct'], margin=pct(EX_MARGIN), grade=grade(EX_MARGIN),
    gradeword=GRADE_WORD[grade(EX_MARGIN)],
    per10k=usd(10000 * BR['ltv'] / 100), permonth=usd(EX['pay'] + EX['carry_month']),
    perhalf=usd_u(mortgage(B75['loan'], BR['rate'] + 0.5) - B75['pay']),
)
assert B75['cf'] < 0 < brrrr(60)['cf'] and B75['left'] > 0      # the prose above describes this shape
faqs7 = [
    ('What does BRRRR stand for?',
     'Buy, Rehab, Rent, Refinance, Repeat. You buy a property that needs work, renovate it, rent it out, refinance into a long-term mortgage based on the new value, and use the cash the refinance returns to buy the next one.'),
    ('How do you calculate a BRRRR deal?',
     'Add up the all-in cost (purchase, rehab, closing costs, points, interest and holding costs), subtract the refinance loan (appraised value times the lender\'s loan-to-value) to get the cash left in, then check that the rent covers the new mortgage payment and running costs. In the example on this page, a %s all-in cost and a %s refinance loan leave %s in the deal.' % (usd(BR['in']), usd_u(B75['loan']), usd_s(B75['left']))),
    ('How much can you borrow on a BRRRR refinance?',
     'It depends on the lender and loan type. Fannie Mae\'s Eligibility Matrix (August 2026) allows a cash-out refinance of up to 75% of value on a one-unit investment property and 70% on two to four units. Kiavi\'s blog says DSCR cash-out loans are typically 70% to 75% of appraised value.'),
    ('How long do you have to wait to refinance a BRRRR property?',
     'For a conventional loan, Fannie Mae requires at least one borrower to have been on title for six months, and a first mortgage being paid off to be at least 12 months old. Some private lenders are shorter: Kiavi says cash-out is available after 90 days of ownership. Ask the refinance lender before you buy, because the wait has to fit inside your short-term loan.'),
    ('What is a DSCR loan?',
     'A rental property loan that qualifies on the property\'s rent instead of your personal income. The debt service coverage ratio is the monthly rent divided by the monthly payment including principal, interest, taxes, insurance and association dues. RCN Capital says most lenders prefer 1.1 or greater.'),
    ('Is BRRRR better than flipping?',
     'They pay differently. A flip pays once, in cash, at the sale. BRRRR leaves you with a rental, equity and a monthly result that can be positive or negative. In the example on this page the flip nets %s, while the BRRRR leaves %s in the deal with %s of equity and about %s a month. Which is better depends on whether the rent carries the new loan and whether you want the cash now.' % (usd(EX['net']), usd_s(B75['left']), usd_u(BR['equity']), usd_s(B75['cf']))),
]
script7 = """
function upd() {
  var cost = num('b-purchase') + num('b-rehab') + num('b-other'), arv = num('b-arv'), loan = arv * num('b-ltv') / 100;
  var r = num('b-rate') / 100 / 12, pay = r > 0 ? loan * r / (1 - Math.pow(1 + r, -360)) : loan / 360;
  var rent = num('b-rent'), ti = num('b-ti'), left = cost - loan;
  var cf = rent * (1 - num('b-vac') / 100) * (1 - num('b-mgmt') / 100) - ti - arv * num('b-upkeep') / 100 / 12 - pay;
  $('b-in').textContent = usd(cost);
  $('b-loan').textContent = usd(loan);
  $('b-left').textContent = usd(left);
  $('b-pay').textContent = usd(pay);
  $('b-cf').textContent = usd(cf);
  $('b-cf').className = 'v ' + (Math.round(cf) >= 0 ? 'good' : 'bad');
  $('b-coc').textContent = left > 0 ? (cf * 12 / left * 100).toFixed(1) + '%' : 'n/a';
  $('b-dscr').textContent = (pay + ti) > 0 && rent > 0 ? (rent / (pay + ti)).toFixed(2) : '—';
  $('b-note').textContent = left <= 0 ? 'The refinance loan covers the whole all-in cost and returns ' + usd(-left) + ' on top. With no cash left in, cash-on-cash return has no meaning.' : '';
}
['b-purchase','b-rehab','b-other','b-arv','b-ltv','b-rate','b-rent','b-ti','b-vac','b-mgmt','b-upkeep'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
"""

# ═════════════ 8. Holding costs ═════════════
# The shared example's $600 a month of "taxes, insurance and utilities", itemised. The analyzer link sends
# taxes as t=350 and the rest as i=250 (the analyzer has no utilities field), so the split must add up the same way.
HC = dict(tax=350, ins=150, util=100)
assert HC['tax'] + HC['ins'] + HC['util'] == EX['carry_month'] and HC['tax'] == 350 and HC['ins'] + HC['util'] == 250
HC['month'] = EX['pay'] + EX['carry_month']                 # everything paid per month of ownership
HC['day'] = HC['month'] * 12 / 365
HC['total'] = HC['month'] * EX['months']
assert HC['total'] == EX['interest'] + EX['carry']
HC['share_arv'] = HC['total'] / EX['arv'] * 100
HC['share_net'] = HC['total'] / EX['net'] * 100
HC['fin_month'] = FL['pay_full'] + EX['carry_month']        # same deal with the rehab financed too (guide 6)
# National reference figures, each from a source fetched December 17, 2026 (see SRC below)
HC_REF = dict(days=151, days_prev=162, gross=44589, gross_roi=15.8,          # ATTOM Q3 2026 flipping report
              tax_bill=4427, tax_rate=0.90, tax_rate_prev=0.86,              # ATTOM 2025 property tax analysis
              tax_states=[('Hawaii (lowest)', 0.33), ('U.S. average', 0.90), ('New Jersey', 1.58), ('Illinois (highest)', 1.84)],
              nj_bill=10499, wv_bill=1081,
              elec=142.26, elec_kwh=863, elec_hi=212.12, elec_lo=92.88,      # EIA Table 5A, 2024
              hoa=135, hoa_payers=21.6, hoa_owners=86.6)                     # Census, 2024 ACS
HC_REF['hoa_share'] = HC_REF['hoa_payers'] / HC_REF['hoa_owners'] * 100
assert 24 < HC_REF['hoa_share'] < 26                                         # the prose says "about a quarter"
HC['attom_cost'] = HC['day'] * HC_REF['days']               # the example's daily cost over ATTOM's average hold
def hold_case(m):
    cost = HC['month'] * m
    net = EX['net'] - HC['month'] * (m - EX['months'])
    margin = net / EX['arv'] * 100
    return dict(m=m, cost=cost, net=net, margin=margin, grade=grade(margin))
HOLDS = [hold_case(m) for m in (4, 6, 8, 10, 12)]
assert HOLDS[1]['net'] == EX['net'] and HOLDS[0]['grade'] == 'C' and HOLDS[1]['grade'] == 'D' and HOLDS[-1]['grade'] == 'F'
def hold_row(h):
    return '<tr%s><td>%d months%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        ' class="total"' if h['m'] == EX['months'] else '', h['m'], ' (the example)' if h['m'] == EX['months'] else '',
        usd(h['cost']), usd(h['net']), pct(h['margin']), h['grade'])
def tax_row(name, rate):
    return '<tr><td>%s</td><td class="num">%s%%</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        name, '%g' % rate, usd_u(EX['arv'] * rate / 100), usd_u(EX['arv'] * rate / 100 / 12))
SRC['attomq3'] = ('ATTOM, Q3 2026 U.S. Home Flipping Report (published December 10, 2026)',
                  'https://www.attomdata.com/news/market-trends/flipping/q3-2026-home-flipping-report/')
SRC['attomtax'] = ('ATTOM, 2025 property tax analysis: Average Single-Family Home Property Tax Bill Rose 3 Percent in 2025 (published April 9, 2026)',
                   'https://www.attomdata.com/news/market-trends/home-sales-prices/2025-annual-tax-report')
SRC['eia5a'] = ('U.S. Energy Information Administration, Table 5A: 2024 Average Monthly Bill, Residential (checked December 17, 2026)',
                'https://www.eia.gov/electricity/sales_revenue_price/pdf/table_5A.pdf')
SRC['censushoa'] = ('U.S. Census Bureau, Condo or Homeowners Association Fees Topped $500 Monthly for About 3 Million Households (2024 American Community Survey; published September 11, 2025)',
                    'https://www.census.gov/library/stories/2025/09/condo-hoa-fees.html')
SRC['geico'] = ('GEICO, What Insurance Do I Need for an Unoccupied House? (October 1, 2026)',
                'https://www.geico.com/living/what-insurance-do-i-need-for-an-unoccupied-house/')
SRC['nerdvacant'] = ('NerdWallet, Unoccupied and Vacant Home Insurance: What to Know (updated April 17, 2026)',
                     'https://www.nerdwallet.com/article/insurance/unoccupied-vacant-home-insurance')
ANALYZE_HC = ANALYZE_EX.format(from_='guide-holding')
body8 = """
  <div class="answer"><p><strong>Short answer:</strong> holding costs are what you pay for every month you own the property, from the day you close on the purchase to the day the sale closes: loan interest, property taxes, insurance, utilities, and any HOA dues or upkeep. To estimate them, add up one month of each and multiply by the months you expect to hold. In the worked example below that is <strong>%(month)s a month</strong>, or <strong>%(total)s</strong> over %(months)s months.</p></div>

  <h2>What counts as a holding cost</h2>
  <p>Holding costs, also called carrying costs, are the bills that depend on time. They are the same whether the crew is working or the house is sitting on the market, and they stop only when the sale closes.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Cost</th><th>How to get the number</th></tr></thead>
    <tbody>
      <tr><td><strong>Loan interest</strong></td><td>Loan amount × annual rate ÷ 12 on an interest-only loan. Often the largest line on a financed deal. Use the rate on your term sheet.</td></tr>
      <tr><td><strong>Property taxes</strong></td><td>The current annual bill from the county's records, divided by 12.</td></tr>
      <tr><td><strong>Insurance</strong></td><td>A quote for a vacant house or one under renovation, not an owner-occupied premium.</td></tr>
      <tr><td><strong>Utilities</strong></td><td>Electricity, water, and heat in winter. Ask the utility or the seller for recent bills.</td></tr>
      <tr><td><strong>HOA or condo dues</strong></td><td>The association's current monthly fee, plus any special assessment due while you own it.</td></tr>
      <tr><td><strong>Upkeep</strong></td><td>Lawn, snow, security, and whatever else the property needs to stay presentable and safe while it is empty.</td></tr>
    </tbody>
  </table></div>
  <p>These are <em>not</em> holding costs, because they are paid once however long you hold: the rehab budget, closing costs on the purchase, loan points, and selling costs. They belong elsewhere in the budget. See <a href="/cost-to-flip-a-house">what it costs to flip a house</a> for all five categories.</p>

  <h2>The formula</h2>
  <div class="formula-box">Monthly holding cost = Loan interest + Property taxes + Insurance + Utilities + HOA + Upkeep<br>Total holding costs = Monthly holding cost × Months held<br>Daily holding cost = Monthly holding cost × 12 ÷ 365</div>
  <p>Count the months from closing on the purchase to closing on the sale. That is the rehab, plus the time on the market, plus the buyer's time to close. Counting only the rehab leaves out months you will still pay for.</p>

  <h2>Worked example</h2>
  <p>An illustration, using the same deal as our other guides: buy at %(purchase)s with a %(loan)s interest-only loan at %(rate)s%%, spend %(rehab)s on rehab, and sell at %(arv)s after %(months)s months.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Line</th><th class="num">Per month</th><th class="num">Over %(months)s months</th></tr></thead>
    <tbody>
      %(exrows)s
    </tbody>
  </table></div>
  <p>That is about <strong>%(day)s a day</strong>. Over the hold it comes to %(sharearv)s of the sale price, and it equals %(sharenet)s of the deal's %(net)s net profit. The deal nets %(net)s after every cost, which is %(margin)s of ARV; FlipIQ's analyzer grades that %(grade)s (%(gradeword)s).</p>
  <p>If the same loan also funded the rehab, as in our <a href="/fix-and-flip-loans">fix and flip loans guide</a>, interest would be %(finpay)s a month on the full balance and the monthly holding cost would be %(finmonth)s.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>
  <p class="note" style="margin-top:10px">The analyzer has monthly fields for property taxes, insurance and HOA. It has no utilities field, so this link enters insurance and utilities together.</p>

  <div class="calc-card">
    <h3>Holding cost calculator</h3>
    <div class="calc-grid">
      <div class="form-group"><label for="hc-loan">Loan amount ($)</label><input id="hc-loan" type="number" inputmode="decimal" value="%(loan_raw)s" /></div>
      <div class="form-group"><label for="hc-rate">Annual rate (%%)</label><input id="hc-rate" type="number" inputmode="decimal" step="0.25" value="%(rate)s" /></div>
      <div class="form-group"><label for="hc-tax">Property taxes / month ($)</label><input id="hc-tax" type="number" inputmode="decimal" value="%(tax_raw)s" /></div>
      <div class="form-group"><label for="hc-ins">Insurance / month ($)</label><input id="hc-ins" type="number" inputmode="decimal" value="%(ins_raw)s" /></div>
      <div class="form-group"><label for="hc-util">Utilities / month ($)</label><input id="hc-util" type="number" inputmode="decimal" value="%(util_raw)s" /></div>
      <div class="form-group"><label for="hc-other">HOA and upkeep / month ($)</label><input id="hc-other" type="number" inputmode="decimal" value="0" /></div>
      <div class="form-group"><label for="hc-months">Months held</label><input id="hc-months" type="number" inputmode="decimal" value="%(months)s" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Loan interest / month</div><div class="v" id="hc-int"></div></div>
      <div class="tile"><div class="k">Holding cost / month</div><div class="v" id="hc-month"></div></div>
      <div class="tile"><div class="k">Holding cost / day</div><div class="v" id="hc-day"></div></div>
      <div class="tile"><div class="k">Total over the hold</div><div class="v" id="hc-total"></div></div>
      <div class="tile"><div class="k">If it runs 2 months long</div><div class="v" id="hc-plus"></div></div>
    </div>
    <p class="note" style="margin-top:12px">Interest is worked out as interest only on the full loan amount. Paying cash? Enter 0 for the loan. The <a href="/hard-money-loan-calculator">hard money loan calculator</a> adds points, and the <a href="/house-flipping-profit-calculator">profit calculator</a> puts holding costs next to every other cost.</p>
  </div>

  <h2>Estimating each line</h2>
  <p>Use the property's own numbers wherever you can get them. The national figures below are reference points for checking a number that looks too low, not a substitute for a quote.</p>

  <h3>Loan interest</h3>
  <p>Most fix-and-flip loans are interest only, so the payment is the loan amount times the annual rate, divided by 12. In the example, %(loan)s × %(rate)s%% ÷ 12 = %(pay)s. Ask the lender whether interest runs on the full loan from day one or only on the rehab funds you have drawn; it changes this line. <a href="/hard-money-loan-payments">How to calculate hard money loan payments</a> covers the arithmetic, and the <a href="/fix-and-flip-loans">loans guide</a> covers how the loan is sized.</p>
  <p>Paying cash removes this line, which in the example leaves %(carrymonth)s a month. The money still has a cost, what it could have earned elsewhere, but that is not a bill you pay.</p>

  <h3>Property taxes</h3>
  <p>%(attomtax)s put the average 2025 property tax bill on a U.S. single-family home at <strong>%(taxbill)s</strong>, about %(taxmonth)s a month, and the national effective rate (average bill divided by average estimated home value) at %(taxrate)s%%, up from %(taxprev)s%% in 2024. The spread between states is wide: the average bill was %(njbill)s in New Jersey and %(wvbill)s in West Virginia.</p>
  <p>To show what that spread means for one house, here is the arithmetic at ATTOM's 2025 state effective rates on a home worth %(arv)s, the example's sale price. It is an illustration; a real bill depends on the assessed value and the local rate.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Effective rate</th><th class="num">Rate</th><th class="num">Per year</th><th class="num">Per month</th></tr></thead>
    <tbody>
      %(taxrows)s
    </tbody>
  </table></div>
  <p>Look up the actual bill in the county's records before you offer. Taxes are normally split between buyer and seller at each closing, so you pay for the days you own. Assessment and reassessment rules differ by state and county; check with the county tax office or a tax professional if the bill could change after your purchase.</p>

  <h3>Insurance</h3>
  <p>A flip is usually empty, and that changes the coverage. %(geico)s says standard homeowners policies often carry vacancy provisions that take effect after a home has been unoccupied for a set period, often 30 to 60 consecutive days, after which losses such as vandalism, glass breakage and some types of water damage may not be covered. %(nerdvacant)s gives the same window, typically 30 or 60 consecutive days. Both say to expect vacant-home coverage to cost more than a standard policy; neither gives a figure, and neither do we.</p>
  <p>Tell the agent the house will be vacant and under renovation, ask for a policy written for that, and put the quoted premium in your budget. Coverage terms vary by insurer and state, so confirm them with a licensed insurance agent.</p>

  <h3>Utilities</h3>
  <p>The %(eia)s reports that the average U.S. residential electricity bill was <strong>%(elec)s a month</strong> in 2024, for %(kwh)s kilowatt-hours, ranging from %(eleclo)s in New Mexico to %(elechi)s in Hawaii. That is for lived-in homes. An empty house uses less; a crew running tools, or heat left on through a northern winter, uses more. Add water, and gas or oil if the house heats with it. Keep the utilities on: the crew needs power, buyers need to see the systems work, and an unheated house in winter risks frozen pipes.</p>

  <h3>HOA and condo dues</h3>
  <p>The %(census)s found that about a quarter of U.S. homeowner households, %(hoapayers)s million of %(hoaowners)s million, paid a condo or HOA fee in 2024, and that the median fee among those who paid was <strong>%(hoa)s a month</strong>. About 3 million households paid more than $500 a month. If the property is in an association, get the current dues and ask about special assessments and any rules on renovation work or resale before you close.</p>

  <h2>How long will you hold?</h2>
  <p>%(attomq3)s says flips sold in the third quarter of 2026 took an average of <strong>%(days)s days</strong> from purchase to resale, down from %(daysprev)s days in both the previous quarter and a year earlier. ATTOM counts a flip as a home resold within 12 months of its purchase. At the example's %(day)s a day, %(days)s days of holding costs about %(attomcost)s.</p>
  <p>Build your own estimate from three parts: the rehab schedule your contractor will commit to, the time homes like yours take to go under contract in that neighborhood (ask a local agent for recent figures), and the buyer's time to close. Then test the deal at a longer hold than you expect.</p>

  <h2>What a longer hold does to the deal</h2>
  <p>Here is the example again with only the hold period changed. Every other number stays the same.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Hold</th><th class="num">Holding costs</th><th class="num">Net profit</th><th class="num">Share of ARV</th><th class="num">FlipIQ grade</th></tr></thead>
    <tbody>
      %(holdrows)s
    </tbody>
  </table></div>
  <p>Each extra month takes %(month)s out of the profit. Two months over plan costs %(two)s; a hold that doubles to %(lastm)s months leaves %(lastnet)s, and the grade drops from %(grade)s to %(lastgrade)s. A thin deal has less room for delay than a fat one: the same %(two)s matters far more against a %(net)s profit than against one twice that size.</p>
  <p>The same ATTOM report shows how little room the typical deal has. The typical flip in the third quarter of 2026 grossed %(gross)s, a %(groi)s%% return on the purchase price, before renovation and other costs. Holding costs come out of that along with everything else.</p>

  <h2>Ways to hold for less time</h2>
  <ul>
    <li><strong>Line up the work before you close.</strong> Have the scope written, the contractor booked and permit applications ready, so work starts the week you take title.</li>
    <li><strong>Order long-lead items early.</strong> Cabinets, windows and special-order materials are common causes of idle weeks.</li>
    <li><strong>Prepare the listing during the rehab.</strong> Book the photographer and agree the price with your agent before the last coat of paint.</li>
    <li><strong>Price it to sell.</strong> A month spent waiting for a higher offer costs a month of holding. In the example, that is %(month)s.</li>
    <li><strong>Check the loan term.</strong> If the project may run past the loan's maturity, ask the lender now what an extension costs.</li>
  </ul>

  <h2>Holding costs in FlipIQ</h2>
  <p>FlipIQ's analyzer takes the hold period in months, the loan amount and rate, and monthly property taxes, insurance and HOA. It works out carrying costs as (monthly interest + taxes + insurance + HOA) × months held, charges interest on the full loan for the whole hold, and lists the result in the cost breakdown, on the free plan (5 analyses a month) and on Pro. The Pro deal memo adds a risk table that re-runs the deal with the hold two months long. <a href="/how-flipiq-calculates">How FlipIQ calculates</a> shows every formula. The figures are estimates from the numbers you enter.</p>
""" % dict(
    month=usd(HC['month']), total=usd(HC['total']), months=EX['months'], day=usd_u(HC['day']),
    purchase=usd(EX['purchase']), loan=usd(EX['loan']), rate='%g' % EX['rate'], rehab=usd(EX['rehab']), arv=usd(EX['arv']),
    exrows=''.join('<tr%s><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        ' class="total"' if tot else '', lab, usd(v), usd(v * EX['months'])) for lab, v, tot in [
        ('Loan interest', EX['pay'], 0),
        ('Property taxes', HC['tax'], 0),
        ('Insurance', HC['ins'], 0),
        ('Utilities', HC['util'], 0),
        ('Total holding costs', HC['month'], 1),
    ]),
    sharearv=pct(HC['share_arv']), sharenet=pct(HC['share_net'], 0), net=usd(EX['net']),
    margin=pct(EX_MARGIN), grade=grade(EX_MARGIN), gradeword=GRADE_WORD[grade(EX_MARGIN)],
    finpay=usd_u(FL['pay_full']), finmonth=usd_u(HC['fin_month']), analyze=ANALYZE_HC,
    loan_raw=EX['loan'], tax_raw=HC['tax'], ins_raw=HC['ins'], util_raw=HC['util'],
    pay=usd(EX['pay']), carrymonth=usd(EX['carry_month']),
    attomtax=cite('attomtax').replace('>ATTOM<', ">ATTOM's 2025 property tax analysis<"),
    taxbill=usd(HC_REF['tax_bill']), taxmonth=usd_u(HC_REF['tax_bill'] / 12),
    taxrate='%g' % HC_REF['tax_rate'], taxprev='%g' % HC_REF['tax_rate_prev'],
    njbill=usd(HC_REF['nj_bill']), wvbill=usd(HC_REF['wv_bill']),
    taxrows=''.join(tax_row(n, r) for n, r in HC_REF['tax_states']),
    geico=cite('geico'), nerdvacant=cite('nerdvacant'),
    eia=cite('eia5a'), elec='$%.2f' % HC_REF['elec'], kwh=HC_REF['elec_kwh'],
    eleclo='$%.2f' % HC_REF['elec_lo'], elechi='$%.2f' % HC_REF['elec_hi'],
    census=cite('censushoa'), hoa=usd(HC_REF['hoa']), hoapayers='%g' % HC_REF['hoa_payers'], hoaowners='%g' % HC_REF['hoa_owners'],
    attomq3=cite('attomq3').replace('>ATTOM<', ">ATTOM's Q3 2026 home flipping report<"),
    days=HC_REF['days'], daysprev=HC_REF['days_prev'], attomcost=usd(round(HC['attom_cost'], -2)),
    holdrows=''.join(hold_row(h) for h in HOLDS),
    two=usd(HC['month'] * 2), lastm=HOLDS[-1]['m'], lastnet=usd(HOLDS[-1]['net']), lastgrade=HOLDS[-1]['grade'],
    gross=usd(HC_REF['gross']), groi='%g' % HC_REF['gross_roi'],
)
assert HOLDS[-1]['m'] == 2 * EX['months']                    # "a hold that doubles"
faqs8 = [
    ('What are holding costs in house flipping?',
     'Holding costs are the bills you pay for each month you own the property between buying it and selling it: loan interest, property taxes, insurance, utilities, and any HOA dues or upkeep. They are also called carrying costs. Rehab, closing costs, loan points and selling costs are not holding costs, because they do not grow with time.'),
    ('How do you calculate holding costs on a flip?',
     'Add up one month of loan interest, property taxes, insurance, utilities, HOA dues and upkeep, then multiply by the number of months from closing on the purchase to closing on the sale. In the example on this page, %s a month for %d months is %s.' % (usd(HC['month']), EX['months'], usd(HC['total']))),
    ('How much are holding costs per month?',
     'It depends on the loan, the tax bill and the property. In the illustration on this page, a %s interest-only loan at %g%% plus taxes, insurance and utilities comes to %s a month, about %s a day. Loan interest is %s of that.' % (usd(EX['loan']), EX['rate'], usd(HC['month']), usd_u(HC['day']), usd(EX['pay']))),
    ('Are holding costs and carrying costs the same thing?',
     'Yes. Flippers and lenders use the two terms for the same thing: the time-based costs of owning the property until it sells. FlipIQ\'s analyzer labels them carrying costs.'),
    ('Are loan points a holding cost?',
     'No. Points are a one-time fee paid at closing, so they do not change with how long you hold. Monthly loan interest is a holding cost, and it is usually the largest one. Budget for both.'),
    ('How long does a house flip take?',
     'ATTOM\'s Q3 2026 home flipping report puts the average at %d days from purchase to resale, down from %d days a year earlier. Your own hold is the rehab, plus the time on the market, plus the buyer\'s time to close.' % (HC_REF['days'], HC_REF['days_prev'])),
]
script8 = """
function upd() {
  var interest = num('hc-loan') * num('hc-rate') / 100 / 12;
  var month = interest + num('hc-tax') + num('hc-ins') + num('hc-util') + num('hc-other'), m = num('hc-months');
  $('hc-int').textContent = usd(interest);
  $('hc-month').textContent = usd(month);
  $('hc-day').textContent = usd(month * 12 / 365);
  $('hc-total').textContent = usd(month * m);
  $('hc-plus').textContent = usd(month * (m + 2));
}
['hc-loan','hc-rate','hc-tax','hc-ins','hc-util','hc-other','hc-months'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
"""

# ═════════════ 9. House flipping formulas ═════════════
# Same arithmetic as the analyzer (how-flipiq-calculates.html): interest-only on the full loan, costs as percentages.
def flip_at(price, arv=None):
    arv = EX['arv'] if arv is None else arv
    d = dict(price=price, loan=price * EX['ltv'])
    d['buy'] = price * EX['buy_close_pct'] / 100
    d['pts'] = d['loan'] * EX['points'] / 100
    d['int'] = d['loan'] * EX['rate'] / 100 / 12 * EX['months']
    d['sell'] = arv * EX['sell_pct'] / 100
    d['before_sale'] = price + EX['rehab'] + d['buy'] + d['pts'] + d['int'] + EX['carry']
    d['total'] = d['before_sale'] + d['sell']
    d['net'] = arv - d['total']
    d['margin'] = d['net'] / arv * 100
    d['cash'] = (price - d['loan']) + EX['rehab'] + d['buy'] + d['pts']       # the analyzer's "cash needed"
    d['roi'] = d['net'] / d['cash'] * 100
    d['aroi'] = d['roi'] / EX['months'] * 12
    d['breakeven'] = d['before_sale'] / (1 - EX['sell_pct'] / 100)
    return d
FF = flip_at(EX['purchase'])
assert abs(FF['net'] - EX['net']) < 0.01 and abs(FF['total'] - EX['total_cost']) < 0.01
FM = dict(mao=EX['arv'] * 0.70 - EX['rehab'])
FM['over'] = EX['purchase'] - FM['mao']
FM['at'] = flip_at(FM['mao'])                                               # the same deal bought at the 70% rule price
FM['other'] = FM['at']['buy'] + FM['at']['pts'] + FM['at']['int'] + EX['carry'] + FM['at']['sell']
assert abs(EX['arv'] * 0.30 - FM['other'] - FM['at']['net']) < 0.01         # the 30% = other costs + profit
# Max offer for a target profit: every cost that scales with price is folded into K
FM['k'] = 1 + EX['buy_close_pct'] / 100 + EX['ltv'] * (EX['rate'] / 100 * EX['months'] / 12 + EX['points'] / 100)
FM['fixed'] = EX['arv'] * (1 - EX['sell_pct'] / 100) - EX['rehab'] - EX['carry']
def max_offer(target_pct): return (FM['fixed'] - EX['arv'] * target_pct / 100) / FM['k']
FM['t'] = 15
FM['offer'] = max_offer(FM['t'])
assert abs(flip_at(FM['offer'])['margin'] - FM['t']) < 1e-6                 # buying at that price does hit the target
assert FM['over'] > 0 and FM['offer'] > FM['mao'] and grade(FM['at']['margin']) == 'B' and grade(FF['margin']) == 'D'
FM['cash_incl'] = EX['cash_in']                                             # cash in counting interest and holding costs too
assert pct(FF['aroi']) == pct(round(FF['roi'], 1) / EX['months'] * 12)      # the table's working uses the rounded ROI
ATTOM3 = dict(buy=282500, sell=327089, profit=44589, roi=15.8)              # as published; checked below
assert ATTOM3['sell'] - ATTOM3['buy'] == ATTOM3['profit'] and round(ATTOM3['profit'] / ATTOM3['buy'] * 100, 1) == ATTOM3['roi']
ANALYZE_FM = ('/analyze?src=calc&from=guide-formula-mao&p=%d&v=%d&r-other=%d&m=%d&l=%d&r=%g&cb=%g&cs=%g&t=350&i=250&pts=%g'
              % (FM['mao'], EX['arv'], EX['rehab'], EX['months'], FM['at']['loan'], EX['rate'],
                 EX['buy_close_pct'], EX['sell_pct'], EX['points']))
assert FM['mao'] == int(FM['mao']) and FM['at']['loan'] == int(FM['at']['loan'])
SRC['kiavi70'] = ('Kiavi, The 70% Rule in House Flipping: How to Use It (and When to Break It) (blog post, updated July 2026)',
                  'https://www.kiavi.com/blog/what-is-70-rule-in-house-flipping')
SRC['newsilver70'] = ('New Silver, What Is The 70% Rule In House Flipping (November 13, 2025)',
                      'https://newsilver.com/the-lender/what-is-the-70-rule-in-house-flipping/')
SRC['rocket70'] = ('Rocket Mortgage, What is the 70% rule in house flipping? (updated February 9, 2026)',
                   'https://www.rocketmortgage.com/learn/what-is-70-rule-in-house-flipping')
def offer_row(t):
    o = max_offer(t)
    return '<tr><td>%d%% of ARV (%s)</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        t, usd(EX['arv'] * t / 100), usd_u(o), pct((o + EX['rehab']) / EX['arv'] * 100), grade(t))
body9 = """
  <div class="answer"><p><strong>Short answer:</strong> flippers lean on four formulas. The <strong>70%% rule</strong> sets a quick ceiling on price: after-repair value (ARV) × 70%% − rehab. A <strong>maximum offer</strong> worked back from the profit you want replaces the rule once you know your costs. <strong>Net profit</strong> is ARV minus every cost, the purchase included. <strong>Return on cash (ROI)</strong> is net profit divided by the cash you put in. All four are simple arithmetic. The hard part is the two inputs you have to estimate, ARV and rehab.</p></div>

  <h2>The formulas at a glance</h2>
  <div class="formula-box">70%% rule max offer = ARV × 70%% − Rehab<br>Net profit = ARV − (Purchase + Rehab + Buying costs + Loan points + Interest and holding costs + Selling costs)<br>Profit margin = Net profit ÷ ARV<br>Return on cash (ROI) = Net profit ÷ Cash invested<br>Annualized ROI = ROI ÷ Months held × 12<br>Break-even sale price = Costs before the sale ÷ (1 − Selling cost %%)</div>
  <p>Each one is worked through below on a single illustrative deal, the same one used across our guides: buy at %(purchase)s, spend %(rehab)s on rehab, sell at an ARV of %(arv)s after %(months)s months, with a loan for %(ltvp)s of the purchase price at %(rate)s%% interest and %(points)s points, buying costs of %(bcp)s%%, selling costs of %(scp)s%%, and %(carrym)s a month for taxes and insurance. It is an example, not market data.</p>

  <h2>1. The 70%% rule</h2>
  <div class="formula-box">Maximum offer = ARV × 70%% − Rehab</div>
  <p>This is the formula as lenders publish it. %(kiavi70)s writes it as "Maximum Allowable Offer (MAO) = (ARV × 0.70) − Estimated Repair Costs", and %(newsilver70)s and %(rocket70)s give the same calculation.</p>
  <p>On the example: %(arv)s × 70%% − %(rehab)s = <strong>%(mao)s</strong>. The example's %(purchase)s purchase is %(over)s above that line.</p>
  <h3>What the other 30%% is for</h3>
  <p>The 30%% is not all profit. Kiavi describes it as a buffer for "financing, holding costs, selling fees, and profit." Here is how it splits if the example house is bought at exactly the 70%% rule price, with the same loan terms and costs:</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Where the 30%% goes</th><th class="num">Amount</th><th class="num">Share of ARV</th></tr></thead>
    <tbody>%(splitrows)s</tbody>
  </table></div>
  <p>So on this deal the rule leaves a %(atmargin)s margin, not 30%%. FlipIQ's analyzer grades that %(atgrade)s (%(atgradeword)s). A longer hold, a costlier loan or higher selling costs would take more of the 30%% and leave less.</p>
  <p><a href="%(analyze_mao)s">Open the %(mao)s version in the analyzer</a> to see the same %(atnet)s.</p>
  <h3>When investors move off 70%%</h3>
  <p>The percentage is a convention, not a law. New Silver says experienced flippers "may increase the offer to as much as 75%%-80%% of the ARV (minus repair costs)", and warns against doing so if market conditions are not favourable when you sell. Kiavi suggests newer investors stay "closer to 65-70%% of ARV". Rocket Mortgage notes the rule "may not work in some markets, especially hot markets where homes are in demand", and that going above 70%% carries "a risk of making a bad deal". Kiavi's own summary is the useful one: "Treat the 70%% rule as a first filter, not a final offer."</p>

  <h2>2. Maximum offer from the profit you want</h2>
  <p>The 70%% rule guesses at your costs. Once you have real figures you can work back from a target profit instead:</p>
  <div class="formula-box">Maximum offer = (ARV − Selling costs − Rehab − Taxes and insurance for the hold − Target profit) ÷ K<br>K = 1 + Buying cost %% + Loan share of price × (Annual rate × Months ÷ 12 + Points %%)</div>
  <p>K is there because some costs grow with the price you pay: buying costs, and interest and points on a loan sized from the purchase. Dividing by K accounts for them in one step. With cash and no loan, K is just 1 plus the buying cost percentage.</p>
  <p>On the example, K = 1 + %(bcd)s + %(ltvd)s × (%(rated)s × %(months)s ÷ 12 + %(ptsd)s) = %(k)s. For a profit of %(t)s%% of ARV (%(target)s):</p>
  <div class="formula-box">(%(arv)s − %(sell)s − %(rehab)s − %(carry)s − %(target)s) ÷ %(k)s = %(offer)s</div>
  <p>Offer plus rehab comes to %(offerpct)s of ARV where the rule allows 70%%, so the offer is %(offerdiff)s higher than the rule's, because this deal's costs are lower than the rule assumes. The same formula at other targets:</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Target profit</th><th class="num">Maximum offer</th><th class="num">Offer plus rehab, as share of ARV</th><th class="num">FlipIQ grade at that margin</th></tr></thead>
    <tbody>%(offerrows)s</tbody>
  </table></div>
  <p>The example's actual price of %(purchase)s sits above the 10%% row, which is why it grades lower, as the next section shows.</p>

  <h2>3. Net profit and profit margin</h2>
  <div class="formula-box">Net profit = ARV − Total cost<br>Profit margin = Net profit ÷ ARV</div>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Line</th><th>Working</th><th class="num">Amount</th></tr></thead>
    <tbody>%(profitrows)s</tbody>
  </table></div>
  <p>Profit margin is %(net)s ÷ %(arv)s = <strong>%(margin)s</strong>. Margin is the cushion against a low sale price or a rehab overrun. FlipIQ grades deals on it alone: A at 20%% or more, B from 15%%, C from 10%%, D ("thin") from 5%%, and F below 5%% or at a loss. The example grades <strong>%(grade)s (%(gradeword)s)</strong>.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>
  <h3>Gross profit is a different number</h3>
  <p>Published flipping statistics use gross profit: resale price minus purchase price, nothing else subtracted. %(attomq3)s reports a median purchase price of %(a_buy)s and a median resale price of %(a_sell)s for homes flipped in the third quarter of 2026, a gross profit of <strong>%(a_profit)s</strong> and a gross return of <strong>%(a_roi)s</strong> on the purchase price. ATTOM says that is "not including rehab costs and other expenses incurred, which flipping veterans estimate typically run between 20 percent and 33 percent of the property's after-repair value". The example's gross profit is %(gross)s; its net is %(net)s. Do not compare your net figures with gross statistics.</p>

  <h2>4. Return on cash (ROI)</h2>
  <div class="formula-box">Cash invested = Down payment + Rehab + Buying costs + Loan points<br>ROI = Net profit ÷ Cash invested<br>Annualized ROI = ROI ÷ Months held × 12</div>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Step</th><th>Working</th><th class="num">Result</th></tr></thead>
    <tbody>
      <tr><td>Cash invested</td><td>%(down)s + %(rehab)s + %(buy)s + %(ptsc)s</td><td class="num">%(cash)s</td></tr>
      <tr><td>ROI</td><td>%(net)s ÷ %(cash)s</td><td class="num">%(roi)s</td></tr>
      <tr><td>Annualized ROI</td><td>%(roi)s ÷ %(months)s × 12</td><td class="num">%(aroi)s</td></tr>
    </tbody>
  </table></div>
  <p>Two cautions. First, ROI depends on what you count as cash. The version above is the one FlipIQ's analyzer uses; it leaves out interest and holding costs because they are paid month by month. Count those too and the cash is %(cashincl)s and the ROI <strong>%(roiincl)s</strong>, which is the figure our other guides quote for this deal. Neither is wrong; just compare deals on the same basis. Second, annualized ROI is a simple scaling, not a compounded rate. It lets you compare a four-month flip with a nine-month one, and it overstates what you earn if the cash sits idle between deals.</p>
  <p>Notice what ROI hides: this deal returns %(roi0)s on cash and still has a margin of only %(margin)s. Leverage raises ROI without adding any cushion, so read the two together.</p>

  <h2>5. Break-even sale price</h2>
  <div class="formula-box">Break-even sale price = (Total cost − Selling costs) ÷ (1 − Selling cost %%)</div>
  <p>On the example: %(before)s ÷ (1 − %(scp)s%%) = <strong>%(be)s</strong>. The sale could come in %(cushion)s under the %(arv)s ARV before the deal loses money. This is the plainest way to ask how wrong your ARV can be.</p>

  <div class="calc-card">
    <h3>Flip formula calculator</h3>
    <p class="note">Starts with the example deal. Change any figure to see all the formulas at once.</p>
    <div class="calc-grid">
      <div class="form-group"><label for="x-arv">After-repair value ($)</label><input id="x-arv" type="number" inputmode="decimal" value="%(arv_raw)s" /></div>
      <div class="form-group"><label for="x-rehab">Rehab ($)</label><input id="x-rehab" type="number" inputmode="decimal" value="%(rehab_raw)s" /></div>
      <div class="form-group"><label for="x-price">Your offer price ($)</label><input id="x-price" type="number" inputmode="decimal" value="%(purchase_raw)s" /></div>
      <div class="form-group"><label for="x-target">Target profit (%% of ARV)</label><input id="x-target" type="number" inputmode="decimal" value="%(t)s" /></div>
      <div class="form-group"><label for="x-months">Months held</label><input id="x-months" type="number" inputmode="decimal" value="%(months)s" /></div>
      <div class="form-group"><label for="x-ltv">Loan (%% of purchase)</label><input id="x-ltv" type="number" inputmode="decimal" value="%(ltv_raw)s" /></div>
      <div class="form-group"><label for="x-rate">Loan rate (%%)</label><input id="x-rate" type="number" inputmode="decimal" step="0.25" value="%(rate)s" /></div>
      <div class="form-group"><label for="x-pts">Points (%%)</label><input id="x-pts" type="number" inputmode="decimal" step="0.25" value="%(points)s" /></div>
      <div class="form-group"><label for="x-buy">Buying costs (%% of price)</label><input id="x-buy" type="number" inputmode="decimal" step="0.25" value="%(bcp)s" /></div>
      <div class="form-group"><label for="x-sell">Selling costs (%% of ARV)</label><input id="x-sell" type="number" inputmode="decimal" step="0.25" value="%(scp)s" /></div>
      <div class="form-group"><label for="x-carry">Taxes and insurance ($/mo)</label><input id="x-carry" type="number" inputmode="decimal" value="%(carrym_raw)s" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">70%% rule max offer</div><div class="v" id="x-mao"></div></div>
      <div class="tile"><div class="k">Max offer for your target</div><div class="v" id="x-offer"></div></div>
      <div class="tile"><div class="k">Net profit at your price</div><div class="v" id="x-net"></div></div>
      <div class="tile"><div class="k">Profit margin</div><div class="v" id="x-margin"></div></div>
      <div class="tile"><div class="k">Return on cash</div><div class="v" id="x-roi"></div></div>
      <div class="tile"><div class="k">Annualized ROI</div><div class="v" id="x-aroi"></div></div>
      <div class="tile"><div class="k">Break-even sale price</div><div class="v" id="x-be"></div></div>
    </div>
    <p class="note" style="margin-top:12px">Interest is charged on the full loan for the whole hold, as in the analyzer. For the rule on its own use the <a href="/70-rule-calculator">70%% rule calculator</a>; for profit and ROI with more inputs, the <a href="/house-flipping-profit-calculator">profit calculator</a> and the <a href="/real-estate-roi-calculator">ROI calculator</a>.</p>
  </div>

  <h2>Which formula to use when</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Stage</th><th>Formula</th><th>What it tells you</th></tr></thead>
    <tbody>
      <tr><td>Screening a listing</td><td>70%% rule</td><td>Whether the asking price is in range at all</td></tr>
      <tr><td>Writing an offer</td><td>Maximum offer from target profit</td><td>The most you can pay and still make your number with your costs</td></tr>
      <tr><td>Checking the deal</td><td>Net profit and margin</td><td>Dollars made and how much cushion there is</td></tr>
      <tr><td>Comparing deals or raising money</td><td>ROI and annualized ROI</td><td>What the cash earns, and how fast</td></tr>
      <tr><td>Stress testing</td><td>Break-even sale price</td><td>How far the sale can fall short</td></tr>
    </tbody>
  </table></div>

  <h2>Where the formulas go wrong</h2>
  <ul>
    <li><strong>The ARV is optimistic.</strong> Every formula starts from it. Rocket Mortgage calls reliance on estimates "the greatest limitation of the rule". See <a href="/how-to-calculate-arv">how to calculate ARV</a> from sold comparables.</li>
    <li><strong>The rehab number is a guess.</strong> In the example a 20%% overrun (%(overrun)s) takes the margin from %(margin)s to %(overmargin)s. Build the budget line by line with the <a href="/house-flipping-cost-estimator">rehab cost estimator</a>.</li>
    <li><strong>Costs the 70%% rule never sees.</strong> New Silver lists them: financing, points, closing, carrying, taxes, insurance and selling fees. The <a href="/cost-to-flip-a-house">cost to flip a house</a> guide goes through each, and <a href="/fix-and-flip-loans">how fix and flip loans work</a> covers the financing.</li>
    <li><strong>Time.</strong> Each extra month in the example costs %(permonth)s in interest, taxes and insurance.</li>
    <li><strong>Income tax.</strong> None of these formulas subtracts it. See <a href="/house-flipping-taxes">how flip profits are taxed</a>, and ask a tax professional about your own situation.</li>
  </ul>

  <h2>These formulas in FlipIQ</h2>
  <p>FlipIQ's analyzer runs the profit, margin, ROI and annualized ROI formulas on the figures you enter, grades the deal A to F on margin, and shows the 70%% rule maximum offer for reference. The free plan covers 5 analyses a month. Every formula and default is written out on <a href="/how-flipiq-calculates">how FlipIQ calculates</a>, so you can check any number by hand. The ARV and rehab budget are figures you enter, and the result is only as good as they are. FlipIQ is not a lender or a broker and has no affiliation with the companies cited on this page.</p>
""" % dict(
    purchase=usd(EX['purchase']), rehab=usd(EX['rehab']), arv=usd(EX['arv']), months=EX['months'],
    ltvp=pct(EX['ltv'] * 100, 0), rate='%g' % EX['rate'], points='%g' % EX['points'],
    bcp='%g' % EX['buy_close_pct'], scp='%g' % EX['sell_pct'], carrym=usd(EX['carry_month']),
    kiavi70=cite('kiavi70'), newsilver70=cite('newsilver70'), rocket70=cite('rocket70'), attomq3=cite('attomq3'),
    mao=usd(FM['mao']), over=usd(FM['over']),
    splitrows=''.join('<tr%s><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
        ' class="total"' if tot else '', lab, usd_u(v), pct(v / EX['arv'] * 100)) for lab, v, tot in [
        ('Buying closing costs (%g%% of %s)' % (EX['buy_close_pct'], usd(FM['mao'])), FM['at']['buy'], 0),
        ('Loan points (%g%% of a %s loan)' % (EX['points'], usd(FM['at']['loan'])), FM['at']['pts'], 0),
        ('Loan interest (%g%% for %d months)' % (EX['rate'], EX['months']), FM['at']['int'], 0),
        ('Taxes and insurance (%s a month)' % usd(EX['carry_month']), EX['carry'], 0),
        ('Selling costs (%g%% of ARV)' % EX['sell_pct'], FM['at']['sell'], 0),
        ('Net profit', FM['at']['net'], 0),
        ('Total: 30% of ARV', EX['arv'] * 0.30, 1),
    ]),
    atmargin=pct(FM['at']['margin']), atgrade=grade(FM['at']['margin']), atgradeword=GRADE_WORD[grade(FM['at']['margin'])],
    atnet=usd_u(FM['at']['net']), analyze_mao=ANALYZE_FM,
    bcd='%g' % (EX['buy_close_pct'] / 100), ltvd='%g' % EX['ltv'], rated='%g' % (EX['rate'] / 100), ptsd='%g' % (EX['points'] / 100),
    k='%g' % round(FM['k'], 4), t=FM['t'], target=usd(EX['arv'] * FM['t'] / 100),
    sell=usd(EX['sell_cost']), carry=usd(EX['carry']), offer=usd_u(FM['offer']),
    offerpct=pct((FM['offer'] + EX['rehab']) / EX['arv'] * 100), offerdiff=usd_u(FM['offer'] - FM['mao']),
    offerrows=''.join(offer_row(t) for t in (20, 15, 10)),
    profitrows=''.join('<tr%s><td>%s</td><td>%s</td><td class="num">%s</td></tr>' % (' class="total"' if tot else '', a, b_, c) for a, b_, c, tot in [
        ('Purchase price', '', usd(EX['purchase']), 0),
        ('Rehab', '', usd(EX['rehab']), 0),
        ('Buying costs', '%s × %g%%' % (usd(EX['purchase']), EX['buy_close_pct']), usd(EX['buy_close']), 0),
        ('Loan points', '%s × %g%%' % (usd(EX['loan']), EX['points']), usd(EX['points_cost']), 0),
        ('Interest and holding costs', '(%s interest + %s) × %d' % (usd(EX['pay']), usd(EX['carry_month']), EX['months']), usd(EX['interest'] + EX['carry']), 0),
        ('Selling costs', '%s × %g%%' % (usd(EX['arv']), EX['sell_pct']), usd(EX['sell_cost']), 0),
        ('Total cost', '', usd(EX['total_cost']), 1),
        ('Net profit', '%s − %s' % (usd(EX['arv']), usd(EX['total_cost'])), usd(EX['net']), 1),
    ]),
    net=usd(EX['net']), margin=pct(FF['margin']), grade=grade(FF['margin']), gradeword=GRADE_WORD[grade(FF['margin'])],
    analyze=ANALYZE_EX.format(from_='guide-formula'),
    a_buy=usd(ATTOM3['buy']), a_sell=usd(ATTOM3['sell']), a_profit=usd(ATTOM3['profit']), a_roi=pct(ATTOM3['roi']),
    gross=usd(EX['gross']),
    down=usd(EX['down']), buy=usd(EX['buy_close']), ptsc=usd(EX['points_cost']), cash=usd(FF['cash']),
    roi=pct(FF['roi']), aroi=pct(FF['aroi']), roi0=pct(FF['roi'], 0),
    cashincl=usd(FM['cash_incl']), roiincl=pct(EX['cash_roi']),
    before=usd(FF['before_sale']), be=usd_u(FF['breakeven']), cushion=pct((1 - FF['breakeven'] / EX['arv']) * 100),
    arv_raw=EX['arv'], rehab_raw=EX['rehab'], purchase_raw=EX['purchase'], ltv_raw='%g' % (EX['ltv'] * 100),
    carrym_raw=EX['carry_month'],
    overrun=usd(EX['rehab'] * 0.2), overmargin=pct((EX['net'] - EX['rehab'] * 0.2) / EX['arv'] * 100),
    permonth=usd(EX['pay'] + EX['carry_month']),
)
faqs9 = [
    ('What is the formula for flipping houses?',
     'There is no single formula; flippers use a short set. The 70%% rule (ARV × 70%% − rehab) sets a quick ceiling on price. Net profit is ARV minus the purchase price, rehab, buying costs, financing, holding costs and selling costs. Return on cash is net profit divided by the cash invested. In the example on this page those give a %s rule-of-thumb offer, a %s net profit and a %s return on cash.' % (usd(FM['mao']), usd(EX['net']), pct(FF['roi']))),
    ('What is the 70% rule in house flipping?',
     'A rule of thumb that says to pay no more than 70%% of the after-repair value minus the cost of repairs. With an ARV of %s and a %s rehab, the maximum offer is %s. Kiavi describes the remaining 30%% as a buffer for financing, holding costs, selling fees and profit.' % (usd(EX['arv']), usd(EX['rehab']), usd(FM['mao']))),
    ('How do you calculate the maximum offer on a flip?',
     'Start from the ARV, subtract selling costs, rehab, holding costs and the profit you want, then divide by a factor that covers the costs that grow with the price (buying costs, loan interest and points). In the example on this page, a target profit of %d%% of ARV gives a maximum offer of %s, against %s from the 70%% rule.' % (FM['t'], usd_u(FM['offer']), usd(FM['mao']))),
    ('How do you calculate ROI on a house flip?',
     'Divide net profit by the cash you invested: down payment, rehab, buying costs and loan points. In the example, %s ÷ %s = %s. To compare deals of different lengths, annualize it: ROI ÷ months held × 12. Some investors also count interest and holding costs as cash invested, which lowers the figure (%s on the same deal).' % (usd(EX['net']), usd(FF['cash']), pct(FF['roi']), pct(EX['cash_roi']))),
    ('Is the 70% rule accurate?',
     'It is a screen, not an answer. Rocket Mortgage notes that it relies on estimates and ignores costs such as the cost of getting a loan. Kiavi calls it a first filter, not a final offer. New Silver says experienced flippers may go as high as 75% to 80% of ARV minus repairs. Run the full profit calculation with your own costs before you make an offer.'),
    ('What is a good profit margin on a flip?',
     'There is no official standard. For reference, ATTOM reported a typical gross return of %s on the purchase price for the third quarter of 2026, before rehab and all other costs. FlipIQ grades a net profit of 20%% or more of ARV as A, 15%% as B, 10%% as C, 5%% as D (thin) and anything lower as F. The grade is a screen; it does not know your market or your experience.' % pct(ATTOM3['roi'])),
]
script9 = """
function upd() {
  var arv = num('x-arv'), rehab = num('x-rehab'), price = num('x-price'), m = num('x-months'), ltv = num('x-ltv') / 100;
  var s = num('x-sell') / 100, hold = num('x-carry') * m;
  var k = 1 + num('x-buy') / 100 + ltv * (num('x-rate') / 100 * m / 12 + num('x-pts') / 100);
  var offer = (arv * (1 - s) - rehab - hold - arv * num('x-target') / 100) / k;
  var before = price * k + rehab + hold, net = arv - before - arv * s;
  var cash = price * (1 - ltv) + rehab + price * num('x-buy') / 100 + price * ltv * num('x-pts') / 100;
  var roi = cash > 0 ? net / cash * 100 : null;
  $('x-mao').textContent = usd(arv * 0.7 - rehab);
  $('x-offer').textContent = usd(offer);
  $('x-net').textContent = usd(net);
  $('x-net').className = 'v ' + (Math.round(net) >= 0 ? 'good' : 'bad');
  $('x-margin').textContent = arv > 0 ? (net / arv * 100).toFixed(1) + '%' : '—';
  $('x-roi').textContent = roi === null ? '—' : roi.toFixed(1) + '%';
  $('x-aroi').textContent = roi === null || m <= 0 ? '—' : (roi / m * 12).toFixed(1) + '%';
  $('x-be').textContent = s < 1 ? usd(before / (1 - s)) : '—';
}
['x-arv','x-rehab','x-price','x-target','x-months','x-ltv','x-rate','x-pts','x-buy','x-sell','x-carry'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
"""

# ═════════════ 10. FlipIQ vs DealCheck ═════════════
# Every statement about DealCheck comes from DealCheck's own pages, read on DC_CHECKED. Re-read them before changing a word.
DC_CHECKED = 'December 31, 2026'
SRC['dcpricing'] = ('DealCheck, Plans & Pricing (read %s)' % DC_CHECKED, 'https://dealcheck.io/pricing/')
SRC['dcfeatures'] = ('DealCheck, Features (read %s)' % DC_CHECKED, 'https://dealcheck.io/features/')
SRC['dcvsbp'] = ('DealCheck, Why Go With DealCheck vs BiggerPockets? (read %s)' % DC_CHECKED,
                 'https://dealcheck.io/dealcheck-vs-biggerpockets/')
SRC['dchelp'] = ('DealCheck Help Center, DealCheck Plus & Pro (article dated December 6, 2023; read %s)' % DC_CHECKED,
                 'https://help.dealcheck.io/en/articles/2023912-dealcheck-plus-pro')
SRC['fqpricing'] = ('FlipIQ, Pricing & Features', 'https://reflipiq.com/pricing')
SRC['fqmethod'] = ('FlipIQ, How FlipIQ calculates', 'https://reflipiq.com/how-flipiq-calculates')
# DealCheck's figures exactly as its pricing page lists them
DC = dict(plus=10, pro=20, trial=14,
          starter=dict(props=15, photos=5, comps=5, templates=5),
          plusl=dict(props=50, photos=15, comps=10, templates=10))
# FlipIQ's own prices (pricing.html)
FQ = dict(month=29, year=228, free=5, trial=7, saved=5)
FQ['year_pm'] = FQ['year'] / 12
FQ['year_saving'] = FQ['month'] * 12 - FQ['year']
FQ['breakeven_m'] = next(m for m in range(1, 13) if FQ['month'] * m > FQ['year'])   # months at which yearly billing is cheaper
assert FQ['year_pm'] == 19 and FQ['year_saving'] == 120 and FQ['breakeven_m'] == 8
VS = dict(months=12, deals=10)                                              # the calculator's starting values
VS['monthly_total'] = FQ['month'] * VS['months']
VS['best'] = min(VS['monthly_total'], FQ['year'])
VS['per'] = VS['best'] / (VS['deals'] * VS['months'])
def usd2(n): return '${:,.2f}'.format(n)
assert grade(FF['margin']) == 'D'
ANALYZE_VS = ANALYZE_EX.format(from_='guide-dealcheck')
body10 = """
  <div class="answer"><p><strong>Short answer:</strong> DealCheck is the broader tool. Its own site says it analyzes rentals, BRRRRs, flips, multi-family and commercial properties, imports property details and comps for most U.S. properties, and runs on the web, iOS and Android. FlipIQ is narrower: a fix-and-flip analyzer that works only from the numbers you type in, grades each deal A to F, publishes every formula and produces a report written for a lender. If you want property data and comps pulled in for you, or you mostly buy rentals, DealCheck covers more. If you flip houses and want a quick, checkable verdict and a lender-ready report, FlipIQ is built for that. Both have a free plan, so you can run the same deal through each.</p></div>
  <p class="note">This page is published by FlipIQ, so read it with that in mind. Everything said about DealCheck comes from DealCheck's own website as we read it on %(checked)s, and is linked under Sources. Plans and prices change; check both sites before you pay for either.</p>

  <h2>Side by side</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th></th><th>FlipIQ</th><th>DealCheck</th></tr></thead>
    <tbody>
      <tr><td>Built for</td><td>Fix-and-flip deals, with a rental hold and BRRRR comparison on the same deal</td><td>"rentals, BRRRR's, flips, multi-family, commercial buildings and Airbnb's" (%(dcfeatures)s)</td></tr>
      <tr><td>Where the numbers come from</td><td>You enter them. No property records, valuations or comps are looked up</td><td>Searches "public records &amp; online listings" and imports details, list price, estimated value and rent, property taxes, HOA fees and photos; "available for most US properties"</td></tr>
      <tr><td>Comparable sales</td><td>An ARV calculator that averages comps you type in (Pro)</td><td>Recent sales comps, comparable rental listings and market statistics, "for most US properties"</td></tr>
      <tr><td>Verdict on a deal</td><td>A to F deal score from profit as a share of ARV</td><td>Purchase criteria you set, and an offer calculator for "the highest price you can offer"</td></tr>
      <tr><td>Reports</td><td>One-page lender report and two-page deal memo as PDFs (Pro); a read-only deal page link (free)</td><td>"professional online or PDF reports", with custom branding and logo</td></tr>
      <tr><td>Where it runs</td><td>In a web browser</td><td>Web browser, iOS app and Android app, synced to the cloud</td></tr>
      <tr><td>Free plan</td><td>%(fq_free)s analyses a month, up to %(fq_saved)s saved deals</td><td>Starter: up to %(dc_props)s saved properties, %(dc_photos)s photos, %(dc_comps)s sales and rental comps</td></tr>
      <tr><td>Paid plans</td><td>Pro: %(fq_month)s a month, or %(fq_year)s a year</td><td>Plus listed at %(dc_plus)s/mo, Pro at %(dc_pro)s/mo</td></tr>
      <tr><td>Free trial of paid plans</td><td>%(fq_trial)s days, card required</td><td>%(dc_trial)s days</td></tr>
    </tbody>
  </table></div>

  <h2>Where DealCheck is stronger</h2>
  <ul>
    <li><strong>Property data.</strong> DealCheck's features page says you can "import property details, list price, estimated value &amp; rent, property taxes, HOA fees and photos", with data "available for most US properties". FlipIQ looks nothing up; you type every figure.</li>
    <li><strong>Comps.</strong> DealCheck shows "recent sales comps, comparable rental listings and market statistics". FlipIQ's ARV calculator only averages the comps you find and enter yourself.</li>
    <li><strong>More kinds of deal.</strong> DealCheck lists rental property, BRRRR, fix and flip, commercial and wholesaling analysis among its uses. FlipIQ starts from a flip. It shows the same house as a rental hold or a BRRRR, and it does not analyze multi-family, commercial or short-term rental deals.</li>
    <li><strong>More return metrics.</strong> DealCheck says it shows "dozens of analysis metrics, including cap rates, COC, ROE, ROI, IRR, rent to value, GRM and break-even ratios" (%(dcvsbp)s). FlipIQ shows fewer: profit, margin, return on cash, annualized ROI, the 70%% rule offer and break-even ARV for the flip, and cash flow, cap rate, DSCR and cash-on-cash for the rental views. It does not calculate IRR.</li>
    <li><strong>Mobile apps.</strong> DealCheck has iOS and Android apps and syncs between devices. FlipIQ runs in a browser, on a phone or a computer, and has no app in either store.</li>
    <li><strong>Price.</strong> DealCheck's listed paid prices (%(dc_plus)s/mo and %(dc_pro)s/mo) are lower than FlipIQ Pro's %(fq_month)s a month, and its paid trial is %(dc_trial)s days to FlipIQ's %(fq_trial)s.</li>
    <li><strong>Owner lookup and a lender directory.</strong> DealCheck's pricing page lists a property owner lookup and a "Nationwide Lender Directory". FlipIQ has neither.</li>
    <li><strong>Support.</strong> DealCheck's pricing page says it offers "live chat customer support 7 days a week". FlipIQ's support is by email, with a reply within one business day.</li>
  </ul>

  <h2>Where FlipIQ is different</h2>
  <ul>
    <li><strong>One grade per deal.</strong> Every analysis gets a letter from A to F based only on net profit as a share of ARV: A at 20%% or more, B from 15%%, C from 10%%, D ("thin") from 5%%, F below 5%% or at a loss. We did not find a letter grade described on the DealCheck pages we read; it screens deals against purchase criteria you set instead.</li>
    <li><strong>Every formula is published.</strong> <a href="/how-flipiq-calculates">How FlipIQ calculates</a> lists each formula and default, with a worked example you can check by hand.</li>
    <li><strong>Reports written for a lender.</strong> Pro produces a one-page lender report and a two-page deal memo, and there is a <a href="/for-lenders">page for lenders</a> that explains how to read them and what FlipIQ does not verify. DealCheck also produces PDF reports you can share with lenders; compare the samples each site publishes.</li>
    <li><strong>A deal link anyone can open.</strong> Each deal has a read-only summary page that opens without an account, on the free plan too.</li>
    <li><strong>No account needed to start.</strong> You can run an analysis without signing up; your figures stay in your browser unless you create an account.</li>
  </ul>
  <p>What FlipIQ does not do matters as much. It does not check your inputs, value the property or find comps. A report built on an optimistic ARV is an optimistic report, in any tool.</p>

  <h2>What each one costs</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>Plan</th><th>Listed price</th><th>Main limits</th></tr></thead>
    <tbody>
      <tr><td>FlipIQ Free</td><td>$0</td><td>%(fq_free)s analyses a month, %(fq_saved)s saved deals, no PDF reports</td></tr>
      <tr><td>FlipIQ Pro</td><td>%(fq_month)s a month, or %(fq_year)s a year (%(fq_year_pm)s a month)</td><td>Unlimited analyses and saved deals</td></tr>
      <tr><td>DealCheck Starter</td><td>$0</td><td>Up to %(dc_props)s saved properties, %(dc_photos)s photos, %(dc_comps)s sales and rental comps, %(dc_templates)s templates</td></tr>
      <tr><td>DealCheck Plus</td><td>%(dc_plus)s/mo</td><td>Up to %(dcp_props)s saved properties, %(dcp_photos)s photos, %(dcp_comps)s sales and rental comps, %(dcp_templates)s templates</td></tr>
      <tr><td>DealCheck Pro</td><td>%(dc_pro)s/mo</td><td>Unlimited saved properties, photos, comps and templates</td></tr>
    </tbody>
  </table></div>
  <p>Three things to know before you compare the prices:</p>
  <ul>
    <li>%(dcpricing)s has a "Pay Monthly" and "Pay Yearly" switch, with "3 months free!" on yearly. The page as we read it showed one set of prices and did not say which billing period they belong to, so confirm the amount at checkout.</li>
    <li>The two free plans are limited in different ways. DealCheck's allows "up to 15 properties at any given time"; FlipIQ's counts analyses per month. They are not directly comparable.</li>
    <li>DealCheck's pricing page and its %(dchelp)s do not list the same features for each plan (the help article puts owner lookup and custom report branding under Pro only). Check its pricing page for what your plan includes.</li>
  </ul>
  <p>Both FlipIQ Pro plans start with a %(fq_trial)s-day free trial; a card is required and you are charged when the trial ends unless you cancel first. DealCheck's pricing page says "Every paid plan starts with a free 14 day trial" and that you can cancel during it without being charged. Full FlipIQ details are on the <a href="/pricing">pricing page</a>.</p>

  <div class="calc-card">
    <h3>Which FlipIQ plan would you need?</h3>
    <p class="note">This works out FlipIQ's cost only, from its own prices. It does not estimate what DealCheck would cost you; use the prices on its site for that.</p>
    <div class="calc-grid">
      <div class="form-group"><label for="v-deals">Deals you analyze a month</label><input id="v-deals" type="number" inputmode="decimal" min="0" value="%(v_deals)s" /></div>
      <div class="form-group"><label for="v-months">Months you would use it this year (1 to 12)</label><input id="v-months" type="number" inputmode="decimal" min="1" max="12" value="%(v_months)s" /></div>
    </div>
    <div class="calc-out">
      <div class="tile"><div class="k">Plan that fits</div><div class="v" id="v-plan"></div></div>
      <div class="tile"><div class="k">Pro, billed monthly</div><div class="v" id="v-monthly"></div></div>
      <div class="tile"><div class="k">Pro, billed yearly</div><div class="v" id="v-yearly"></div></div>
      <div class="tile"><div class="k">Lowest cost for the year</div><div class="v" id="v-best"></div></div>
      <div class="tile"><div class="k">Cost per analysis</div><div class="v" id="v-per"></div></div>
    </div>
    <p class="note" style="margin-top:12px" id="v-note"></p>
  </div>
  <p>At %(v_deals)s deals a month for %(v_months)s months, Pro billed monthly comes to %(v_monthly)s and billed yearly to %(fq_year)s, which is %(v_per)s per analysis. Yearly billing is the cheaper of the two once you would subscribe for %(be)s months or more. At %(fq_free)s deals a month or fewer the free plan covers the analysis itself, though not the PDF reports.</p>

  <h2>One deal as FlipIQ shows it</h2>
  <p>To make the difference concrete, here is the illustrative deal used across our guides: buy at %(purchase)s, spend %(rehab)s on rehab, sell at an ARV of %(arv)s after %(months)s months, with a loan for %(ltvp)s of the purchase price at %(rate)s%% and %(points)s points. It is an example, not market data.</p>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>FlipIQ result</th><th class="num">Value</th></tr></thead>
    <tbody>
      %(exrows)s
    </tbody>
  </table></div>
  <p>FlipIQ grades this deal <strong>%(grade)s (%(gradeword)s)</strong>: it makes %(net)s, and that is only %(margin)s of the sale price. The grade is a screen, not a verdict; it does not know your market or your contractor.</p>
  <a class="cta" href="%(analyze)s">Open this deal in the analyzer →</a>
  <p style="margin-top:16px">A fair test is to enter the same deal in both tools on their free plans. The arithmetic of a flip is the same everywhere, so if the profit differs, look at which costs each one includes and how it counts loan interest. FlipIQ charges interest on the full loan for the whole hold, as its <a href="/how-flipiq-calculates">methodology page</a> explains, and the <a href="/house-flipping-formula">house flipping formulas</a> guide works through each step.</p>

  <h2>Which one fits</h2>
  <div class="table-wrap"><table class="example-table">
    <thead><tr><th>If you...</th><th>Look first at</th></tr></thead>
    <tbody>
      <tr><td>Want property details, value estimates and comps imported for you</td><td>DealCheck</td></tr>
      <tr><td>Buy rentals, multi-family or commercial property, or wholesale</td><td>DealCheck</td></tr>
      <tr><td>Want to work mainly in a phone app</td><td>DealCheck</td></tr>
      <tr><td>Want the lowest paid price</td><td>DealCheck, on its listed prices</td></tr>
      <tr><td>Flip houses and want a letter grade and a checkable calculation on each deal</td><td>FlipIQ</td></tr>
      <tr><td>Need a report and a deal link to send a hard money or private lender</td><td>Either; compare their sample reports</td></tr>
      <tr><td>Analyze a handful of flips a month and do not want to pay</td><td>Either free plan</td></tr>
    </tbody>
  </table></div>
  <p>Neither tool decides whether a deal is good. Both do arithmetic on an ARV and a rehab budget that someone has to get right: see <a href="/how-to-calculate-arv">how to calculate ARV</a> and the <a href="/house-flipping-cost-estimator">rehab cost estimator</a>. For a quick estimate without signing up for anything, use the <a href="/fix-and-flip-calculator">fix and flip calculator</a>. Before you commit money to a deal, check the numbers with your lender and contractor, and ask a tax professional about the tax on the profit.</p>
  <p class="note">DealCheck is a trademark of its owner. FlipIQ is based in New Jersey, is independent, and has no affiliation with DealCheck. FlipIQ is not a lender or a broker. If something on this page about DealCheck is out of date, email <a href="mailto:support@reflipiq.com">support@reflipiq.com</a> and we will correct it.</p>
""" % dict(
    checked=DC_CHECKED, dcfeatures=cite('dcfeatures'), dcvsbp=cite('dcvsbp'), dcpricing=cite('dcpricing'), dchelp=cite('dchelp'),
    fq_free=FQ['free'], fq_saved=FQ['saved'], fq_month=usd(FQ['month']), fq_year=usd(FQ['year']), fq_year_pm=usd(FQ['year_pm']),
    fq_trial=FQ['trial'], dc_trial=DC['trial'], dc_plus=usd(DC['plus']), dc_pro=usd(DC['pro']),
    dc_props=DC['starter']['props'], dc_photos=DC['starter']['photos'], dc_comps=DC['starter']['comps'], dc_templates=DC['starter']['templates'],
    dcp_props=DC['plusl']['props'], dcp_photos=DC['plusl']['photos'], dcp_comps=DC['plusl']['comps'], dcp_templates=DC['plusl']['templates'],
    v_deals=VS['deals'], v_months=VS['months'], v_monthly=usd(VS['monthly_total']), v_per=usd2(VS['per']), be=FQ['breakeven_m'],
    purchase=usd(EX['purchase']), rehab=usd(EX['rehab']), arv=usd(EX['arv']), months=EX['months'],
    ltvp=pct(EX['ltv'] * 100, 0), rate='%g' % EX['rate'], points='%g' % EX['points'],
    exrows=''.join(row(a, b_, c) for a, b_, c in [
        ('Total cost, purchase included', usd(EX['total_cost']), ''),
        ('Net profit', usd(EX['net']), 'total'),
        ('Profit margin (net profit ÷ ARV)', pct(FF['margin']), ''),
        ('Deal score', '%s · %s' % (grade(FF['margin']), GRADE_WORD[grade(FF['margin'])].capitalize()), ''),
        ('Cash needed', usd(FF['cash']), ''),
        ('Return on cash', pct(FF['roi']), ''),
        ('Annualized ROI', pct(FF['aroi']), ''),
        ('Maximum offer, 70% rule', usd(FM['mao']), ''),
        ('Break-even ARV', usd_u(FF['breakeven']), ''),
    ]),
    grade=grade(FF['margin']), gradeword=GRADE_WORD[grade(FF['margin'])], net=usd(EX['net']), margin=pct(FF['margin']),
    analyze=ANALYZE_VS,
)
faqs10 = [
    ('Is DealCheck free?',
     'DealCheck has a free Starter plan. Its pricing page, read on %s, lists up to %d saved properties, %d property photos and %d sales and rental comps on that plan, and paid Plus and Pro plans listed at %s/mo and %s/mo with a free %d day trial. Check its pricing page for current terms.' % (
         DC_CHECKED, DC['starter']['props'], DC['starter']['photos'], DC['starter']['comps'], usd(DC['plus']), usd(DC['pro']), DC['trial'])),
    ('Is FlipIQ free?',
     'FlipIQ has a free plan with %d deal analyses a month, including profit, return on cash, the 70%% rule maximum offer, the A to F deal score, the full cost breakdown and a shareable deal page. FlipIQ Pro is %s a month or %s a year, and both start with a %d-day free trial (card required; you are charged when the trial ends unless you cancel first).' % (
         FQ['free'], usd(FQ['month']), usd(FQ['year']), FQ['trial'])),
    ('Which is better for fix and flip deals, FlipIQ or DealCheck?',
     'It depends on what you need. DealCheck covers more: it imports property data and comps for most U.S. properties, handles rentals and commercial deals as well as flips, and has mobile apps. FlipIQ does less and is aimed only at flips: you enter the numbers, and it returns the profit, a letter grade and a lender-ready report, with every formula published. Both have free plans, so try the same deal in each.'),
    ('Does FlipIQ pull comps or property data like DealCheck?',
     'No. FlipIQ does not look up property records, valuations or comparable sales. You enter the purchase price, rehab budget and ARV yourself, and its ARV calculator averages comps you type in. DealCheck says it imports property details, estimated value and rent, property taxes and photos from public records and listings, and shows recent sales and rental comps, for most U.S. properties.'),
    ('How much do FlipIQ and DealCheck cost?',
     'FlipIQ Pro is %s a month, or %s a year (%s a month). DealCheck lists Plus at %s/mo and Pro at %s/mo and offers monthly and yearly billing; its pricing page, as read on %s, did not say which billing period those listed prices are for. On listed prices DealCheck is the cheaper of the two.' % (
         usd(FQ['month']), usd(FQ['year']), usd(FQ['year_pm']), usd(DC['plus']), usd(DC['pro']), DC_CHECKED)),
    ('Can I use FlipIQ and DealCheck together?',
     'Yes. They are separate products and nothing stops you using both. Some of the work does not overlap: DealCheck can bring in property data and comps, and FlipIQ gives a letter grade and a lender report on the flip. Figures do not transfer between them, so you would enter the deal in each.'),
]
script10 = """
var FQ_MONTH = %(month)d, FQ_YEAR = %(year)d, FQ_FREE = %(free)d;
function usd2(n) { return '$' + n.toFixed(2); }
function upd() {
  var deals = Math.max(0, num('v-deals')), m = Math.min(12, Math.max(1, Math.round(num('v-months')) || 1));
  var monthly = FQ_MONTH * m, free = deals <= FQ_FREE, best = free ? 0 : Math.min(monthly, FQ_YEAR);
  $('v-plan').textContent = free ? 'Free' : (FQ_YEAR < monthly ? 'Pro yearly' : 'Pro monthly');
  $('v-monthly').textContent = usd(monthly);
  $('v-yearly').textContent = usd(FQ_YEAR);
  $('v-best').textContent = usd(best);
  $('v-per').textContent = deals > 0 ? usd2(best / (deals * m)) : '—';
  $('v-note').textContent = free
    ? 'The free plan covers ' + FQ_FREE + ' analyses a month. PDF reports, the deal memo, the ARV comp calculator and sensitivity analysis need Pro.'
    : (FQ_YEAR < monthly ? 'Yearly billing saves ' + usd(monthly - FQ_YEAR) + ' over ' + m + ' months of monthly billing.'
                         : 'For ' + m + (m === 1 ? ' month' : ' months') + ', monthly billing costs ' + usd(FQ_YEAR - monthly) + ' less than a year up front.');
}
['v-deals','v-months'].forEach(function(id){ $(id).addEventListener('input', upd); });
upd();
""" % dict(month=FQ['month'], year=FQ['year'], free=FQ['free'])

PAGES = [
    dict(slug='how-much-do-house-flippers-make',
         title='How Much Do House Flippers Make? Average Profit Per Flip (2026) | FlipIQ',
         desc='The typical U.S. house flip grossed $60,526 in Q2 2026, a 21.5% return before costs. See what is left after rehab, financing and selling costs, with a worked example.',
         badge='Guide · 2026 data', h1='How Much Do House Flippers Make?',
         lede='The headline numbers are gross. Here is what the latest national data says, and how a gross profit turns into what a flipper keeps.',
         body=body1, faqs=faqs1, sources=['attom'], script=script1,
         related_calcs=['house-flipping-profit-calculator', '70-rule-calculator']),
    dict(slug='cost-to-flip-a-house',
         title='How Much Does It Cost to Flip a House? Full Cost Breakdown (2026) | FlipIQ',
         desc='What it costs to flip a house beyond the purchase price: rehab per square foot, buying costs, financing, holding and selling costs, with a worked budget and cash needed.',
         badge='Guide · Cost breakdown', h1='How Much Does It Cost to Flip a House?',
         lede='Every cost category in a flip, the ranges to budget with, and one deal worked through from purchase to sale.',
         body=body2, faqs=faqs2, sources=['attom', 'angi', 'nerd', 'newsilver', 'redfin', 'opendoor', 'bankrate'], script=script2,
         related_calcs=['house-flipping-cost-estimator', 'house-flipping-profit-calculator']),
    dict(slug='hard-money-loan-payments',
         title='How to Calculate Hard Money Loan Payments (With Examples) | FlipIQ',
         desc='Hard money loan payments are usually interest only: loan amount times rate, divided by 12. See worked examples, a payment table by rate, points, and total financing cost.',
         badge='Guide · Financing', h1='How to Calculate Hard Money Loan Payments',
         lede='The formula, a worked example, a payment table by rate, and the fees that change what the loan really costs.',
         body=body3, faqs=faqs3, sources=['newsilver'], script=script3,
         related_calcs=['hard-money-loan-calculator', 'house-flipping-profit-calculator']),
    dict(slug='house-flipping-taxes',
         title='House Flipping Taxes: How Flip Profits Are Taxed (2026) | FlipIQ',
         desc='Flip profits are usually ordinary income plus 15.3% self-employment tax if you are a dealer, or capital gains if you are an investor. See the rules, 2026 rates and a tax estimate.',
         badge='Guide · Taxes', h1='House Flipping Taxes: How Flip Profits Are Taxed',
         lede='Dealer or investor, ordinary income or capital gain, and what each means in dollars on the same deal.',
         body=body4, faqs=faqs4, sources=['pub334', 'tc409', 'pub544', 'kiplinger', 'trwage', 'illinois', 'hrblock', 'tamu'], script=script4,
         related_calcs=['house-flipping-profit-calculator']),
    dict(slug='how-to-calculate-arv',
         title='How to Calculate ARV (After-Repair Value): Steps and Example | FlipIQ',
         desc='How to calculate ARV for a flip: choose at least three renovated comps, average their price per square foot, apply it to your property and adjust. Worked example and calculator.',
         badge='Guide · Valuation', h1='How to Calculate ARV (After-Repair Value)',
         lede='How to pick comparable sales, turn them into a value for your property, and check the number before it sets your offer.',
         body=body5, faqs=faqs5, sources=['fannie'], script=script5,
         related_calcs=['arv-calculator', '70-rule-calculator']),
    dict(slug='fix-and-flip-loans',
         title='How Fix and Flip Loans Work: Loan-to-Cost, Draws, Rates (2026) | FlipIQ',
         desc='How fix and flip loans work: how lenders size the loan from cost and ARV, rehab holdbacks and draws, 2026 rates and points, a worked example and a loan calculator.',
         badge='Guide · Financing', h1='How Fix and Flip Loans Work',
         lede='How lenders size the loan, how the rehab money reaches you, what it costs in 2026, and one deal worked through with a calculator.',
         body=body6, faqs=faqs6, sources=['rcn', 'kiavi', 'kiavidraw', 'newsilver'], script=script6,
         related_calcs=['hard-money-loan-calculator', 'house-flipping-profit-calculator'],
         updated=('2026-12-03', 'December 3, 2026')),
    dict(slug='brrrr-method',
         title='The BRRRR Method Explained: Steps, Math and a Worked Example | FlipIQ',
         desc='How the BRRRR method works: buy, rehab, rent, refinance, repeat. The formulas, one deal worked through, what refinance lenders check in 2026, and a BRRRR calculator.',
         badge='Guide · Rentals', h1='The BRRRR Method, Step by Step',
         lede='What each step involves, how to tell whether the refinance returns your cash and the rent carries the new loan, and one deal worked through.',
         body=body7, faqs=faqs7, sources=['fanniecash', 'fanniematrix', 'kiavidscr', 'kiavibrrrr', 'rcndscr', 'pmms'], script=script7,
         related_calcs=['house-flipping-cost-estimator', 'arv-calculator'],
         updated=('2026-12-10', 'December 10, 2026')),
    dict(slug='house-flipping-holding-costs',
         title='House Flipping Holding Costs: What They Are and How to Estimate Them | FlipIQ',
         desc='Holding costs on a flip are the monthly bills of owning it: loan interest, taxes, insurance, utilities, HOA. How to estimate them per month, a worked example and a calculator.',
         badge='Guide · Holding costs', h1='House Flipping Holding Costs: What They Are and How to Estimate Them',
         lede='What counts as a holding cost, how to put a monthly number on each one, and what a longer hold does to the profit on one worked deal.',
         body=body8, faqs=faqs8, sources=['attomq3', 'attomtax', 'eia5a', 'censushoa', 'geico', 'nerdvacant'], script=script8,
         related_calcs=['hard-money-loan-calculator', 'house-flipping-profit-calculator'],
         updated=('2026-12-17', 'December 17, 2026')),
    dict(slug='house-flipping-formula',
         title='House Flipping Formulas: 70% Rule, Max Offer, Profit and ROI | FlipIQ',
         desc='The formulas house flippers use, each worked through on one deal: the 70% rule, maximum offer from a target profit, net profit and margin, ROI and break-even sale price. With a calculator.',
         badge='Guide · Formulas', h1='House Flipping Formulas: 70% Rule, Max Offer, Profit and ROI',
         lede='The handful of formulas flippers actually use, what each one is for, and all of them worked through on the same deal.',
         body=body9, faqs=faqs9, sources=['kiavi70', 'newsilver70', 'rocket70', 'attomq3'], script=script9,
         related_calcs=['70-rule-calculator', 'house-flipping-profit-calculator'],
         updated=('2026-12-24', 'December 24, 2026')),
    dict(slug='flipiq-vs-dealcheck',
         title='FlipIQ vs DealCheck: An Honest Comparison for House Flippers | FlipIQ',
         desc='FlipIQ and DealCheck compared from each company\'s own published pages: what each analyzes, property data and comps, reports, mobile apps, free plans and prices, and who each one suits.',
         badge='Comparison · Checked December 31, 2026', h1='FlipIQ vs DealCheck: An Honest Comparison',
         lede='What each tool does, where DealCheck is the stronger choice, where FlipIQ is different, and what both cost, taken from each company\'s own pages.',
         body=body10, faqs=faqs10, sources=['dcpricing', 'dcfeatures', 'dcvsbp', 'dchelp', 'fqpricing', 'fqmethod'], script=script10,
         related_calcs=['house-flipping-profit-calculator', '70-rule-calculator'],
         updated=('2026-12-31', 'December 31, 2026')),
]
for p in PAGES:
    html = page(**p)
    with open(os.path.join(REPO, p['slug'] + '.html'), 'w') as f:
        f.write(html)
    print('wrote', p['slug'], len(html))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_chrome
apply_chrome.main(REPO)
print(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in EX.items()}))
print('brrrr', {k: round(v, 2) for k, v in B75.items() if v is not None}, round(BR['breakeven_rent']))
print('implied', round(implied_purchase), round(implied_resale), 'apr', round(apr_like, 2), 'draw', round(draw_full), round(draw_avg))
