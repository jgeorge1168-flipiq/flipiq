// /api/account-status.js
// Vercel serverless function — tells a signed-in FlipIQ account whether it has Pro.
// POST with header "Authorization: Bearer <Supabase access token>"
//   → { pro: true, email, amount, currency } | { pro: false }
//
// The token is verified with Supabase (never trusted as-is). Pro is granted when the account's
// verified email, or a checkout email the user linked to the account, has an active subscription.

const stripe = require('stripe')(process.env.STRIPE_SECRET_KEY);
const { findActiveSubscription } = require('./_pro');

// Public values (the publishable key is designed to be shipped to browsers).
const SUPABASE_URL = process.env.SUPABASE_URL || 'https://xoijwwgtqxnwqpojyeip.supabase.co';
const SUPABASE_KEY = process.env.SUPABASE_PUBLISHABLE_KEY || 'sb_publishable_Ewi5-GbKvbxEmPP47KkqlQ_xUsj9V22';

module.exports = async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', 'https://reflipiq.com');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  res.setHeader('Cache-Control', 'no-store');

  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const auth = req.headers.authorization || '';
  const token = auth.startsWith('Bearer ') ? auth.slice(7).trim() : '';
  if (!token) return res.status(401).json({ error: 'Sign-in required' });

  if (!process.env.STRIPE_SECRET_KEY) {
    return res.status(500).json({ error: 'Stripe not configured' });
  }

  let user;
  try {
    const r = await fetch(SUPABASE_URL + '/auth/v1/user', {
      headers: { apikey: SUPABASE_KEY, Authorization: 'Bearer ' + token }
    });
    if (r.status === 401 || r.status === 403) return res.status(401).json({ error: 'Session expired' });
    if (!r.ok) return res.status(502).json({ error: 'Could not verify account' });
    user = await r.json();
  } catch (err) {
    console.error('Account verification error:', err.message);
    return res.status(502).json({ error: 'Could not verify account' });
  }
  if (!user || !user.id || !user.email) return res.status(401).json({ error: 'Session expired' });

  const linked = user.user_metadata && typeof user.user_metadata.stripe_email === 'string'
    ? user.user_metadata.stripe_email : null;

  try {
    const result = await findActiveSubscription(stripe, [user.email, linked]);
    if (!result.pro) return res.status(200).json({ pro: false });
    return res.status(200).json({ pro: true, email: result.email, amount: result.amount, currency: result.currency });
  } catch (err) {
    console.error('Stripe lookup error:', err.message);
    return res.status(500).json({ error: 'Could not verify subscription. Please try again.' });
  }
};
