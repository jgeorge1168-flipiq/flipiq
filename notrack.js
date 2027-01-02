// Keeps two kinds of visit out of Google Analytics: the site owner's own, and automated browsers.
// Open any page with ?notrack=1 once in a browser to switch analytics off for that browser;
// ?notrack=0 switches it back on. Must load before the Google tag.
(function () {
  try {
    var q = new URLSearchParams(location.search).get('notrack');
    if (q === '1') localStorage.setItem('flipiq_notrack', '1');
    if (q === '0') localStorage.removeItem('flipiq_notrack');
    var off = localStorage.getItem('flipiq_notrack') === '1';
    // Automated browsers (scrapers, monitors, test tools) are not visitors: keep them out too.
    var bot = navigator.webdriver === true ||
      /bot\b|crawl|spider|slurp|headless|lighthouse|pagespeed|gtmetrix|pingdom|uptime|monitor|scrap|python-requests|curl\/|wget\//i.test(navigator.userAgent || '');
    if (bot) window.flipiqBot = true;
    if (off || bot) { window['ga-disable-G-7TY5V5RCS9'] = true; }
    if (off) { window.flipiqNoTrack = true; }
    if (q === '1' || q === '0') {
      document.addEventListener('DOMContentLoaded', function () {
        var d = document.createElement('div');
        d.id = 'notrack-note';
        d.textContent = off ? 'Analytics is off for this browser. Your visits are not counted.' : 'Analytics is back on for this browser.';
        d.style.cssText = 'position:fixed;left:16px;bottom:16px;z-index:9999;background:#0f172a;color:#fff;font:600 14px Inter,system-ui,sans-serif;padding:12px 16px;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.25);max-width:calc(100vw - 32px)';
        document.body.appendChild(d);
        setTimeout(function () { d.remove(); }, 8000);
      });
    }
  } catch (e) {}
})();
