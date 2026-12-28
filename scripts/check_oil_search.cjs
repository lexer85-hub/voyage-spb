// Проверяем общие правила поиска на реальных позициях из собранного каталога.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const read = file => fs.readFileSync(path.join(__dirname, "../dist", file), "utf8");
const search = {};
vm.runInNewContext(read("oil-search.js"), search);

const index = JSON.parse(read("catalog.html").match(/id="oil-index">([^<]+)<\/script>/)[1]);
const prices = JSON.parse(read("catalog.html").match(/id="price-index">([^<]+)<\/script>/)[1]);
assert(index.length > 0);
for (const [name, , , price, slug, i] of index) {
  assert(prices[slug][i][1] <= price, name);
}
const keywords = index.map(([name, type, volume]) => search.oilKeywords(name, type, volume));

function find(query) {
  const terms = search.oilTerms(query);
  return index.filter((_, i) => search.matchesOil(keywords[i], terms));
}

for (const row of index) {
  const [name, , volume, price] = row;
  assert(Number.isInteger(price) && price > 0, name);
  const matches = find(name + " " + volume + " л");
  assert(matches.includes(row), name);
  assert(matches.every(item => item[2] === volume), name);
}

// Сверяемся с названиями из прайса, чтобы тест работал и после смены ассортимента.
for (const grade of ["0W-20", "5W-30", "5W-40", "15W-40"]) {
  const pattern = new RegExp("\\b" + grade + "\\b", "i");
  const expected = index.filter(([name]) => pattern.test(name));
  for (const separator of ["-", "‑", "–", "−"]) {
    assert.deepEqual(find(grade.replace("-", separator)), expected);
    assert.deepEqual(find(grade.replace("W-", "В" + separator)), expected);
  }
}
const lukoil = index.filter(([name]) => /лукойл/i.test(name) && /\b5W-40\b/i.test(name));
assert.deepEqual(find("Лукойл 5W-40"), lukoil);
assert.deepEqual(find("Lukoil 5W40"), lukoil);
console.log("OK: поиск по названию, объёму и вязкости. Проверено позиций в прайсе —", index.length);
