// Dark mode toggle functionality

document.addEventListener('DOMContentLoaded', function() {
    const toggle = document.getElementById('dark-toggle');
    if (!toggle) return;

    const html = document.documentElement;
    const stored = localStorage.getItem('darkMode');

    if (stored === 'true') {
        html.classList.add('dark');
    }

    toggle.addEventListener('click', function() {
        html.classList.toggle('dark');
        localStorage.setItem('darkMode', html.classList.contains('dark'));
    });
});
