'use strict';

const aliases = {
  'automotive-chemicals': 'незамерзайка незамерзающая омывайка омыватель стеклоомыватель',
  'relays-sensors-fuses': 'ДПКВ ДМРВ датчик распредвала',
  'engine-parts': 'коленвал распредвал маслосъемные колпачки',
  'body-parts': 'локеры подкрылки ручка стеклоподъемник',
  'accumulators': 'АКБ AKB батарея аккумуляторная',
  'battery-chargers': 'зарядка АКБ зарядное устройство',
  'fuel-pumps-injectors': 'бензонасос электробензонасос',
  'cylinder-heads': 'ГБЦ',
  'wiper-blades': 'дворник дворники щетка стеклоочиститель',
  'oxygen-sensors': 'датчик кислорода лямбда зонд',
  'cv-joints-boots': 'граната шарнир',
  'wheel-bearings': 'ступичный подшипник',
  'suspension-arms-bushes': 'сайлентблок сайлентблоки',
  'gearshift-mechanisms': 'КПП кулиса',
  'transmission': 'коробка передач КПП подшипник сальник',
  'braking-system': 'тормозная жидкость тормозуха тормозной барабан цилиндр штуцер усилитель тормозов',
  'suspension': 'шаровая опора',
  'ignition-and-glow-plugs': 'катушка зажигания',
  'electrical-system': 'замок зажигания разъем провод',
  'exhaust-system': 'выпускной коллектор гофра выхлопа приемная труба',
  'timing-belts-chains': 'ремень ГРМ газораспределение',
  'transmission-oils': 'КПП трансмиссионка',
  'heater-cores': 'печка радиатор печки отопитель',
  'water-pumps': 'водяная помпа',
  'headlights-and-bulbs': 'лампочка поворотник',
  'brake-pads-discs': 'колодки передние задние тормозной диск',
  'antifreeze-and-coolant': 'тосол охлаждайка зелёный красный синий жёлтый',
  'motor-oils': 'масло моторное двигатель ДВС',
  'maintenance-kit': 'комплект для ТО техническое обслуживание плановое техобслуживание набор расходники',
  'oils-coolant-brake-fluid': 'гидравлическое индустриальное масло ВМГЗ промывочное бытовое',
  'air-ducts-cabin-filters': 'салонный фильтр',
  'gaz-parts': 'ГАЗель Соболь Волга',
  'vaz-parts': 'LADA Лада Нива Гранта Приора Калина Веста Ларгус Granta Vesta Niva Largus Kalina Priora',
  'uaz-parts': 'Патриот Буханка Хантер'
};
const omittedWords = new Set(['и', 'в', 'для', 'на', 'по', 'с', 'к', 'из']);


// The catalogue names groups in the plural, while customers often type a single part.
function words(text) {
  const tokens = text.toLocaleLowerCase('ru').replaceAll('ё', 'е').match(/[а-яa-z0-9]+/g) || [];
  return tokens.filter(word => !omittedWords.has(word)).map(word => {
    const root = word.replace(/(ыми|ими|ого|его|ому|ему|ая|яя|ое|ее|ые|ие|ый|ий|ой|ым|им|ую|юю|ых|их|ов|ев|ам|ям|ах|ях|ом|ем|ами|ями|а|я|о|у|ю|ы|и|е|ь)$/, '');
    return root.length >= 3 ? root : word;
  });
}

const vazWords = new Set(words('ВАЗ Лада LADA'));
const brands = ['vaz-parts', 'gaz-parts', 'uaz-parts'];
const brandTerms = brands.map((id, i) => words(['ВАЗ', 'ГАЗ', 'УАЗ'][i] + ' ' + aliases[id]));
const vehicleWords = new Set(words(['ВАЗ ГАЗ УАЗ', aliases['vaz-parts'], aliases['gaz-parts'], aliases['uaz-parts']].join(' ')));

