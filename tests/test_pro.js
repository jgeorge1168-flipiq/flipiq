// Checks for api/_pro.js (who counts as Pro) with Stripe faked.  node tests/test_pro.js
const path = require('path');
const { findActiveSubscription } = require(path.join(__dirname, '..', 'api', '_pro.js'));
let passed = 0, total = 0;
function check(name, cond, extra) { total++; if (cond) passed++; console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra !== undefined ? ' ' + JSON.stringify(extra) : '')); }

function fakeStripe(byEmail) {
  const calls = [];
  return {
    calls,
    customers: { list: async ({ email }) => { calls.push(email); return { data: (byEmail[email] || []).map((subs, i) => ({ id: email + '#' + i, subs })) }; } },
    subscriptions: { list: async ({ customer, status }) => {
      const [email, i] = customer.split('#');
      const subs = byEmail[email][Number(i)];
      return { data: subs.filter((s) => status === 'all' || s.status === status) };
    } }
  };
}
const sub = (status, amount) => ({ status, items: { data: [{ price: { unit_amount: amount, currency: 'usd' } }] } });

(async () => {
  let r = await findActiveSubscription(fakeStripe({ 'a@x.com': [[sub('active', 2900)]] }), ['A@X.com ']);
  check('active subscriber is Pro', r.pro === true && r.trial === false && r.amount === 29 && r.email === 'a@x.com', r);
  r = await findActiveSubscription(fakeStripe({ 't@x.com': [[sub('trialing', 2900)]] }), ['t@x.com']);
  check('subscriber in free trial is Pro, flagged as trial', r.pro === true && r.trial === true, r);
  r = await findActiveSubscription(fakeStripe({ 't@x.com': [[sub('trialing', 22800)]] }), ['t@x.com']);
  check('annual trial reports the annual price', r.amount === 228, r);
  for (const st of ['canceled', 'past_due', 'unpaid', 'incomplete', 'incomplete_expired', 'paused']) {
    r = await findActiveSubscription(fakeStripe({ 'c@x.com': [[sub(st, 2900)]] }), ['c@x.com']);
    check(st + ' subscription is not Pro', r.pro === false, r);
  }
  r = await findActiveSubscription(fakeStripe({ 'm@x.com': [[sub('canceled', 2900), sub('trialing', 2900), sub('active', 22800)]] }), ['m@x.com']);
  check('active wins over trialing and cancelled', r.pro === true && r.trial === false && r.amount === 228, r);
  r = await findActiveSubscription(fakeStripe({ 'two@x.com': [[sub('canceled', 2900)], [sub('trialing', 2900)]] }), ['two@x.com']);
  check('second customer record with a trial counts', r.pro === true && r.trial === true, r);
  r = await findActiveSubscription(fakeStripe({ 'b@x.com': [[sub('active', 2900)]] }), ['none@x.com', 'b@x.com']);
  check('second email is checked', r.pro === true && r.email === 'b@x.com', r);
  const s = fakeStripe({});
  r = await findActiveSubscription(s, ['', null, 'not-an-email', 'd@x.com', 'D@X.COM']);
  check('bad and duplicate emails are skipped', r.pro === false && s.calls.length === 1, s.calls);
  console.log('\n' + passed + '/' + total + ' passed');
  process.exit(passed === total ? 0 : 1);
})();
