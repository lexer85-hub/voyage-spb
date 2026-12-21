{
  const catalog = document.querySelector('.oil-catalog');
  const controls = catalog.querySelector('[data-oil-controls]');
  const query = controls.querySelector('[data-oil-query]');
  const volumeField = controls.querySelector('[data-oil-volumes]');
  const volumeMenu = controls.querySelector('[data-oil-volume-menu]');
  const volumeValue = controls.querySelector('#oil-volume-value');
  const category = controls.querySelector('[data-oil-category]');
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

  function searchWords(value) {
    // Сначала сводим все разделители, включая дефисы Unicode и минус, к пробелу.
    return value.toLowerCase().replace(/ё/g, 'е')
      .replace(/[^\p{L}\p{N}]+/gu, ' ')
      .replace(/(^| )(\d{1,2}) ?[wв] ?(\d{2,3})(?= |$)/g, '$1$2w$3')
      .split(' ').filter(Boolean);
  }

  function matchesTerm(words, term) {
    // Вязкость ищем целиком: 5W-40 не должна совпадать с 15W-40.
    if (/^\d{1,2}w\d{2,3}$/.test(term)) return words.includes(term);
    return words.some((word) => word.includes(term));
  }

  const items = [...tableBody.rows].map((row) => {
    const { category, volume } = row.dataset;
    const name = row.querySelector('.oil-name').textContent;
    return {
      row, category, volume, name,
      price: Number(row.querySelector('data').value),
      words: searchWords(`${name} ${decimal.format(Number(volume))} л`),
    };
  });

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
    const terms = searchWords(query.value);
    const chosenVolumes = new Set(volumeInputs.filter((input) => input.checked).map((input) => input.value));
    let total = 0;
    for (const item of items) {
      const match = (!category.value || item.category === category.value) &&
        (!chosenVolumes.size || chosenVolumes.has(item.volume)) &&
        terms.every((term) => matchesTerm(item.words, term));
      item.row.hidden = !match;
      total += Number(match);
    }
    const checkedLabels = [...chosenVolumes].map((volume) => `${decimal.format(Number(volume))} л`);
    volumeValue.textContent = checkedLabels.length > 2
      ? `Выбрано ${checkedLabels.length}`
      : checkedLabels.join(', ') || 'Любой';
    status.textContent = `${total} ${textForms[plural.select(total)]}`;
    empty.hidden = total !== 0;
    table.hidden = total === 0;
    reset.hidden = !query.value && !chosenVolumes.size && !category.value;
  }

  function clearFilters() {
    query.value = '';
    for (const input of volumeInputs) input.checked = false;
  }

  function selectAnchor() {
    const anchor = location.hash.slice(1);
    if (!anchor || ![...category.options].some((option) => option.value === anchor)) return;
    category.value = anchor;
    clearFilters();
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
  category.addEventListener('change', render);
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
    render();
    query.focus();
  });
  window.addEventListener('hashchange', selectAnchor);

  sortRows();
  render();
  controls.hidden = false;
  selectAnchor();
}
