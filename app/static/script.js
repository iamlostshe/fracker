(function() {
    var s = document.currentScript;
    if (!s) return;

    var src = s.src;
    var base = src.substring(0, src.lastIndexOf('/'));

    var id = s.getAttribute('data-website-id');
    if (!id) return;

    var p = new URLSearchParams(window.location.search);
    var r = p.get('r') || '';
    var data = new URLSearchParams({
        website_id: id,
        referrer: r,
        referrer_url: document.referrer || '',
        page_url: window.location.href,
        screen: screen.width + 'x' + screen.height,
        lang: navigator.language || '',
        tz: Intl.DateTimeFormat().resolvedOptions().timeZone || ''
    });

    fetch(base + '/api/track?' + data.toString(), { method: 'POST', keepalive: true });
})();
