{
  const catalog = document.querySelector('.oil-catalog');
  const controls = catalog.querySelector('[data-oil-controls]');
  const query = controls.querySelector('[data-oil-query]');
  const volumeField = controls.querySelector('[data-oil-volumes]');
  const volumeMenu = controls.querySelector('[data-oil-volume-menu]');
  const volumeValue = controls.querySelector('#oil-volume-value');
  const category = controls.querySelector('[data-oil-category]');
  const fitment = catalog.querySelector('[data-oil-fitment]');
  const engine = fitment.querySelector('[data-oil-engine]');
  const specification = fitment.querySelector('[data-oil-spec]');
  const viscosity = fitment.querySelector('[data-oil-sae]');
  const status = controls.querySelector('[data-oil-status]');
  const reset = controls.querySelector('[data-oil-reset]');
  const empty = catalog.querySelector('[data-oil-empty]');
  const table = catalog.querySelector('[data-oil-table]');
  const tableBody = table.querySelector('tbody');
  const sortButtons = [...table.querySelectorAll('[data-oil-sort]')];
  const russianNames = new Intl.Collator('ru', { sensitivity: 'base', numeric: true });
  const decimal = new Intl.NumberFormat('ru');
  const plural = new Intl.PluralRules('ru');
  const textForms = { one: 'позиция', few: 'позиции', many: 'позиций', other: 'позиций' };
  // API defines different compatibility rules for gasoline and diesel classes.
  const gasolineClasses = ['SG', 'SH', 'SJ', 'SL', 'SM', 'SN', 'SN PLUS', 'SP', 'SQ']
    .map((grade) => `API ${grade}`);
  const engineClasses = {
    'API SG': gasolineClasses,
    'API SL': gasolineClasses.slice(gasolineClasses.indexOf('API SL')),
    'API SN': gasolineClasses.slice(gasolineClasses.indexOf('API SN')),
    'API CI-4': ['API CI-4', 'API CI-4 PLUS', 'API CJ-4', 'API CK-4'],
    'API CJ-4': ['API CJ-4', 'API CK-4'],
  };

  function normalize(value) {
    return value.toLowerCase().replace(/ё/g, 'е')
      .replace(/(\d{1,2})\s*[wв]\s*[-–—]?\s*(\d{2})\b/g, '$1w$2')
      .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }

  const items = [...tableBody.rows].map((row) => {
    const { category, volume } = row.dataset;
    const name = row.querySelector('.oil-name').textContent;
    const data = row.querySelector('.oil-specs')?.dataset;
    return {
      row, category, volume, name,
      price: Number(row.querySelector('data').value),
      search: normalize(`${name} ${decimal.format(Number(volume))} л`),
      viscosity: data?.sae,
      specifications: data?.specs.split('|') ?? [],
    };
  });

  const allSpecifications = [...new Set(items.flatMap((item) => item.specifications))];
  for (const spec of allSpecifications.sort(russianNames.compare)) {
    specification.add(new Option(spec, spec));
  }
  const allViscosities = [...new Set(items.map((item) => item.viscosity).filter(Boolean))]
    .sort(russianNames.compare);

  const volumes = [...new Set(items.map((item) => item.volume))].sort((a, b) => Number(a) - Number(b));
  const volumeInputs = volumes.map((volume) => {
    const label = document.createElement('label');
    const check = document.createElement('input');
    const caption = document.createElement('span');
    check.type = 'checkbox';
    check.value = volume;
    caption.textContent = `${decimal.format(Number(volume))} л`;
    label.append(check, caption);
    volumeField.append(label);
    return check;
  });

  let sortKey = 'name';
  let direction = 1;

  function byName(a, b) {
    return russianNames.compare(a.name, b.name);
  }

  function sortRows() {
    items.sort((a, b) => {
      const primary = sortKey === 'price' ? a.price - b.price : byName(a, b);
      return direction * primary || byName(a, b) || Number(a.volume) - Number(b.volume);
    });
    tableBody.append(...items.map((item) => item.row));

    for (const button of sortButtons) {
      const heading = button.closest('th');
      const arrow = button.querySelector('span');
      if (button.dataset.oilSort === sortKey) {
        heading.setAttribute('aria-sort', direction === 1 ? 'ascending' : 'descending');
        arrow.textContent = direction === 1 ? '↑' : '↓';
      } else {
        heading.removeAttribute('aria-sort');
        arrow.textContent = '↕';
      }
    }
  }

  function render() {
    const terms = normalize(query.value).split(' ').filter(Boolean);
    const chosenVolumes = new Set(volumeInputs.filter((input) => input.checked).map((input) => input.value));
    const profile = engine.selectedOptions[0];
    const engineApi = engineClasses[profile.dataset.api];
    const engineViscosities = profile.dataset.sae?.split(' ');
    const fitmentActive = Boolean(engineApi || specification.value || viscosity.value);
    let total = 0;
    let fitmentTotal = 0;
    for (const item of items) {
      const specs = item.specifications;
      const fits = (!engineApi || (
        engineApi.some((grade) => specs.includes(grade)) &&
        engineViscosities.includes(item.viscosity) &&
        (!profile.hasAttribute('data-umz') || !specs.some((spec) => ['ACEA A1/B1', 'ACEA A5/B5'].includes(spec)))
      )) && (!specification.value || specs.includes(specification.value)) &&
        (!viscosity.value || item.viscosity === viscosity.value);
      fitmentTotal += Number(fits);
      const match = fits && (!category.value || item.category === category.value) &&
        (!chosenVolumes.size || chosenVolumes.has(item.volume)) &&
        terms.every((term) => item.search.includes(term));
      item.row.hidden = !match;
      total += Number(match);
    }
    const checkedLabels = [...chosenVolumes].map((volume) => `${decimal.format(Number(volume))} л`);
    volumeValue.textContent = checkedLabels.length > 2
      ? `Выбрано ${checkedLabels.length}`
      : checkedLabels.join(', ') || 'Любой';
    status.textContent = `${total} ${textForms[plural.select(total)]}`;
    empty.hidden = total !== 0;
    empty.textContent = fitmentActive && !fitmentTotal
      ? 'В таблице пока нет масла с подтверждёнными характеристиками для этого подбора. Уточните варианты в магазине.'
      : 'Нет совпадений по текущим фильтрам. Попробуйте изменить запрос или сбросить фильтры.';
    table.hidden = total === 0;
    reset.hidden = !query.value && !chosenVolumes.size && !category.value && !fitmentActive;
  }

  function updateFitmentOptions() {
    const { api, sae } = engine.selectedOptions[0].dataset;
    specification.options[0].text = api ? `По руководству (${api})` : 'Любой';
    const selectedViscosity = viscosity.value;
    const availableViscosities = sae?.split(' ') ?? allViscosities;
    viscosity.options.length = 1;
    for (const grade of availableViscosities) viscosity.add(new Option(grade, grade));
    viscosity.value = availableViscosities.includes(selectedViscosity) ? selectedViscosity : '';
  }

  function clearFitment() {
    engine.value = '';
    specification.value = '';
    viscosity.value = '';
    updateFitmentOptions();
  }

  fitment.addEventListener('change', (event) => {
    if (event.target === engine) {
      specification.value = '';
      updateFitmentOptions();
    }
    if (engine.value || specification.value || viscosity.value) category.value = 'oil-motor';
    render();
  });

  function clearFilters() {
    query.value = '';
    for (const input of volumeInputs) input.checked = false;
  }

  function selectAnchor() {
    const anchor = location.hash.slice(1);
    if (!anchor || ![...category.options].some((option) => option.value === anchor)) return;
    category.value = anchor;
    clearFilters();
    clearFitment();
    render();
    requestAnimationFrame(() => catalog.scrollIntoView());
  }

  for (const button of sortButtons) {
    button.hidden = false;
    button.addEventListener('click', () => {
      const chosen = button.dataset.oilSort;
      direction = chosen === sortKey ? -direction : 1;
      sortKey = chosen;
      sortRows();
    });
  }
  for (const label of table.querySelectorAll('[data-oil-static-label]')) label.hidden = true;

  query.addEventListener('input', render);
  category.addEventListener('change', () => {
    if (category.value && category.value !== 'oil-motor') clearFitment();
    render();
  });
  volumeField.addEventListener('change', render);
  document.addEventListener('click', (event) => {
    if (volumeMenu.open && !volumeMenu.contains(event.target)) volumeMenu.open = false;
  });
  volumeMenu.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || !volumeMenu.open) return;
    event.preventDefault();
    volumeMenu.open = false;
    volumeMenu.querySelector('summary').focus();
  });
  reset.addEventListener('click', () => {
    category.value = '';
    clearFilters();
    clearFitment();
    render();
    query.focus();
  });
  window.addEventListener('hashchange', selectAnchor);

  sortRows();
  updateFitmentOptions();
  render();
  fitment.hidden = false;
  controls.hidden = false;
  selectAnchor();
}
