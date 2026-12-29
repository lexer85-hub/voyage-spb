'use strict';

(() => {
  document.querySelectorAll('[data-year]').forEach(year => {
    year.textContent = String(new Date().getFullYear());
  });

  const header = document.querySelector('.common');
  const mobile = matchMedia('(max-width: 860px)');
  const form = document.getElementById('searchBox');
  const {q, category} = form.elements;
  const clear = document.getElementById('emptyQ');

  function compact() {
    const threshold = header.classList.contains('compact') ? 56 : 64;
    header.classList.toggle('compact', mobile.matches && scrollY >= threshold);
  }
  compact();
  mobile.addEventListener('change', compact);
  window.addEventListener('scroll', compact, {passive: true});
  window.addEventListener('pageshow', compact);
  requestAnimationFrame(() => header.classList.add('motion'));

  function hint() {
    const size = q.clientWidth;
    q.placeholder = size < 111 ? 'Поиск' : size < 157 ? 'Поиск детали' :
      size < 206 ? 'Деталь или размер' : 'Деталь, марка или размер';
  }
  hint();
  if ('ResizeObserver' in window) new ResizeObserver(hint).observe(q);

  // В каталоге и на страницах цен состоянием формы управляют их собственные скрипты.
  if (!document.documentElement.classList.contains('catalog-root')) {
    function reflect() {
      clear.hidden = !q.value;
      form.querySelector('.filter span').textContent = category.selectedOptions[0].textContent;
      form.classList.toggle('filtered', !!category.value);
    }
    q.addEventListener('input', reflect);
    clear.addEventListener('click', () => { q.value = ''; reflect(); q.focus(); });
    category.addEventListener('change', () => { reflect(); if (category.value) form.requestSubmit(); });
    form.addEventListener('submit', event => {
      event.preventDefault();
      const url = new URL(form.action);
      if (q.value.trim()) url.searchParams.set('q', q.value.trim());
      if (category.value) url.searchParams.set('category', category.value);
      location.assign(url.href);
    });
    window.addEventListener('pageshow', reflect);
    reflect();
  }

  const nav = document.querySelector('.mobile-sections');
  if (!nav) return;
  nav.addEventListener('click', event => {
    const link = event.target.closest('a[data-child]');
    if (!link || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const {child: slug, from} = link.dataset;
    try {
      sessionStorage.setItem('voyazh-menu-position', JSON.stringify({slug, from, top: 0}));
    } catch { /* Переход на страницу доступен и без хранилища. */ }
  });
  for (const section of nav.querySelectorAll('details')) {
    section.addEventListener('toggle', () => {
      if (!section.open || !nav.offsetWidth) return;
      for (const other of nav.querySelectorAll('details[open]')) if (other !== section) other.open = false;
      const top = section.getBoundingClientRect().top;
      if (top < 68 || top > innerHeight - 230) section.scrollIntoView({block: 'start'});
    });
  }
})();
