// api/review.js
// Vercel serverless function — receives a review a visitor chose to leave after
// downloading a report or deal memo, and emails it to FlipIQ support.
// POST { rating: 1-5, comment?, kind?: "report"|"memo", plan?: "pro"|"free",
//        allowQuote?: boolean, name?, location? } → { ok: true|false }
//
// The review is only ever emailed to the fixed support address below, so this
// endpoint cannot be used to send mail to anyone else. Nothing is published:
// a review appears on the site only if someone adds it by hand, and only when
// the visitor ticked the box allowing FlipIQ to quote it.
// Needs RESEND_API_KEY (the same key the welcome series uses).

const TO = 'support@reflipiq.com';
const FROM = 'FlipIQ <support@reflipiq.com>';

// Plain text only: drop control characters (keeping line breaks in comments), trim, cap length.
function clean(value, max, keepNewlines) {
  if (typeof value !== 'string') return '';
  const stripped = keepNewlines
    ? value.replace(/[\u0000-\u0009\u000B-\u001F\u007F]/g, ' ')
    : value.replace(/[\u0000-\u001F\u007F]/g, ' ');
  return stripped.trim().slice(0, max);
}

module.exports = async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', 'https://reflipiq.com');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const body = req.body && typeof req.body === 'object' ? req.body : {};

  // Hidden field no person fills in. Answer as if it worked and send nothing.
  if (body.website) return res.status(200).json({ ok: true });

  const rating = Number(body.rating);
  if (!Number.isInteger(rating) || rating < 1 || rating > 5) {
    return res.status(400).json({ error: 'Rating from 1 to 5 required' });
  }
  const kind = body.kind === 'memo' ? 'deal memo' : 'report';
  const plan = body.plan === 'pro' ? 'Pro' : 'Free';
  const comment = clean(body.comment, 1000, true);
  const allowQuote = body.allowQuote === true;
  // A name and place are kept only when the visitor agreed to be quoted.
  const name = allowQuote ? clean(body.name, 60) : '';
  const location = allowQuote ? clean(body.location, 80) : '';

  const key = process.env.RESEND_API_KEY;
  if (!key) return res.status(500).json({ error: 'Reviews not configured' });

  const lines = [
    'Rating: ' + rating + ' out of 5',
    'After downloading: ' + kind,
    'Plan: ' + plan,
    '',
    'Comment:',
    comment || '(none)',
    '',
    'May FlipIQ quote this on its website? ' + (allowQuote ? 'YES' : 'No'),
  ];
  if (allowQuote) {
    lines.push('Name to show: ' + (name || '(not given)'));
    lines.push('Location to show: ' + (location || '(not given)'));
  }
  lines.push('', 'Sent from the review prompt in the FlipIQ analyzer.');

  try {
    const sent = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: { 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        from: FROM,
        to: [TO],
        subject: 'FlipIQ review: ' + rating + '/5 after a ' + kind + ' download',
        text: lines.join('\n')
      })
    });
    if (!sent.ok) {
      console.error('Review email failed:', sent.status);
      return res.status(502).json({ ok: false });
    }
    return res.status(200).json({ ok: true });
  } catch (err) {
    console.error('Review email error:', err.message);
    return res.status(502).json({ ok: false });
  }
};
