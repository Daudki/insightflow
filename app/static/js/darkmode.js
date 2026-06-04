// Dark mode toggle functionality

document.addEventListener('DOMContentLoaded', function() {
    const toggle = document.getElementById('dark-toggle');
    if (!toggle) return;

    const html = document.documentElement;
    const stored = localStorage.getItem('darkMode');

    if (stored === 'true') {
        html.classList.add('dark');
        updateIcon(true);
        try { toggle.setAttribute('aria-pressed', 'true'); } catch(e) {}
    }

    toggle.addEventListener('click', function() {
        html.classList.toggle('dark');
        const isDark = html.classList.contains('dark');
        localStorage.setItem('darkMode', isDark);
        updateIcon(isDark);
        try { toggle.setAttribute('aria-pressed', isDark.toString()); } catch(e) {}
    });
    
    function updateIcon(isDark) {
        const icon = document.getElementById('dark-icon');
        const path = document.getElementById('dark-path');
        if (!icon || !path) return;
        if (isDark) {
            // show sun (light) icon
            path.setAttribute('d', 'M12 3v2m0 14v2m9-9h-2M5 12H3m15.364-6.364l-1.414 1.414M7.05 16.95l-1.414 1.414M16.95 16.95l1.414 1.414M6.343 6.343L4.929 4.929');
        } else {
            // show moon (dark) icon
            path.setAttribute('d', 'M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z');
        }
    }
});
