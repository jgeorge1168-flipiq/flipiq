// /api/verify-session.js
// Vercel serverless function — confirms a Stripe Checkout session was paid before the
// browser unlocks Pro. Stripe redirects buyers to /analyze?session_id={CHECKOUT_SESSION_ID}.
// POST { session_id: "cs_..." } → { pro: true, trial, email, amount, currency } | { pro: false }
// A checkout that starts a free trial has payment_status "no_payment_required" and a trialing subscription.

const stripe = require('stripe')(process.env.STRIPE_SECRET_KEY);

module.exports = async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', 'https://reflipiq.com');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const { session_id } = req.body || {};
  if (!session_id || typeof session_id !== 'string' || !/^cs_[A-Za-z0-9_]+$/.test(session_id)) {
    return res.status(400).json({ error: 'Valid session_id required' });
  }

  if (!process.env.STRIPE_SECRET_KEY) {
    return res.status(500).json({ error: 'Stripe not configured' });
  }

  try {
    const session = await stripe.checkout.sessions.retrieve(session_id, { expand: ['subscription'] });

    const paid = session.status === 'complete' &&
      (session.payment_status === 'paid' || session.payment_status === 'no_payment_required');
    const sub = session.subscription;
    const subActive = sub && typeof sub === 'object' && (sub.status === 'active' || sub.status === 'trialing');

    if (session.mode !== 'subscription' || !paid || !subActive) {
      return res.status(200).json({ pro: false });
    }

    return res.status(200).json({
      pro: true,
      trial: sub.status === 'trialing',
      email: (session.customer_details && session.customer_details.email) || session.customer_email || null,
      amount: typeof session.amount_total === 'number' ? session.amount_total / 100 : null,
      currency: session.currency || 'usd'
    });
  } catch (err) {
    console.error('Session verification error:', err.message);
    // An unknown or malformed session is simply "not Pro"; anything else is a server problem.
    if (err && err.type === 'StripeInvalidRequestError') return res.status(200).json({ pro: false });
    return res.status(500).json({ error: 'Could not verify checkout. Please try again.' });
  }
};
