// api/subscribe.js
// Vercel serverless function — records an email signup from the analyzer.
// POST { email: "user@example.com", source: "checklist_bar" } → { ok: true|false }
//
// Two things happen, independently (one failing never blocks the other):
//   1. Resend: the address becomes a contact and the "subscriber.created" event
//      is sent, which starts the welcome series built in Resend → Automations.
//      Needs RESEND_API_KEY. An address that is already a contact is left alone,
//      so nobody receives the series twice.
//   2. Mailchimp: the address is added to the FlipIQ audience (list keeping only;
//      Mailchimp sends nothing). Needs the three MAILCHIMP_* variables.

const WELCOME_EVENT = 'subscriber.created';
const ALLOWED_SOURCES = ['checklist_bar', 'pdf_download', 'upgrade_wall', 'capture_bar'];

async function startWelcomeSeries(email, source) {
  const key = process.env.RESEND_API_KEY;
  if (!key) return 'not_configured';
  const headers = { 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json' };

  // Already a contact → they have had (or are in) the series, or have unsubscribed.
  const existing = await fetch('https://api.resend.com/contacts/' + encodeURIComponent(email), { headers });
  if (existing.ok) return 'exists';
  if (existing.status !== 404) {
    // Anything other than "not found" (bad key, rate limit, outage): do not risk a duplicate send.
    console.error('Resend contact lookup failed:', existing.status);
    return 'failed';
  }

  const created = await fetch('https://api.resend.com/contacts', {
    method: 'POST',
    headers,
    body: JSON.stringify({ email, unsubscribed: false })
  });
  if (!created.ok) {
    console.error('Resend contact create failed:', created.status);
    return 'failed';
  }

  const sent = await fetch('https://api.resend.com/events/send', {
    method: 'POST',
    headers,
    body: JSON.stringify({ event: WELCOME_EVENT, email, payload: { source } })
  });
  if (!sent.ok) {
    console.error('Resend event send failed:', sent.status);
    return 'failed';
  }
  return 'started';
}

async function addToMailchimp(email, source) {
  const apiKey = process.env.MAILCHIMP_API_KEY;
  const audienceId = process.env.MAILCHIMP_AUDIENCE_ID;
  const server = process.env.MAILCHIMP_SERVER;
  if (!apiKey || !audienceId || !server) return 'not_configured';

  const response = await fetch(
    `https://${server}.api.mailchimp.com/3.0/lists/${audienceId}/members`,
    {
      method: 'POST',
      headers: {
        'Authorization': 'Basic ' + Buffer.from('anystring:' + apiKey).toString('base64'),
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        email_address: email,
        status: 'subscribed',
        tags: ['flipiq', source]
      })
    }
  );
  const data = await response.json().catch(() => ({}));
  // 200 = new subscriber, 400 with title "Member Exists" = already subscribed (both are fine)
  if (response.ok || data.title === 'Member Exists') return 'ok';
  console.error('Mailchimp error:', data && data.title);
  return 'failed';
}

module.exports = async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', 'https://reflipiq.com');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const body = req.body || {};
  const email = typeof body.email === 'string' ? body.email.toLowerCase().trim() : '';
  if (!/^[^\s@<>"',;]+@[^\s@<>"',;]+\.[^\s@<>"',;]+$/.test(email) || email.length > 254) {
    return res.status(400).json({ error: 'Valid email required' });
  }
  const source = ALLOWED_SOURCES.includes(body.source) ? body.source : 'unknown';

  const settle = (p) => p.catch((err) => { console.error('Subscribe error:', err.message); return 'failed'; });
  const [welcome, mailchimp] = await Promise.all([
    settle(startWelcomeSeries(email, source)),
    settle(addToMailchimp(email, source))
  ]);

  if (welcome === 'not_configured' && mailchimp === 'not_configured') {
    return res.status(500).json({ error: 'Email signup not configured' });
  }
  const ok = welcome === 'started' || welcome === 'exists' || mailchimp === 'ok';
  return res.status(200).json({ ok });
};

module.exports.startWelcomeSeries = startWelcomeSeries;
