"use strict";

// Отдельный счётчик сайта Вояж-СПб.
const VOYAGE_METRIKA_ID = 114224616;

/** Согласие относится к конкретному счётчику и действует 180 дней. */
function initAnalyticsConsent(counterId = VOYAGE_METRIKA_ID) {
  const banner = document.querySelector("#analytics-banner");
  const accept = document.querySelector("#analytics-accept");
  const reject = document.querySelector("#analytics-reject");
  const settings = document.querySelectorAll(".analytics-settings");
  if (!banner || !accept || !reject) return;

  const storageKey = "voyage-spb-analytics-consent-v1";
  const consentLifetime = 180 * 24 * 60 * 60 * 1000;
  const configured = Number.isSafeInteger(counterId) && counterId > 0;
  const availability = document.querySelector("#analytics-availability");
  if (availability) availability.hidden = configured;
  let allowed = false;
  let initialized = false;
  let tagReady = false;
  let tagScript = null;
  let returnFocus = null;

  function readChoice(raw) {
    try {
      const value = JSON.parse(raw);
      return value &&
        value.counterId === counterId &&
        value.expiresAt > Date.now() &&
        ["accepted", "rejected"].includes(value.choice)
        ? value.choice
        : null;
    } catch {
      return null;
    }
  }

  function showBanner() {
    banner.hidden = false;
    document.body.classList.add("analytics-prompt-open");
  }

  function hideBanner() {
    banner.hidden = true;
    document.body.classList.remove("analytics-prompt-open");
    if (returnFocus?.isConnected) returnFocus.focus();
    returnFocus = null;
  }

  function initializeCounter() {
    if (!allowed || !configured || initialized || typeof window.ym !== "function") return;
    window.ym(counterId, "init", {
      trackLinks: true,
      accurateTrackBounce: true,
      clickmap: false,
      webvisor: false,
    });
    initialized = true;
  }

  function startAnalytics() {
    if (!allowed || !configured || initialized) return;
    if (tagReady) {
      initializeCounter();
      return;
    }
    if (tagScript) return;

    window.ym =
      window.ym ||
      function () {
        (window.ym.a = window.ym.a || []).push(arguments);
      };
    window.ym.l = Date.now();
    tagScript = document.createElement("script");
    tagScript.async = true;
    tagScript.src = "https://mc.yandex.ru/metrika/tag.js";
    tagScript.onload = () => {
      tagReady = true;
      // Отказ во время загрузки не должен приводить к запуску счётчика.
      initializeCounter();
    };
    tagScript.onerror = () => {
      tagScript.remove();
      tagScript = null;
    };
    document.head.append(tagScript);
  }

  function applyChoice(choice) {
    allowed = choice === "accepted";
    if (!allowed) clearTimeout(emptyTimer);
    if (allowed) startAnalytics();
    else if (initialized) {
      window.ym(counterId, "destruct");
      initialized = false;
    }
  }

  function saveChoice(choice) {
    try {
      localStorage.setItem(
        storageKey,
        JSON.stringify({
          choice,
          counterId,
          expiresAt: Date.now() + consentLifetime,
        }),
      );
    } catch {
      // Если хранилище недоступно, выбор действует только на текущей странице.
    }
    applyChoice(choice);
    hideBanner();
  }

  accept.addEventListener("click", () => saveChoice("accepted"));
  reject.addEventListener("click", () => saveChoice("rejected"));
  settings.forEach((button) => {
    button.hidden = false;
    button.addEventListener("click", () => {
      returnFocus = button;
      showBanner();
      reject.focus();
    });
  });

  // Общие параметры визита. Цель каталога по-прежнему передаёт группу и адрес.
  window.addEventListener("click", (event) => {
    if (!allowed || !initialized) return;
    const link = event.target.closest("a[href]");
    if (!link) return;
    if (link.matches(".visit a")) {
      window.ym(counterId, "params", {"Построить маршрут": "Контакты"});
      return;
    }
    if (link.protocol !== "tel:") return;
    const place = link.closest("header") ? "Шапка" :
      link.closest(".mobile-contact-bar") ? "Панель телефона" :
      link.closest("footer") ? "Подвал" :
      link.closest("dialog") ? "Подбор" : "Контакты";
    const line = link.href.startsWith("tel:+7812") ? "Городской" : "Мобильный";
    const details = {"Кнопка звонка": {[place]: line}};
    if (document.documentElement.classList.contains("catalog-root")) {
      details["Страница каталога"] = {
        [location.pathname]: document.documentElement.dataset.catalogGroup,
      };
      window.ym(counterId, "reachGoal", "catalog_phone_click", details);
    } else {
      window.ym(counterId, "params", details);
    }
  });

  // Не передаём в параметры текст, введённый покупателем. Не считаем набор по буквам.
  let emptyTimer;
  document.addEventListener("catalog:results", ({detail}) => {
    clearTimeout(emptyTimer);
    if (!allowed || !detail.hasQuery || detail.count) return;
    const section = document.querySelector("#category").selectedOptions[0].textContent;
    emptyTimer = setTimeout(() => {
      if (allowed && initialized) window.ym(counterId, "params", {"Поиск без результатов": section});
    }, 1400);
  });

  // Смена выбора в другой вкладке останавливает счётчик и здесь.
  window.addEventListener("storage", (event) => {
    if (event.key !== storageKey && event.key !== null) return;
    const choice = readChoice(event.newValue);
    applyChoice(choice);
    if (choice) hideBanner();
    else showBanner();
  });

  let choice = null;
  try {
    choice = readChoice(localStorage.getItem(storageKey));
  } catch {}
  applyChoice(choice);
  if (!choice) showBanner();
}

initAnalyticsConsent();
