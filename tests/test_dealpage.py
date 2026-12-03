"""Shareable deal page: its numbers must match the analyzer's for the same deal."""
import sys, threading, http.server, functools, random
from playwright.sync_api import sync_playwright
root = sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def translate_path(self, path):
        p = path.split('?')[0]
        if p != '/' and '.' not in p.rsplit('/',1)[-1]:
            path = p + '.html'
        return super().translate_path(path)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8771), functools.partial(H, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B='http://127.0.0.1:8771'
res=[]
def check(name, cond, detail=''):
    res.append((name, bool(cond), detail)); print(('PASS' if cond else 'FAIL'), name, detail)

CLIP = "window.__copied='';Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:function(t){window.__copied=t;return Promise.resolve();}}});"
KEYS = ['purchase','arv','rehab','months','loan','rate','closingBuy','closingSell','carrying','points','totalOut','profit','margin','cashIn','roi','aroi','mao']

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    def newpage(viewport=None):
        ctx = br.new_context(viewport=viewport or {'width':1200,'height':900})
        ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
        ctx.route('**/api/**', lambda r: r.fulfill(json={'ok': True}))
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script("window.__ev=[];window.gtag=function(){window.__ev.push(Array.from(arguments))};")
        return ctx, pg, errs

    ctx, pg, errs = newpage()
    pg.goto(B+'/robots.txt'); pg.evaluate("localStorage.setItem('flipiq_pro','1');localStorage.setItem('flipiq_tour_seen','1')")
    pg.goto(B+'/analyze'); pg.wait_for_timeout(800)
    ctx2, dp, errs2 = newpage()

    random.seed(7)
    deals = [dict(p=180000, v=290000, m=6, t=350, i=250, l=144000, r=11, pts=2, hoa=0, cb=2.5, cs=7, rehab={'r-kitchen':20000,'r-bath':15000,'r-other':10000}, custom=[]),
             dict(p=95000, v=120000, m=4, t=150, i=90, l=0, r=0, pts=0, hoa=0, cb=2.5, cs=8, rehab={'r-paint':8000}, custom=[]),
             dict(p=410000, v=560000, m=9, t=900, i=300, l=350000, r=12.5, pts=1.5, hoa=220, cb=3, cs=6, rehab={'r-roof':18000,'r-hvac':9000}, custom=[('Foundation & grading', 14500), ('Dumpster', 1200)])]
    for _ in range(4):
        p = random.randrange(60, 600) * 1000
        deals.append(dict(p=p, v=int(p * random.uniform(1.1, 1.7)), m=random.choice([3,5,6,8,12]), t=random.randrange(0,900), i=random.randrange(0,400),
                          l=int(p * random.choice([0, 0.7, 0.8, 0.9])), r=random.choice([0, 9.5, 11, 13]), pts=random.choice([0, 1, 2.5]), hoa=random.choice([0, 0, 150]),
                          cb=random.choice([2.5, 2, 3.5]), cs=random.choice([8, 6, 7.5]),
                          rehab={'r-kitchen': random.randrange(0,30)*1000, 'r-floor': random.randrange(0,12)*1000, 'r-other': random.randrange(0,20)*1000}, custom=[]))

    link = ''
    for n, d in enumerate(deals):
        pg.evaluate("resetForm && 0")
        pg.evaluate("""(d) => {
          customRehabItems = []; renderCustomRehabItems();
          var set = function(id, v) { var e = document.getElementById(id); if (e) e.value = v; };
          set('f-addr', d.addr); set('f-purchase', d.p); set('f-arv', d.v); set('f-months', d.m); set('f-taxes', d.t); set('f-ins', d.i);
          set('f-loan', d.l); set('f-rate', d.r); set('f-points', d.pts || ''); set('f-hoa', d.hoa); set('f-rent', 0);
          set('f-close-buy', d.cb); set('f-close-sell', d.cs);
          REHAB_IDS.forEach(function(id) { set(id, d.rehab[id] || 0); });
          d.custom.forEach(function(c) {
            addCustomRehabItem(); var it = customRehabItems[customRehabItems.length - 1];
            document.getElementById(it.id).value = c[1];
            var li = document.querySelector('[data-custom-label="' + it.id + '"]'); li.value = c[0]; it.label = c[0];
          });
          calcRehab(); calc();
        }""", dict(d, addr='%d Test St, Trenton NJ' % (100 + n)))
        pg.wait_for_timeout(150)
        a = pg.evaluate("lastCalc")
        pg.evaluate(CLIP + "shareDeal();"); pg.wait_for_timeout(100)
        link = pg.evaluate("window.__copied")
        dp.goto(B + '/deal?' + link.split('?',1)[1]); dp.wait_for_timeout(250)
        b = dp.evaluate("window.__deal")
        bad = [k for k in KEYS if abs((a[k] or 0) - (b[k] or 0)) > 0.005]
        check('deal %d: page numbers match the analyzer' % (n+1), not bad and a['score'] == b['score'], str(bad))
        if n == 0:
            check('share link points at the deal page', '/deal?' in link and '/analyze?' not in link, link[:60])
            check('share link carries a date', 'd=20' in link)
            txt = dp.inner_text('#deal-card')
            check('page shows the address', '100 Test St, Trenton NJ' in dp.inner_text('#d-title'))
            check('page shows profit, cash needed and score', '$25,800' in dp.inner_text('#d-profit') and '$88,380' in txt and 'Deal score' in txt, txt[:400])
            check('page shows the breakdown with its real percentages', 'Selling costs (7%)' in txt and 'Loan points (2%)' in txt and '$2,880' in txt)
            check('page says the figures are unverified', 'has not verified' in txt and 'not an appraisal' in txt)
            check('page is kept out of search engines', dp.get_attribute('meta[name=robots]', 'content').startswith('noindex'))
            ev = dp.evaluate("Array.from(window.dataLayer).map(a => Array.from(a))")
            check('page view is tracked without the deal in it', any(e[0]=='event' and e[1]=='deal_page_view' for e in ev) and 'Test St' not in str(ev))
            href = dp.get_attribute('#cta-open', 'href')
            check('open-in-analyzer link keeps the numbers', href.startswith('/analyze?') and 'p=180000' in href and 'pts=2' in href and 'd=20' not in href)
            check('page links to About, Privacy and Terms', all(dp.locator('footer a[href="%s"]' % h).count() == 1 for h in ('/about','/privacy','/terms')))
        if d['custom']:
            txt = dp.inner_text('#deal-card')
            check('custom rehab lines appear on the page', 'Foundation & grading' in txt and '$14,500' in txt and 'Dumpster' in txt)
            check('rehab total includes custom lines', round(b['rehab']) == 18000 + 9000 + 14500 + 1200, b['rehab'])
            ctx3, pg3, errs3 = newpage(); pg3.goto(B+'/robots.txt'); pg3.evaluate("localStorage.setItem('flipiq_pro','1');localStorage.setItem('flipiq_tour_seen','1')")
            pg3.goto(B + dp.get_attribute('#cta-open', 'href')); pg3.wait_for_timeout(900)
            c = pg3.evaluate("lastCalc")
            check('opening the deal in the analyzer restores custom lines and profit', round(c['rehab']) == round(a['rehab']) and round(c['profit']) == round(a['profit']) and not errs3, '%s %s' % (c['rehab'], errs3))
            ctx3.close()

    # a losing deal
    dp.goto(B + '/deal?p=200000&v=210000&m=6&l=160000&r=12&r-other=30000'); dp.wait_for_timeout(250)
    check('a losing deal shows a negative profit and score F', dp.inner_text('#d-profit').startswith('-$') and dp.evaluate("window.__deal.score") == 'F', dp.inner_text('#d-profit'))
    # all cash
    dp.goto(B + '/deal?p=100000&v=160000&m=4&r-other=20000'); dp.wait_for_timeout(250)
    check('an all-cash deal says so', 'All cash' in dp.inner_text('#d-deal') and 'Loan amount' not in dp.inner_text('#d-deal'))
    # empty / broken links
    for q, name in (('', 'no numbers'), ('?p=abc&v=', 'bad numbers'), ('?a=Only+an+address', 'address only')):
        dp.goto(B + '/deal' + q); dp.wait_for_timeout(200)
        check('link with %s shows the fallback, not a broken page' % name, dp.is_visible('#deal-empty') and not dp.is_visible('#deal-card') and not dp.is_visible('#deal-cta'))
    # hostile text in the link is shown as text
    dp.goto(B + '/deal?p=100000&v=150000&a=%3Cimg%20src%3Dx%20onerror%3D%22window.__x%3D1%22%3E&cx=%3Cb%3Ex%3C%2Fb%3E~500%7C%3Cscript%3Ewindow.__x%3D1%3C%2Fscript%3E~700'); dp.wait_for_timeout(300)
    check('markup in the link is not executed', dp.evaluate("window.__x") is None and dp.locator('#deal-card img, #deal-card b, #deal-card script').count() == 0 and '<img' in dp.inner_text('#d-title'))
    check('no JS errors on the deal page or analyzer', not errs and not errs2, str(errs + errs2))

    # phone layout
    ctxm, mp, errsm = newpage({'width': 375, 'height': 800})
    mp.goto(B + '/deal?' + link.split('?',1)[1].replace('Test+St', 'Extremely+Long+Street+Name+Boulevard+Apartment+Complex')); mp.wait_for_timeout(300)
    check('no sideways scroll on a phone', mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), str(mp.evaluate("document.documentElement.scrollWidth")))
    br.close()
ok = sum(1 for r in res if r[1]); print('\n%d/%d passed' % (ok, len(res))); sys.exit(0 if ok == len(res) else 1)
