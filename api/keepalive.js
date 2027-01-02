// Daily keep-alive for the Supabase project.
// Supabase pauses free-plan projects that see almost no database activity for a week, which takes
// account sign-in and cloud-saved deals offline (this happened in December 2026). Vercel calls this
// endpoint once a day (see "crons" in vercel.json); it runs one tiny read against the deals table.
// It uses the same publishable key the browser uses, can read no one's deals, and changes nothing.

const SUPABASE_URL = 'https://xoijwwgtqxnwqpojyeip.supabase.co';
const SUPABASE_KEY = 'sb_publishable_Ewi5-GbKvbxEmPP47KkqlQ_xUsj9V22'; // publishable key: safe to ship

async function ping(fetchImpl) {
  const f = fetchImpl || fetch;
  const started = Date.now();
  try {
    const r = await f(SUPABASE_URL + '/rest/v1/deals?select=id&limit=1', {
      headers: { apikey: SUPABASE_KEY, Authorization: 'Bearer ' + SUPABASE_KEY },
    });
    // The table only lets signed-in users read their own rows, so the anonymous key gets a
    // "permission denied" answer (HTTP 401, Postgres code 42501). That answer comes from the
    // database itself, so it still counts as activity and proves the project is running.
    // A paused or broken project answers with a 5xx status or not at all.
    return { ok: r.status < 500, status: r.status, ms: Date.now() - started };
  } catch (e) {
    return { ok: false, status: 0, ms: Date.now() - started, error: 'unreachable' };
  }
}

module.exports = async function handler(req, res) {
  if (req.method !== 'GET') { res.status(405).json({ error: 'GET only' }); return; }
  const result = await ping();
  res.setHeader('Cache-Control', 'no-store');
  // 200 when the database answered; 503 otherwise, so a paused project shows up as a failed cron run.
  res.status(result.ok ? 200 : 503).json({ database: result.ok ? 'awake' : 'not responding', status: result.status, ms: result.ms, at: new Date().toISOString() });
};
module.exports.ping = ping;
