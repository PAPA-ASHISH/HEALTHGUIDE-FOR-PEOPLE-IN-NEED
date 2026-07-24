/*  HealthGuide — Theme Switcher (Light / Dark mode) */

(function() {
  const savedTheme = localStorage.getItem('hg_theme');
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  const initialTheme = savedTheme || (prefersDark ? 'dark' : 'light');

  if (initialTheme === 'dark') {
    document.documentElement.setAttribute('data-theme', 'dark');
  } else {
    document.documentElement.setAttribute('data-theme', 'light');
  }

  window.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;

    function updateBtnText() {
      const current = document.documentElement.getAttribute('data-theme');
      btn.innerHTML = current === 'dark' ? '☀️ Light' : '🌙 Dark';
    }

    updateBtnText();

    btn.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme');
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('hg_theme', next);
      updateBtnText();
    });
  });
})();
