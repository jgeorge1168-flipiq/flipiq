"""Embeddable calculator, its instructions page, and the page for lenders."""
import sys, threading, http.server, functools, os, re
from playwright.sync_api import sync_playwright
root = sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def translate_path(self, path):
        p = path.split('?')[0]
        if p != '/' and '.' not in p.rsplit('/',1)[-1]:
            path = p + '.html'
        return super().translate_path(path)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8775), functools.partial(H, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B='http://127.0.0.1:8775'
res=[]
def check(name, cond, detail=''):
    res.append((name, bool(cond), detail)); print(('PASS' if cond else 'FAIL'), name, detail)
read = lambda f: open(os.path.join(root, f), encoding='utf-8').read()
w = read('embed-calculator.html'); sm = read('sitemap.xml')

check('widget runs no analytics and sets no cookies', not re.search(r'googletagmanager|gtag\(|document\.cookie|localStorage|sessionStorage', w))
check('widget loads nothing from other sites', not re.search(r'(src|href)="https?://(?!reflipiq\.com)', w))
check('widget is noindex and not in the sitemap', 'name="robots" content="noindex"' in w and 'embed-calculator' not in sm)
check('widget keeps its own layout, without the site header', 'fq:header' not in w and 'Powered by' in w)
check('instructions and lender pages are in the sitemap', '/embed<' in sm and '/for-lenders<' in sm)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    def newpage(vp=None):
        ctx = br.new_context(viewport=vp or {'width': 1200, 'height': 900})
        reqs = []
        def route(r):
            reqs.append(r.request.url)
            r.continue_() if r.request.url.startswith(B) else r.abort()
        ctx.route('**/*', route)
        ctx.route('**/api/**', lambda r: r.fulfill(json={'ok': True}))
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        return ctx, pg, errs, reqs

    ctx, pg, errs, reqs = newpage({'width': 520, 'height': 760})
    pg.goto(B + '/embed-calculator?ref=Acme%20Lending!!<script>'); pg.wait_for_timeout(300)
    check('widget shows a result on load', pg.inner_text('#e-grade') == 'B' and pg.inner_text('#e-profit') == '$45,450' and pg.inner_text('#e-mao') == '$142,000', pg.inner_text('#e-profit'))
    check('site name in the link is reduced to safe characters', pg.evaluate("window.__embed.ref") == 'acmelendingscript', pg.evaluate("window.__embed.ref"))
    check('widget makes no requests to other sites', all(u.startswith(B) for u in reqs), str([u for u in reqs if not u.startswith(B)][:3]))
    check('widget stores nothing in the browser', pg.evaluate("document.cookie === '' && localStorage.length === 0"))
    cases = [(200000, 40000, 290000), (120000, 30000, 240000), (300000, 20000, 330000), (95000, 15000, 100000)]
    ctx2, an, errs2, _ = newpage()
    an.goto(B + '/robots.txt'); an.evaluate("localStorage.setItem('flipiq_pro','1');localStorage.setItem('flipiq_tour_seen','1')")
    bad = []
    for p, r, v in cases:
        pg.fill('#e-purchase', str(p)); pg.fill('#e-rehab', str(r)); pg.fill('#e-arv', str(v)); pg.wait_for_timeout(80)
        e = pg.evaluate("window.__embed"); href = pg.get_attribute('#e-full', 'href')
        an.goto(href.replace('https://reflipiq.com', B)); an.wait_for_timeout(700)
        a = an.evaluate("lastCalc")
        if not a or abs(a['profit'] - e['profit']) > 0.01 or a['score'] != e['grade']: bad.append((p, r, v, e, a and a['profit'], a and a['score']))
    check('widget profit and grade match the analyzer on four deals', not bad and not errs2, str(bad)[:300])
    href = pg.get_attribute('#e-full', 'href')
    check('full-analysis link opens FlipIQ in a new tab and names the referring site', href.startswith('https://reflipiq.com/analyze?src=calc&from=embed-acmelendingscript') and pg.get_attribute('#e-full', 'target') == '_blank' and 'noopener' in pg.get_attribute('#e-full', 'rel'))
    check('a losing deal is graded F', pg.inner_text('#e-grade') == 'F' and pg.inner_text('#e-profit').startswith('-$'), pg.inner_text('#e-grade'))
    pg.fill('#e-arv', ''); pg.wait_for_timeout(80)
    check('widget handles an empty field', pg.inner_text('#e-grade') == '–' and 'src=calc' not in pg.get_attribute('#e-full', 'href'))
    for wd in (300, 375, 520, 760):
        pg.set_viewport_size({'width': wd, 'height': 760}); pg.wait_for_timeout(120)
        if pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"): bad.append(wd)
    check('widget fits widths from 300 to 760 pixels', not bad, str(bad))
    pg.set_viewport_size({'width': 320, 'height': 760}); pg.wait_for_timeout(120)
    check('widget fits the recommended 740-pixel height on a small phone', pg.evaluate("document.querySelector('.w').getBoundingClientRect().height") <= 740, str(pg.evaluate("document.querySelector('.w').getBoundingClientRect().height")))
    check('no JS errors in the widget', not errs, str(errs))

    # instructions page
    ctx3, ep, errs3, _ = newpage()
    ep.goto(B + '/embed'); ep.wait_for_timeout(500)
    code = ep.inner_text('#embed-code')
    check('embed code is a plain iframe pointing at the widget', code.startswith('<iframe src="https://reflipiq.com/embed-calculator"') and 'height="740"' in code and '<script' not in code, code[:90])
    ep.fill('#embed-ref', '  Acme Lending & Co. '); ep.wait_for_timeout(80)
    code = ep.inner_text('#embed-code')
    check('typing a site name adds it to the code', 'embed-calculator?ref=acme-lending-co"' in code, code[:110])
    ep.evaluate("window.__copied='';Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:function(t){window.__copied=t;return Promise.resolve();}}});")
    ep.click('#copy-btn'); ep.wait_for_timeout(150)
    check('copy button copies exactly the code shown', ep.evaluate("window.__copied") == code and ep.is_visible('#copy-done'))
    fr = ep.frame_locator('.preview iframe')
    check('live preview renders the widget', fr.locator('#e-grade').inner_text() == 'B')
    tx = ep.inner_text('main')
    check('instructions state the terms plainly', all(s in tx for s in ('No account, no fee', 'sets no cookies', 'Powered by FlipIQ', 'all-cash', 'one business day')))
    check('no JS errors on the instructions page', not errs3, str(errs3))

    # lender page
    ep.goto(B + '/for-lenders'); ep.wait_for_timeout(300)
    tx = ep.inner_text('main')
    check('lender page says what FlipIQ does not verify', all(s in tx for s in ('does not verify anything', 'not an appraisal', "borrower's own figures", 'not a credit decision')))
    check('lender page explains the grade bands and the interest method', all(s in tx for s in ('A is 20% or more', 'B is 15%', 'C is 10%', 'D is 5%', 'interest-only on the full loan amount')))
    check('lender page shows both samples', ep.locator('.shots a[href$=".pdf"]').count() == 2 and all(ep.evaluate("Promise.all([...document.querySelectorAll('.shots img')].map(i => i.decode().then(() => i.naturalWidth > 0, () => false)))")))
    check('lender page claims no partnerships, endorsements or customer counts', not re.search(r'trusted by|partner(ed)? with|approved by|endorsed|\d+\+? (lenders|investors|users)|testimonial', tx, re.I))
    for path in ('/embed', '/for-lenders'):
        ep.goto(B + path); ep.wait_for_timeout(200)
        hrefs = set(h.split('#')[0].split('?')[0] for h in ep.eval_on_selector_all('main a[href^="/"]', "els => els.map(e => e.getAttribute('href'))"))
        missing = [h for h in hrefs if h and not os.path.exists(os.path.join(root, h.lstrip('/'))) and not os.path.exists(os.path.join(root, h.lstrip('/') + '.html'))]
        check('links on %s resolve' % path, not missing, str(missing))
    ep.goto(B + '/'); ep.wait_for_timeout(300)
    check('home page links to both new pages', ep.locator('#partners a[href="/for-lenders"]').count() == 1 and ep.locator('#partners a[href="/embed"]').count() == 1)
    br.close()
ok = sum(1 for r in res if r[1]); print('\n%d/%d passed' % (ok, len(res))); sys.exit(0 if ok == len(res) else 1)
