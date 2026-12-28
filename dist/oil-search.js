"use strict";

// Одни правила для поля в каталоге и фильтра над прайсом.
function oilWords(value) {
  return value.toLowerCase().replaceAll('ё', 'е')
    .replace(/(\d{1,2})\s*[wв]\s*[\p{Pd}−]?\s*(\d{2})\b/gu, '$1w$2')
    .replace(/(?:0[.,]1\s*[лl]|100\s*(?:мл|ml))(?!\p{L})/gu, '100мл')
    .replace(/(\d+)\s*(?:л|l)(?!\p{L})/gu, '$1л')
    .replace(/х(?=[59]\b)/g, 'x').replace(/lukoil/g, 'лукойл').replace(/кастрол/g, 'castrol')
    .match(/[\p{L}\p{N}]+/gu) || [];
}

function oilKeywords(name, type, volume) {
  return oilWords([name, type, volume + 'л'].join(' '));
}

function oilTerms(query) {
  return oilWords(query).filter(word => !['масло', 'масла', 'sae'].includes(word));
}

function matchesOil(keywords, terms) {
  return terms.every(term => {
    // У 5W-40 и 15W-40 разная вязкость, у 1 л и 10 л разная фасовка.
    if (/^\d+(w\d{2}|л)$/.test(term)) return keywords.includes(term);
    if (/^\d+w/.test(term)) return keywords.some(word => word.startsWith(term));
    return keywords.some(word => word.includes(term));
  });
}

const oilPlural = new Intl.PluralRules('ru');
function oilCount(count) {
  const forms = { one: 'позиция', few: 'позиции', many: 'позиций', other: 'позиций' };
  return count + ' ' + forms[oilPlural.select(count)];
}
