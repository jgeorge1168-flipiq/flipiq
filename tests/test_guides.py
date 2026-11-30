"""Guide pages: render, calculators, links, analyzer handoff.  python3 tests/test_guides.py ."""
import sys, os, re, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
GUIDES = ['how-much-do-house-flippers-make', 'cost-to-flip-a-house', 'hard-money-loan-payments']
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

    # The "open this deal" link loads the example into the analyzer
    pg.goto(base + '/cost-to-flip-a-house')
    href = pg.get_attribute('a.cta', 'href')
    pg.goto(base + href); pg.wait_for_timeout(900)
    vals = pg.evaluate("({p: document.getElementById('f-purchase').value, v: document.getElementById('f-arv').value, m: document.getElementById('f-months').value, l: document.getElementById('f-loan').value, r: document.getElementById('f-rate').value, rehab: document.getElementById('r-other').value})")
    check('analyzer receives the example deal', vals == {'p': '180000', 'v': '290000', 'm': '6', 'l': '144000', 'r': '11', 'rehab': '45000'}, vals)
    body = pg.inner_text('body')
    check('analyzer net profit matches the note on the guide ($28,680)', 'Net profit\n$28,680' in body or '$28,680' in body, re.sub(r'\s+', ' ', body[body.find('Net profit'):][:60]))
    check('guide explains the points difference', '$28,680' in open(os.path.join(ROOT, 'cost-to-flip-a-house.html')).read())
    b.close()

sm = open(os.path.join(ROOT, 'sitemap.xml')).read()
check('guides are in the sitemap', all('https://reflipiq.com/' + g + '<' in sm for g in GUIDES))
print('\n%d/%d passed' % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
