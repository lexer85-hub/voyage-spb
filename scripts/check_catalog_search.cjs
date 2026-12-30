// Запускаем клиентский поиск на индексах из собранного каталога без сети.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const read = file => fs.readFileSync(path.join(__dirname, '../dist', file), 'utf8');
const html = read('catalog.html');
const field = id => html.match(new RegExp('id="' + id + '">([^<]+)</script>'))[1];
const prices = JSON.parse(field('price-index'));
const labels = JSON.parse(field('price-labels'));
const form = {elements: {q: {value: ''}, category: {value: '', selectedOptions: [{}]}},
  querySelector: () => ({}), classList: {toggle() {}}};
const noop = {addEventListener() {}};
const links = [...html.matchAll(/<a class="card" id="([^"]+)" href="([^"]+)" data-sections="([^"]+)" data-example="([^"]*)" data-terms="([^"]*)">[\s\S]*?<b>([^<]+)<\/b>/g)]
  .map(([,id,href,sections,example,terms,textContent]) => ({
    id, href, dataset: {sections, example, terms}, getAttribute() { return this.href; },
    querySelector() { return {textContent, cloneNode() { return this; }}; }
  }));
assert.equal(links.length, Object.keys(prices).length);
const document = {
  querySelectorAll: () => links,
  querySelector: selector => selector === '#searchBox' ? form : selector.endsWith('-index') || selector === '#price-labels'
    ? {textContent: field(selector.slice(1))} : noop,
  dispatchEvent(event) { this.last = event.detail; }
};
const ctx = {document, CustomEvent: class { constructor(type, options) {this.detail = options.detail;} }};
vm.runInNewContext(read('oil-search.js'), ctx);
vm.runInNewContext(read('catalog.js').split('function restoreSearch()')[0], ctx);
ctx.catalogMenu = {select() {}};
let found;
ctx.showPrice = (card, index, query, help) => found.set(card.slug, {index, help});
function run(query, category='') {
  found = new Map();
  form.elements.q.value = query;
  form.elements.category.value = category;
  ctx.filterCatalog();
  assert.equal(document.last.count, found.size);
  return found;
}
let tested = 0;
for (const [slug, rows] of Object.entries(prices)) {
  for (const [i, [name]] of rows.entries()) {
    for (const text of new Set([name, labels[name] || name])) {
      assert.equal(run(text).get(slug)?.index, i, slug + ' — ' + text);
      tested++;
    }
  }
}
for (const [query, slug, match] of [
  ['воздушный фильтр ГАЗель', 'oil-and-air-filters', /ГАЗель/],
  ['воздушный фильтр УАЗ', 'maintenance-kit', /УАЗ/],
  ['фары Газель Некст', 'headlights-and-bulbs', /Next/],
  ['дворники УАЗ', 'wiper-blades', /УАЗ/],
  ['масло 5w30 4 литра', 'motor-oils', /5W-30, 4 л/],
  ['5w30 гранта', 'motor-oils', /5W-30/],
  ['АКБ 60', 'accumulators', /60 А/],
  ['G13 5 кг', 'antifreeze-and-coolant', /G13, 5 кг/],
  ['замок зажигания', 'ignition-and-glow-plugs', /Замки/]
]) {
  const index = run(query).get(slug)?.index;
  assert.match(prices[slug][index]?.[0] || '', match, query);
}
for (const [query, slug] of [
  ['ВАЗ 2107', 'vaz-parts'], ['колодки 2110', 'brake-pads-discs'],
  ['колодки газель некст', 'gaz-parts'], ['ГАЗель Бизнес', 'gaz-parts'],
  ['генератор УАЗ', 'alternators-and-starters'], ['фары Газель Бизнес', 'headlights-and-bulbs']
]) {
  assert(run(query).has(slug), query);
  assert.equal(found.get(slug).index, undefined, query);
}
for (const query of ['тормозная жидкость', 'штуцер', 'гофры выхлопной системы']) {
  assert.equal(run(query).size, 1, query);
  const result = [...found.values()][0];
  assert(result.help && result.index === undefined, query);
}
assert.equal(run('АКБ 60', 'brakes').size, 0);
assert.deepEqual({...document.last}, {count: 0, section: 'brakes', hasQuery: true});
assert.equal(run('G13 20 кг').size, 0);
console.log('OK: поиск по марке, модели, фасовке и названиям из прайса. Проверено названий —', tested);
