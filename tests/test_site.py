"""Site-wide checks: shared header and footer, link previews, home page pieces, methodology page."""
import sys, threading, http.server, functools, glob, os, re, json
from playwright.sync_api import sync_playwright
root = sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def translate_path(self, path):
        p = path.split('?')[0]
        if p != '/' and '.' not in p.rsplit('/',1)[-1]:
            path = p + '.html'
        return super().translate_path(path)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8773), functools.partial(H, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B='http://127.0.0.1:8773'
res=[]
def check(name, cond, detail=''):
    res.append((name, bool(cond), detail)); print(('PASS' if cond else 'FAIL'), name, detail)

OWN = {'analyze.html', 'deal.html', 'embed-calculator.html'}
pages = sorted(os.path.basename(p) for p in glob.glob(os.path.join(root, '*.html')))
src = {p: open(os.path.join(root, p), encoding='utf-8').read() for p in pages}
marketing = [p for p in pages if p not in OWN]

# ── static checks ──
head = lambda s: re.search(r'<!-- fq:header -->.*?<!-- /fq:header -->', s, re.S)
foot = lambda s: re.search(r'<!-- fq:footer -->.*?<!-- /fq:footer -->', s, re.S)
check('every marketing page has the shared header and footer', all(head(src[p]) and foot(src[p]) for p in marketing), str([p for p in marketing if not (head(src[p]) and foot(src[p]))]))
check('header and footer are identical on every page', len({head(src[p]).group(0) for p in marketing}) == 1 and len({foot(src[p]).group(0) for p in marketing}) == 1)
check('no page still carries an old <nav> or <footer> block', not [p for p in marketing if re.search(r'<nav\b|<footer\b', src[p])], str([p for p in marketing if re.search(r'<nav\b|<footer\b', src[p])]))
check('every marketing page loads the shared stylesheet', all('href="/site.css"' in src[p] for p in marketing))
check('every page has a link preview image', all('og:image' in src[p] and 'twitter:card' in src[p] for p in pages), str([p for p in pages if 'og:image' not in src[p]]))
ga = [p for p in pages if 'googletagmanager.com/gtag/js' in src[p]]
check('every page with analytics loads the owner opt-out first', all('/notrack.js' in src[p] and src[p].index('/notrack.js') < src[p].index('googletagmanager.com/gtag/js') for p in ga), str([p for p in ga if '/notrack.js' not in src[p]]))
check('every page except the embedded widget reports to analytics', [p for p in pages if 'googletagmanager.com/gtag/js' not in src[p]] == ['embed-calculator.html'], str([p for p in pages if 'googletagmanager.com/gtag/js' not in src[p]]))
check('preview image file exists', os.path.getsize(os.path.join(root, 'og-image.png')) > 20000)
f = foot(src['index.html']).group(0)
links = set(re.findall(r'href="/([a-z0-9-]*)"', f))
check('footer links all resolve to pages', all((l + '.html') in pages for l in links if l), str([l for l in links if l and (l + '.html') not in pages]))
sm = open(os.path.join(root, 'sitemap.xml')).read()
guides = [u.rsplit('/', 1)[1] for u in re.findall(r'<loc>(.*?)</loc>', sm) if (u.rsplit('/', 1)[1] + '.html') in pages and 'Guide' in src[u.rsplit('/', 1)[1] + '.html'][:6000] and 'calculator' not in u and u.rsplit('/',1)[1] not in ('about','pricing','privacy','terms','referral','analyze','how-flipiq-calculates','for-lenders','embed')]
check('footer lists every guide in the sitemap', all(g in links for g in guides), str([g for g in guides if g not in links]))
check('footer has no personal name', not any(w in f for w in ('Jeff', 'George')))
check('sitemap lists the methodology page but not the 404 or deal page', 'how-flipiq-calculates<' in sm and '/404' not in sm and '/deal<' not in sm)
check('404 page is noindex', 'noindex' in src['404.html'])
allsrc = ' '.join(src.values())
check('support reply time says one business day everywhere', 'within a few hours' not in allsrc and 'within one business day' in src['index.html'])
check('no unmeasured speed stat on the home page', '60s' not in src['index.html'] and '60 seconds' not in src['index.html'] and '10 seconds' not in src['index.html'])
check('home page has no testimonials or customer counts', not re.search(r'testimonial|trusted by|investors use|customers love|\d+\+? (investors|users|customers)', src['index.html'], re.I))
ld = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', src['index.html'], re.S)]
faq = [x for x in ld if x.get('@type') == 'FAQPage']
check('home page FAQ data matches the visible questions', faq and [q['name'] for q in faq[0]['mainEntity']] == [re.sub(r'<[^>]+>', '', q).replace('&amp;', '&') for q in re.findall(r'<summary>(.*?)</summary>', src['index.html'])])
check('structured data makes no rating claims', 'aggregateRating' not in allsrc and '"review"' not in allsrc)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    posts = []
    def newpage(vp=None):
        ctx = br.new_context(viewport=vp or {'width': 1280, 'height': 900})
        ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
        def api(route):
            posts.append((route.request.url, json.loads(route.request.post_data or '{}'))); route.fulfill(json={'ok': True})
        ctx.route('**/api/**', api)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        return ctx, pg, errs

    # The test browser is itself automated, so pose as an ordinary visitor except where noted.
    HUMAN = "Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false}});Object.defineProperty(Navigator.prototype,'userAgent',{get:function(){return 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'}})"
    ctxb, bp, errsb = newpage()
    bp.goto(B + '/'); bp.wait_for_timeout(300); b1 = bp.evaluate("window['ga-disable-G-7TY5V5RCS9'] === true && window.flipiqBot === true")
    bp.goto(B + '/analyze'); bp.wait_for_timeout(300); b2 = bp.evaluate("window['ga-disable-G-7TY5V5RCS9'] === true")
    check('automated browsers are kept out of analytics', b1 and b2 and not errsb, str([b1, b2, errsb]))
    ctxb.close()
    ctxu = br.new_context(user_agent='Mozilla/5.0 (compatible; ExampleBot/1.0; +http://example.com/bot)')
    ctxu.route('**/*', lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
    up = ctxu.new_page(); up.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false}})"); up.goto(B + '/pricing'); up.wait_for_timeout(300)
    check('visitors that announce themselves as bots are kept out of analytics', up.evaluate("window['ga-disable-G-7TY5V5RCS9'] === true"))
    ctxu.close()
    ctx, pg, errs = newpage(); pg.add_init_script(HUMAN)
    pg.goto(B + '/'); pg.wait_for_timeout(500)
    check('analytics is on by default', pg.evaluate("window['ga-disable-G-7TY5V5RCS9'] !== true && !window.flipiqBot"))
    ctxn, np_, errsn = newpage(); np_.add_init_script(HUMAN)
    np_.goto(B + '/?notrack=1'); np_.wait_for_timeout(300)
    on1 = np_.evaluate("window['ga-disable-G-7TY5V5RCS9'] === true") and np_.is_visible('#notrack-note')
    np_.goto(B + '/pricing'); np_.wait_for_timeout(200); on2 = np_.evaluate("window['ga-disable-G-7TY5V5RCS9'] === true")
    np_.goto(B + '/analyze'); np_.wait_for_timeout(300); on3 = np_.evaluate("window['ga-disable-G-7TY5V5RCS9'] === true")
    np_.goto(B + '/?notrack=0'); np_.wait_for_timeout(200); off = np_.evaluate("window['ga-disable-G-7TY5V5RCS9'] !== true")
    check('?notrack=1 switches analytics off across the site for that browser, ?notrack=0 back on', on1 and on2 and on3 and off and not errsn, str([on1, on2, on3, off, errsn]))
    ctxn.close()
    # quick calculator
    check('quick calculator shows a result on load', pg.inner_text('#t-grade') == 'A' and pg.inner_text('#t-profit') == '$57,100' and pg.inner_text('#t-mao') == '$150,500', pg.inner_text('#t-profit'))
    pg.fill('#t-purchase', '200000'); pg.fill('#t-rehab', '40000'); pg.fill('#t-arv', '290000'); pg.wait_for_timeout(100)
    home_profit = pg.inner_text('#t-profit'); home_grade = pg.inner_text('#t-grade')
    check('quick calculator updates as you type', home_profit == '$21,800' and home_grade == 'D', home_profit + ' ' + home_grade)
    href = pg.get_attribute('#t-full', 'href')
    check('full-analysis link carries the numbers', 'src=calc' in href and 'p=200000' in href and 'v=290000' in href and 'r-other=40000' in href, href)
    pg.fill('#t-arv', ''); pg.wait_for_timeout(100)
    check('quick calculator handles an empty field', pg.inner_text('#t-grade') == '–' and pg.get_attribute('#t-full', 'href') == '/analyze')
    ctx2, pg2, errs2 = newpage()
    pg2.goto(B + '/robots.txt'); pg2.evaluate("localStorage.setItem('flipiq_tour_seen','1')")
    pg2.goto(B + href); pg2.wait_for_timeout(900)
    a = pg2.evaluate("lastCalc")
    check('the analyzer shows the same profit and grade as the home page', a and round(a['profit']) == 21800 and a['score'] == home_grade and not errs2, str(a and a.get('profit')) + str(errs2))
    ctx2.close()
    # checklist signup
    pg.fill('#checklist-email', 'not-an-email'); pg.click('#checklist-form button'); pg.wait_for_timeout(200)
    check('checklist form rejects a bad email', not posts and pg.is_visible('#checklist-form'))
    pg.fill('#checklist-email', 'reader@example.com')
    with pg.expect_download() as dl:
        pg.click('#checklist-form button')
    pg.wait_for_timeout(300)
    check('checklist signup posts to the welcome series and downloads the PDF', posts and posts[-1][1] == {'email': 'reader@example.com', 'source': 'checklist_bar'} and dl.value.suggested_filename.endswith('.pdf') and pg.is_visible('#checklist-thanks'), str(posts[-1:]))
    # FAQ, support, links
    pg.click('#faq summary >> nth=4'); pg.wait_for_timeout(100)
    check('refund answer states the policy and the trial', 'except where the law requires' in pg.inner_text('#faq details[open]') and '7 free days' in pg.inner_text('#faq details[open]'))
    pg.click('#faq .link-btn'); pg.wait_for_timeout(150)
    check('support box opens and promises one business day', pg.is_visible('#support-modal') and 'one business day' in pg.inner_text('#support-modal'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    check('support box closes with Escape', not pg.is_visible('#support-modal'))
    hrefs = set(h for h in pg.eval_on_selector_all('a[href^="/"]', "els => els.map(e => e.getAttribute('href').split('#')[0].split('?')[0])") if h not in ('/', ''))
    missing = [h for h in hrefs if not os.path.exists(os.path.join(root, h.lstrip('/'))) and not os.path.exists(os.path.join(root, h.lstrip('/') + '.html'))]
    check('every internal link on the home page resolves', not missing, str(missing))
    check('home page anchors used by the header exist', all(pg.locator(s).count() == 1 for s in ('#how', '#calculators', '#guides', '#pricing', '#faq')))
    imgs = pg.evaluate("Promise.all([...document.images].map(i => i.decode().then(() => i.naturalWidth > 0, () => false)))")
    check('all home page images load', all(imgs), str(imgs))
    check('images keep their proportions', pg.evaluate("[...document.images].every(i => !i.naturalWidth || Math.abs(i.clientWidth / i.clientHeight - i.naturalWidth / i.naturalHeight) < 0.05)"))
    check('no JS errors on the home page', not errs, str(errs))

    # methodology page agrees with the analyzer
    pg.goto(B + '/how-flipiq-calculates'); pg.wait_for_timeout(300)
    tx = pg.inner_text('main')
    link = pg.get_attribute('.callout a', 'href')
    ctx3, pg3, errs3 = newpage(); pg3.goto(B + '/robots.txt'); pg3.evaluate("localStorage.setItem('flipiq_tour_seen','1')")
    pg3.goto(B + link); pg3.wait_for_timeout(900)
    a = pg3.evaluate("lastCalc"); be = pg3.evaluate("breakEvenArv(lastCalc)")
    money = lambda n: '${:,.0f}'.format(n)
    shown = [money(a['closingBuy']), money(a['points']), money(a['carrying']), money(a['closingSell']), money(a['totalOut']), money(a['profit']), money(a['cashIn']), money(a['mao']), money(be), '%.1f%%' % a['margin'], '%.1f%%' % a['roi'], '%.1f%%' % a['aroi']]
    check('methodology example matches the analyzer line by line', all(s in tx for s in shown) and a['score'] == 'D' and round(a['profit']) == 25800, str([s for s in shown if s not in tx]))
    check('methodology states the grade thresholds and defaults', all(s in tx for s in ('20% or more', '15% to under 20%', '10% to under 15%', '5% to under 10%', 'Under 5%', '2.5%', '8%', '30 years at 7.5%', '75% of the ARV')))
    check('a 5-10% margin grades D and is called a thin deal', a['score'] == 'D' and a['stitle'] == 'Thin deal', a['stitle'])
    def grade(p, v):
        pg3.fill('#f-purchase', str(p)); pg3.fill('#f-arv', str(v)); pg3.wait_for_timeout(150)
        c = pg3.evaluate("lastCalc"); return c['score'], c['stitle'], round(c['margin'], 1)
    g1 = grade(195000, 290000); g2 = grade(230000, 290000)
    check('under 5% grades F (poor), and a loss is called a losing deal', g1[0] == 'F' and g1[1] == 'Poor deal' and 0 <= g1[2] < 5 and g2[0] == 'F' and g2[1] == 'Losing deal' and g2[2] < 0, str(g1) + str(g2))
    check('grade key in the analyzer lists A to F', all(x in pg3.inner_text('#score-explain-panel') for x in ('≥ 20%', '≥ 15%', '≥ 10%', '≥ 5%', 'below 5%')) if pg3.locator('#score-explain-panel').count() else False)
    ctx3.close()

    # every marketing page renders the header, with no sideways scroll on a phone
    ctxm, mp, errsm = newpage({'width': 375, 'height': 800})
    bad = []
    for p in marketing:
        mp.goto(B + '/' + p[:-5]); mp.wait_for_timeout(250)
        ok = mp.is_visible('.fq-header .fq-cta') and mp.is_visible('.fq-footer') and mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        if not ok: bad.append(p)
    check('header, footer and phone layout hold on every marketing page', not bad and not errsm, str(bad) + str(errsm)[:200])
    mp.goto(B + '/no-such-page'); 
    br.close()
ok = sum(1 for r in res if r[1]); print('\n%d/%d passed' % (ok, len(res))); sys.exit(0 if ok == len(res) else 1)
