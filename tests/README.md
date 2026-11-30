# Site tests

Browser tests that run against a local copy of the site (no network, payments simulated).

    pip install playwright
    python3 tests/test_core.py .      # analyzer math, free-analysis counter, Pro unlock
    python3 tests/test_handoff.py .   # calculators -> analyzer, shared links, 0% inputs

Both expect Google Chrome at /usr/bin/google-chrome; edit `executable_path` if yours differs.

    python3 tests/test_accounts.py .  # sign-in, deal sync across devices, Pro via account (Supabase simulated)

## Accounts

Accounts are built but switched off for the public. To try them on any browser, open
`/analyze?accounts=1` (and `/analyze?accounts=0` to switch back). To launch for everyone,
set `ACCOUNTS_LIVE = true` in `account.js` once sign-in email delivery is configured in Supabase.