// В выдаче показываем цену подходящего вида товара с указанием объёма или ёмкости.
function priceWords(value) {
  return words(value.toLowerCase().replace(/акб|akb/g, 'аккумулятор')
    .replace(/(\d+)\s*а[·.\s]?ч/g, '$1')
    .replace(/(\d+)\s*л(?![а-я])/g, '$1 л')
    .replace(/незамерзающ[а-я]*(?:\s+жидкост[а-я]*)?|(?:стекло)?омывайк[а-я]*|(?:жидкост[а-я]*\s+)?стеклоомывател[а-я]*/g, 'незамерзайка')
    .replace(/дворник[а-я]*/g, 'щетки стеклоочистителя')
    .replace(/[gг]\s*-?\s*12\s*\+/g, 'gplus12')
    .replace(/[gг]\s*-?\s*(1[123])/g, 'g$1')
    .replace(/(\d+)\s*кг/g, '$1 кг')
    .replace(/колодок/g, 'колодки')
    .replace(/ремень/g, 'ремни')
    .replace(/коленвал(?![а-я])/g, 'коленчатые валы')
    .replace(/распредвал(?![а-я])/g, 'распределительные валы')
    .replace(/дпкв/g, 'датчик положения коленвала')
    .replace(/дмрв/g, 'датчик массового расхода воздуха')
    .replace(/(передн|задн)их(?=\s|$)/g, '$1ие')
    .replace(/помп[а-я]*/g, 'водяные насосы'));
}
const form = document.querySelector('#searchBox');
const {q: search, category} = form.elements;
const clear = document.querySelector('#emptyQ');
const title = document.querySelector('h1');
const statusLine = document.querySelector('#catalog-status');
const filters = document.querySelectorAll('[data-cat]');
const prices = JSON.parse(document.querySelector('#price-index').textContent);
const oils = JSON.parse(document.querySelector('#oil-index').textContent)
  .map(([name, type, volume, , slug, index]) => ({slug, index, keywords: oilKeywords(name, type, volume)}));
const oilPages = new Set(oils.map(row => row.slug));
const cards = Array.from(document.querySelectorAll('.card'), link => ({
  link,
  slug: link.id,
  sections: link.dataset.sections.split(' '),
  terms: words([link.querySelector('b').textContent, link.dataset.terms, aliases[link.id]].join(' ')),
  entries: prices[link.id].map(([name]) => priceWords(name)),
  original: link.querySelector('.item').cloneNode(true)
}));

function matches(keywords, terms) {
  return terms.every(t => keywords.some(w => t.length < 3 || /\d/.test(t) ? t === w : w.startsWith(t)));
}

function groupCount(n) {
  return n + ' ' + ({one: 'группа', few: 'группы', many: 'групп', other: 'группы'})[oilPlural.select(n)];
}

function showPrice(card, index, query) {
  const {link, slug, original} = card;
  if (query === card.lastQuery) return;
  card.lastQuery = query;
  const item = original.cloneNode(true);
  link.querySelector('.item').replaceWith(item);
  link.hash = '';
  if (!query) {
    if (link.dataset.example !== '' && (slug === 'antifreeze-and-coolant' || link.dataset.example !== '0')) {
      link.hash = 'price-' + link.dataset.example;
    }
    return;
  }
  item.querySelector('.money, .pricehint')?.remove();
  const caption = item.querySelector('.sample');
  if (index === undefined) {
    if (prices[slug].length) caption.textContent = 'Посмотреть варианты';
    return;
  }
  link.hash = 'price-' + index;
  const [name, price, from] = prices[slug][index];
  caption.textContent = name.replace(/^(Аккумуляторы|Незамерзайка|Антифриз) /, '');
  const amount = document.createElement('strong');
  amount.className = 'money';
  if (from) {
    const prefix = document.createElement('small');
    prefix.textContent = 'от ';
    amount.append(prefix);
  }
  const value = document.createElement('data');
  value.value = price;
  value.textContent = String(price).replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0') + '\u00a0₽';
  amount.append(value);
  item.append(amount);
}

