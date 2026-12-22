"use strict";

// Границы совпадают с соответствующими правилами в styles.css.
const DESKTOP_MENU_QUERY = "(min-width: 1001px)";
const COMPACT_CATALOGUE_QUERY = "(max-width: 960px)";
const COMPACT_STORE_QUERY = "(max-width: 800px)";

/** Мобильное меню: кнопка, переход по ссылке и закрытие клавишей Escape. */
function initMobileMenu() {
  const toggle = document.querySelector(".menu-toggle");
  const menu = document.querySelector("#mobile-menu");
  if (!toggle || !menu) return;

  function setOpen(open) {
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Закрыть меню" : "Открыть меню");
    menu.hidden = !open;
  }

  toggle.addEventListener("click", () => setOpen(menu.hidden));
  menu.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => setOpen(false));
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !menu.hidden) {
      setOpen(false);
      toggle.focus();
    }
  });
  window.matchMedia(DESKTOP_MENU_QUERY).addEventListener("change", () => setOpen(false));
}

/** Без JavaScript и на широком экране группы товаров всегда доступны. */
function initCatalogue() {
  const compact = window.matchMedia(COMPACT_CATALOGUE_QUERY);
  const syncCards = [];

  document.querySelectorAll(".category-grid .category").forEach((card, index) => {
    const heading = card.querySelector(".category-heading");
    const title = card.querySelector(".category-title");
    const content = card.querySelector(".category-content");
    if (!heading || !title || !content) return;

    const toggle = document.createElement("button");
    content.id = `category-products-${index + 1}`;
    toggle.type = "button";
    toggle.className = "category-toggle";
    toggle.setAttribute("aria-label", title.textContent.trim());
    toggle.setAttribute("aria-controls", content.id);
    toggle.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
    heading.append(toggle);

    let expanded = false;
    function sync() {
      toggle.hidden = !compact.matches;
      content.hidden = compact.matches && !expanded;
      toggle.setAttribute("aria-expanded", String(!content.hidden));
      card.classList.toggle("category-collapsible", compact.matches);
    }

    toggle.addEventListener("click", () => {
      expanded = !expanded;
      sync();
    });
    syncCards.push(sync);
    sync();
  });

  compact.addEventListener("change", () => syncCards.forEach((sync) => sync()));
}

/** На телефоне преимущества свёрнуты; на компьютере видны все шесть. */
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

initEdoCopy();
initMobileMenu();
initCatalogue();
initAdvantages();

document.querySelectorAll("[data-year]").forEach((element) => {
  element.textContent = String(new Date().getFullYear());
});

;(() => {
  function protectMap(container, map) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'map-activate';
    const hint = document.createElement('span');
    hint.textContent = 'Нажмите для управления картой';
    button.append(hint);
    button.setAttribute('aria-label', hint.textContent + ' — ' + (map.title || map.dataset.place));
    container.classList.add('map-gate');
    container.append(button);
    map.inert = true;
    button.addEventListener('click', () => {
      button.hidden = true;
      map.inert = false;
      map.focus({preventScroll: true});
    });
    function lockOutside(event) {
      if (button.hidden && !container.contains(event.target)) {
        map.inert = true;
        button.hidden = false;
      }
    }
    document.addEventListener('pointerdown', lockOutside);
    document.addEventListener('focusin', lockOutside);
  }

  const nearby = new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (!isIntersecting) continue;
      nearby.unobserve(target);
      target.src = target.dataset.mapSrc;
      protectMap(target.parentElement, target);
    }
  }, {rootMargin: '650px 0px'});
  document.querySelectorAll('iframe[data-map-src]').forEach(frame => nearby.observe(frame));
})();
