"""Accounts: sign-in, two-way deal sync, Pro via account. Supabase is replaced by an in-memory fake."""
import sys, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
root = sys.argv[1]
SERVER = {'rows': {}, 'fail': False}   # rows: {user_id: {client_id: data}}

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        p = path.split('?')[0]
        if p != '/' and '.' not in p.rsplit('/', 1)[-1]: path = p + '.html'
        return super().translate_path(path)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        out = {'data': None, 'error': None}
        if self.path == '/api/account-status':
            tok = (self.headers.get('Authorization') or '')[7:]
            out = {'pro': True, 'email': 'buyer@example.com', 'amount': 29, 'currency': 'usd'} if tok == 'tok-buyer@example.com' else {'pro': False}
        elif SERVER['fail']:
            out = {'data': None, 'error': {'message': 'mock outage'}}
        elif not body.get('user'):
            out = {'data': [], 'error': None} if body.get('op') == 'select' else {'data': None, 'error': {'message': 'row-level security'}}
        else:
            mine = SERVER['rows'].setdefault(body['user'], {})
            if body['op'] == 'select': out['data'] = [{'client_id': k, 'data': v} for k, v in mine.items()]
            elif body['op'] == 'upsert':
                for r in body['rows']: mine[r['client_id']] = r['data']
            elif body['op'] == 'delete':
                for i in body.get('ids') or []: mine.pop(str(i), None)
        b = json.dumps(out).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8771), functools.partial(H, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://127.0.0.1:8771'
FAKE_SDK = r"""
window.supabase = { createClient: function () {
  var cbs = [];
  function sess() { var e = localStorage.getItem('mock_user'); return e ? { access_token: 'tok-' + e, user: { id: 'uid-' + e, email: e, user_metadata: {} } } : null; }
  function rpc(b) { return fetch('/__mock', { method: 'POST', body: JSON.stringify(b) }).then(function (r) { return r.json(); }); }
  function q() { var s = {}; var api = {
    select: function () { s.op = 'select'; return api; }, delete: function () { s.op = 'delete'; return api; },
    in: function (c, v) { s.ids = v; return api; }, upsert: function (rows) { s.op = 'upsert'; s.rows = rows; return api; },
    then: function (ok, bad) { var u = sess(); return rpc({ op: s.op, ids: s.ids, rows: s.rows, user: u ? u.user.id : null }).then(ok, bad); } };
    return api; }
  var client = { from: function () { return q(); }, auth: {
    getSession: function () { return Promise.resolve({ data: { session: sess() } }); },
    onAuthStateChange: function (cb) { cbs.push(cb); },
    signInWithOtp: function (o) { window.__otp = o; return Promise.resolve({ error: null }); },
    signInWithOAuth: function (o) { window.__oauth = o; return Promise.resolve({ error: null }); },
    updateUser: function () { return Promise.resolve({ error: null }); },
    verifyOtp: function (o) { if (o.token === '123456' && o.type === 'email') { client.auth._login(o.email); return Promise.resolve({ error: null }); } return Promise.resolve({ error: { message: 'Token has expired or is invalid' } }); },
    signOut: function () { localStorage.removeItem('mock_user'); cbs.forEach(function (c) { c('SIGNED_OUT', null); }); return Promise.resolve({}); },
    _login: function (email) { localStorage.setItem('mock_user', email); cbs.forEach(function (c) { c('SIGNED_IN', sess()); }); } } };
  window.__client = client; return client; } };
"""
res = []
def check(n, c, d=''):
    res.append(bool(c)); print('PASS' if c else 'FAIL', n, d)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    def device(flag=True):
        ctx = br.new_context(); sdk = []
        def route(r):
            u = r.request.url
            if u.startswith(B): r.continue_()
            elif 'supabase-js' in u: sdk.append(u); r.fulfill(body=FAKE_SDK, content_type='application/javascript')
            else: r.abort()
        ctx.route('**/*', route)
        ctx.add_init_script("try{localStorage.setItem('flipiq_tour_seen','1');%s}catch(e){}" % ("if(!sessionStorage.getItem('f')){sessionStorage.setItem('f','1');localStorage.setItem('flipiq_accounts','1')}" if flag else ''))
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(B + '/analyze'); pg.wait_for_timeout(900)
        return ctx, pg, errs, sdk
    names = lambda pg: pg.evaluate("getSavedDeals().map(d=>d.name)")
    def save(pg, name):
        pg.evaluate("(n)=>{el('save-name-input').value=n;confirmSaveDeal()}", name); pg.wait_for_timeout(60)
    close = lambda pg: pg.evaluate("document.querySelectorAll('.modal-backdrop.open').forEach(e=>e.classList.remove('open'))")
    rows = lambda u: sorted(d['name'] for d in SERVER['rows'].get('uid-' + u, {}).values())

    # switched off: nothing changes
    ctx, pg, errs, sdk = device(flag=False)
    check('live for everyone: sign-in button shown without any switch', pg.locator('#nav-account-btn').is_visible() and len(sdk) == 1)
    save(pg, 'Local only'); check('saving works signed out', names(pg) == ['Local only'] and not errs, str(errs)); ctx.close()

    # device A
    ctx, A, errsA, sdk = device()
    check('on: sign-in button shown and SDK loaded', A.locator('#nav-account-btn').is_visible() and 'Sign in' in A.inner_text('#nav-account-btn') and len(sdk) == 1)
    save(A, 'Elm St'); A.wait_for_timeout(1100)
    check('first save offers to back up (once)', A.locator('#auth-modal.open').count() == 1 and 'backed up' in A.inner_text('#auth-title'))
    close(A); save(A, 'Oak Ave'); A.wait_for_timeout(1100)
    check('second save does not nag', A.locator('#auth-modal.open').count() == 0)
    A.evaluate("openDealsModal()"); A.wait_for_timeout(200)
    check('deals list says browser-only when signed out', 'this browser only' in A.inner_text('#account-banner')); close(A)
    A.click('#nav-account-btn'); A.click('#auth-google'); A.wait_for_timeout(200)
    oa = A.evaluate("window.__oauth")
    check('Google button starts Google sign-in and returns to the analyzer', oa and oa['provider'] == 'google' and oa['options']['redirectTo'].endswith('/analyze'), str(oa))
    A.fill('#auth-email', 'not-an-email'); A.click('#auth-submit')
    check('rejects a bad email', A.locator('#auth-error').is_visible())
    A.fill('#auth-email', 'ann@example.com'); A.click('#auth-submit'); A.wait_for_timeout(300)
    otp = A.evaluate("window.__otp")
    check('sends link with redirect back to the analyzer', A.locator('#auth-sent').is_visible() and otp['email'] == 'ann@example.com' and otp['options']['emailRedirectTo'].endswith('/analyze'), str(otp))
    A.fill('#auth-code', '999999'); A.click('#auth-code-submit'); A.wait_for_timeout(300)
    check('wrong code is rejected', A.locator('#auth-code-error').is_visible() and 'Sign in' in A.inner_text('#nav-account-btn'))
    A.fill('#auth-code', '123 456'); A.click('#auth-code-submit'); A.wait_for_timeout(900)
    check('correct code signs in', 'ann' in A.inner_text('#nav-account-btn'))
    check('signing in uploads existing browser deals', rows('ann@example.com') == ['Elm St', 'Oak Ave'], str(rows('ann@example.com')))
    check('nav shows the account', 'ann' in A.inner_text('#nav-account-btn') and A.locator('#auth-modal.open').count() == 0)
    A.evaluate("openDealsModal()"); A.wait_for_timeout(200)
    check('deals list says backed up', 'Backed up to ann@example.com' in A.inner_text('#account-banner')); close(A)

    # device B, same account
    ctxB, Bp, errsB, _ = device()
    Bp.evaluate("__client.auth._login('ann@example.com')"); Bp.wait_for_timeout(900)
    check('second device receives the deals', sorted(names(Bp)) == ['Elm St', 'Oak Ave'], str(names(Bp)))
    Bp.wait_for_timeout(20); save(Bp, 'Pine Rd'); Bp.wait_for_timeout(700)
    Bp.evaluate("(()=>{var d=getSavedDeals();d.find(x=>x.name==='Elm St').notes='lender called';d=d.filter(x=>x.name!=='Oak Ave');saveSavedDeals(d)})()"); Bp.wait_for_timeout(800)
    check('new, edited and deleted deals reach the account', rows('ann@example.com') == ['Elm St', 'Pine Rd'], str(rows('ann@example.com')))
    A.reload(); A.wait_for_timeout(1300)
    da = A.evaluate("getSavedDeals().map(d=>[d.name,d.notes||''])")
    check('first device picks up the add, edit and delete', sorted(da) == [['Elm St', 'lender called'], ['Pine Rd', '']], str(da))

    # outage: nothing is lost
    SERVER['fail'] = True
    A.wait_for_timeout(20); save(A, 'Offline deal'); A.wait_for_timeout(700)
    A.evaluate("openDealsModal()"); A.wait_for_timeout(200)
    check('outage: deal kept locally and problem shown', 'Offline deal' in names(A) and 'Could not reach' in A.inner_text('#account-banner'))
    SERVER['fail'] = False
    A.click('#account-banner-btn'); A.wait_for_timeout(800)
    check('retry after outage uploads it', 'Offline deal' in rows('ann@example.com'), str(rows('ann@example.com'))); close(A)
    A.evaluate("(()=>{var d=getSavedDeals().filter(x=>x.name!=='Offline deal');saveSavedDeals(d)})()"); A.wait_for_timeout(700)

    # sign out, then a different person on the same browser
    A.click('#nav-account-btn'); A.wait_for_timeout(150)
    check('account panel shows email and plan', 'ann@example.com' in A.inner_text('#account-email') and 'Free' in A.inner_text('#account-plan'))
    A.click('#account-signout'); A.wait_for_timeout(500)
    check('sign out removes account deals from this browser', names(A) == [] and 'Sign in' in A.inner_text('#nav-account-btn'), str(names(A)))
    check('account still holds them', rows('ann@example.com') == ['Elm St', 'Pine Rd'])
    A.evaluate("__client.auth._login('bob@example.com')"); A.wait_for_timeout(800)
    check('another person signing in sees none of them', names(A) == [] and rows('bob@example.com') == [], str(names(A)))
    A.evaluate("__client.auth.signOut()"); A.wait_for_timeout(300)

    # Pro follows the account
    A.evaluate("__client.auth._login('buyer@example.com')"); A.wait_for_timeout(900)
    check('subscriber account unlocks Pro on a new device', A.evaluate("localStorage.getItem('flipiq_pro')") == '1' and A.inner_text('#usage-badge') == 'Pro')
    href = A.evaluate("document.querySelector('a[href*=\"buy.stripe.com\"]').href")
    check('checkout links carry the account email', 'prefilled_email=buyer%40example.com' in href, href[-60:])
    A.click('#nav-account-btn'); A.wait_for_timeout(150); A.click('#account-signout'); A.wait_for_timeout(500)
    check('signing out removes Pro that came from the account', A.evaluate("localStorage.getItem('flipiq_pro')") is None and 'free' in A.inner_text('#usage-badge').lower(), A.inner_text('#usage-badge'))
    check('no JS errors on either device', not errsA and not errsB, str(errsA + errsB)[:300])
    ctx.close(); ctxB.close(); br.close()
print(f'{sum(res)}/{len(res)} passed'); sys.exit(0 if all(res) else 1)
