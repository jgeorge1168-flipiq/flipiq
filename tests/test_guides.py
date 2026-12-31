"""Guide pages: render, calculators, links, analyzer handoff.  python3 tests/test_guides.py ."""
import sys, os, re, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
GUIDES = ['how-much-do-house-flippers-make', 'cost-to-flip-a-house', 'hard-money-loan-payments', 'house-flipping-taxes', 'how-to-calculate-arv', 'fix-and-flip-loans', 'brrrr-method', 'house-flipping-holding-costs', 'house-flipping-formula', 'flipiq-vs-dealcheck']
results = []
def check(name, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra)

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path.split('?')[0]
        if p != '/' and '.' not in os.path.basename(p) and os.path.exists(os.path.join(ROOT, p.lstrip('/') + '.html')):
            self.path = p + '.html' + (('?' + self.path.split('?', 1)[1]) if '?' in self.path else '')
        return super().do_GET()
socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:%d' % port

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = b.new_context()
    ctx.route(re.compile(r'https?://(?!127\.0\.0\.1)'), lambda r: r.abort())
    for slug in GUIDES:
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + '/' + slug); pg.wait_for_timeout(300)
        html = open(os.path.join(ROOT, slug + '.html')).read()
        check(slug + ': one h1', pg.locator('h1').count() == 1)
        check(slug + ': canonical', pg.get_attribute('link[rel=canonical]', 'href') == 'https://reflipiq.com/' + slug)
        lds = [json.loads(x) for x in pg.locator('script[type="application/ld+json"]').all_inner_texts()]
        flat = [i for x in lds for i in (x if isinstance(x, list) else [x])]
        check(slug + ': Article + FAQ structured data', {'Article', 'FAQPage'} <= {i['@type'] for i in flat})
        faq = [i for i in flat if i['@type'] == 'FAQPage'][0]
        check(slug + ': FAQ data matches visible questions', len(faq['mainEntity']) == pg.locator('.faq-q').count() >= 4)
        check(slug + ': no stray template marks', '%(' not in html and '%%' not in html and '{from_}' not in html)
        check(slug + ': no testimonials or legal name', 'Marcus' not in html and 'testimonial' not in html.lower())
        links = set(re.findall(r'href="(/[^"#?]*)', html))
        missing = [l for l in links if l != '/' and not os.path.exists(os.path.join(ROOT, l.lstrip('/') + '.html')) and not os.path.exists(os.path.join(ROOT, l.lstrip('/')))]
        check(slug + ': internal links resolve', not missing, missing)
        check(slug + ': has sources', pg.locator('.sources li').count() >= 1)
        pg.set_viewport_size({'width': 375, 'height': 800}); pg.wait_for_timeout(150)
        check(slug + ': no sideways scroll on a phone', pg.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
        check(slug + ': no JS errors', not errs, errs)
        pg.close()

    # Calculators agree with the worked example printed on the page
    pg = ctx.new_page(); pg.goto(base + '/how-much-do-house-flippers-make')
    check('profit guide calc: gross $110,000', pg.inner_text('#g-gross') == '$110,000', pg.inner_text('#g-gross'))
    check('profit guide calc: net $25,800', pg.inner_text('#g-net') == '$25,800', pg.inner_text('#g-net'))
    check('profit guide text shows same net', 'Net profit</td><td class="num">$25,800' in pg.content())
    pg.fill('#g-other', '200000')
    check('profit guide calc: loss shown as negative', pg.inner_text('#g-net').startswith('-$') and 'bad' in pg.get_attribute('#g-net', 'class'))
    pg.goto(base + '/cost-to-flip-a-house')
    check('cost guide calc: 1,500 sq ft moderate = $45,000 + 10%', pg.inner_text('#c-base') == '$45,000' and pg.inner_text('#c-total') == '$49,500')
    pg.select_option('#c-level', '100'); pg.fill('#c-sqft', '2000')
    check('cost guide calc updates', pg.inner_text('#c-total') == '$220,000', pg.inner_text('#c-total'))
    check('cost guide table total', 'Total beyond the purchase price</td><td class="num">$84,200</td><td class="num">29.0%' in pg.content())
    pg.goto(base + '/hard-money-loan-payments')
    check('loan guide calc: $1,320 a month', pg.inner_text('#h-pay') == '$1,320', pg.inner_text('#h-pay'))
    check('loan guide calc: total $10,800 and 15.0%', pg.inner_text('#h-tot') == '$10,800' and pg.inner_text('#h-apr') == '15.0%')
    pg.fill('#h-loan', '100000'); pg.fill('#h-rate', '12')
    check('loan guide calc: $100k at 12% = $1,000', pg.inner_text('#h-pay') == '$1,000')
    check('loan guide table row 12%', '<td>12%</td><td class="num">$1,000</td><td class="num">$6,000</td><td class="num">$12,000</td>' in pg.content())

    # Tax guide: dealer = SE tax + income tax on profit less half the SE tax
    pg.goto(base + '/house-flipping-taxes')
    se = 25800 * 0.9235 * 0.153; inc = (25800 - se / 2) * 0.22
    fmt = lambda n: '${:,.0f}'.format(n)
    check('tax guide calc: dealer SE tax', pg.inner_text('#t-se') == fmt(se) == '$3,645', pg.inner_text('#t-se'))
    check('tax guide calc: dealer total', pg.inner_text('#t-tot') == fmt(se + inc) == '$8,920', pg.inner_text('#t-tot'))
    check('tax guide table matches calc', '<td class="num">$8,920</td><td class="num">$5,676</td><td class="num">$3,870</td>' in pg.content())
    pg.select_option('#t-type', 'st')
    check('tax guide calc: short-term investor', pg.inner_text('#t-se') == '$0' and pg.inner_text('#t-tot') == '$5,676' and pg.inner_text('#t-keep') == '$20,124')
    pg.select_option('#t-type', 'lt'); pg.select_option('#t-lt', '0')
    check('tax guide calc: long-term at 0%', pg.inner_text('#t-tot') == '$0' and pg.inner_text('#t-keep') == '$25,800')
    pg.select_option('#t-type', 'dealer'); pg.fill('#t-profit', '-5000')
    check('tax guide calc: a loss shows no tax', pg.inner_text('#t-tot') == '$0')
    txt = pg.inner_text('main')
    check('tax guide carries the advice caveat', 'tax professional' in txt and 'not financial, tax or legal advice' in txt)
    # ARV guide
    pg.goto(base + '/how-to-calculate-arv')
    check('ARV guide calc: $194.20 and $291,300', pg.inner_text('#a-ppsf') == '$194.20' and pg.inner_text('#a-arv') == '$291,300', pg.inner_text('#a-arv'))
    check('ARV guide text matches calc', '$194.20 × 1,500 sq ft = $291,300' in pg.inner_text('main'))
    check('ARV guide range', pg.inner_text('#a-range') == '$285,000 – $294,825', pg.inner_text('#a-range'))
    pg.fill('#a-adj', '-8000')
    check('ARV guide calc applies adjustment', pg.inner_text('#a-arv') == '$283,300' and '$283,300' in pg.inner_text('main'))
    pg.fill('#a-p2', ''); pg.fill('#a-adj', '0')
    check('ARV guide calc works with two comps', pg.inner_text('#a-ppsf') == '$196.30', pg.inner_text('#a-ppsf'))
    check('ARV guide 70% rule figure', '= $158,910' in pg.inner_text('main'))
    href = pg.get_attribute('a.cta', 'href'); pg.goto(base + href); pg.wait_for_timeout(900)
    check('ARV guide link loads ARV and rehab into analyzer', pg.input_value('#f-arv') == '291300' and pg.input_value('#r-other') == '45000')

    # Fix and flip loans guide: calculator matches the worked example, and the analyzer agrees
    pg.goto(base + '/fix-and-flip-loans')
    main = pg.inner_text('main')
    tiles = lambda: {k: pg.inner_text('#l-' + k) for k in ('loan', 'ltc', 'ltarv', 'down', 'pts', 'pay', 'int', 'tot')}
    t = tiles()
    check('loans guide calc: example loan', t == {'loan': '$189,000', 'ltc': '84.0%', 'ltarv': '65.2%', 'down': '$36,000', 'pts': '$3,780', 'pay': '$1,733', 'int': '$10,395', 'tot': '$14,175'}, t)
    check('loans guide text matches calc', all(x in main for x in ('$144,000 + $45,000', '$189,000 ÷ $225,000', '84.0%', '65.2%', '$3,780', '$1,733', 'interest over 6 months is $10,395')))
    pg.select_option('#l-method', 'drawn')
    check('loans guide calc: interest only on drawn funds', pg.inner_text('#l-int') == '$9,158' and 'about $9,158' in main, pg.inner_text('#l-int'))
    pg.select_option('#l-method', 'full'); pg.fill('#l-pp', '100')
    t = tiles()
    check('loans guide calc: ARV cap trims the loan', t['loan'] == '$217,500' and t['down'] == '$7,500' and t['ltarv'] == '75.0%' and '$217,500' in pg.inner_text('#l-note'), t)
    pg.fill('#l-pp', '80'); pg.fill('#l-rp', '0')
    t = tiles()
    check('loans guide calc: purchase-only loan equals the shared example', t['loan'] == '$144,000' and t['int'] == '$7,920' and t['tot'] == '$10,800' and pg.inner_text('#l-note') == '', t)
    check('loans guide comparison table', '<td>Net profit</td><td class="num">$25,800</td><td class="num">$22,425</td>' in pg.content() and '<td class="num">$99,900</td><td class="num">$58,275</td>' in pg.content())
    check('loans guide carries the advice caveats', 'qualified professional' in main and 'not financial, tax or legal advice' in main and 'not a lender' in main)
    check('loans guide links to lender pages and related guides', all(pg.locator('main a[href="%s"]' % h).count() >= 1 for h in ('/for-lenders', '/embed', '/hard-money-loan-payments', '/hard-money-loan-calculator', '/how-to-calculate-arv')))
    check('loans guide lists four sources', pg.locator('.sources li').count() == 4)
    href = pg.get_attribute('a.cta', 'href'); pg.goto(base + href); pg.wait_for_timeout(900)
    check('loans guide link loads the financed-rehab loan into the analyzer', pg.input_value('#f-loan') == '189000' and pg.input_value('#f-points') == '2' and pg.input_value('#r-other') == '45000')
    check('analyzer shows the same net profit as the loans guide ($22,425)', pg.inner_text('#m-profit') == '$22,425', pg.inner_text('#m-profit'))
    check('analyzer gives the grade the loans guide states (D)', pg.inner_text('#score-badge') == 'D' and 'grades that D (thin)' in main, pg.inner_text('#score-badge'))
    pg.goto(base + '/hard-money-loan-calculator')
    check('hard money calculator links to the loans guide', pg.locator('a[href="/fix-and-flip-loans"]').count() >= 2)
    pg.goto(base + '/')
    check('home page has a tile for the loans guide', pg.locator('#guides .tiles a[href="/fix-and-flip-loans"]').count() == 1)

    # BRRRR guide: calculator matches the worked example, and the analyzer's BRRRR tab agrees
    pg.goto(base + '/brrrr-method')
    main = pg.inner_text('main')
    tiles = lambda: {k: pg.inner_text('#b-' + k) for k in ('in', 'loan', 'left', 'pay', 'cf', 'coc', 'dscr')}
    t = tiles()
    check('brrrr guide calc: example deal', t == {'in': '$243,900', 'loan': '$217,500', 'left': '$26,400', 'pay': '$1,521', 'cf': '-$70', 'coc': '-3.2%', 'dscr': '1.37'}, t)
    check('brrrr guide calc: a monthly loss is marked', 'bad' in pg.get_attribute('#b-cf', 'class'))
    check('brrrr guide text matches calc', all(x in main for x in ('$243,900 − $217,500', '$99,900 − $73,500', 'loses about $70 a month', 'a DSCR of 1.37', 'about $2,980 a month')), main[:0])
    c = pg.content()
    check('brrrr guide tables match calc', 'All-in cost</td><td class="num">$243,900' in c and 'Monthly cash flow</td><td class="num">-$70' in c
          and '<tr><td>75%</td><td class="num">$217,500</td><td class="num">$26,400</td><td class="num">$1,521</td><td class="num">-$70</td><td class="num">-3.2%</td></tr>' in c)
    pg.fill('#b-ltv', '60')
    t = tiles()
    check('brrrr guide calc: lower leverage turns cash flow positive', t['loan'] == '$174,000' and t['left'] == '$69,900' and t['cf'] == '$235' and 'good' in pg.get_attribute('#b-cf', 'class'), t)
    check('brrrr guide table row for 60% matches calc', '<tr><td>60%</td><td class="num">$174,000</td><td class="num">$69,900</td><td class="num">$1,217</td><td class="num">$235</td><td class="num">4.0%</td></tr>' in c)
    pg.fill('#b-ltv', '75'); pg.fill('#b-arv', '340000')
    t = tiles()
    check('brrrr guide calc: full recovery is explained, not shown as a return', t['left'] == '-$11,100' and t['coc'] == 'n/a' and '$11,100' in pg.inner_text('#b-note'), t)
    check('brrrr guide carries the advice caveats', 'qualified professional' in main and 'tax professional' in main and 'not financial, tax or legal advice' in main and 'not a lender' in main)
    check('brrrr guide links to related pages', all(pg.locator('main a[href="%s"]' % h).count() >= 1 for h in ('/brrrr-calculator', '/rental-cash-flow-calculator', '/fix-and-flip-loans', '/how-to-calculate-arv', '/how-flipiq-calculates', '/house-flipping-taxes')))
    check('brrrr guide lists six sources', pg.locator('.sources li').count() == 6)
    check('brrrr guide names no person and promises no response time', not any(w in main for w in ('Jeff', 'George', 'within one', 'hours')))
    href = pg.get_attribute('a.cta', 'href'); pg.goto(base + href); pg.wait_for_timeout(900)
    check('brrrr guide link loads the deal and rent into the analyzer', pg.input_value('#f-rent') == '2900' and pg.input_value('#f-loan') == '144000' and pg.input_value('#r-other') == '45000')
    check('analyzer gives the flip result the brrrr guide states ($25,800, D)', pg.inner_text('#m-profit') == '$25,800' and pg.inner_text('#score-badge') == 'D' and 'grades that D (thin)' in main)
    pg.evaluate("switchResultTab('brrrr')"); pg.wait_for_timeout(300)
    bt = re.sub(r'\s+', ' ', pg.inner_text('#brrrr-content'))
    check('analyzer BRRRR tab shows the same cash left in and refinance loan', '$26,400' in bt and '$217,500' in bt and '$243,900' in bt and '$72,500' in bt, bt[:300])
    check('analyzer BRRRR tab shows the same monthly cash flow (-$70)', re.search(r'net cash flow\s*-\$70/mo', bt, re.I), bt[-200:])
    pg.goto(base + '/brrrr-calculator')
    check('BRRRR calculator links to the brrrr guide', pg.locator('a[href="/brrrr-method"]').count() >= 2)
    pg.goto(base + '/')
    check('home page has a tile for the brrrr guide', pg.locator('#guides .tiles a[href="/brrrr-method"]').count() == 1)

    # Holding costs guide: calculator matches the worked example, and the analyzer agrees at each hold length
    pg.goto(base + '/house-flipping-holding-costs')
    main = pg.inner_text('main')
    tiles = lambda: {k: pg.inner_text('#hc-' + k) for k in ('int', 'month', 'day', 'total', 'plus')}
    t = tiles()
    check('holding guide calc: example deal', t == {'int': '$1,320', 'month': '$1,920', 'day': '$63', 'total': '$11,520', 'plus': '$15,360'}, t)
    check('holding guide text matches calc', all(x in main for x in ('$1,920 a month', '$11,520 over 6 months', 'about $63 a day', '$144,000 × 11% ÷ 12 = $1,320', 'Two months over plan costs $3,840')))
    c = pg.content()
    check('holding guide tables match calc', '<tr class="total"><td>Total holding costs</td><td class="num">$1,920</td><td class="num">$11,520</td></tr>' in c
          and '<tr class="total"><td>6 months (the example)</td><td class="num">$11,520</td><td class="num">$25,800</td><td class="num">8.9%</td><td class="num">D</td></tr>' in c
          and '<tr><td>8 months</td><td class="num">$15,360</td><td class="num">$21,960</td><td class="num">7.6%</td><td class="num">D</td></tr>' in c)
    check('holding guide property tax table is the stated arithmetic', '<tr><td>New Jersey</td><td class="num">1.58%</td><td class="num">$4,582</td><td class="num">$382</td></tr>' in c and round(290000 * 0.0158) == 4582)
    pg.fill('#hc-loan', '0')
    t = tiles()
    check('holding guide calc: a cash deal has no interest', t['int'] == '$0' and t['month'] == '$600' and t['total'] == '$3,600' and 'leaves $600 a month' in main, t)
    pg.fill('#hc-loan', '189000'); pg.fill('#hc-other', '135'); pg.fill('#hc-months', '8')
    t = tiles()
    check('holding guide calc updates with loan, dues and months', t == {'int': '$1,733', 'month': '$2,468', 'day': '$81', 'total': '$19,740', 'plus': '$24,675'}, t)
    check('holding guide text gives the financed-rehab figure', 'interest would be $1,733 a month' in main and 'would be $2,333' in main)
    check('holding guide carries the advice caveats', 'tax professional' in main and 'licensed insurance agent' in main and 'not financial, tax or legal advice' in main)
    check('holding guide links to related pages', all(pg.locator('main a[href="%s"]' % h).count() >= 1 for h in ('/cost-to-flip-a-house', '/fix-and-flip-loans', '/hard-money-loan-payments', '/hard-money-loan-calculator', '/house-flipping-profit-calculator', '/how-flipiq-calculates')))
    check('holding guide lists six sources', pg.locator('.sources li').count() == 6)
    check('holding guide names no person and promises no response time', not any(w in main for w in ('Jeff', 'George', 'within one')) and not re.search(r'\b\d+ hours?\b', main))  # 'kilowatt-hours' is fine
    href = pg.get_attribute('a.cta', 'href'); pg.goto(base + href); pg.wait_for_timeout(900)
    check('holding guide link loads the deal into the analyzer', pg.input_value('#f-loan') == '144000' and pg.input_value('#f-months') == '6' and pg.input_value('#f-taxes') == '350' and pg.input_value('#f-ins') == '250')
    check('analyzer shows the same carrying costs and result as the holding guide ($11,520, $25,800, D)', '$11,520' in pg.inner_text('#breakdown') and pg.inner_text('#m-profit') == '$25,800' and pg.inner_text('#score-badge') == 'D' and 'grades that D (thin)' in main, pg.inner_text('#breakdown')[:200])
    for months, profit, grd in ((4, '$29,640', 'C'), (12, '$14,280', 'F')):
        pg.fill('#f-months', str(months)); pg.evaluate('calc()'); pg.wait_for_timeout(200)
        check('analyzer agrees with the holding guide at %d months (%s, %s)' % (months, profit, grd),
              pg.inner_text('#m-profit') == profit and pg.inner_text('#score-badge') == grd
              and '<td>%d months</td><td class="num">' % months in c and '<td class="num">%s</td><td class="num">' % profit in c, pg.inner_text('#m-profit') + ' ' + pg.inner_text('#score-badge'))
    pg.goto(base + '/house-flipping-profit-calculator')
    check('profit calculator links to the holding costs guide', pg.locator('a[href="/house-flipping-holding-costs"]').count() >= 2)
    pg.goto(base + '/')
    check('home page has a tile for the holding costs guide', pg.locator('#guides .tiles a[href="/house-flipping-holding-costs"]').count() == 1)

    # Formulas guide: calculator matches the worked example, and the analyzer agrees with both versions of the deal
    pg.goto(base + '/house-flipping-formula')
    main = pg.inner_text('main'); c = pg.content()
    tiles = lambda: {k: pg.inner_text('#x-' + k) for k in ('mao', 'offer', 'net', 'margin', 'roi', 'aroi', 'be')}
    t = tiles()
    check('formula guide calc: example deal', t == {'mao': '$158,000', 'offer': '$163,687', 'net': '$25,800', 'margin': '8.9%', 'roi': '29.2%', 'aroi': '58.4%', 'be': '$262,258'}, t)
    check('formula guide text matches calc', all(x in main for x in ('$290,000 × 70% − $45,000 = $158,000', '÷ 1.085 = $163,687', '$25,800 ÷ $290,000 = 8.9%', '$25,800 ÷ $88,380', '58.4%', '= $262,258', '$22,000 above')), t)
    check('formula guide tables match calc', '<td>Net profit</td><td>$290,000 − $264,200</td><td class="num">$25,800</td>' in c and '<td>15% of ARV ($43,500)</td><td class="num">$163,687</td><td class="num">72.0%</td><td class="num">B</td>' in c)
    pg.fill('#x-price', '158000')
    t = tiles()
    check('formula guide calc: bought at the 70% rule price', t['net'] == '$49,670' and t['margin'] == '17.1%' and '<td>Net profit</td><td class="num">$49,670</td><td class="num">17.1%</td>' in c and 'grades that B (good)' in main, t)
    pg.fill('#x-price', '163687')
    check('formula guide calc: the target-profit offer hits the target', pg.inner_text('#x-margin') == '15.0%', pg.inner_text('#x-margin'))
    pg.fill('#x-price', '150323'); pg.fill('#x-target', '20')
    check('formula guide calc: 20% target row', pg.inner_text('#x-offer') == '$150,323' and pg.inner_text('#x-margin') == '20.0%' and '<td class="num">$150,323</td>' in c)
    pg.fill('#x-price', '230000')
    check('formula guide calc: a loss is marked', pg.inner_text('#x-net').startswith('-$') and 'bad' in pg.get_attribute('#x-net', 'class'))
    pg.fill('#x-price', '180000'); pg.fill('#x-ltv', '0'); pg.fill('#x-target', '10')
    check('formula guide calc: all cash', pg.inner_text('#x-net') == '$36,600' and pg.inner_text('#x-roi') == '15.9%' and pg.inner_text('#x-offer') == '$187,415', tiles())
    check('formula guide quotes the ATTOM figures consistently', '$282,500' in main and '$327,089' in main and '$44,589' in main and '15.8%' in main)
    check('formula guide carries the advice caveats', 'tax professional' in main and 'not financial, tax or legal advice' in main and 'not a lender' in main)
    check('formula guide links to related pages', all(pg.locator('main a[href="%s"]' % h).count() >= 1 for h in ('/70-rule-calculator', '/house-flipping-profit-calculator', '/real-estate-roi-calculator', '/how-to-calculate-arv', '/house-flipping-cost-estimator', '/how-flipiq-calculates', '/house-flipping-taxes', '/fix-and-flip-loans')))
    check('formula guide lists four sources', pg.locator('.sources li').count() == 4)
    check('formula guide names no person and promises no response time', not any(w in main for w in ('Jeff', 'George', 'within one', 'hours')))
    mao_href = pg.get_attribute('main a[href*="guide-formula-mao"]', 'href')
    href = pg.get_attribute('a.cta', 'href')
    # a separate browser profile, so these two analyses do not use up the free monthly allowance the later checks rely on
    ctx2 = b.new_context(); ctx2.route(re.compile(r'https?://(?!127\.0\.0\.1)'), lambda r: r.abort())
    pg0, pg = pg, ctx2.new_page()
    pg.goto(base + href); pg.wait_for_timeout(900)
    check('formula guide link loads the example into the analyzer', pg.input_value('#f-purchase') == '180000' and pg.input_value('#f-loan') == '144000' and pg.input_value('#r-other') == '45000')
    check('analyzer agrees with the formula guide ($25,800, 8.9%, 29.2%, 58.4%, D)', pg.inner_text('#m-profit') == '$25,800' and pg.inner_text('#m-margin') == '8.9%' and pg.inner_text('#m-roi') == '29.2%' and pg.inner_text('#m-aroi') == '58.4%' and pg.inner_text('#score-badge') == 'D' and 'grades D (thin)' in main,
          [pg.inner_text('#m-' + k) for k in ('profit', 'margin', 'roi', 'aroi')])
    pg.goto(base + mao_href); pg.wait_for_timeout(900)
    check('analyzer agrees with the 70% rule version ($49,670, B)', pg.input_value('#f-purchase') == '158000' and pg.inner_text('#m-profit') == '$49,670' and pg.inner_text('#m-margin') == '17.1%' and pg.inner_text('#score-badge') == 'B', pg.inner_text('#m-profit'))
    ctx2.close(); pg = pg0
    pg.goto(base + '/70-rule-calculator')
    check('70% rule calculator links to the formula guide', pg.locator('a[href="/house-flipping-formula"]').count() >= 2)
    pg.goto(base + '/')
    check('home page has a tile for the formula guide', pg.locator('#guides .tiles a[href="/house-flipping-formula"]').count() == 1)

    # FlipIQ vs DealCheck: prices match the pricing page, the plan calculator matches the text, and the analyzer agrees with the example
    pg.goto(base + '/flipiq-vs-dealcheck')
    main = pg.inner_text('main'); c = pg.content()
    tiles = lambda: {k: pg.inner_text('#v-' + k) for k in ('plan', 'monthly', 'yearly', 'best', 'per')}
    t = tiles()
    check('comparison calc: 10 deals a month for 12 months', t == {'plan': 'Pro yearly', 'monthly': '$348', 'yearly': '$228', 'best': '$228', 'per': '$1.90'}, t)
    check('comparison text matches calc', all(x in main for x in ('Pro billed monthly comes to $348 and billed yearly to $228', '$1.90 per analysis', 'for 8 months or more')) and 'saves $120' in pg.inner_text('#v-note'))
    pg.fill('#v-months', '7')
    t = tiles()
    check('comparison calc: monthly billing is cheaper for 7 months', t['plan'] == 'Pro monthly' and t['best'] == '$203' and '$25 less' in pg.inner_text('#v-note'), t)
    pg.fill('#v-months', '8')
    check('comparison calc: yearly billing is cheaper from 8 months', pg.inner_text('#v-plan') == 'Pro yearly' and pg.inner_text('#v-best') == '$228')
    pg.fill('#v-months', '12'); pg.fill('#v-deals', '5')
    t = tiles()
    check('comparison calc: 5 deals a month fits the free plan', t['plan'] == 'Free' and t['best'] == '$0' and t['per'] == '$0.00' and 'need Pro' in pg.inner_text('#v-note'), t)
    pricing = open(os.path.join(ROOT, 'pricing.html')).read()
    check('comparison states FlipIQ prices as the pricing page does', all(x in main for x in ('$29 a month', '$228 a year', '5 analyses a month', '7-day free trial', 'card is required')) and '$228/year' in pricing and '$29/month' in pricing and '5 deal analyses per month' in pricing and 'Save $120' in pricing)
    check('comparison states the DealCheck figures as read, with the date', all(x in main for x in ('$10/mo', '$20/mo', 'up to 15 saved properties', 'December 31, 2026', 'did not say which billing period')))
    check('comparison says where DealCheck is stronger', 'Where DealCheck is stronger' in main and all(x in main for x in ('Property data.', 'Mobile apps.', 'Price.', 'It does not calculate IRR')))
    check('comparison example matches the analyzer figures', all(x in c for x in ('<td>Net profit</td><td class="num">$25,800</td>', '<td class="num">8.9%</td>', '<td class="num">D · Thin</td>', '<td class="num">$88,380</td>', '<td class="num">29.2%</td>', '<td class="num">58.4%</td>', '<td class="num">$158,000</td>', '<td class="num">$262,258</td>')) and 'grades this deal D (thin)' in main)
    check('comparison carries the advice caveats and independence note', 'tax professional' in main and 'not financial, tax or legal advice' in main and 'not a lender' in main and 'no affiliation with DealCheck' in main and 'based in New Jersey' in main)
    check('comparison links to related pages', all(pg.locator('main a[href="%s"]' % h).count() >= 1 for h in ('/pricing', '/how-flipiq-calculates', '/for-lenders', '/house-flipping-formula', '/how-to-calculate-arv', '/house-flipping-cost-estimator', '/fix-and-flip-calculator')))
    srcs = [a.get_attribute('href') for a in pg.locator('.sources li a').all()]
    check('comparison lists six sources, the competitor facts only from its own site', len(srcs) == 6 and sum('dealcheck.io' in u for u in srcs) == 4 and all('dealcheck.io' in u or 'reflipiq.com' in u for u in srcs), srcs)
    check('comparison cites nothing but the two companies in the text', all(re.search(r'^https://((help\.)?dealcheck\.io|fonts\.googleapis\.com|www\.googletagmanager\.com|reflipiq\.com|billing\.stripe\.com)(/|$)', u) for u in re.findall(r'(?:href|src)="(https?://[^"]+)"', c)))
    check('comparison uses no competitor logo or screenshot and no checkout button', pg.locator('main img').count() == 0 and 'buy.stripe.com' not in c)
    check('comparison names no person, quotes no reviews and states only the one response time', not any(w in main for w in ('Jeff', 'George', 'hours', 'Trusted by', 'stars')) and main.count('within one business day') == 1 and 'review' not in main.lower())
    href = pg.get_attribute('a.cta', 'href')
    ctx3 = b.new_context(); ctx3.route(re.compile(r'https?://(?!127\.0\.0\.1)'), lambda r: r.abort())
    pg0, pg = pg, ctx3.new_page()
    pg.goto(base + href); pg.wait_for_timeout(900)
    check('comparison link loads the example into the analyzer', 'from=guide-dealcheck' in href and pg.input_value('#f-purchase') == '180000' and pg.input_value('#f-loan') == '144000' and pg.input_value('#r-other') == '45000')
    check('analyzer agrees with the comparison page ($25,800, 8.9%, 29.2%, 58.4%, D)', pg.inner_text('#m-profit') == '$25,800' and pg.inner_text('#m-margin') == '8.9%' and pg.inner_text('#m-roi') == '29.2%' and pg.inner_text('#m-aroi') == '58.4%' and pg.inner_text('#score-badge') == 'D',
          [pg.inner_text('#m-' + k) for k in ('profit', 'margin', 'roi', 'aroi')])
    ctx3.close(); pg = pg0
    pg.goto(base + '/fix-and-flip-calculator')
    check('fix and flip calculator links to the comparison', pg.locator('a[href="/flipiq-vs-dealcheck"]').count() >= 2)
    pg.goto(base + '/')
    check('home page has a tile for the comparison', pg.locator('#guides .tiles a[href="/flipiq-vs-dealcheck"]').count() == 1)

    # The "open this deal" link loads the example into the analyzer
    pg.goto(base + '/cost-to-flip-a-house')
    href = pg.get_attribute('a.cta', 'href')
    pg.goto(base + href); pg.wait_for_timeout(900)
    vals = pg.evaluate("({p: document.getElementById('f-purchase').value, v: document.getElementById('f-arv').value, m: document.getElementById('f-months').value, l: document.getElementById('f-loan').value, r: document.getElementById('f-rate').value, rehab: document.getElementById('r-other').value})")
    check('analyzer receives the example deal', vals == {'p': '180000', 'v': '290000', 'm': '6', 'l': '144000', 'r': '11', 'rehab': '45000'}, vals)
    body = pg.inner_text('body')
    check('analyzer shows the same net profit as the guide ($25,800)', pg.inner_text('#m-profit') == '$25,800', pg.inner_text('#m-profit'))
    check('analyzer lists the loan points ($2,880)', 'Loan points (2%)' in pg.inner_text('#breakdown') and '$2,880' in pg.inner_text('#breakdown'))
    b.close()

sm = open(os.path.join(ROOT, 'sitemap.xml')).read()
check('guides are in the sitemap', all('https://reflipiq.com/' + g + '<' in sm for g in GUIDES))

# About page
import glob as _glob
about = open(os.path.join(ROOT, 'about.html')).read()
check('about page is in the sitemap', 'https://reflipiq.com/about<' in sm)
check('about page has the mailing address', '152 Washington Street, Unit B' in about and 'Morristown, NJ 07960' in about)
check('about page has the support email', 'mailto:support@reflipiq.com' in about)
check('about page names no person', not any(w in about for w in ('Jeff', 'George', 'founder', 'Founder')))
check('about page makes no customer claims', not any(w in about.lower() for w in ('testimonial', 'trusted by', 'investors use', 'customers')))
check('about page states the trial and prices', '$29 per month' in about and '$228 per year' in about and '7-day free trial' in about)
_pages = [p for p in _glob.glob(os.path.join(ROOT, '*.html')) if not p.endswith('embed-calculator.html')]
check('every page links to the about page', all('href="/about"' in open(p).read() for p in _pages))
print('\n%d/%d passed' % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
