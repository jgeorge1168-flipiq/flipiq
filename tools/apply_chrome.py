#!/usr/bin/env python3
"""Give every marketing page the same header, footer, stylesheet link and link-preview tags.

    python3 tools/apply_chrome.py .

Idempotent. The analyzer (its own app header) and the shared deal page (deliberately minimal)
keep their own header and footer and only receive the link-preview tags. tools/build_guides.py
calls this after writing the guides. To change the header or footer, edit HEADER / FOOTER below
(and site.css for the look), then re-run. New guide pages belong in GUIDES.
"""
import glob, html, os, re, sys

OWN_CHROME = {'analyze.html', 'deal.html', 'embed-calculator.html'}
OG_IMAGE = 'https://reflipiq.com/og-image.png'

CALCS = [('fix-and-flip-calculator', 'Fix &amp; flip calculator'), ('house-flipping-calculator', 'House flipping calculator'),
         ('house-flipping-profit-calculator', 'Profit calculator'), ('70-rule-calculator', '70% rule calculator'),
         ('arv-calculator', 'ARV calculator'), ('hard-money-loan-calculator', 'Hard money loan calculator'),
         ('house-flipping-cost-estimator', 'Rehab cost estimator'), ('real-estate-roi-calculator', 'ROI calculator'),
         ('brrrr-calculator', 'BRRRR calculator'), ('rental-cash-flow-calculator', 'Rental cash flow calculator')]
GUIDES = [('how-much-do-house-flippers-make', 'How much flippers make'), ('cost-to-flip-a-house', 'Cost to flip a house'),
          ('hard-money-loan-payments', 'Hard money loan payments'), ('house-flipping-taxes', 'House flipping taxes'),
          ('how-to-calculate-arv', 'How to calculate ARV'), ('fix-and-flip-loans', 'Fix and flip loans'),
          ('brrrr-method', 'The BRRRR method'), ('house-flipping-holding-costs', 'Holding costs on a flip'),
          ('house-flipping-formula', 'House flipping formulas'),
          ('flipiq-vs-dealcheck', 'FlipIQ vs DealCheck')]

HEADER = '''<!-- fq:header -->
<header class="fq-header">
  <div class="fq-wrap">
    <a class="fq-logo" href="/"><img src="/favicon.svg" alt="" width="32" height="32" /><span>FlipIQ</span></a>
    <div class="fq-links" role="navigation" aria-label="Main">
      <a class="fq-link fq-wide" href="/#how">How it works</a>
      <a class="fq-link fq-wide" href="/#calculators">Calculators</a>
      <a class="fq-link fq-wide" href="/#guides">Guides</a>
      <a class="fq-link" href="/pricing">Pricing</a>
      <a class="fq-cta" href="/analyze">Open the analyzer</a>
    </div>
  </div>
</header>
<!-- /fq:header -->'''

def _links(items):
    return '\n'.join('          <li><a href="/%s">%s</a></li>' % it for it in items)

FOOTER = '''<!-- fq:footer -->
<div class="fq-footer" role="contentinfo">
  <div class="fq-wrap">
    <div class="fq-cols">
      <div>
        <p class="fq-brand">FlipIQ</p>
        <p>Fix-and-flip deal analysis with lender-ready reports. Based in New Jersey.</p>
        <p><a href="mailto:support@reflipiq.com">support@reflipiq.com</a></p>
      </div>
      <div>
        <p class="fq-h">Product</p>
        <ul>
          <li><a href="/analyze">Deal analyzer</a></li>
          <li><a href="/pricing">Pricing</a></li>
          <li><a href="/how-flipiq-calculates">How FlipIQ calculates</a></li>
          <li><a href="/for-lenders">For lenders</a></li>
          <li><a href="/embed">Embed the calculator</a></li>
          <li><a href="/about">About</a></li>
          <li><a href="/referral">Refer a friend</a></li>
        </ul>
      </div>
      <div>
        <p class="fq-h">Free calculators</p>
        <ul>
%s
        </ul>
      </div>
      <div>
        <p class="fq-h">Guides</p>
        <ul>
%s
        </ul>
        <p class="fq-h" style="margin-top:20px;">Legal</p>
        <ul>
          <li><a href="/privacy">Privacy Policy</a></li>
          <li><a href="/terms">Terms of Service</a></li>
          <li><a href="https://billing.stripe.com/p/login/eVq5kCa42crE2sM92R4AU00" target="_blank" rel="noopener">Manage subscription</a></li>
        </ul>
      </div>
    </div>
    <div class="fq-legal">
      <span>&copy; 2026 FlipIQ. All rights reserved.</span>
      <span>FlipIQ's results are estimates from the numbers you enter. They are not financial, tax, legal or lending advice.</span>
    </div>
  </div>
</div>
<!-- /fq:footer -->''' % (_links(CALCS), _links(GUIDES))


GA_SNIPPET = """  <script async src="https://www.googletagmanager.com/gtag/js?id=G-7TY5V5RCS9"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', 'G-7TY5V5RCS9');
  </script>
"""


def apply(path):
    name = os.path.basename(path)
    s = open(path, encoding='utf-8').read()
    o = s
    if name not in OWN_CHROME:
        s, n1 = re.subn(r'<!-- fq:header -->.*?<!-- /fq:header -->|<nav\b.*?</nav>', lambda m: HEADER, s, count=1, flags=re.S)
        s, n2 = re.subn(r'<!-- fq:footer -->.*?<!-- /fq:footer -->|<footer\b.*?</footer>', lambda m: FOOTER, s, count=1, flags=re.S)
        if not (n1 and n2):
            raise SystemExit('%s: header or footer not found' % name)
        if '/site.css' not in s:
            s = s.replace('</head>', '  <link rel="stylesheet" href="/site.css" />\n</head>', 1)
    # Every marketing page reports to Google Analytics; the embedded widget never does.
    if name not in ('embed-calculator.html',) and 'googletagmanager.com/gtag/js' not in s:
        s = s.replace('</head>', GA_SNIPPET + '</head>', 1)
    # Owner opt-out must load before the Google tag (see notrack.js).
    if 'googletagmanager.com/gtag/js' in s and '/notrack.js' not in s:
        s = re.sub(r'([ \t]*)(<script async src="https://www\.googletagmanager\.com/gtag/js)', r'\1<script src="/notrack.js"></script>\n\1\2', s, count=1)
    if 'og:image' not in s:
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
        tags = []
        if 'og:title' not in s and t:
            tags.append('<meta property="og:title" content="%s" />' % html.escape(html.unescape(t.group(1).strip()), quote=True))
        if 'og:description' not in s and d:
            tags.append('<meta property="og:description" content="%s" />' % d.group(1))
        if 'og:type' not in s:
            tags.append('<meta property="og:type" content="website" />')
        if 'og:site_name' not in s:
            tags.append('<meta property="og:site_name" content="FlipIQ" />')
        tags += ['<meta property="og:image" content="%s" />' % OG_IMAGE,
                 '<meta property="og:image:width" content="1200" />', '<meta property="og:image:height" content="630" />',
                 '<meta name="twitter:card" content="summary_large_image" />', '<meta name="twitter:image" content="%s" />' % OG_IMAGE]
        s = s.replace('</head>', ''.join('  %s\n' % x for x in tags) + '</head>', 1)
    if s != o:
        open(path, 'w', encoding='utf-8').write(s)
    return s != o


def main(repo):
    changed = [os.path.basename(p) for p in sorted(glob.glob(os.path.join(repo, '*.html'))) if apply(p)]
    print('chrome applied; changed: %s' % (', '.join(changed) or 'nothing'))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
