// Runs before the first paint so that the chosen theme does not flash.
try {
  const t = localStorage.getItem('theme');
  if (t === 'light' || t === 'dark') document.documentElement.dataset.theme = t;
} catch (e) { /* storage may be blocked */ }
