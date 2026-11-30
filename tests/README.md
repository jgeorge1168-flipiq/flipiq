# Site tests

Browser tests that run against a local copy of the site (no network, payments simulated).

    pip install playwright
    python3 tests/test_core.py .      # analyzer math, free-analysis counter, Pro unlock
    python3 tests/test_handoff.py .   # calculators -> analyzer, shared links, 0% inputs

Both expect Google Chrome at /usr/bin/google-chrome; edit `executable_path` if yours differs.

    python3 tests/test_accounts.py .  # sign-in, deal sync across devices, Pro via account (Supabase simulated)

## Accounts

Accounts are live for every visitor (`ACCOUNTS_LIVE = true` in `account.js`). Sign-in emails are
sent by Supabase Auth through Resend from support@reflipiq.com. To hide accounts again, set
`ACCOUNTS_LIVE = false`; a single browser can still opt in with `/analyze?accounts=1`.

    node tests/test_subscribe.js      # email signup -> welcome series (Resend and Mailchimp simulated)

## Welcome emails

`api/subscribe.js` adds each new signup as a Resend contact and sends the `subscriber.created`
event, which starts the welcome series built in Resend -> Automations. It needs `RESEND_API_KEY`
in Vercel; without it the function only adds the address to Mailchimp, as before.
