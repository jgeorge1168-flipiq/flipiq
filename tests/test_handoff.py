import sys, threading, http.server, functools, json, re
from playwright.sync_api import sync_playwright
root=sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def translate_path(self, path):
        p=path.split('?')[0]
        if p!='/' and '.' not in p.rsplit('/',1)[-1]: path=p+'.html'
        return super().translate_path(path)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8767),functools.partial(H,directory=root))
threading.Thread(target=srv.serve_forever,daemon=True).start()
B='http://127.0.0.1:8767'; res=[]
def check(n,c,d=''): res.append(c); print('PASS' if c else 'FAIL',n,d)
CASES={
 '70-rule-calculator':({'c-arv':'300000','c-rehab':'40000','c-offer':'160000'},{'f-purchase':'160000','f-arv':'300000','r-other':'40000'}),
 'fix-and-flip-calculator':({'c-purchase':'150000','c-arv':'260000','c-rehab':'30000','c-months':'6'},{'f-purchase':'150000','f-arv':'260000','r-other':'30000','f-months':'6'}),
 'house-flipping-profit-calculator':({'c-purchase':'150000','c-arv':'260000','c-rehab':'30000','c-months':'6','c-loan':'120000','c-rate':'12','c-taxes':'180','c-ins':'90'},{'f-purchase':'150000','f-arv':'260000','r-other':'30000','f-loan':'120000','f-rate':'12','f-taxes':'180','f-ins':'90'}),
 'house-flipping-calculator':({'purchase':'150000','arv':'260000','rehab':'30000','months':'6','loan':'120000','rate':'12'},{'f-purchase':'150000','f-arv':'260000','r-other':'30000','f-months':'6','f-loan':'120000','f-rate':'12'}),
 'hard-money-loan-calculator':({'c-loan':'120000','c-rate':'12','c-months':'7'},{'f-loan':'120000','f-rate':'12','f-months':'7'}),
 'brrrr-calculator':({'c-purchase':'150000','c-arv':'260000','c-rehab':'30000','c-rent':'2100'},{'f-purchase':'150000','f-arv':'260000','r-other':'30000','f-rent':'2100'}),
 'rental-cash-flow-calculator':({'c-price':'210000','c-rent':'2100'},{'f-purchase':'210000','f-rent':'2100'}),
 'house-flipping-cost-estimator':({'c-purchase':'150000','c-arv':'260000','c-kitchen':'12000','c-bath':'7000','c-landscape':'2500'},{'f-purchase':'150000','f-arv':'260000','r-kitchen':'12000','r-bath':'7000','r-other':'2500'}),
 'real-estate-roi-calculator':({'purchase':'150000','arv':'260000','rehab':'30000','months':'6','loan':'120000','rate':'12'},{'f-purchase':'150000','f-arv':'260000','r-other':'30000','f-months':'6'}),
}
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def ctxpage():
        ctx=br.new_context(); ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(B) else r.abort())
        pg=ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e))); return ctx,pg,errs
    for name,(inp,exp) in CASES.items():
        ctx,pg,errs=ctxpage(); pg.goto(B+'/'+name); pg.wait_for_timeout(300)
        for k,v in inp.items(): pg.fill('#'+k,v)
        pg.wait_for_timeout(200)
        src_rehab=pg.evaluate("['c-kitchen','c-bath','c-floor','c-roof','c-hvac','c-paint','c-elec','c-plumb','c-windows','c-landscape'].reduce((a,i)=>{var e=document.getElementById(i);return a+(e?(parseFloat(e.value)||0):0)},0)")
        link=pg.locator('a[href="/analyze"]:visible, a[href^="/analyze?"]:visible').last
        link.click(); pg.wait_for_url('**/analyze**'); pg.wait_for_timeout(900)
        got={k:pg.input_value('#'+k) for k in exp}
        ok=all(float(got[k] or 0)==float(v) for k,v in exp.items())
        check(f'{name} -> analyzer carries numbers', ok and not errs, '' if ok else str(got)+str(errs)[:200])
        if name=='house-flipping-cost-estimator':
            tot=pg.inner_text('#rehab-total-display'); check('rehab total equals handed-over items only', int(tot.replace(',','').replace('$',''))==int(src_rehab), f'{tot} vs {src_rehab}')
        if name=='fix-and-flip-calculator':
            check('url cleaned after handoff', 'src=' not in pg.url, pg.url)
            check('handoff counts as a real analysis', pg.inner_text('#usage-badge').startswith('4 of 5'), pg.inner_text('#usage-badge'))
            check('results rendered', '$' in pg.inner_text('#analysis-panel'))
            check('tour not shown over handed-off deal', pg.locator('.tour-backdrop.open').count()==0)
        ctx.close()
    # ARV calculator
    ctx,pg,errs=ctxpage(); pg.goto(B+'/arv-calculator'); pg.wait_for_timeout(300)
    pg.fill('#subject-sqft','1500')
    ids=pg.evaluate("[...document.querySelectorAll('input[id^=cp-]')].map(e=>e.id.slice(3))")
    for i,cid in enumerate(ids[:3]): pg.fill('#cp-'+cid,str(300000+i*10000)); pg.fill('#cs-'+cid,'1500')
    pg.wait_for_timeout(200)
    btn=pg.locator('button:has-text("Calculate")'); 
    if btn.count(): btn.first.click()
    pg.wait_for_timeout(300)
    arv=pg.inner_text('#arv-result'); pg.locator('#analyze-link').click(); pg.wait_for_url('**/analyze**'); pg.wait_for_timeout(800)
    check('arv-calculator -> analyzer carries ARV', pg.input_value('#f-arv')==arv.replace('$','').replace(',','') and not errs, arv+' / '+pg.input_value('#f-arv')+str(errs)[:200]); ctx.close()
    # zero vacancy respected; shared link still works; plain visit still shows example
    ctx,pg,errs=ctxpage(); pg.goto(B+'/analyze?p=150000&v=260000&rent=2000&r-other=30000'); pg.wait_for_timeout(800)
    check('shared deal link still loads', pg.input_value('#f-purchase')=='150000' and pg.input_value('#r-other')=='30000')
    pg.evaluate("document.querySelectorAll('.open').forEach(e=>e.classList.remove('open'))")
    pg.fill('#f-vacancy','0'); pg.fill('#f-mgmt-pct','0'); pg.evaluate("switchResultTab('hold')"); pg.wait_for_timeout(300)
    t=pg.inner_text('#hold-rent-content')
    check('0% vacancy and management respected', 'Vacancy Loss (0%)' in t and 'Property Management (0%)' in t, re.sub(r'\s+',' ',t)[250:420])
    pg.fill('#f-vacancy',''); pg.evaluate("switchResultTab('hold')"); pg.wait_for_timeout(300)
    check('blank vacancy falls back to 5%', 'Vacancy Loss (5%)' in pg.inner_text('#hold-rent-content'))
    check('no JS errors', not errs, str(errs)[:300]); ctx.close()
    # shared maths + custom rehab items
    ctx,pg,errs=ctxpage(); pg.goto(B+'/analyze'); pg.wait_for_timeout(800)
    pg.evaluate("document.querySelectorAll('.open').forEach(e=>e.classList.remove('open'))")
    r=pg.evaluate("(()=>{var d=lastCalc;var b=scenarioNumbers(d,0,0,0);var be=breakEvenArv(d);var z=scenarioNumbers(Object.assign({},d,{arv:be,closingSell:be*(d.closingSell/d.arv)}),0,0,0);return [d.profit,b.profit,z.profit,scenarioNumbers(d,-0.05,0,0).profit<d.profit,scenarioNumbers(d,0,0,2).profit<d.profit]})()")
    check('base scenario equals the analysis profit', abs(r[0]-r[1])<0.01, str(r[:2]))
    check('break-even ARV gives zero profit', abs(r[2])<0.01, str(r[2]))
    check('downside scenarios reduce profit', r[3] and r[4])
    pg.evaluate("switchResultTab('brrrr')"); pg.wait_for_timeout(200)
    m=re.search(r'MONTHLY CASH FLOW\s*([-+−]?)\$([\d,]+)', pg.inner_text('#brrrr-content'), re.I)
    cf=pg.evaluate("calcBrrrrNumbers(lastCalc).brrrCF")
    check('BRRRR panel and memo maths agree', m and abs(abs(cf)-int(m.group(2).replace(',','')))<1, f'{cf} vs {m.group(0) if m else None}')
    pg.evaluate("localStorage.setItem('flipiq_pro','1')")
    pg.evaluate("addCustomRehabItem()"); pg.wait_for_timeout(150)  # the app moves focus to the new item's name 50ms after adding
    a=pg.evaluate("customRehabItems[0].id"); pg.fill('#'+a,'6500')
    pg.locator(f'[data-custom-label="{a}"]').fill('Foundation')
    pg.evaluate("addCustomRehabItem()"); pg.wait_for_timeout(150)
    b=pg.evaluate("customRehabItems[1].id"); pg.fill('#'+b,'1500'); pg.wait_for_timeout(200)
    check('adding a custom rehab item keeps earlier amounts', pg.input_value('#'+a)=='6500' and pg.inner_text('#rehab-total-display')=='$43,000', pg.input_value('#'+a)+' '+pg.inner_text('#rehab-total-display'))
    items=pg.evaluate("getRehabItems().map(i=>i.label+':'+i.amount)")
    check('memo rehab scope lists entered items', 'Foundation:6500' in items and 'Kitchen:14000' in items, str(items))
    pg.evaluate(f"removeCustomRehabItem('{b}')"); pg.wait_for_timeout(200)
    check('removing a custom item updates the total', pg.input_value('#'+a)=='6500' and pg.inner_text('#rehab-total-display')=='$41,500', pg.inner_text('#rehab-total-display'))
    check('no JS errors (maths)', not errs, str(errs)[:300]); ctx.close()
    ctx,pg,errs=ctxpage(); pg.goto(B+'/analyze'); pg.wait_for_timeout(800)
    check('plain visit still shows example deal', pg.input_value('#f-purchase')=='148000' and pg.inner_text('#usage-badge').startswith('5 of 5')); ctx.close()
    br.close()
print(f'{sum(res)}/{len(res)} passed'); sys.exit(0 if all(res) else 1)
