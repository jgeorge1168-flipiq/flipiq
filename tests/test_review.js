// Checks for api/review.js with the email service faked.
// Run from the repo root:  node tests/test_review.js
const path = require('path');
const handler = require(path.join(__dirname, '..', 'api', 'review.js'));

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
function installFetch(status) {
  const calls = [];
  global.fetch = async (url, init = {}) => {
    calls.push({ url, method: init.method, headers: init.headers, body: init.body ? JSON.parse(init.body) : null });
    if (status === 'throw') throw new Error('network down');
    return { ok: status >= 200 && status < 300, status, json: async () => ({}) };
  };
  return calls;
}
async function post(body, method) {
  const res = fakeRes();
  await handler({ method: method || 'POST', body }, res);
  return res;
}

(async () => {
  process.env.RESEND_API_KEY = 're_test_key';

  let calls = installFetch(200);
  let res = await post({ rating: 4, comment: 'Lender liked the layout.', kind: 'report', plan: 'pro' });
  check('a valid review is accepted', res.code === 200 && res.body.ok === true);
  check('exactly one email is sent, through Resend', calls.length === 1 && calls[0].url === 'https://api.resend.com/emails' && calls[0].method === 'POST');
  check('it goes only to FlipIQ support', JSON.stringify(calls[0].body.to) === '["support@reflipiq.com"]' && !calls[0].body.cc && !calls[0].body.bcc);
  check('it is sent from the FlipIQ support address', calls[0].body.from === 'FlipIQ <support@reflipiq.com>');
  check('the subject carries the rating and what was downloaded', calls[0].body.subject === 'FlipIQ review: 4/5 after a report download', calls[0].body.subject);
  check('the email is plain text with the comment and plan', !calls[0].body.html && calls[0].body.text.includes('Lender liked the layout.') && calls[0].body.text.includes('Plan: Pro') && calls[0].body.text.includes('Rating: 4 out of 5'));
  check('no permission to quote unless the box was ticked', calls[0].body.text.includes('quote this on its website? No'));

  calls = installFetch(200);
  res = await post({ rating: 5, kind: 'memo', allowQuote: true, name: 'Dana', location: 'Newark, NJ' });
  check('a rating with no comment is accepted', res.code === 200 && calls[0].body.text.includes('(none)'));
  check('a deal memo review is labelled as one', calls[0].body.subject.includes('deal memo'));
  check('permission, name and location are passed on when given', calls[0].body.text.includes('website? YES') && calls[0].body.text.includes('Name to show: Dana') && calls[0].body.text.includes('Location to show: Newark, NJ'));

  calls = installFetch(200);
  res = await post({ rating: 3, allowQuote: false, name: 'Dana', location: 'Newark, NJ' });
  check('a name is dropped when quoting was not allowed', !calls[0].body.text.includes('Dana') && !calls[0].body.text.includes('Newark'));

  calls = installFetch(200);
  res = await post({ rating: 2, comment: 'x'.repeat(5000) + '\u0000\u0007', allowQuote: true, name: 'n'.repeat(500) });
  check('long text is cut to size', calls[0].body.text.length < 1500, calls[0].body.text.length);
  check('control characters are removed', !/[\u0000-\u0009\u000B-\u001F]/.test(calls[0].body.text));

  calls = installFetch(200);
  res = await post({ rating: 4, comment: 'line one\nline two', to: 'someone@example.com', email: 'someone@example.com', subject: 'Hi', from: 'x@example.com' });
  check('a visitor cannot choose who the email goes to or from', JSON.stringify(calls[0].body.to) === '["support@reflipiq.com"]' && calls[0].body.from === 'FlipIQ <support@reflipiq.com>' && !JSON.stringify(calls[0].body).includes('someone@example.com'));
  check('line breaks in a comment are kept', calls[0].body.text.includes('line one\nline two'));

  for (const bad of [undefined, 0, 6, 3.5, 'five', null, -1]) {
    calls = installFetch(200);
    res = await post({ rating: bad });
    check('rating ' + JSON.stringify(bad) + ' is refused and nothing is sent', res.code === 400 && calls.length === 0);
  }

  calls = installFetch(200);
  res = await post({ rating: 5, website: 'http://spam.example' });
  check('a filled hidden field sends nothing', res.code === 200 && calls.length === 0);

  calls = installFetch(200);
  res = await post({ rating: 5 }, 'GET');
  check('GET is refused', res.code === 405 && calls.length === 0);
  res = await post(undefined, 'OPTIONS');
  check('OPTIONS answers for the site only', res.code === 200 && res.headers['Access-Control-Allow-Origin'] === 'https://reflipiq.com');
  calls = installFetch(200);
  res = await post(undefined);
  check('a missing body is refused', res.code === 400 && calls.length === 0);

  calls = installFetch(500);
  res = await post({ rating: 4 });
  check('a failed send is reported as not ok', res.code === 502 && res.body.ok === false);
  calls = installFetch('throw');
  res = await post({ rating: 4 });
  check('a network error is reported as not ok', res.code === 502 && res.body.ok === false);

  delete process.env.RESEND_API_KEY;
  calls = installFetch(200);
  res = await post({ rating: 4 });
  check('without the email key nothing is sent', res.code === 500 && calls.length === 0);

  console.log('\n' + passed + '/' + total + ' passed');
  process.exit(passed === total ? 0 : 1);
})();
