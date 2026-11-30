// api/_pro.js — shared helper (the leading underscore keeps Vercel from exposing it as a route).
// Looks up whether any of the given email addresses has an active FlipIQ Pro subscription.

async function findActiveSubscription(stripe, emails) {
  const seen = new Set();
  for (const raw of emails) {
    const email = String(raw || '').toLowerCase().trim();
    if (!email || !email.includes('@') || seen.has(email)) continue;
    seen.add(email);

    const customers = await stripe.customers.list({ email, limit: 5 });
    for (const customer of customers.data) {
      const subs = await stripe.subscriptions.list({ customer: customer.id, status: 'active', limit: 10 });
      if (subs.data.length > 0) {
        const item = subs.data[0].items && subs.data[0].items.data[0];
        const price = item && item.price;
        return {
          pro: true,
          email,
          amount: price && typeof price.unit_amount === 'number' ? price.unit_amount / 100 : null,
          currency: (price && price.currency) || 'usd'
        };
      }
    }
  }
  return { pro: false };
}

module.exports = { findActiveSubscription };
