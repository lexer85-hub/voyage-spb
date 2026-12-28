const form = document.querySelector('.catalog-filters');
const toolsBar = form.closest('.catalog-tools');
const search = form.elements.q;
const category = form.elements.category;
const reset = form.querySelector('[type="reset"]');
const statusLine = document.querySelector('#catalog-status');
const empty = document.querySelector('.catalog-empty');
const captions = document.querySelectorAll('.catalog-caption');
const catalogPage = document.querySelector('main.catalog-page');
const quickLinks = document.querySelector('.catalog-quick-links');
const kit = document.querySelector('#maintenance-kit-link');
const shortcuts = quickLinks.querySelectorAll('a:not(#maintenance-kit-link)');
const guides = document.querySelector('#manufacturer-guides');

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
  'braking-system': 'тормозной барабан цилиндр штуцер усилитель тормозов',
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
  'oils-coolant-brake-fluid': 'моторное масло тормозуха тосол',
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
const vehicleWords = new Set(words(['ВАЗ ГАЗ УАЗ', aliases['vaz-parts'], aliases['gaz-parts'], aliases['uaz-parts']].join(' ')));

// В выдаче показываем цену подходящего вида товара с указанием объёма или ёмкости.
function priceWords(value) {
  return words(value.toLowerCase().replace(/акб|akb/g, 'аккумулятор')
    .replace(/(\d+)\s*а[·.\s]?ч/g, '$1')
    .replace(/(\d+)\s*л(?![а-я])/g, '$1 л')
    .replace(/незамерзающ[а-я]*|омывайк[а-я]*|стеклоомывател[а-я]*/g, 'незамерзайка')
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

const overview = {
  engine: 'engine-parts', maintenance: 'consumables', electrical: 'electrical-system',
  brakes: 'braking-system', chassis: 'suspension', gearbox: 'transmission',
  cooling: 'cooling-system', climate: 'climate-system', exhaust: 'exhaust-system',
  bodywork: 'body-parts', equipment: 'accessories', 'car-care': 'automotive-chemicals'
};

const sections = Array.from(document.querySelectorAll('section.catalog-section'), element => {
  const categoryName = element.querySelector('h2').textContent;
  const cards = Array.from(element.querySelectorAll('.catalog-card'), card => ({
    element: card,
    link: card.querySelector('h3 a'),
    examples: Array.from(card.querySelectorAll('.price-sample > span'), row => ({
      row, keywords: priceWords(row.firstElementChild.textContent)
    })),
    keywords: words([card.querySelector('h3').textContent, card.querySelector('p').textContent,
      categoryName, card.dataset.assortment, aliases[card.id]].join(' '))
  }));
  return {element, cards};
});
const catalogueSize = sections.reduce((sum, section) => sum + section.cards.length, 0);
const kitWords = words('комплект для ТО техническое обслуживание плановое техобслуживание набор расходники');

const oilCard = document.querySelector('#oils-coolant-brake-fluid');
const oilLink = oilCard.querySelector('h3 a');
const oilDescription = oilCard.querySelector('p');
const oilDefault = { href: oilLink.getAttribute('href'), title: oilLink.textContent, text: oilDescription.textContent };
const oils = JSON.parse(document.querySelector('#oil-index').textContent)
  .map(([name, type, volume, price]) => ({ keywords: oilKeywords(name, type, volume), price }));

function updateOilCard(query) {
  const terms = oilTerms(query);
  const matches = terms.some(term => term.length >= 2 && term !== 'то' && !vehicleWords.has(term))
    ? oils.filter(item => matchesOil(item.keywords, terms)) : [];
  if (!matches.length) {
    oilLink.href = oilDefault.href;
    oilLink.textContent = oilDefault.title;
    oilDescription.textContent = oilDefault.text;
    return false;
  }
  const price = Math.min(...matches.map(item => item.price)).toLocaleString('ru');
  oilLink.href = oilDefault.href + '?oil=' + encodeURIComponent(query) + '#oil-prices';
  oilLink.textContent = 'Масла и цены';
  oilDescription.textContent = oilCount(matches.length) + ' · от ' + price + ' ₽ за упаковку';
  return true;
}

function matches(keywords, terms) {
  return terms.every(term => keywords.some(word => term.length < 3 ? term === word : word.startsWith(term)));
}

function filterCatalog() {
  const query = search.value.trim();
  const queryWords = words(query);
  // Model indices such as «ВАЗ 2114» qualify the car, not the type of part.
  const vazQuery = queryWords.some(word => vazWords.has(word));
  const tokens = queryWords.filter(word => !(vazQuery && /^2[1-3]\d{2,3}$/.test(word)));
  const partNames = tokens.filter(word => !vehicleWords.has(word));
  const terms = partNames.length ? partNames : tokens;
  const filtered = Boolean(query || category.value);
  catalogPage.classList.toggle('catalog-results', filtered);
  const foundOils = updateOilCard(query);
  const priceTerms = priceWords(query);
  let shownPrices = 0;
  let count = 0;
  for (const section of sections) {
    const inCategory = !category.value || category.value === section.element.id;
    let visible = 0;
    for (const card of section.cards) {
      const byProduct = card.element === oilCard && foundOils;
      const applicable = inCategory || (query && card.element.id === overview[category.value]);
      const example = card.examples.find(item => matches(item.keywords, priceTerms));
      for (const item of card.examples) item.row.hidden = item !== example;
      const priceMatch = example && priceTerms.some(term => !vehicleWords.has(term));
      if (card.examples.length) card.link.hash = priceMatch ? 'retail-prices' : '';
      card.element.hidden = !applicable || !(byProduct || priceMatch || matches(card.keywords, terms));
      if (example && !card.element.hidden) shownPrices++;
      if (!card.element.hidden) visible++;
    }
    section.element.hidden = visible === 0;
    count += visible;
  }
  const kitMatches = (!category.value || category.value === 'maintenance') && matches(kitWords, terms);
  quickLinks.hidden = filtered && !kitMatches;
  for (const link of shortcuts) link.hidden = filtered;
  guides.hidden = filtered;
  kit.hidden = filtered && !kitMatches;
  const resultCount = count + Number(filtered && kitMatches);
  statusLine.textContent = filtered ? 'Найдено групп: ' + resultCount : 'Групп в каталоге: ' + catalogueSize;
  empty.hidden = resultCount > 0;
  for (const caption of captions) {
    caption.hidden = caption.classList.contains('price-date') ? !shownPrices : !count;
  }
  reset.disabled = !search.value && !category.value;
}

function restoreSearch() {
  const params = new URLSearchParams(location.search);
  search.value = params.get('q') || '';
  category.value = params.get('category') || '';
  if (!category.value) category.value = '';
  filterCatalog();
}

function applySearch() {
  const jumpToResults = statusLine.getBoundingClientRect().top < toolsBar.offsetHeight;
  const url = new URL(location.href);
  for (const field of [search, category]) {
    const value = field.value.trim();
    if (value) url.searchParams.set(field.name, value);
    else url.searchParams.delete(field.name);
  }
  url.hash = '';
  if (url.href !== location.href) history.replaceState(history.state, '', url);
  filterCatalog();
  if (jumpToResults) {
    const start = quickLinks.hidden ? statusLine : quickLinks;
    start.scrollIntoView({block: 'start', behavior: 'instant'});
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  applySearch();
  if (matchMedia('(pointer: coarse)').matches) search.blur();
});
form.addEventListener('reset', event => {
  event.preventDefault();
  search.value = '';
  category.value = '';
  applySearch();
});
search.addEventListener('input', applySearch);
category.addEventListener('change', applySearch);
window.addEventListener('pageshow', restoreSearch);
window.addEventListener('popstate', restoreSearch);
toolsBar.hidden = false;
const updateScrollPadding = () => {
  document.documentElement.style.setProperty('--catalog-tools-height', toolsBar.offsetHeight + 'px');
};
updateScrollPadding();
new ResizeObserver(updateScrollPadding).observe(toolsBar);
restoreSearch();
