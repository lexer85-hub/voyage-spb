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
  'transmission': 'коробка передач КПП',
  'braking-system': 'цилиндр усилитель тормозов',
  'ignition-and-glow-plugs': 'катушка зажигания',
  'electrical-system': 'разъем провод',
  'exhaust-system': 'выпускной коллектор выхлопная труба',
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

const brands = ['vaz-parts', 'gaz-parts', 'uaz-parts'];
const vehicles = new Map();
for (const [i, id] of brands.entries()) {
  for (const word of words(['ВАЗ', 'ГАЗ', 'УАЗ'][i] + ' ' + aliases[id])) vehicles.set(word, id);
}

function normalizeQuery(value) {
  return value.toLowerCase().replaceAll('ё', 'е')
    .replace(/(?:автомобилей\s+)?волжского автомобильного завода/g, 'ваз')
    .replace(/(?:автомобилей\s+)?ульяновского автомобильного завода/g, 'уаз')
    .replace(/(?:автомобилей\s+)?горьковского автомобильного завода/g, 'газ')
    .replace(/некст/g, 'next')
    .replace(/акумулятор/g, 'аккумулятор')
    .replace(/(\d+)\s*(?:литр(?:а|ов)?|l)(?![a-zа-я])/g, '$1 л')
    .replace(/(\d+)\s*(?:а[·./\s]?ч|ah|ампер(?:ов)?)(?![a-zа-я])/g, '$1 ач')
    .replace(/лампочк[а-я]*/g, 'лампа').replace(/н([147])\b/g, 'h$1');
}

// Эти позиции из ассортимента на главной уточняют у продавца, цены в прайсе нет.
function helpFor(terms) {
  const has = word => terms.includes(word);
  if ((has('тормозн') && has('жидкост')) || has('dot') || has('дот')) return ['braking-system', 'Тормозная жидкость'];
  if (has('штуцер')) return ['brake-hoses', 'Штуцеры тормозных трубок'];
  if (has('гофр') && (has('выхлопн') || has('глушител'))) return ['exhaust-system', 'Гофры выхлопной системы'];
  if (has('кпп') && !has('ремкомплект') && (has('подшипник') || has('сальник'))) return ['transmission', 'Подшипники и сальники КПП'];
  if (has('отбойник') || (has('пыльник') && has('амортизатор'))) return ['shocks-and-struts', 'Пыльники и отбойники амортизаторов'];
  return [];
}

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
    .replace(/замок(?![а-я])/g, 'замки')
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
const priceLabels = JSON.parse(document.querySelector('#price-labels').textContent);
const prices = JSON.parse(document.querySelector('#price-index').textContent);
const oils = JSON.parse(document.querySelector('#oil-index').textContent)
  .map(([name, type, volume, , slug, index]) => ({slug, index, keywords: oilKeywords(name, type, volume)}));
const oilPages = new Set(oils.map(row => row.slug));
const cards = Array.from(document.querySelectorAll('.card'), link => ({
  link,
  slug: link.id,
  sections: link.dataset.sections.split(' '),
  terms: words([link.querySelector('b').textContent, link.dataset.terms, aliases[link.id]].join(' ')),
  href: link.getAttribute('href'),
  entries: prices[link.id].map(([name], index) => {
    const keywords = priceWords(name);
    return {index, keywords, vehicle: keywords.find(word => vehicles.has(word))};
  }),
  original: link.querySelector('.item').cloneNode(true)
}));

function matches(keywords, terms) {
  return terms.every(t => keywords.some(w => t.length < 3 || /\d/.test(t) ? t === w : w.startsWith(t)));
}

function groupCount(n) {
  return n + ' ' + ({one: 'группа', few: 'группы', many: 'групп', other: 'группы'})[oilPlural.select(n)];
}

