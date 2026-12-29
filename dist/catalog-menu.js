'use strict';

// Меню и ссылки работают как обычные HTML-элементы даже без JavaScript.
const catalogMenu = (() => {
  const panel = document.getElementById('panel');
  const nav = document.getElementById('departments');
  const rootLink = document.getElementById('all');
  const trail = document.getElementById('trail');
  const openButton = document.getElementById('open-menu');
  const closeButton = document.getElementById('close-menu');
  const veil = document.querySelector('.veil');
  const narrow = matchMedia('(max-width: 860px)');
  const sections = [...nav.querySelectorAll('details')];
  const storageKey = 'voyazh-menu-position';
  const slug = document.body.dataset.slug;
  const background = document.querySelectorAll('header, .mobile-strip, main, footer, .mobile-contact-bar, .analytics-banner, .skip-link');

  function updateEdges() {
    nav.classList.toggle('above', nav.scrollTop > 4);
    nav.classList.toggle('below', nav.scrollTop + nav.clientHeight < nav.scrollHeight - 4);
  }

  // Прокручивается только список разделов. Текст и цены справа остаются на месте.
  function reveal(element) {
    if (!element || !element.offsetHeight) return;
    const rect = element.getBoundingClientRect();
    const area = nav.getBoundingClientRect();
    if (rect.height > area.height - 40 || rect.top < area.top + 16) {
      nav.scrollTop += rect.top - area.top - 16;
    } else if (rect.bottom > area.bottom - 20) {
      nav.scrollTop += rect.bottom - area.bottom + 20;
    }
  }

  function select(key, searching = false) {
    const current = sections.find(row => row.querySelector('summary').dataset.expand === key);
    if (!key && !searching) rootLink.setAttribute('aria-current', 'page');
    else rootLink.removeAttribute('aria-current');
    for (const row of sections) {
      row.classList.toggle('here', row === current);
      row.open = row === current;
    }
    for (const link of nav.querySelectorAll('[data-child]')) {
      if (link.dataset.child === slug && link.dataset.from === key) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    if (!slug) {
      const link = trail.querySelector('a');
      link.textContent = current ? current.querySelector('summary span').textContent : 'Весь каталог';
      link.href = key ? '?category=' + key : 'catalog.html';
      if (!key && !searching) nav.scrollTop = 0;
      if (current) reveal(current);
    }
    updateEdges();
  }

  for (const row of sections) {
    row.querySelector('summary').addEventListener('click', () => {
      requestAnimationFrame(() => {
        if (row.open) {
          // Поддержка браузеров без группировки details по name.
          for (const other of sections) if (other !== row) other.open = false;
          reveal(row);
        }
        updateEdges();
      });
    });
  }

  // У масел один адрес на два раздела. Вкладка запоминает, какую ветку открывал покупатель.
  nav.addEventListener('click', event => {
    const link = event.target.closest('a[data-child]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({
        slug: link.dataset.child, from: link.dataset.from, top: nav.scrollTop
      }));
    } catch { /* Хранилище недоступно. Раздел берём из разметки. */ }
    if (document.body.classList.contains('drawer')) toggleDrawer(false);
  });

  function selectGroup(category) {
    let saved;
    try {
      saved = JSON.parse(sessionStorage.getItem(storageKey));
      sessionStorage.removeItem(storageKey);
    } catch { /* Ссылки не зависят от доступа к хранилищу. */ }
    const position = saved?.slug === slug ? saved : history.state?.catalogMenu;
    if (position) {
      try {
        history.replaceState({...history.state, catalogMenu: position}, '');
      } catch { /* Переход не требует записи в историю. */ }
    }
    const links = [...nav.querySelectorAll('[data-child]')].filter(link => link.dataset.child === slug);
    const selected = links.find(link => link.dataset.from === (position?.from || category)) || links[0];
    const key = selected.dataset.from;
    select(key);
    const name = selected.closest('details').querySelector('summary span').textContent;
    for (const link of document.querySelectorAll('[data-section]')) {
      link.textContent = name;
      link.search = '?category=' + key;
    }
    const back = document.querySelector('[data-catalog-return]');
    if (back.search) trail.replaceChildren(back.cloneNode(true));
    if (position) nav.scrollTop = position.top;
    reveal(selected);
    updateEdges();
    return key;
  }

  function toggleDrawer(show) {
    const wasOpen = document.body.classList.contains('drawer');
    document.body.classList.toggle('drawer', show);
    openButton.setAttribute('aria-expanded', String(show));
    veil.hidden = !show;
    panel.inert = narrow.matches && !show;
    for (const el of background) el.inert = show;
    if (show) {
      panel.setAttribute('role', 'dialog');
      panel.setAttribute('aria-modal', 'true');
      closeButton.focus({preventScroll: true});
      reveal(nav.querySelector('[aria-current]'));
    } else {
      panel.removeAttribute('role');
      panel.removeAttribute('aria-modal');
      if (wasOpen) openButton.focus({preventScroll: true});
    }
  }

  openButton.addEventListener('click', event => { event.preventDefault(); toggleDrawer(true); });
  closeButton.addEventListener('click', event => { event.preventDefault(); toggleDrawer(false); });
  veil.addEventListener('click', () => toggleDrawer(false));
  panel.addEventListener('keydown', event => {
    if (!document.body.classList.contains('drawer')) return;
    if (event.key === 'Escape') toggleDrawer(false);
    if (event.key !== 'Tab') return;
    const links = [...panel.querySelectorAll('a,summary')].filter(link => link.offsetHeight);
    const first = links[0], last = links[links.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
  narrow.addEventListener('change', () => toggleDrawer(false));
  window.addEventListener('pageshow', event => { if (event.persisted) toggleDrawer(false); });
  nav.addEventListener('scroll', updateEdges, {passive: true});
  if ('ResizeObserver' in window) new ResizeObserver(updateEdges).observe(nav);
  document.documentElement.classList.add('menu-ready');
  toggleDrawer(false);
  return {select, selectGroup};
})();
