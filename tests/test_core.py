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
                sid = body.get('session_id')
                if sid == 'cs_test_trial': route.fulfill(json={'pro': True, 'trial': True, 'email': 'trial@example.com', 'amount': 0, 'currency': 'usd'})
                else: route.fulfill(json={'pro': True, 'trial': False, 'email': 'buyer@example.com', 'amount': 29, 'currency': 'usd'} if sid == 'cs_test_good' else {'pro': False})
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
    # free trial checkout: unlocks Pro, records a trial start, not a purchase
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze?session_id=cs_test_trial'); pg.wait_for_timeout(1200)
    check('trial checkout unlocks Pro', pg.evaluate("localStorage.getItem('flipiq_pro')") == '1')
    evs = pg.evaluate("(window.dataLayer||[]).map(a=>Array.from(a)).filter(a=>a[0]==='event').map(a=>a[1])")
    check('trial checkout fires start_trial, not purchase', evs.count('start_trial') == 1 and 'purchase' not in evs, str(evs))
    check('no JS errors (trial)', not errs, str(errs)[:200])
    ctx.close()
    # trial terms are disclosed wherever a checkout button appears
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze'); pg.wait_for_timeout(700)
    pg.evaluate("openUpgradeModal()"); pg.wait_for_timeout(200)
    mt = pg.inner_text('#upgrade-modal')
    check('upgrade modal discloses trial terms', '7-day free trial' in mt and 'card is required' in mt.lower() and "charged when the trial ends" in mt and 'No refunds' in mt, mt[:200])
    for page in ['/pricing', '/']:
        pg.goto(B+page); pg.wait_for_timeout(500)
        tx = pg.inner_text('body')
        check(page + ' discloses trial terms', ('7 days free, then $29/month' in tx) and ('ard required' in tx), '')
        check(page + ' has no "no time-limited trial" or founding-member claim', 'no time-limited trial' not in tx and 'founding members' not in tx)
    pg.goto(B+'/terms'); check('terms describe the free trial', 'Free trial.' in pg.inner_text('body') and 'charged for the plan you chose when the trial ends' in pg.inner_text('body'))
    pg.goto(B+'/'); pg.wait_for_timeout(400)
    check('home page leads with lender-ready report', 'lender-ready report' in pg.inner_text('h1'), pg.inner_text('h1'))
    check('home page shows both sample documents', pg.locator('#sample-reports img').count() == 2 and pg.locator('#sample-reports a[href$="sample-lender-report.pdf"]').count() >= 1 and pg.locator('#sample-reports a[href$="sample-deal-memo.pdf"]').count() >= 1)
    pg.evaluate("setBilling('annual')")
    check('annual toggle discloses annual trial terms', '7 days free, then $228/year' in pg.inner_text('#pro-desc') and pg.get_attribute('#pro-cta','href').endswith('4AU04'))
    pg.set_viewport_size({'width': 375, 'height': 800}); pg.wait_for_timeout(200)
    check('home page has no sideways scroll on a phone', pg.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'))
    check('no JS errors (trial copy)', not errs, str(errs)[:200])
    ctx.close()
    ctx, pg, errs = newpage(); pg.goto(B+'/analyze?session_id=cs_test_bad'); pg.wait_for_timeout(1000)
    check('bad session does not unlock', pg.evaluate("localStorage.getItem('flipiq_pro')") is None and pg.locator('#restore-modal.open').count()==1)
    ctx.close()
    # 7 legacy pro user untouched
    ctx, pg, errs = newpage(); pg.goto(B+'/robots.txt'); pg.evaluate("localStorage.setItem('flipiq_pro','1')")
    pg.goto(B+'/analyze'); pg.wait_for_timeout(900)
    check('existing Pro browser keeps Pro', pg.evaluate("localStorage.getItem('flipiq_pro')")=='1' and badge(pg)=='Pro')
    pg.goto(B+'/house-flipping-calculator'); check('garbled title fixed', '—' in pg.title() and 'â' not in pg.title(), pg.title())
    ctx.close()
    # loan points (Pro browser so nothing is gated)
    ctx, pg, errs = newpage(); pg.goto(B+'/robots.txt'); pg.evaluate("localStorage.setItem('flipiq_pro','1');localStorage.setItem('flipiq_tour_seen','1')")
    pg.goto(B+'/analyze'); pg.wait_for_timeout(900)
    money = lambda s: int(s.replace('$','').replace(',','').replace('−','-'))
    for f, v in [('#f-purchase','180000'),('#f-arv','290000'),('#f-months','6'),('#f-loan','144000'),('#f-rate','11')]: pg.fill(f, v)
    pg.wait_for_timeout(200)
    base = pg.evaluate("({p:lastCalc.profit, c:lastCalc.cashIn, be:breakEvenArv(lastCalc), s:scenarioNumbers(lastCalc,-0.05,0.1,2).profit, b:calcBrrrrNumbers(lastCalc).totalCashIn})")
    check('no points: no points line in breakdown', 'Loan points' not in pg.inner_text('#breakdown'))
    pg.fill('#f-points', '2'); pg.wait_for_timeout(200)
    w = pg.evaluate("({p:lastCalc.profit, c:lastCalc.cashIn, be:breakEvenArv(lastCalc), s:scenarioNumbers(lastCalc,-0.05,0.1,2).profit, b:calcBrrrrNumbers(lastCalc).totalCashIn, pts:lastCalc.points, tot:lastCalc.totalOut, arv:lastCalc.arv})")
    check('2 points on $144,000 costs $2,880', round(w['pts']) == 2880, str(w['pts']))
    check('points reduce profit by exactly their cost', round(base['p'] - w['p']) == 2880)
    check('points add to cash invested', round(w['c'] - base['c']) == 2880)
    check('profit equals ARV minus total cost', round(w['arv'] - w['tot']) == round(w['p']))
    check('points flow into the risk scenarios', round(base['s'] - w['s']) == 2880)
    check('points raise the break-even ARV', w['be'] > base['be'] + 2880)
    check('points count toward BRRRR cash in', round(w['b'] - base['b']) == 2880)
    check('points line shown in breakdown', 'Loan points (2%)' in pg.inner_text('#breakdown') and '$2,880' in pg.inner_text('#breakdown'))
    pg.evaluate("window.__copied='';Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:function(t){window.__copied=t;return Promise.resolve();}}});shareDeal();")
    pg.wait_for_timeout(200); link = pg.evaluate("window.__copied")
    check('share link carries the points', 'pts=2' in link, link[-80:])
    if 'pts=2' in link:
        ctx2, pg2, errs2 = newpage(); pg2.goto(B+'/robots.txt'); pg2.evaluate("localStorage.setItem('flipiq_pro','1');localStorage.setItem('flipiq_tour_seen','1')")
        pg2.goto(B + '/analyze?' + link.split('?',1)[1]); pg2.wait_for_timeout(900)
        check('shared link restores the points', pg2.input_value('#f-points') == '2' and round(pg2.evaluate("lastCalc.points")) == 2880)
        ctx2.close()
    pg.fill('#f-points', '0'); pg.wait_for_timeout(200)
    check('zero points returns to the original profit', round(pg.evaluate("lastCalc.profit")) == round(base['p']) and 'Loan points' not in pg.inner_text('#breakdown'))
    pg.fill('#f-points', '-3'); pg.wait_for_timeout(200)
    check('negative points are ignored', round(pg.evaluate("lastCalc.profit")) == round(base['p']))
    check('no JS errors (points)', not errs, str(errs)[:300])
    ctx.close(); br.close()
bad=[r for r in res if not r[1]]
print(f'\n{len(res)-len(bad)}/{len(res)} passed'); sys.exit(1 if bad else 0)
