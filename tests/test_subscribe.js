// Checks for api/subscribe.js with every outside service faked.
// Run from the repo root:  node tests/test_subscribe.js
const path = require('path');
const handler = require(path.join(__dirname, '..', 'api', 'subscribe.js'));

let passed = 0, total = 0;
function check(name, cond, extra) {
  total++;
  if (cond) passed++;
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra !== undefined ? ' ' + JSON.stringify(extra) : ''));
}

function fakeRes() {
  return {
    code: null, body: null, headers: {},
    setHeader(k, v) { this.headers[k] = v; },
    status(c) { this.code = c; return this; },
    json(b) { this.body = b; return this; },
    end() { return this; }
  };
}

// contacts: set of emails Resend "knows". opts tweak failures.
function installFetch(contacts, opts = {}) {
  const calls = [];
  global.fetch = async (url, init = {}) => {
    const method = init.method || 'GET';
    calls.push({ url, method, body: init.body ? JSON.parse(init.body) : null });
    const reply = (status, data) => ({ ok: status >= 200 && status < 300, status, json: async () => data });
    if (url.startsWith('https://api.resend.com/contacts/') && method === 'GET') {
      if (opts.lookupStatus) return reply(opts.lookupStatus, {});
      const email = decodeURIComponent(url.split('/contacts/')[1]);
      return contacts.has(email) ? reply(200, { email }) : reply(404, { name: 'not_found' });
    }
    if (url === 'https://api.resend.com/contacts' && method === 'POST') {
      contacts.add(JSON.parse(init.body).email);
      return reply(201, { object: 'contact', id: 'c1' });
    }
    if (url === 'https://api.resend.com/events/send') {
      return reply(opts.eventStatus || 202, { object: 'event' });
    }
    if (url.includes('api.mailchimp.com')) {
      if (opts.mailchimpThrows) throw new Error('network down');
      return reply(opts.mailchimpExists ? 400 : 200, opts.mailchimpExists ? { title: 'Member Exists' } : {});
    }
    return reply(500, {});
  };
  return calls;
}

function setEnv(resend, mailchimp) {
  for (const k of ['RESEND_API_KEY', 'MAILCHIMP_API_KEY', 'MAILCHIMP_AUDIENCE_ID', 'MAILCHIMP_SERVER']) delete process.env[k];
  if (resend) process.env.RESEND_API_KEY = 'test-key';
  if (mailchimp) { process.env.MAILCHIMP_API_KEY = 'k'; process.env.MAILCHIMP_AUDIENCE_ID = 'a'; process.env.MAILCHIMP_SERVER = 'us0'; }
}

async function post(body) {
  const res = fakeRes();
  await handler({ method: 'POST', body }, res);
  return res;
}
const events = (calls) => calls.filter((c) => c.url.endsWith('/events/send'));

(async () => {
  console.error = () => {};

  // New address, both services on
  setEnv(true, true);
  let contacts = new Set();
  let calls = installFetch(contacts);
  let res = await post({ email: '  New.Person@Example.com ', source: 'checklist_bar' });
  check('new signup returns ok', res.code === 200 && res.body.ok === true, res.body);
  check('new signup starts the welcome series once', events(calls).length === 1);
  check('event is the welcome event, lowercased email, with source',
    events(calls)[0].body.event === 'subscriber.created' &&
    events(calls)[0].body.email === 'new.person@example.com' &&
    events(calls)[0].body.payload.source === 'checklist_bar', events(calls)[0].body);
  check('contact is created before the event',
    calls.findIndex((c) => c.url === 'https://api.resend.com/contacts' && c.method === 'POST') <
    calls.findIndex((c) => c.url.endsWith('/events/send')));
  check('address is also added to Mailchimp', calls.some((c) => c.url.includes('mailchimp')));

  // Same address again → no second series
  calls = installFetch(contacts, { mailchimpExists: true });
  res = await post({ email: 'new.person@example.com', source: 'upgrade_wall' });
  check('repeat signup returns ok', res.body.ok === true);
  check('repeat signup does not restart the series', events(calls).length === 0);

  // Resend lookup error → no send, still ok because Mailchimp took it
  calls = installFetch(new Set(), { lookupStatus: 403 });
  res = await post({ email: 'a@example.com', source: 'pdf_download' });
  check('lookup error sends nothing', events(calls).length === 0);
  check('lookup error still ok via Mailchimp', res.body.ok === true);

  // Mailchimp down → welcome series still starts
  calls = installFetch(new Set(), { mailchimpThrows: true });
  res = await post({ email: 'b@example.com', source: 'checklist_bar' });
  check('Mailchimp outage does not block the series', events(calls).length === 1 && res.body.ok === true);

  // Resend only
  setEnv(true, false);
  calls = installFetch(new Set());
  res = await post({ email: 'c@example.com', source: 'checklist_bar' });
  check('works with Resend only', res.body.ok === true && events(calls).length === 1 && !calls.some((c) => c.url.includes('mailchimp')));

  // Mailchimp only (state before the Resend key is added)
  setEnv(false, true);
  calls = installFetch(new Set());
  res = await post({ email: 'd@example.com', source: 'checklist_bar' });
  check('works with Mailchimp only, no Resend calls', res.body.ok === true && !calls.some((c) => c.url.includes('resend')));

  // Nothing configured
  setEnv(false, false);
  calls = installFetch(new Set());
  res = await post({ email: 'e@example.com' });
  check('nothing configured returns 500', res.code === 500 && calls.length === 0);

  // Event send failure with Resend only → not ok
  setEnv(true, false);
  calls = installFetch(new Set(), { eventStatus: 500 });
  res = await post({ email: 'f@example.com', source: 'checklist_bar' });
  check('failed event send reports not ok', res.code === 200 && res.body.ok === false);

  // Input handling
  setEnv(true, true);
  for (const bad of ['', 'nope', 'a@b', 'a b@c.com', '<x>@y.com', null, 42]) {
    calls = installFetch(new Set());
    res = await post({ email: bad });
    check('rejects bad email ' + JSON.stringify(bad), res.code === 400 && calls.length === 0);
  }
  calls = installFetch(new Set());
  res = await post({ email: 'g@example.com', source: '<script>' });
  check('unknown source is replaced', events(calls)[0].body.payload.source === 'unknown');

  const r2 = fakeRes();
  await handler({ method: 'GET' }, r2);
  check('GET is refused', r2.code === 405);

  console.log('\n' + passed + '/' + total + ' passed');
  process.exit(passed === total ? 0 : 1);
})();
