#!/usr/bin/env python3
"""Generate the three guide pages for reflipiq.com. Usage: guides.py <repo dir>"""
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

ANALYZE_EX = ('/analyze?src=calc&from={from_}&p=%d&v=%d&r-other=%d&m=%d&l=%d&r=%g&cb=%g&cs=%g&t=350&i=250'
              % (EX['purchase'], EX['arv'], EX['rehab'], EX['months'], EX['loan'], EX['rate'],
                 EX['buy_close_pct'], EX['sell_pct']))
assert EX['carry_month'] == 350 + 250
ANALYZER_NOTE = ('<p class="note" style="margin-top:10px">The analyzer has no line for loan points, so it shows %s for this deal. '
                 'Subtract the %s of points to get the %s above.</p>'
                 % (usd(EX['net'] + EX['points_cost']), usd(EX['points_cost']), usd(EX['net'])))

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
    'bankrate': ('Bankrate, closing costs for sellers',
                 'https://www.bankrate.com/mortgages/closing-costs-for-sellers'),
}
def cite(k): return '<a href="%s" target="_blank" rel="noopener nofollow">%s</a>' % (SRC[k][1], SRC[k][0].split(',')[0])

CSS = """
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    :root { --bg: #0f172a; --surface: #1e293b; --border: #334155; --text: #f1f5f9; --muted: #94a3b8; --accent: #2563eb; --accent-light: #3b82f6; --green: #059669; }
    body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }
    a { color: var(--accent-light); text-decoration: none; }
    a:hover { text-decoration: underline; }
    nav { background: #0f172a; border-bottom: 1px solid var(--border); padding: 0 24px; display: flex; align-items: center; justify-content: space-between; height: 56px; position: sticky; top: 0; z-index: 50; }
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
    .hero p.lede { font-size: 1.08rem; color: #cbd5e1; }
    .hero p.meta { font-size: 0.82rem; color: var(--muted); margin-top: 14px; }
    .content { max-width: 800px; margin: 0 auto; padding: 0 24px 64px; }
    .content h2 { font-size: 1.45rem; font-weight: 700; margin: 40px 0 14px; letter-spacing: -0.3px; }
    .content h3 { font-size: 1.08rem; font-weight: 700; margin: 26px 0 10px; color: var(--accent-light); }
    .content p, .content li { color: #cbd5e1; font-size: 0.975rem; }
    .content p { margin-bottom: 14px; }
    .content ul, .content ol { margin: 0 0 14px 22px; }
    .content li { margin-bottom: 6px; }
    .answer { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--green); border-radius: 8px; padding: 18px 20px; margin: 8px 0 8px; }
    .answer p { margin: 0; color: var(--text); font-size: 1rem; }
    .formula-box { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--accent); border-radius: 8px; padding: 16px 20px; margin: 16px 0; font-family: monospace; font-size: 0.9rem; color: #7dd3fc; line-height: 1.8; overflow-x: auto; }
    .table-wrap { overflow-x: auto; margin: 16px 0; }
    .example-table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
    .example-table th { text-align: left; padding: 10px 14px; background: var(--surface); color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.4px; border-bottom: 1px solid var(--border); }
    .example-table td { padding: 10px 14px; border-bottom: 1px solid rgba(51,65,85,0.5); color: #cbd5e1; }
    .example-table td.num, .example-table th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .example-table tr.total td { font-weight: 700; color: var(--text); border-top: 1px solid var(--border); }
    .calc-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin: 20px 0; }
    .calc-card h3 { margin-top: 0; color: var(--text); }
    .calc-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 14px 0; }
    .form-group { display: flex; flex-direction: column; gap: 6px; }
    .form-group label { font-size: 0.74rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.4px; }
    .form-group input, .form-group select { background: #0f172a; border: 1px solid var(--border); border-radius: 6px; padding: 10px 12px; color: var(--text); font-size: 0.95rem; font-family: inherit; outline: none; width: 100%; }
    .form-group input:focus, .form-group select:focus { border-color: var(--accent); }
    .calc-out { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-top: 14px; }
    .tile { background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 14px; }
    .tile .k { font-size: 0.72rem; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.4px; }
    .tile .v { font-size: 1.35rem; font-weight: 800; margin-top: 4px; font-variant-numeric: tabular-nums; }
    .tile .v.good { color: #34d399; } .tile .v.bad { color: #f87171; }
    .cta { display: inline-block; background: var(--accent); color: #fff; padding: 12px 22px; border-radius: 8px; font-weight: 700; font-size: 0.95rem; margin-top: 16px; }
    .cta:hover { background: var(--accent-light); text-decoration: none; }
    .faq-item { border-bottom: 1px solid var(--border); padding: 18px 0; }
    .faq-item:last-child { border-bottom: none; }
    .faq-q { font-weight: 700; margin-bottom: 8px; font-size: 0.975rem; color: var(--text); }
    .faq-a { color: #cbd5e1; font-size: 0.93rem; }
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
    ('hard-money-loan-payments', 'Hard money loan payments', 'How to work out the monthly payment and total cost'),
]
CALCS = [
    ('house-flipping-profit-calculator', 'Profit calculator', 'Net profit and ROI on one deal'),
    ('house-flipping-cost-estimator', 'Rehab cost estimator', 'Build a rehab budget line by line'),
    ('hard-money-loan-calculator', 'Hard money loan calculator', 'Payments, points and total carry'),
    ('70-rule-calculator', '70% rule calculator', 'Quick max offer from ARV and rehab'),
]

def page(slug, title, desc, badge, h1, lede, body, faqs, sources, script, related_calcs):
    url = 'https://reflipiq.com/' + slug
    faq_html = ''.join('<div class="faq-item"><div class="faq-q">%s</div><div class="faq-a">%s</div></div>' % (q, a) for q, a in faqs)
    import re
    strip = lambda s: re.sub(r'<[^>]+>', '', s)
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": h1, "description": desc,
         "datePublished": TODAY_ISO, "dateModified": TODAY_ISO, "mainEntityOfPage": url,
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
    <a href="mailto:support@reflipiq.com">support@reflipiq.com</a>
  </div>
  <p>© 2026 FlipIQ · reflipiq.com · For informational purposes only.</p>
  <div style="flex-basis:100%%;width:100%%;text-align:center;font-size:12px;margin-top:8px;color:inherit;"><a href="/privacy" style="color:inherit;">Privacy Policy</a> · <a href="/terms" style="color:inherit;">Terms of Service</a> · <a href="https://billing.stripe.com/p/login/eVq5kCa42crE2sM92R4AU00" target="_blank" rel="noopener" style="color:inherit;">Manage subscription</a></div>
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
           rel=rel_html, src=src_html, script=script, css=CSS, today=TODAY_TXT, ld=json.dumps(ld))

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
]
for p in PAGES:
    html = page(**p)
    with open(os.path.join(REPO, p['slug'] + '.html'), 'w') as f:
        f.write(html)
    print('wrote', p['slug'], len(html))
print(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in EX.items()}))
print('implied', round(implied_purchase), round(implied_resale), 'apr', round(apr_like, 2), 'draw', round(draw_full), round(draw_avg))
