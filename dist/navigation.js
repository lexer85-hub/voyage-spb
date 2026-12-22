"use strict";

// Общие элементы главной, каталога и страницы конфиденциальности.
document.querySelectorAll("[data-year]").forEach((year) => {
  year.textContent = String(new Date().getFullYear());
});

function initMobileMenu() {
  const header = document.querySelector(".header");
  const toggle = header.querySelector(".menu-toggle");
  const panel = header.querySelector("#mobile-menu");
  const compact = window.matchMedia("(max-width: 960px)");

  function setOpen(open) {
    panel.hidden = compact.matches && !open;
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Закрыть меню" : "Открыть меню");
  }

  function reset() {
    toggle.hidden = !compact.matches;
    setOpen(false);
  }

  reset();
  compact.addEventListener("change", reset);
  toggle.addEventListener("click", () => setOpen(panel.hidden));
  document.addEventListener("click", (event) => {
    if (panel.hidden || !compact.matches || toggle.contains(event.target)) return;
    if (!panel.contains(event.target) || event.target.closest("a")) setOpen(false);
  });
  document.addEventListener("focusin", (event) => {
    if (compact.matches && !panel.hidden && !header.contains(event.target)) setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && compact.matches && !panel.hidden) {
      setOpen(false);
      toggle.focus();
    }
  });
}

initMobileMenu();
