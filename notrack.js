// Lets the site's owner keep their own visits out of Google Analytics.
// Open any page with ?notrack=1 once in a browser to switch analytics off for that browser;
// ?notrack=0 switches it back on. Must load before the Google tag.
(function () {
  try {
    var q = new URLSearchParams(location.search).get('notrack');
    if (q === '1') localStorage.setItem('flipiq_notrack', '1');
    if (q === '0') localStorage.removeItem('flipiq_notrack');
    var off = localStorage.getItem('flipiq_notrack') === '1';
    if (off) { window['ga-disable-G-7TY5V5RCS9'] = true; window.flipiqNoTrack = true; }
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