function filterCatalog() {
  const query = search.value.trim();
  const section = category.value;
  const tokens = words(query);
  const vaz = tokens.some(w => vazWords.has(w));
  const requestedBrands = brands.filter((id, i) => tokens.some(t => brandTerms[i].includes(t)));
  const parts = tokens.filter(w => !vehicleWords.has(w) && !(vaz && /^2[1-3]\d{2,3}$/.test(w)));
  const terms = parts.length ? parts : tokens;
  const rowTerms = priceWords(query).filter(w => !vehicleWords.has(w) && !(vaz && /^2[1-3]\d{2,3}$/.test(w)));
  const oilQuery = oilTerms(query);
  const oilHits = new Map();
  if (query && oilQuery.some(t => t.length >= 2 && t !== 'то' && !vehicleWords.has(t))) {
    for (const {slug, index, keywords} of oils) {
      if (!matchesOil(keywords, oilQuery)) continue;
      const prev = oilHits.get(slug);
      if (prev === undefined || prices[slug][prev][1] > prices[slug][index][1]) oilHits.set(slug, index);
    }
  }
  let count = 0;
  for (const card of cards) {
    const {link, slug, entries} = card;
    let index;
    if (query && rowTerms.length) {
      if (oilPages.has(slug)) index = oilHits.get(slug);
      else {
        const i = entries.findIndex(entry => matches(entry, rowTerms));
        if (i !== -1) index = i;
      }
    }
    const wrongBrand = requestedBrands.length && brands.includes(slug) && !requestedBrands.includes(slug);
    const match = !wrongBrand && (index !== undefined || matches(card.terms, terms));
    link.hidden = (section && !card.sections.includes(section)) || !match;
    if (link.hidden) continue;
    count++;
    showPrice(card, index, query);
  }
  for (const link of filters) {
    const on = link.dataset.cat === section;
    link.classList.toggle('active', on);
    if (on) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
  const name = category.selectedOptions[0].textContent;
  title.textContent = query ? 'Результаты поиска' : section ? name : 'Каталог автозапчастей';
  statusLine.textContent = groupCount(count);
  clear.hidden = !query;
  form.querySelector('.filter span').textContent = name;
  form.classList.toggle('filtered', !!section);
  document.querySelector('.empty').hidden = count > 0;
  document.querySelector('#show-coolant').hidden = !rowTerms.some(t => /^(антифриз|тосол|g(plus)?1[123])/.test(t));
  document.querySelector('.legend').hidden = !count;
  document.querySelector('#manufacturer-guides').hidden = !!(query || section);
  const reset = document.querySelector('#reset-filters');
  reset.hidden = !(query || section);
  reset.textContent = section ? name + ' ×' : 'Сбросить поиск';
}

function restoreSearch() {
  const params = new URLSearchParams(location.search);
  search.value = params.get('q') || '';
  const old = params.get('category');
  category.value = old === 'assortment-overview' ? 'brands' : old || '';
  if (!category.value) category.value = '';
  const key = location.hash.slice(1);
  if (!category.value && !search.value && [...filters].some(el => el.dataset.cat === key)) category.value = key;
  filterCatalog();
  if (key === 'manufacturer-guides') document.querySelector('#manufacturer-guides').open = true;
}

function applySearch() {
  const url = new URL(location.href);
  for (const field of [search, category]) {
    const value = field.value.trim();
    if (value) url.searchParams.set(field.name, value);
    else url.searchParams.delete(field.name);
  }
  url.hash = '';
  if (url.href !== location.href) history.replaceState(history.state, '', url);
  filterCatalog();
  if (window.scrollY > 0) window.scrollTo(0, 0);
}

form.addEventListener('submit', event => {event.preventDefault(); applySearch(); search.blur();});
search.addEventListener('input', applySearch);
category.addEventListener('change', applySearch);
clear.addEventListener('click', () => {search.value = ''; applySearch(); search.focus();});
document.querySelector('#show-coolant').addEventListener('click', () => {
  location.assign(document.getElementById('antifreeze-and-coolant').pathname);
});
document.querySelector('#reset-filters').addEventListener('click', () => {
  category.value = '';
  search.value = '';
  applySearch();
});
for (const link of filters) {
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    category.value = link.dataset.cat;
    search.value = '';
    applySearch();
  });
}
window.addEventListener('popstate', restoreSearch);
window.addEventListener('pageshow', event => {if (event.persisted) restoreSearch();});
restoreSearch();
