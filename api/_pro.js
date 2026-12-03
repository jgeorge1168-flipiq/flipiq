// api/_pro.js — shared helper (the leading underscore keeps Vercel from exposing it as a route).
// Looks up whether any of the given email addresses has an active (or trialing) FlipIQ Pro subscription.

async function findActiveSubscription(stripe, emails) {
  const seen = new Set();
  for (const raw of emails) {
    const email = String(raw || '').toLowerCase().trim();
    if (!email || !email.includes('@') || seen.has(email)) continue;
    seen.add(email);

    const customers = await stripe.customers.list({ email, limit: 5 });
    for (const customer of customers.data) {
      // A subscription in its free trial counts as Pro; one that is past due, unpaid or cancelled does not.
      const all = await stripe.subscriptions.list({ customer: customer.id, status: 'all', limit: 20 });
      const live = all.data.filter((s) => s.status === 'active' || s.status === 'trialing');
      if (live.length > 0) {
        const sub = live.find((s) => s.status === 'active') || live[0];
        const item = sub.items && sub.items.data[0];
        const price = item && item.price;
        return {
          pro: true,
          trial: sub.status === 'trialing',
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
