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
const form = document.querySelector('.catalog-filters');
const {q: search, category} = form.elements;
const clear = document.querySelector('#emptyQ');
if (results && (results.searchParams.get('q') || results.searchParams.get('category'))) {
  returnLink.href = results.href;
  returnLink.querySelector('span').textContent = 'К результатам';
  form.elements.q.value = results.searchParams.get('q') || '';
  const section = results.searchParams.get('category');
  category.value = section === 'assortment-overview' ? 'brands' : section || '';
  if (!category.value) category.value = '';
}
// Ссылка назад хранит исходную выдачу, а новый поиск учитывает только текущий раздел.
const currentSection = catalogMenu.selectGroup(category.value);
if (category.value !== currentSection) category.value = '';
try {
  if (results) sessionStorage.setItem(key + location.pathname, results.href);
  else sessionStorage.removeItem(key + location.pathname);
} catch {
  // При отключённом хранилище возврат из каталога продолжает работать.
}
function showSelection() {
  clear.hidden = !search.value;
  form.querySelector('.filter span').textContent = category.selectedOptions[0].textContent;
  form.classList.toggle('filtered', !!category.value);
}
showSelection();
search.addEventListener('input', showSelection);
clear.addEventListener('click', () => {search.value = ''; showSelection(); search.focus();});
category.addEventListener('change', () => form.requestSubmit());
form.addEventListener('submit', event => {
  event.preventDefault();
  const url = new URL(form.action);
  if (search.value.trim()) url.searchParams.set('q', search.value.trim());
  if (category.value) url.searchParams.set('category', category.value);
  location.assign(url.href);
});

const priceTable = document.getElementById('retail-prices');
let highlightedRow;
let highlightTimer;

function clearHighlight() {
  clearTimeout(highlightTimer);
  highlightedRow?.classList.remove('picked');
  highlightedRow = null;
}

function highlightRow(row) {
  clearHighlight();
  highlightedRow = row;
  row.classList.add('picked');
  highlightTimer = setTimeout(clearHighlight, 3000);
}

// На компьютере после первого движения в таблице работает обычное наведение.
// На сенсорном экране даём такую же краткую подсветку только после касания.
priceTable.addEventListener('pointermove', event => {
  if (highlightedRow && event.pointerType === 'mouse') clearHighlight();
});
document.addEventListener('pointerdown', clearHighlight);
priceTable.addEventListener('pointerup', event => {
  if (event.pointerType === 'mouse') return;
  const row = event.target.closest('.variants > div, .matrix tbody tr');
  if (row) highlightRow(row);
});
window.addEventListener('pagehide', clearHighlight);

function openSelection() {
  clearHighlight();
  const fragment = location.hash.slice(1);
  // Сохранённые ссылки на прежнюю общую таблицу масел.
  if (document.body.dataset.slug === 'oils-coolant-brake-fluid') {
    const params = new URLSearchParams(location.search);
    if (params.get('oil')) {
      const url = new URL(catalog.href);
      url.hash = '';
      params.set('q', params.get('oil'));
      params.delete('oil');
      url.search = params;
      location.replace(url.href);
      return;
    }
    const legacy = {'oil-motor': 'motor-oils', 'oil-gear': 'transmission-oils', 'oil-atf': 'transmission-oils'};
    if (Object.prototype.hasOwnProperty.call(legacy, fragment)) {
      location.replace(legacy[fragment] + '.html' + location.search + location.hash);
      return;
    }
  }
  const found = /^price-(\d+)$/.exec(fragment);
  if (!found) return;
  const cells = priceTable.querySelectorAll('[data-price-index="' + found[1] + '"]');
  const visible = [...cells].find(cell => cell.getClientRects().length);
  if (!visible) return;
  const row = visible.closest('tr') || visible;
  highlightRow(row);
  const rect = row.getBoundingClientRect();
  const top = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
  if (rect.top < top || rect.bottom > innerHeight - 80) {
    row.scrollIntoView({block: 'center'});
  }
}
window.addEventListener('hashchange', openSelection);
openSelection();
