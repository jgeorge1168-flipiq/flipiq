import sys, threading, http.server, os, json, functools
from playwright.sync_api import sync_playwright
root = sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def translate_path(self, path):
        p = path.split('?')[0]
        if p != '/' and '.' not in p.rsplit('/',1)[-1]:
            path = p + '.html'
        return super().translate_path(path)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), functools.partial(H, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B='http://127.0.0.1:8765'
res=[]
def check(name, cond, detail=''):
    res.append((name, bool(cond), detail)); print(('PASS' if cond else 'FAIL'), name, detail)
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    def newpage():
        ctx = br.new_context()
        ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
        def api(route):
            u = route.request.url; body = json.loads(route.request.post_data or '{}')
            if 'verify-session' in u:
                ok = body.get('session_id') == 'cs_test_good'
                route.fulfill(json={'pro': True, 'email': 'buyer@example.com', 'amount': 29, 'currency': 'usd'} if ok else {'pro': False})
            elif 'restore-pro' in u:
                e = body.get('email')
                route.fulfill(json={'pro': True, 'amount': 29, 'currency': 'usd'} if e == 'buyer@example.com' else {'pro': False})
            else: route.fulfill(json={'ok': True})
        ctx.route('**/api/**', api)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script("window.__ev=[];window.gtag=function(){window.__ev.push(Array.from(arguments))};")
        return ctx, pg, errs
    badge = lambda pg: pg.inner_text('#usage-badge')
    # 1-3 counter + BRRRR
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze'); pg.wait_for_timeout(800)
    check('example deal does not use a free analysis', badge(pg).startswith('5 of 5'), badge(pg))
    pg.evaluate("document.querySelectorAll('.modal-backdrop.open,[class*=tour]').forEach(e=>e.classList.remove('open'))")
    pg.fill('#f-purchase', '200000'); pg.wait_for_timeout(300)
    check('first real edit uses one', badge(pg).startswith('4 of 5'), badge(pg))
    pg.fill('#f-arv', '270000'); pg.wait_for_timeout(300)
    check('further edits in same visit do not', badge(pg).startswith('4 of 5'), badge(pg))
    pg.evaluate("switchResultTab('brrrr')"); pg.wait_for_timeout(300)
    txt = pg.inner_text('#brrrr-content'); print(txt.replace('\n',' | ')[:600])
    import re
    m = re.search(r'Refi Mortgage \(7\.5% · 30yr\)\s*−\$([\d,]+)', txt)
    pay = int(m.group(1).replace(',','')) if m else None
    exp = 270000*0.75*(0.075/12)/(1-(1+0.075/12)**-360)
    check('BRRRR refi payment correct', pay is not None and abs(pay-exp) < 2, f'{pay} vs {exp:.0f}')
    pg.evaluate("switchResultTab('hold')"); pg.wait_for_timeout(300)
    t2 = pg.inner_text('#hold-rent-content'); m = re.search(r'Mortgage \(20% down · 7\.5% · 30yr\)\s*−\$([\d,]+)', t2)
    pay = int(m.group(1).replace(',','')) if m else None
    exp = 200000*0.8*(0.075/12)/(1-(1+0.075/12)**-360)
    check('Hold & Rent mortgage correct', pay is not None and abs(pay-exp) < 2, f'{pay} vs {exp:.0f}')
    pg.evaluate("openUpgradeModal()")
    check('nav upgrade opens plan chooser with both plans', pg.locator('#upgrade-modal.open a[href*="buy.stripe.com"]').count()==2 and pg.locator('#nav-upgrade-btn').is_visible())
    check('no JS errors (analyzer)', not errs, str(errs)[:300]); ctx.close()
    # 4 bare pro=1
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze?pro=1'); pg.wait_for_timeout(800)
    check('?pro=1 alone does not unlock Pro', pg.evaluate("localStorage.getItem('flipiq_pro')") is None)
    check('?pro=1 asks for checkout email', pg.locator('#restore-modal.open').count()==1)
    pg.fill('#restore-email-input','stranger@example.com'); pg.click('#restore-submit-btn'); pg.wait_for_timeout(500)
    check('unknown email stays locked', pg.evaluate("localStorage.getItem('flipiq_pro')") is None)
    pg.fill('#restore-email-input','buyer@example.com'); pg.click('#restore-submit-btn'); pg.wait_for_timeout(900)
    check('subscriber email unlocks Pro', pg.evaluate("localStorage.getItem('flipiq_pro')")=='1' and badge(pg)=='Pro', badge(pg))
    ev = [e for e in pg.evaluate("(window.dataLayer||[]).map(a=>Array.from(a)).filter(a=>a[0]==='event')") if e[1]=='purchase']
    check('purchase event carries real amount', len(ev)==1 and ev[0][2].get('value')==29, str(ev))
    check('upgrade button hidden for Pro', not pg.locator('#nav-upgrade-btn').is_visible())
    check('no JS errors (pro=1)', not errs, str(errs)[:300]); ctx.close()
    # 5 verified session
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze?session_id=cs_test_good'); pg.wait_for_timeout(1200)
    check('verified session unlocks Pro', pg.evaluate("localStorage.getItem('flipiq_pro')")=='1' and badge(pg)=='Pro')
    check('welcome modal shown', pg.locator('#welcome-modal.open').count()==1)
    check('URL cleaned', 'session_id' not in pg.url, pg.url)
    ev = [e for e in pg.evaluate("(window.dataLayer||[]).map(a=>Array.from(a)).filter(a=>a[0]==='event')") if e[1]=='purchase']
    check('purchase event once with value 29', len(ev)==1 and ev[0][2].get('value')==29, str(ev))
    check('email stored for re-checks', pg.evaluate("localStorage.getItem('flipiq_pro_email')")=='buyer@example.com')
    # weekly recheck: cancelled sub loses pro
    pg.evaluate("localStorage.setItem('flipiq_pro_email','stranger@example.com');localStorage.setItem('flipiq_pro_checked','1')")
    pg.goto(B+'/analyze'); pg.wait_for_timeout(900)
    check('cancelled subscriber loses Pro on weekly re-check', pg.evaluate("localStorage.getItem('flipiq_pro')") is None)
    check('no JS errors (session)', not errs, str(errs)[:300]); ctx.close()
    # 6 bad session
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze?session_id=cs_test_bad'); pg.wait_for_timeout(1000)
    check('bad session does not unlock', pg.evaluate("localStorage.getItem('flipiq_pro')") is None and pg.locator('#restore-modal.open').count()==1)
    ctx.close()
    # 7 legacy pro user untouched
    ctx, pg, errs = newpage(); pg.goto(B+'/robots.txt'); pg.evaluate("localStorage.setItem('flipiq_pro','1')")
    pg.goto(B+'/analyze'); pg.wait_for_timeout(900)
    check('existing Pro browser keeps Pro', pg.evaluate("localStorage.getItem('flipiq_pro')")=='1' and badge(pg)=='Pro')
    pg.goto(B+'/house-flipping-calculator'); check('garbled title fixed', '—' in pg.title() and 'â' not in pg.title(), pg.title())
    ctx.close(); br.close()
bad=[r for r in res if not r[1]]
print(f'\n{len(res)-len(bad)}/{len(res)} passed'); sys.exit(1 if bad else 0)
