// Keep-alive endpoint: pings Supabase read-only and reports honestly.
const handler = require('../api/keepalive.js');
const vercel = require('../vercel.json');
let pass = 0, fail = 0;
function check(name, cond, detail) { if (cond) { pass++; console.log('PASS', name); } else { fail++; console.log('FAIL', name, detail || ''); } }
function mockRes() { return { code: 0, body: null, headers: {}, status(c) { this.code = c; return this; }, json(b) { this.body = b; return this; }, setHeader(k, v) { this.headers[k] = v; } }; }

(async () => {
  const calls = [];
  const realFetch = global.fetch;

  global.fetch = async (url, opts) => { calls.push({ url, opts }); return { ok: true, status: 200 }; };
  let res = mockRes(); await handler({ method: 'GET' }, res);
  check('answers 200 when the database responds', res.code === 200 && res.body.database === 'awake');
  check('makes exactly one request, to the deals table', calls.length === 1 && calls[0].url === 'https://xoijwwgtqxnwqpojyeip.supabase.co/rest/v1/deals?select=id&limit=1', calls[0] && calls[0].url);
  check('is a read: no method or body sent', !calls[0].opts.method && !calls[0].opts.body);
  check('uses the publishable key, never a secret one', calls[0].opts.headers.apikey.startsWith('sb_publishable_') && !/service_role|sb_secret/.test(JSON.stringify(calls[0].opts)));
  check('returns no row data', Object.keys(res.body).sort().join() === 'at,database,ms,status');
  check('is not cached', res.headers['Cache-Control'] === 'no-store');

  global.fetch = async () => ({ ok: false, status: 401 });
  res = mockRes(); await handler({ method: 'GET' }, res);
  check('a permission-denied answer from the database counts as awake', res.code === 200 && res.body.database === 'awake' && res.body.status === 401);

  global.fetch = async () => ({ ok: false, status: 540 });
  res = mockRes(); await handler({ method: 'GET' }, res);
  check('answers 503 when the project is paused', res.code === 503 && res.body.database === 'not responding' && res.body.status === 540);

  global.fetch = async () => { throw new Error('network down'); };
  res = mockRes(); await handler({ method: 'GET' }, res);
  check('answers 503, without crashing, when Supabase is unreachable', res.code === 503 && res.body.status === 0);

  calls.length = 0; global.fetch = async (u, o) => { calls.push(u); return { ok: true, status: 200 }; };
  res = mockRes(); await handler({ method: 'POST' }, res);
  check('refuses anything but GET and does not touch the database', res.code === 405 && calls.length === 0);

  const cron = (vercel.crons || []).filter(c => c.path === '/api/keepalive');
  check('Vercel is scheduled to call it once a day', cron.length === 1 && /^\d+ \d+ \* \* \*$/.test(cron[0].schedule), JSON.stringify(vercel.crons));
  check('existing redirects and clean URLs are untouched', vercel.cleanUrls === true && vercel.redirects.length === 9);

  global.fetch = realFetch;
  console.log(`\n${pass}/${pass + fail} passed`);
  process.exit(fail ? 1 : 0);
})();
