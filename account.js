// FlipIQ accounts: sign-in, cloud-saved deals, and Pro tied to the account.
// Loaded by analyze.html after its main script. Everything here is additive: with accounts
// switched off (or if Supabase cannot be reached) the analyzer behaves exactly as before.
(function () {
  'use strict';

  var SUPABASE_URL = 'https://xoijwwgtqxnwqpojyeip.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_Ewi5-GbKvbxEmPP47KkqlQ_xUsj9V22'; // publishable key: safe in the browser
  var SUPABASE_SDK = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.js';

  var ACCOUNTS_LIVE  = true;  // live for everyone since 2026-11-29 (sign-in email sent via Resend)
  var GOOGLE_ENABLED = true;  // Google provider configured in Supabase on 2026-11-29

  var FLAG_KEY  = 'flipiq_accounts';
  var STATE_KEY = 'flipiq_sync_state';   // { user, synced: {dealId: updatedAt}, deletes: [dealId] }
  var NUDGE_KEY = 'flipiq_account_nudged';
  var VIA_KEY   = 'flipiq_pro_via_account';

  // ── Feature switch ──────────────────────────────────────────────────────────
  try {
    var qs = new URLSearchParams(window.location.search);
    if (qs.get('accounts') === '1' || qs.get('accounts') === '0') {
      if (qs.get('accounts') === '1') localStorage.setItem(FLAG_KEY, '1'); else localStorage.removeItem(FLAG_KEY);
      window.location.replace(window.location.pathname); // reload clean so the page starts normally
      return;
    }
  } catch (e) {}
  var enabled = ACCOUNTS_LIVE;
  try { enabled = enabled || localStorage.getItem(FLAG_KEY) === '1'; } catch (e) {}
  if (!enabled) return;

  var client = null;      // Supabase client
  var session = null;     // current session, or null when signed out
  var syncing = false;
  var syncQueued = false;
  var lastSyncError = null;
  var pendingEmail = '';   // address the latest sign-in email went to
  var byId = function (id) { return document.getElementById(id); };
  var toast = function (msg) { if (typeof window.showToast === 'function') window.showToast(msg); };

  // ── Local sync bookkeeping ──────────────────────────────────────────────────
  function readState() {
    try {
      var s = JSON.parse(localStorage.getItem(STATE_KEY) || 'null');
      if (s && typeof s === 'object') return { user: s.user || null, synced: s.synced || {}, deletes: s.deletes || [] };
    } catch (e) {}
    return { user: null, synced: {}, deletes: [] };
  }
  function writeState(s) { try { localStorage.setItem(STATE_KEY, JSON.stringify(s)); } catch (e) {} }

  function localDeals() { return typeof window.getSavedDeals === 'function' ? window.getSavedDeals() : []; }
  var writeLocalRaw = window.saveSavedDeals; // original writer (localStorage only)

  function fingerprint(deal) {
    var copy = {};
    Object.keys(deal).sort().forEach(function (k) { if (k !== 'updatedAt') copy[k] = deal[k]; });
    return JSON.stringify(copy);
  }

  // ── Every local save also goes to the account when signed in ────────────────
  window.saveSavedDeals = function (deals) {
    var before = {};
    localDeals().forEach(function (d) { before[String(d.id)] = d; });
    var now = Date.now();
    var changed = [];
    var keep = {};
    deals.forEach(function (d) {
      var id = String(d.id);
      keep[id] = true;
      var prev = before[id];
      if (!prev || fingerprint(prev) !== fingerprint(d)) { d.updatedAt = now; changed.push(d); }
      else if (!d.updatedAt) { d.updatedAt = prev.updatedAt || now; }
    });
    var removed = Object.keys(before).filter(function (id) { return !keep[id]; });

    writeLocalRaw(deals);

    var st = readState();
    removed.forEach(function (id) {
      // Remember deletions of deals the account already holds, so they are removed there too.
      if (st.synced[id] !== undefined && st.deletes.indexOf(id) === -1) st.deletes.push(id);
      delete st.synced[id];
    });
    writeState(st);

    if (session && (changed.length || removed.length)) requestSync();
  };

  // ── Two-way sync ────────────────────────────────────────────────────────────
  function requestSync() {
    if (!client || !session) return;
    if (syncing) { syncQueued = true; return; }
    syncNow();
  }

  function syncNow() {
    syncing = true;
    renderStatus();
    var userId = session.user.id;
    var st = readState();

    // A different person signed in on this browser: do not mix in the previous account's deals.
    if (st.user && st.user !== userId) {
      var mine = localDeals().filter(function (d) { return st.synced[String(d.id)] === undefined; });
      writeLocalRaw(mine);
      st = { user: userId, synced: {}, deletes: [] };
    }
    st.user = userId;

    var table = function () { return client.from('deals'); };
    var chain = Promise.resolve();

    // 1. Apply deletions made on this device.
    if (st.deletes.length) {
      var ids = st.deletes.slice();
      chain = chain.then(function () { return table().delete().in('client_id', ids); })
        .then(function (res) { if (res.error) throw res.error; st.deletes = []; });
    }

    // 2. Read what the account holds and merge.
    chain = chain.then(function () { return table().select('client_id,data'); })
      .then(function (res) {
        if (res.error) throw res.error;
        var remote = {};
        (res.data || []).forEach(function (row) { if (row && row.data) remote[String(row.client_id)] = row.data; });

        var local = localDeals();
        var merged = [];
        var uploads = [];
        var seen = {};

        local.forEach(function (d) {
          var id = String(d.id);
          seen[id] = true;
          var r = remote[id];
          if (r) {
            var lu = d.updatedAt || 0, ru = r.updatedAt || 0;
            if (ru > lu) { merged.push(r); }
            else { merged.push(d); if (lu > ru) uploads.push(d); }
          } else if (st.synced[id] !== undefined) {
            // Was in the account before and is gone now: deleted on another device.
          } else {
            if (!d.updatedAt) d.updatedAt = Date.now();
            merged.push(d); uploads.push(d);
          }
        });
        Object.keys(remote).forEach(function (id) { if (!seen[id]) merged.push(remote[id]); });

        // Newest first, the order the deals list already uses.
        merged.sort(function (a, b) { return (Number(b.id) || 0) - (Number(a.id) || 0); });

        if (!uploads.length) return merged;
        var rows = uploads.map(function (d) {
          return { client_id: String(d.id), name: String(d.name || 'Untitled deal').slice(0, 200), data: d, updated_at: new Date(d.updatedAt || Date.now()).toISOString() };
        });
        return table().upsert(rows, { onConflict: 'user_id,client_id' }).then(function (up) {
          if (up.error) throw up.error;
          return merged;
        });
      })
      .then(function (merged) {
        writeLocalRaw(merged);
        st.synced = {};
        merged.forEach(function (d) { st.synced[String(d.id)] = d.updatedAt || 0; });
        writeState(st);
        lastSyncError = null;
      });

    chain.catch(function (err) {
      lastSyncError = (err && err.message) || 'Sync failed';
      writeState(st); // keep pending deletions for the next attempt
      if (window.console) console.warn('FlipIQ sync:', lastSyncError);
    }).then(function () {
      syncing = false;
      renderStatus();
      if (typeof window.renderDealsList === 'function' && byId('deals-modal') && byId('deals-modal').classList.contains('open')) {
        try { window.renderDealsList(); } catch (e) {}
      }
      if (syncQueued) { syncQueued = false; requestSync(); }
    });
  }

  // ── Pro follows the account ─────────────────────────────────────────────────
  function refreshPro(allowLink) {
    if (!session) return;
    fetch('/api/account-status', { method: 'POST', headers: { 'Authorization': 'Bearer ' + session.access_token } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data || typeof data.pro !== 'boolean') return;
        var hadPro = localStorage.getItem('flipiq_pro') === '1';
        if (data.pro) {
          localStorage.setItem('flipiq_pro', '1');
          if (data.email) localStorage.setItem('flipiq_pro_email', data.email);
          localStorage.setItem('flipiq_pro_checked', String(Date.now()));
          if (!hadPro) localStorage.setItem(VIA_KEY, '1'); // Pro on this device came from the account
          localStorage.removeItem('flipiq_usage');
          if (!hadPro) toast('Pro unlocked on this device.');
        } else if (hadPro && allowLink) {
          // Pro was unlocked on this device with a different checkout email: attach it to the account.
          var proEmail = localStorage.getItem('flipiq_pro_email') || '';
          if (proEmail && proEmail.toLowerCase() !== String(session.user.email || '').toLowerCase()) {
            client.auth.updateUser({ data: { stripe_email: proEmail } }).then(function (res) {
              if (!res.error) refreshPro(false);
            });
            return;
          }
        }
        if (typeof window.updateUsageBadge === 'function') window.updateUsageBadge();
        if (typeof window.updateProUI === 'function') window.updateProUI();
        if (data.pro && typeof window.hideUpgradeWall === 'function') window.hideUpgradeWall();
      })
      .catch(function () {});
  }

  // Checkout opens with the account's email already filled in, so Pro lands on this account.
  function prefillCheckoutLinks() {
    if (!session || !session.user.email) return;
    document.querySelectorAll('a[href*="buy.stripe.com"]').forEach(function (a) {
      try {
        var url = new URL(a.href);
        url.searchParams.set('prefilled_email', session.user.email);
        a.href = url.toString();
      } catch (e) {}
    });
  }

  // ── Interface ───────────────────────────────────────────────────────────────
  function injectUI() {
    var css = document.createElement('style');
    css.textContent =
      '.nav-account-btn{font-size:13px;color:rgba(255,255,255,0.85);background:rgba(255,255,255,0.1);border:1px solid rgba(255,255,255,0.18);border-radius:8px;padding:6px 12px;margin-right:12px;cursor:pointer;font-family:Inter,sans-serif;display:inline-flex;align-items:center;gap:6px;max-width:210px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}' +
      '.nav-account-btn:hover{background:rgba(255,255,255,0.18);}' +
      '.account-banner{font-size:12.5px;border-radius:8px;padding:9px 12px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;gap:10px;}' +
      '.account-banner.out{background:#eff6ff;border:1px solid #bfdbfe;color:#1e40af;}' +
      '.account-banner.in{background:#ecfdf5;border:1px solid #a7f3d0;color:#047857;}' +
      '.account-banner.err{background:#fef2f2;border:1px solid #fecaca;color:#b91c1c;}' +
      '.account-banner button{background:none;border:none;color:inherit;font-weight:600;cursor:pointer;font-family:Inter,sans-serif;font-size:12.5px;text-decoration:underline;white-space:nowrap;}' +
      '.account-google{width:100%;height:42px;border:1px solid #e2e8f0;background:#fff;border-radius:8px;font-family:Inter,sans-serif;font-size:14px;font-weight:500;cursor:pointer;margin-bottom:12px;}' +
      '.account-or{text-align:center;font-size:12px;color:#94a3b8;margin:0 0 12px;}' +
      '@media(max-width:640px){.nav-account-btn{max-width:110px;margin-right:6px;padding:6px 8px;}}';
    document.head.appendChild(css);

    // Nav button, placed before "My Deals"
    var dealsBtn = document.querySelector('.nav-deals-btn');
    if (dealsBtn && !byId('nav-account-btn')) {
      var b = document.createElement('button');
      b.className = 'nav-account-btn'; b.id = 'nav-account-btn'; b.type = 'button';
      b.onclick = function () { session ? openAccountModal() : openAuthModal(); };
      dealsBtn.parentNode.insertBefore(b, dealsBtn);
    }

    var wrap = document.createElement('div');
    wrap.innerHTML =
      '<div class="modal-backdrop" id="auth-modal">' +
        '<div class="modal">' +
          '<button class="modal-close" id="auth-close" aria-label="Close">&times;</button>' +
          '<div class="modal-icon" style="background:#eff6ff;"><i class="ti ti-user-circle" style="color:#2563eb;"></i></div>' +
          '<h2 id="auth-title">Sign in to FlipIQ</h2>' +
          '<p id="auth-desc">Your saved deals are backed up and available on every device. No password needed.</p>' +
          '<div id="auth-form">' +
            (GOOGLE_ENABLED ? '<button class="account-google" id="auth-google" type="button"><svg width="18" height="18" viewBox="0 0 48 48" style="vertical-align:-3px;margin-right:8px;" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.2C12.4 13.6 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.5 24.6c0-1.6-.1-3.100-.4-4.600H24v9.100h12.700c-.6 3-2.300 5.500-4.800 7.200l7.700 6c4.500-4.200 6.900-10.300 6.900-17.700z"/><path fill="#FBBC05" d="M10.500 28.600c-.5-1.500-.8-3-.8-4.600s.3-3.100.8-4.600l-7.900-6.200C.9 16.500 0 20.100 0 24s.9 7.500 2.600 10.800l7.900-6.200z"/><path fill="#34A853" d="M24 48c6.500 0 11.900-2.100 15.900-5.800l-7.700-6c-2.200 1.500-4.900 2.300-8.200 2.300-6.300 0-11.600-4.100-13.500-9.900l-7.900 6.200C6.500 42.600 14.600 48 24 48z"/></svg>Continue with Google</button><p class="account-or">or</p>' : '') +
            '<input class="modal-input" type="email" id="auth-email" placeholder="you@email.com" autocomplete="email" />' +
            '<button class="modal-submit" id="auth-submit" type="button"><i class="ti ti-mail"></i> Email me a sign-in link</button>' +
            '<div id="auth-error" style="display:none;font-size:13px;color:#dc2626;text-align:center;margin-top:8px;"></div>' +
          '</div>' +
          '<div class="modal-success" id="auth-sent" style="display:none;">' +
            '<i class="ti ti-mail-check"></i><h3>Check your inbox</h3>' +
            '<p id="auth-sent-text"></p>' +
            '<p style="font-size:13px;color:#64748b;margin:14px 0 8px;">Reading the email on another device? Enter the code from it here:</p>' +
            '<input class="modal-input" type="text" id="auth-code" inputmode="numeric" autocomplete="one-time-code" maxlength="10" placeholder="Sign-in code" style="text-align:center;letter-spacing:4px;font-weight:600;" />' +
            '<button class="modal-submit" id="auth-code-submit" type="button"><i class="ti ti-login"></i> Sign in with code</button>' +
            '<div id="auth-code-error" style="display:none;font-size:13px;color:#dc2626;text-align:center;margin-top:8px;"></div>' +
            '<button class="restore-link" id="auth-resend" type="button" style="margin-top:10px;">Use a different email</button>' +
          '</div>' +
          '<p style="text-align:center;font-size:11px;color:#94a3b8;margin-top:12px;">By signing in you agree to our <a href="/terms" target="_blank" style="color:#2563eb;">Terms</a> and <a href="/privacy" target="_blank" style="color:#2563eb;">Privacy Policy</a>.</p>' +
        '</div>' +
      '</div>' +
      '<div class="modal-backdrop" id="account-modal">' +
        '<div class="modal">' +
          '<button class="modal-close" id="account-close" aria-label="Close">&times;</button>' +
          '<div class="modal-icon" style="background:#ecfdf5;"><i class="ti ti-user-check" style="color:#059669;"></i></div>' +
          '<h2>Your account</h2>' +
          '<p id="account-email" style="font-weight:600;color:#0f172a;margin-bottom:4px;"></p>' +
          '<p id="account-plan" style="margin-bottom:4px;"></p>' +
          '<p id="account-sync" style="font-size:13px;margin-bottom:16px;"></p>' +
          '<button class="modal-submit" id="account-deals" type="button"><i class="ti ti-folders"></i> Open my deals</button>' +
          '<button class="restore-link" id="account-signout" type="button" style="margin-top:14px;">Sign out</button>' +
        '</div>' +
      '</div>';
    while (wrap.firstChild) document.body.appendChild(wrap.firstChild);

    byId('auth-modal').addEventListener('click', function (e) { if (e.target === this) closeAuthModal(); });
    byId('account-modal').addEventListener('click', function (e) { if (e.target === this) closeAccountModal(); });
    byId('auth-close').onclick = closeAuthModal;
    byId('account-close').onclick = closeAccountModal;
    byId('auth-submit').onclick = sendLink;
    byId('auth-code-submit').onclick = verifyCode;
    byId('auth-code').addEventListener('keydown', function (e) { if (e.key === 'Enter') verifyCode(); });
    byId('auth-resend').onclick = function () { openAuthModal({ email: '' }); };
    byId('auth-email').addEventListener('keydown', function (e) { if (e.key === 'Enter') sendLink(); });
    if (byId('auth-google')) byId('auth-google').onclick = signInWithGoogle;
    byId('account-deals').onclick = function () { closeAccountModal(); if (typeof window.openDealsModal === 'function') window.openDealsModal(); };
    byId('account-signout').onclick = signOut;

    // Banner at the top of the saved-deals list
    var tabs = byId('pipeline-tabs');
    if (tabs && !byId('account-banner')) {
      var banner = document.createElement('div');
      banner.id = 'account-banner';
      tabs.parentNode.insertBefore(banner, tabs);
    }

    // Offer an account right after someone becomes Pro
    var welcome = byId('welcome-modal');
    if (welcome && !byId('welcome-account-btn')) {
      var inner = welcome.querySelector('.modal');
      var wb = document.createElement('button');
      wb.id = 'welcome-account-btn'; wb.type = 'button'; wb.className = 'restore-link';
      wb.innerHTML = '<i class="ti ti-user-plus"></i> Set up your account so Pro and your deals follow you to any device →';
      wb.onclick = function () {
        if (typeof window.closeWelcomeModal === 'function') window.closeWelcomeModal();
        var e = ''; try { e = localStorage.getItem('flipiq_pro_email') || ''; } catch (x) {}
        openAuthModal({ email: e, title: 'Set up your FlipIQ account', desc: 'Sign in with the email you used at checkout and Pro unlocks automatically on every device.' });
      };
      if (inner) inner.appendChild(wb);
    }
    renderStatus();
  }

  function openAuthModal(opts) {
    opts = opts || {};
    byId('auth-title').textContent = opts.title || 'Sign in to FlipIQ';
    byId('auth-desc').textContent = opts.desc || 'Your saved deals are backed up and available on every device. No password needed.';
    byId('auth-form').style.display = '';
    byId('auth-sent').style.display = 'none';
    byId('auth-error').style.display = 'none';
    byId('auth-code-error').style.display = 'none';
    byId('auth-code').value = '';
    byId('auth-email').value = opts.email || '';
    byId('auth-modal').classList.add('open');
    setTimeout(function () { byId('auth-email').focus(); }, 100);
  }
  function closeAuthModal() { byId('auth-modal').classList.remove('open'); }
  function openAccountModal() { renderStatus(); byId('account-modal').classList.add('open'); }
  function closeAccountModal() { byId('account-modal').classList.remove('open'); }
  window.openFlipiqSignIn = openAuthModal;

  function authError(msg) {
    var e = byId('auth-error'); e.textContent = msg; e.style.display = 'block';
  }

  function redirectUrl() { return window.location.origin + '/analyze'; }

  function sendLink() {
    var email = (byId('auth-email').value || '').trim();
    if (!email || email.indexOf('@') < 1) { authError('Please enter a valid email address.'); return; }
    if (!client) { authError('Sign-in is unavailable right now. Please try again in a moment.'); return; }
    var btn = byId('auth-submit');
    btn.disabled = true; btn.innerHTML = '<i class="ti ti-loader-2"></i> Sending…';
    byId('auth-error').style.display = 'none';
    client.auth.signInWithOtp({ email: email, options: { emailRedirectTo: redirectUrl() } }).then(function (res) {
      btn.disabled = false; btn.innerHTML = '<i class="ti ti-mail"></i> Email me a sign-in link';
      if (res.error) {
        var m = res.error.message || '';
        authError(/rate|limit|seconds/i.test(m) ? 'Too many requests — please wait a minute and try again.' : 'We could not send the link. Please check the address and try again.');
        return;
      }
      byId('auth-form').style.display = 'none';
      byId('auth-sent').style.display = 'block';
      pendingEmail = email;
      byId('auth-sent-text').textContent = 'We sent a sign-in link to ' + email + '. Click it on this device and you are in.';
      if (typeof gtag !== 'undefined') gtag('event', 'account_link_sent', { event_category: 'account' });
    }).catch(function () {
      btn.disabled = false; btn.innerHTML = '<i class="ti ti-mail"></i> Email me a sign-in link';
      authError('Network error — please try again.');
    });
  }

  // The email also carries a short code, for people who read it on a different device.
  function verifyCode() {
    var code = (byId('auth-code').value || '').replace(/\s+/g, '');
    var err = byId('auth-code-error');
    if (!/^\d{6,10}$/.test(code)) { err.textContent = 'Enter the numeric code from the email.'; err.style.display = 'block'; return; }
    if (!client || !pendingEmail) return;
    var btn = byId('auth-code-submit');
    btn.disabled = true; btn.innerHTML = '<i class="ti ti-loader-2"></i> Checking…';
    err.style.display = 'none';
    client.auth.verifyOtp({ email: pendingEmail, token: code, type: 'email' }).then(function (res) {
      // A brand-new account's first code can be issued as a sign-up confirmation; accept that too.
      if (res.error) return client.auth.verifyOtp({ email: pendingEmail, token: code, type: 'signup' });
      return res;
    }).then(function (res) {
      btn.disabled = false; btn.innerHTML = '<i class="ti ti-login"></i> Sign in with code';
      if (res.error) { err.textContent = 'That code did not work. Check it, or request a new email.'; err.style.display = 'block'; }
      // On success Supabase reports the new session and the modal closes itself.
    }).catch(function () {
      btn.disabled = false; btn.innerHTML = '<i class="ti ti-login"></i> Sign in with code';
      err.textContent = 'Network error — please try again.'; err.style.display = 'block';
    });
  }

  function signInWithGoogle() {
    if (!client) return;
    client.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: redirectUrl() } });
  }

  function signOut() {
    if (!client) return;
    var st = readState();
    client.auth.signOut().then(function () {
      // Deals that live in the account leave this browser; unsynced ones stay.
      var keep = localDeals().filter(function (d) { return st.synced[String(d.id)] === undefined; });
      writeLocalRaw(keep);
      writeState({ user: null, synced: {}, deletes: [] });
      // Pro that arrived with the account leaves with it (matters on a shared computer).
      try {
        if (localStorage.getItem(VIA_KEY) === '1') {
          ['flipiq_pro', 'flipiq_pro_email', 'flipiq_pro_checked', VIA_KEY].forEach(function (k) { localStorage.removeItem(k); });
        }
      } catch (e) {}
      if (typeof window.updateUsageBadge === 'function') window.updateUsageBadge();
      if (typeof window.updateProUI === 'function') window.updateProUI();
      closeAccountModal();
      toast('Signed out. Your deals are safe in your account.');
    });
  }

  function renderStatus() {
    var btn = byId('nav-account-btn');
    if (btn) {
      btn.innerHTML = session
        ? '<i class="ti ti-user-check"></i> ' + escapeHtml(String(session.user.email || 'Account').split('@')[0])
        : '<i class="ti ti-user-circle"></i> Sign in';
      btn.title = session ? 'Signed in as ' + (session.user.email || '') : 'Sign in to back up your deals';
    }
    var banner = byId('account-banner');
    if (banner) {
      if (!session) {
        banner.className = 'account-banner out';
        banner.innerHTML = '<span><i class="ti ti-cloud-off"></i> Deals are saved in this browser only.</span><button type="button" id="account-banner-btn">Sign in to back them up</button>';
        byId('account-banner-btn').onclick = function () { if (typeof window.closeDealsModal === 'function') window.closeDealsModal(); openAuthModal(); };
      } else if (lastSyncError) {
        banner.className = 'account-banner err';
        banner.innerHTML = '<span><i class="ti ti-alert-triangle"></i> Could not reach your account. Changes are kept on this device.</span><button type="button" id="account-banner-btn">Retry</button>';
        byId('account-banner-btn').onclick = requestSync;
      } else {
        banner.className = 'account-banner in';
        banner.innerHTML = '<span><i class="ti ti-cloud-check"></i> ' + (syncing ? 'Syncing…' : 'Backed up to ' + escapeHtml(session.user.email || 'your account')) + '</span>';
      }
    }
    if (byId('account-email') && session) {
      byId('account-email').textContent = session.user.email || '';
      var pro = false; try { pro = localStorage.getItem('flipiq_pro') === '1'; } catch (e) {}
      byId('account-plan').textContent = pro ? 'Plan: FlipIQ Pro' : 'Plan: Free';
      var n = localDeals().length;
      byId('account-sync').textContent = lastSyncError ? 'Sync problem: changes are kept on this device and will retry.'
        : (syncing ? 'Syncing your deals…' : n + ' saved deal' + (n === 1 ? '' : 's') + ' backed up.');
      byId('account-sync').style.color = lastSyncError ? '#b91c1c' : '#047857';
    }
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]; });
  }

  // After the first deal a signed-out visitor saves, offer once to back it up.
  var origConfirmSave = window.confirmSaveDeal;
  if (typeof origConfirmSave === 'function') {
    window.confirmSaveDeal = function () {
      var before = localDeals().length;
      origConfirmSave.apply(this, arguments);
      if (session || localDeals().length <= before) return;
      var nudged = false; try { nudged = localStorage.getItem(NUDGE_KEY) === '1'; } catch (e) {}
      if (nudged) return;
      try { localStorage.setItem(NUDGE_KEY, '1'); } catch (e) {}
      setTimeout(function () {
        openAuthModal({ title: 'Deal saved. Want it backed up?', desc: 'Right now this deal lives only in this browser. Sign in and it is safe in your account and available on any device.' });
      }, 900);
    };
  }

  // Keep the banner current whenever the deals list is drawn.
  var origRenderDeals = window.renderDealsList;
  if (typeof origRenderDeals === 'function') {
    window.renderDealsList = function () { var r = origRenderDeals.apply(this, arguments); renderStatus(); return r; };
  }

  // ── Start ───────────────────────────────────────────────────────────────────
  function onSession(newSession, event) {
    var was = session && session.user && session.user.id;
    session = newSession || null;
    var now = session && session.user && session.user.id;
    renderStatus();
    if (now && now !== was) {
      closeAuthModal();
      if (event === 'SIGNED_IN') toast('Signed in as ' + (session.user.email || 'your account'));
      if (typeof gtag !== 'undefined' && event === 'SIGNED_IN') gtag('event', 'login', { method: 'flipiq_account' });
      requestSync();
      refreshPro(true);
      prefillCheckoutLinks();
    }
  }

  function start() {
    injectUI();
    var s = document.createElement('script');
    s.src = SUPABASE_SDK; s.async = true;
    s.onload = function () {
      if (!window.supabase || !window.supabase.createClient) return;
      client = window.supabase.createClient(SUPABASE_URL, SUPABASE_KEY, {
        auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true }
      });
      client.auth.onAuthStateChange(function (event, sess) {
        // Defer: Supabase asks that no other client calls run inside this callback.
        setTimeout(function () { onSession(sess, event); }, 0);
      });
      client.auth.getSession().then(function (res) { onSession(res && res.data ? res.data.session : null, 'INITIAL'); });
      // Pick up changes made on another device when the tab comes back into view.
      document.addEventListener('visibilitychange', function () { if (!document.hidden && session) requestSync(); });
    };
    document.head.appendChild(s);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
