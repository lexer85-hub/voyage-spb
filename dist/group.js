// При переходах по смежным группам сохраняем исходный список этой вкладки.
const returnLink = document.querySelector('[data-catalog-return]');
const catalog = new URL(returnLink.href);
const key = 'voyazh-catalog-return:';

function resultsUrl() {
  if (!document.referrer) return null;
  const from = new URL(document.referrer);
  if (from.origin !== location.origin) return null;

  if (from.pathname === catalog.pathname) {
    from.hash = catalog.hash;
    return from;
  }
  try {
    const saved = sessionStorage.getItem(key + from.pathname);
    if (!saved) return null;
    const url = new URL(saved);
    return url.origin === catalog.origin && url.pathname === catalog.pathname ? url : null;
  } catch {
    return null;
  }
}

const results = resultsUrl();
if (results && (results.searchParams.get('q') || results.searchParams.get('category'))) {
  returnLink.href = results.href;
  returnLink.textContent = 'К результатам';
  const form = document.querySelector('.catalog-filters');
  form.elements.q.value = results.searchParams.get('q') || '';
  form.elements.category.value = results.searchParams.get('category') || '';
}
try {
  if (results) sessionStorage.setItem(key + location.pathname, results.href);
  else sessionStorage.removeItem(key + location.pathname);
} catch {
  // При отключённом хранилище возврат из каталога продолжает работать.
}
