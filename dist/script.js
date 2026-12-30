'use strict';

const COMPACT_STORE_QUERY = "(max-width: 800px)";

/** На телефоне преимущества свёрнуты, на компьютере видны все шесть. */
function initAdvantages() {
  const toggle = document.querySelector(".advantages-toggle");
  const content = document.querySelector("#store-advantages");
  if (!toggle || !content) return;

  const compact = window.matchMedia(COMPACT_STORE_QUERY);
  let expanded = false;

  function sync() {
    toggle.hidden = !compact.matches;
    content.hidden = compact.matches && !expanded;
    toggle.setAttribute("aria-expanded", String(!content.hidden));
  }

  toggle.addEventListener("click", () => {
    expanded = !expanded;
    sync();
  });
  compact.addEventListener("change", sync);
  sync();
}

/** Текст ID остаётся доступным для выделения и без доступа к буферу обмена. */
function initEdoCopy() {
  if (!navigator.clipboard?.writeText) return;

  for (const id of document.querySelectorAll(".requisites-edo code")) {
    const operator = id.closest("div").querySelector("dt").firstChild.textContent.trim();
    const button = document.createElement("button");
    button.type = "button";
    button.className = "copy-id";
    button.title = "Скопировать ID ЭДО — " + operator;
    button.setAttribute("aria-label", button.title);
    button.innerHTML = `
      <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
        <rect x="8" y="8" width="13" height="13" rx="2" />
        <path d="M15 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h1" />
      </svg><span role="status"></span>`;
    const status = button.querySelector("span");
    let timer;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(id.textContent);
        status.textContent = "ID скопирован";
      } catch {
        window.getSelection()?.selectAllChildren(id);
        status.textContent = "Скопируйте выделенный ID";
      }
      clearTimeout(timer);
      timer = setTimeout(() => (status.textContent = ""), 2300);
    });
    id.after(button);
  }
}

initAdvantages();
initEdoCopy();

(() => {
  const picker = document.getElementById('parts-picker');
  if (picker.showModal) {
    const open = () => {
      if (!picker.open) picker.showModal();
      picker.scrollTop = 0;
    };
    document.getElementById('pick').addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      open();
    });
    picker.addEventListener('click', event => {
      if (event.target.closest('a[href="#catalog-help"]')) {
        event.preventDefault();
        open();
        picker.querySelector('.quick a').focus({preventScroll: true});
      }
      if (event.target !== picker) return;
      const rect = picker.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right ||
          event.clientY < rect.top || event.clientY > rect.bottom) picker.close();
    });
    if (location.hash === '#catalog-help') open();
    window.addEventListener('hashchange', () => { if (location.hash === '#catalog-help') open(); });
  }

  // Оставляем размеры виджетов и прямые ссылки, откладываем сетевые запросы.
  const widgets = document.querySelectorAll('iframe[data-src]');
  function loadWidget(frame) {
    if (!frame.dataset.src) return;
    frame.src = frame.dataset.src;
    delete frame.dataset.src;
  }
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        loadWidget(entry.target);
      }
    }, {rootMargin: '360px 0px'});
    widgets.forEach(widget => observer.observe(widget));
  } else {
    widgets.forEach(loadWidget);
  }

  const map = document.querySelector('.address-map');
  const frame = map.querySelector('iframe');
  const button = map.querySelector('.map-switch');
  function activate(on) {
    if (on) loadWidget(frame);
    frame.inert = !on;
    map.classList.toggle('using-map', on);
    button.setAttribute('aria-pressed', String(on));
    button.firstElementChild.textContent = on ? 'Завершить' : 'Управлять картой';
  }
  button.addEventListener('click', () => activate(!map.classList.contains('using-map')));
  for (const type of ['focusin', 'pointerdown']) {
    document.addEventListener(type, event => {
      if (!map.contains(event.target) && map.classList.contains('using-map')) activate(false);
    });
  }
  document.addEventListener('keydown', event => { if (event.key === 'Escape') activate(false); });
})();