function showPrice(card, index, query, help) {
  const {link, slug, original} = card;
  if (query === card.lastQuery) return;
  card.lastQuery = query;
  const item = original.cloneNode(true);
  link.querySelector('.item').replaceWith(item);
  link.setAttribute('href', card.href);
  if (!query) {
    if (link.dataset.example !== '' && link.dataset.example !== '0') {
      link.hash = 'price-' + link.dataset.example;
    }
    return;
  }
  item.querySelector('.money, .pricehint')?.remove();
  const caption = item.querySelector('.sample');
  if (help) {
    item.querySelector('b').textContent = help;
    caption.textContent = 'Уточнить цену и наличие';
    link.href = '/#catalog-help';
    return;
  }
  if (index === undefined) {
    if (prices[slug].length) caption.textContent = 'Посмотреть варианты';
    return;
  }
  link.hash = 'price-' + index;
  const [name, price, from] = prices[slug][index];
  caption.textContent = priceLabels[name] || name.replace(/^(Аккумуляторы|Незамерзайка|Антифриз) /, '');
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

// Марка в прайсе важнее порядка строк. Не обещаем совместимость, если
// у покупателя другая модель или не хватает уточнений для выбора строки.
function choosePrice(rows, requestedBrands, tokens) {
  if (!requestedBrands.size) return rows[0]?.index;
  if (!rows.some(row => row.vehicle)) return rows.length === 1 ? rows[0].index : undefined;
  return rows.find(({vehicle, keywords}) => {
    if (!requestedBrands.has(vehicles.get(vehicle))) return false;
    if (vehicle === 'газел' && (tokens.includes('волг') || tokens.includes('собол'))) return false;
    return !(tokens.includes('бизнес') && keywords.includes('next'));
  })?.index;
}

function filterCatalog() {
  const query = normalizeQuery(search.value.trim());
  const section = category.value;
  const tokens = words(query);
  const requestedBrands = new Set(tokens.map(t => vehicles.get(t)).filter(Boolean));
  const vazModel = word => /^21(?:0[1-9]|1[0-5]|21|23|31)$/.test(word);
  if (!requestedBrands.size && tokens.some(vazModel)) requestedBrands.add('vaz-parts');
  const part = word => !vehicles.has(word)
    && !(requestedBrands.has('vaz-parts') && (/^2[1-3]\d{2,3}$/.test(word) || word === 'шеврол'))
    && !(requestedBrands.has('gaz-parts') && ['бизнес', 'next'].includes(word));
  const terms = tokens.filter(part);
  const rowTerms = priceWords(query).filter(part);
  const [helpSlug, helpTitle] = helpFor(rowTerms);
  const oilQuery = oilTerms(query).filter(w => part(words(w)[0]) && !omittedWords.has(w));
  const oilHits = new Map();
  if (query && oilQuery.some(t => t.length >= 2 && t !== 'то')) {
    for (const {slug, index, keywords} of oils) {
      if (!matchesOil(keywords, oilQuery)) continue;
      const prev = oilHits.get(slug);
      if (prev === undefined || prices[slug][prev][1] > prices[slug][index][1]) oilHits.set(slug, index);
    }
  }
  let count = 0;
  for (const card of cards) {
    const {link, slug, entries} = card;
    let index, hasRows = false;
    if (query && rowTerms.length) {
      if (oilPages.has(slug)) index = oilHits.get(slug);
      else {
        const rows = entries.filter(row => matches(row.keywords, rowTerms));
        hasRows = rows.length > 0;
        index = choosePrice(rows, requestedBrands, tokens);
      }
    }
    const wrongBrand = requestedBrands.size && brands.includes(slug) && !requestedBrands.has(slug);
    let match = !wrongBrand && (hasRows || index !== undefined || matches(card.terms, terms));
    if (requestedBrands.size && !terms.length) match = requestedBrands.has(slug);
    if (helpSlug) match = slug === helpSlug;
    link.hidden = (section && !card.sections.includes(section)) || !match;
    if (link.hidden) continue;
    count++;
    showPrice(card, index, query, helpTitle);
  }
  catalogMenu.select(section, !!query);
  const name = category.selectedOptions[0].textContent;
  title.textContent = query ? 'Результаты поиска' : section ? name : 'Каталог автозапчастей';
  statusLine.textContent = groupCount(count);
  clear.hidden = !query;
  form.querySelector('.filter span').textContent = name;
  form.classList.toggle('filtered', !!section);
  document.querySelector('.empty').hidden = count > 0;
  document.querySelector('.empty h2').textContent = section ? 'В этом разделе ничего не нашли' : 'Ничего не нашли';
  document.querySelector('#search-all').hidden = !(query && section);
  document.querySelector('#show-coolant').hidden = !rowTerms.some(t => /^(антифриз|тосол|g(plus)?1[123])/.test(t));
  document.querySelector('.legend').hidden = !count;
  document.querySelector('#manufacturer-guides').hidden = !!(query || section);
  const reset = document.querySelector('#reset-filters');
  reset.hidden = !(query || section);
  reset.textContent = section ? name + ' ×' : 'Сбросить поиск';
  document.dispatchEvent(new CustomEvent('catalog:results', {detail: {count, section, hasQuery: !!query}}));
}

function restoreSearch() {
  const params = new URLSearchParams(location.search);
  search.value = params.get('q') || '';
  const old = params.get('category');
  category.value = old === 'assortment-overview' ? 'brands' : old || '';
  if (!category.value) category.value = '';
  const key = location.hash.slice(1);
  if (!category.value && !search.value && [...category.options].some(option => option.value === key)) category.value = key;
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
function resetFilter() {
  if (category.value) category.value = '';
  else search.value = '';
  applySearch();
}
document.querySelector('#reset-filters').addEventListener('click', resetFilter);
document.querySelector('#search-all').addEventListener('click', resetFilter);
window.addEventListener('popstate', restoreSearch);
window.addEventListener('pageshow', event => {if (event.persisted) restoreSearch();});
restoreSearch();
