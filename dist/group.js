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
  if (category.value === 'maintenance' && ['motor-oils', 'transmission-oils'].includes(document.body.dataset.slug)) {
    const parentLink = document.querySelector('[data-section]');
    parentLink.textContent = category.selectedOptions[0].textContent;
    parentLink.search = '?category=maintenance';
  }
}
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

// Обе раскладки используют те же индексы прайса. Пустая ячейка не может стать выбором.
const matrix = document.querySelector('.matrix');
const choices = [...document.querySelectorAll('[data-choose]')];
const sizes = [...document.querySelectorAll('thead [data-mass]')];
function selectCoolant(target) {
  const [, weight] = target.dataset.choose.split('|');
  const column = sizes.findIndex(s => s.dataset.mass === weight) + 1;
  for (const tr of matrix.rows) {
    for (const cell of tr.cells) cell.classList.toggle('marked', cell.cellIndex === column);
    tr.classList.toggle('chosen', tr === target.closest('tr'));
  }
  for (const button of choices) button.setAttribute('aria-pressed', String(button === target));
  for (const button of document.querySelectorAll('[data-mass]')) {
    button.setAttribute('aria-pressed', String(button.dataset.mass === weight));
  }
  for (const panel of document.querySelectorAll('[data-weight]')) {
    panel.hidden = panel.dataset.weight !== weight;
    for (const row of panel.children) row.classList.toggle('picked', row.dataset.priceIndex === target.dataset.priceIndex);
  }
}

if (choices.length) {
  selectCoolant(choices.find(b => b.getAttribute('aria-pressed') === 'true') || choices[0]);
  for (const button of choices) button.addEventListener('click', () => selectCoolant(button));
  for (const button of document.querySelectorAll('[data-mass]')) {
    button.addEventListener('click', () => {
      const col = sizes.findIndex(s => s.dataset.mass === button.dataset.mass) + 1;
      const selected = matrix.querySelector('.chosen').cells[col].querySelector('button');
      selectCoolant(selected || choices.find(b => b.parentElement.cellIndex === col));
    });
  }
}

function openSelection() {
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
  const rows = [...document.querySelectorAll('[data-price-index="' + found[1] + '"]')];
  if (!rows.length) return;
  if (choices.length) selectCoolant(rows.find(r => r.hasAttribute('data-choose')));
  else {
    document.querySelectorAll('.picked').forEach(node => node.classList.remove('picked'));
    rows.forEach(row => row.classList.add('picked'));
  }
  const visible = rows.find(row => row.getClientRects().length);
  if (visible && visible.getBoundingClientRect().bottom > innerHeight - 80) {
    visible.scrollIntoView({block: 'center'});
  }
}
window.addEventListener('hashchange', openSelection);
openSelection();
