#!/usr/bin/env python3
"""Собрать статический каталог из scripts/catalog/groups.json, включая страницы групп и Sitemap."""

import json
import re
from html import escape, unescape
from pathlib import Path
from string import Template

import retail

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "dist"
DATA = ROOT / "scripts/catalog"
BASE = "https://xn----btbbq3bin3i.xn--p1ai/"
BATTERY = "akkumulyatory.html"
KIT = "komplekt-dlya-to.html"
OILS = "oils-coolant-brake-fluid"
KIT_ADVICE = "maintenance-kit"
SECTIONS = json.loads((DATA / "groups.json").read_text())
GROUPS = {slug: group for section in SECTIONS.values() for slug, group in section["groups"].items()}
ADVICE = json.loads((DATA / "selection-advice.json").read_text())
MANUFACTURER_LINKS = {
    "gaz-parts": {
        "brand": "ГАЗ",
        "links": [
            ("Руководства ГАЗ у дистрибьютора", "https://belgaz.by/service/rukovodstva-po-ekspluatacii.html"),
            ("Инструкции по моделям у дилера", "https://gazavtomir.ru/info/teh/exploitation/"),
        ],
    },
    "vaz-parts": {
        "brand": "LADA (ВАЗ)",
        "links": [
            ("Руководства LADA по моделям и годам", "https://www.lada.ru/manuals"),
            ("Каталог оригинальных запчастей LADA (PDF)", "https://static.lada.ru/files/catalog_of_original_spare_parts_2024.pdf"),
        ],
    },
    "uaz-parts": {
        "brand": "УАЗ",
        "links": [
            ("Руководства и сервисные книжки УАЗ", "https://www.uaz.ru/owner/manuals"),
            ("Каталоги расходников и запчастей УАЗ", "https://www.uaz.ru/owner/consumables-catalogs"),
        ],
    },
}


def replace_block(page, name, body):
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"
    before, rest = page.split(start)
    _, after = rest.split(end)
    return f"{before}{start}\n{body}\n    {end}{after}"


HEADER = re.compile(r"    <header\b.*?</header>", re.S)
FOOTER = re.compile(r"    <footer\b.*?</footer>", re.S)


def with_layout(page, header, footer):
    """Разместить шапку и подвал главной на странице конфиденциальности."""
    for pattern, part in [(HEADER, header), (FOOTER, footer)]:
        page, count = pattern.subn(lambda _: part, page)
        if count != 1:
            raise ValueError("Проверьте шапку и подвал страницы")
    return page


def assortment_labels(home):
    """Поиск учитывает названия, под которыми детали показаны на главной."""
    labels = {}
    assortment = home.split('<div class="category-grid">')[1].split('<div class="catalog-help">')[0]
    for path, name in re.findall(r'<a href="([^"]+)">([^<]+)</a>', assortment):
        labels.setdefault(path.split("#")[0], []).append(unescape(name))
    return labels


def manufacturer_sources(slugs):
    entries = []
    for slug in slugs:
        source = MANUFACTURER_LINKS[slug]
        links = ' · '.join(f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in source["links"])
        entries.append(f'          <li><strong>{escape(source["brand"])}</strong> · {links}</li>')
    return "\n".join(entries)


def search_preview(slug, group):
    """Заголовок и описание основаны на открытых ценах этой страницы."""
    names = {
        "gaz-parts": "Запчасти для ГАЗели и ГАЗ",
        "vaz-parts": "Запчасти ВАЗ и LADA",
        "uaz-parts": "Запчасти УАЗ",
        "automotive-chemicals": "Незамерзайка и автохимия",
        "heater-cores": "Радиаторы печки",
        "cylinder-heads": "Головки блока цилиндров (ГБЦ)",
        "clutch-components": "Комплекты и диски сцепления",
    }
    label = names.get(slug, group.get("page_heading", group["name"]))
    rows = retail.prices_for(slug)
    if slug == retail.COOLANT:
        return ("Антифриз G11, G12, G12+, G13 и тосол в СПб — цены | Вояж-СПб",
                "Сравните цены на антифриз и тосол по классу и массе канистры. Подбор охлаждающей жидкости для ВАЗ, ГАЗ и УАЗ. Маршала Говорова, 10, круглосуточно.")
    if not rows:
        return (f"{label} в Санкт-Петербурге — Вояж-СПб",
                group["description"] + " Уточните цену и наличие в «Вояж-СПб» на Маршала Говорова, 10.")
    title = f"{label} в СПб — цены | Вояж-СПб"
    offers = []
    for name, price, multiple in rows[:2]:
        amount = f"{price:,}".replace(",", " ")
        offers.append(f"{name} {'от ' if multiple else '— '}{amount} ₽.")
    place = "Круглосуточный магазин автозапчастей в Санкт-Петербурге, ул. Маршала Говорова, 10."
    if len(" ".join(offers)) > 82:
        place = "Санкт-Петербург, Маршала Говорова, 10. Открыто 24/7."
    return title, " ".join([*offers, place])


ICONS = json.loads((DATA / "icons.json").read_text())
TEMPLATE = Template((DATA / "group.html").read_text())
VERSION = "vitrina-20261229-1"
MOTOR, GEAR = "motor-oils", "transmission-oils"
GROUPS[KIT_ADVICE] = {
    "name": "Комплект для ТО",
    "description": "Подбор масла и расходников для технического обслуживания ВАЗ, ГАЗ и УАЗ.",
    "selection": "Для подбора комплекта укажите марку, модель, год выпуска, двигатель и пробег. Пригодится VIN или перечень работ из сервисной книжки.",
    "related": [MOTOR, "oil-and-air-filters", "air-ducts-cabin-filters", "ignition-and-glow-plugs", "brake-pads-discs"],
}
DEPARTMENTS = {
    "car-care": "Автохимия", "engine": "Двигатель", "maintenance": "Расходники и ТО",
    "gearbox": "Трансмиссия", "electrical": "Электрика", "brakes": "Тормоза",
    "chassis": "Подвеска и руль", "cooling": "Охлаждение", "climate": "Отопление и климат",
    "bodywork": "Кузов", "exhaust": "Выхлопная система", "equipment": "Аксессуары",
    "brands": "По марке автомобиля",
}
# У каждой группы одна карточка, даже если на неё ссылаются несколько разделов.
MEMBERSHIP = {slug: [key] for key, section in SECTIONS.items() if section.get("overview")
              for slug in [section["overview"], *section["groups"]]}
for slug in MANUFACTURER_LINKS:
    MEMBERSHIP[slug] = ["brands"]
MEMBERSHIP[KIT_ADVICE] = ["maintenance"]
for slug in (MOTOR, GEAR):
    MEMBERSHIP[slug].append("maintenance")

FIRST = [retail.COOLANT, "accumulators", MOTOR, GEAR, "brake-pads-discs", "automotive-chemicals",
         "wiper-blades", KIT_ADVICE, "oil-and-air-filters", "ignition-and-glow-plugs",
         "shocks-and-struts", "alternators-and-starters", "headlights-and-bulbs"]
LABELS = {
    "automotive-chemicals": "Незамерзайка", "brake-pads-discs": "Колодки и диски",
    "air-ducts-cabin-filters": "Фильтры салона и воздуховоды", "spark-plugs-filters": "Свечи и фильтры для ТО",
    "clutch-components": "Сцепление", "vaz-parts": "ВАЗ и LADA", "gaz-parts": "ГАЗ и ГАЗель",
    "uaz-parts": "УАЗ", "accessories": "Инструменты", "consumables": "Смазки и герметики",
    "engine-parts": "Детали двигателя", "electrical-system": "Автоэлектрика",
    "suspension": "Рулевое управление", "body-parts": "Детали кузова",
    "transmission": "КПП, сцепление и мосты", "braking-system": "Тормозные цилиндры и тросы",
    "cooling-system": "Термостаты и бачки", "climate-system": "Детали печки",
    "exhaust-system": "Выхлопные трубы и коллекторы",
}
PICTURES = {MOTOR: OILS, KIT_ADVICE: "oil-and-air-filters"}
PRICES = {slug: retail.prices_for(slug) for slug in GROUPS}


def group_path(slug):
    return {"accumulators": BATTERY, KIT_ADVICE: KIT}.get(slug, f"catalog/{slug}.html")


def label(slug):
    return escape(LABELS.get(slug, GROUPS[slug]["name"]))


def icon(key, size=18):
    return (f'<svg width="{size}" height="{size}" aria-hidden="true" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            + ICONS.get(key, ICONS["grid"]) + '</svg>')


def photo(slug, root="", lazy=False):
    mode = ' loading="lazy"' if lazy else ''
    if slug == KIT_ADVICE:
        return ('<span class="bundle">' + photo(MOTOR, root, lazy) +
                photo("oil-and-air-filters", root, lazy) + '</span>')
    return (f'<img src="{root}assets/catalog/{PICTURES.get(slug, slug)}.jpg" '
            f'width="512" height="512" alt=""{mode} decoding="async" />')


def json_script(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def oil_index():
    """Искать по названиям из обоих прайсов, показывать цену группы из видимой таблицы."""
    result = []
    position = {slug: {(kind, size): i for i, (kind, size, _) in enumerate(retail.matrix_rows(slug))}
                for slug in retail.OIL_PAGES}
    for (name, kind, size), price in retail.OIL_ITEMS.items():
        slug = retail.oil_group(kind)
        result.append([name, retail.TYPES[kind], size, price, slug, position[slug][retail.oil_grade(name, kind), size]])
    return result


def card(slug, aliases, lazy):
    group = GROUPS[slug]
    names = [group["name"], group["description"], *aliases.get(group_path(slug), [])]
    names.extend(DEPARTMENTS[section] for section in MEMBERSHIP[slug])
    rows = PRICES[slug]
    sample, price, selected = "Цена по запросу", "", ""
    if slug == KIT_ADVICE:
        sample, price = "По модели и пробегу", '<strong class="pricehint">Цены по позициям</strong>'
    elif rows:
        wanted = {MOTOR: "5W-30, 4 л", GEAR: "75W-90, 1 л", OILS: "Промывочное, 4 л"}
        selected = next((i for i, row in enumerate(rows) if row[0] == wanted.get(slug)), 0)
        if slug == "accumulators":
            selected = min(range(len(rows)), key=lambda i: rows[i][1])
        sample, value, multiple = rows[selected]
        sample = sample.removeprefix("Антифриз ").removeprefix("Аккумуляторы ").removeprefix("Незамерзайка ")
        sample = sample.replace("Бескаркасные щётки стеклоочистителя", "Бескаркасные")
        if slug == "brake-pads-discs":
            sample = sample.replace("тормозные ", "")
        if sample == group["name"]:
            sample = ""
        price = retail.money(value, multiple)
    return f'''          <a class="card" id="{slug}" href="{group_path(slug)}" data-sections="{' '.join(MEMBERSHIP[slug])}" data-example="{selected}" data-terms="{escape(' '.join(names))}">
            {photo(slug, lazy=lazy)}
            <span class="item"><b>{label(slug)}</b><span class="sample">{escape(sample)}</span>{price}</span>
            <span class="go">{icon("arrow")}</span>
          </a>'''


def listing(home):
    aliases = assortment_labels(home)
    cards = "\n".join(card(slug, aliases, i >= 6) for i, slug in enumerate(dict.fromkeys([*FIRST, *GROUPS])))
    links = []
    for key, name in {"": "Все группы", **DEPARTMENTS}.items():
        href = "catalog.html" + ("?category=" + key if key else "")
        active = '' if key else ' active'
        count = sum(key in tags for tags in MEMBERSHIP.values())
        number = f"<small>{count}</small>" if key else ""
        links.append(f'<a class="cat{active}" data-cat="{key}" href="{href}">{icon(key)}<span>{name}</span>{number}</a>')
    return f'''      <div class="wrap listing">
        <aside class="side" aria-label="Разделы каталога">
          <h2>Разделы</h2>
          {chr(10).join(links)}
        </aside>
        <section class="gridMain">
          <div class="title"><h1>Каталог автозапчастей</h1><span id="catalog-status" class="num" role="status">{len(GROUPS)} групп</span></div>
          <button id="reset-filters" type="button" class="reset" hidden>Сбросить поиск</button>
          <div class="empty" hidden>
            {icon("search", 28)}<h2>Ничего не нашли</h2><p>Попробуйте другое название или снимите фильтр.</p>
            <button class="dark" id="show-coolant" type="button" hidden>Все фасовки антифризов</button>
          </div>
          <div class="cards">
{cards}
          </div>
          <p class="legend">Цены ориентировочные. Стоимость и наличие уточните перед поездкой.</p>
          <details class="tip" id="manufacturer-guides">
            <summary>{icon("info")}Руководства ГАЗ, LADA и УАЗ{icon("down")}</summary>
            <ul>{manufacturer_sources(MANUFACTURER_LINKS)}</ul>
          </details>
        </section>
      </div>
      <script type="application/json" id="price-index">{json_script(PRICES)}</script>
      <script type="application/json" id="oil-index">{json_script(oil_index())}</script>'''
def stamp(slug):
    if not PRICES[slug]:
        return ""
    unit = {KIT_ADVICE: "за отдельные товары", retail.COOLANT: "за канистру",
            "accumulators": "за аккумулятор"}.get(slug, "в рублях")
    dates = [retail.COOLANT_DATE if slug == retail.COOLANT else retail.DATE]
    if slug in retail.OIL_PAGES:
        unit = "за упаковку"
        fresh = {(n, k, v) for n, k, v, _ in retail.PRICES["oils"]}
        used = {retail.DATE if item in fresh else retail.OIL_DATE for item in retail.OIL_ITEMS
                if retail.oil_group(item[1]) == slug}
        dates = list(dict.fromkeys(d for d in (retail.OIL_DATE, retail.DATE) if d in used))
    date = ("Прайсы" if len(dates) > 1 else "Прайс") + " от " + " и ".join(dates)
    return f'<div class="stamp"><span>Цены {unit}</span><i></i><span>{escape(date)}</span></div>'


def guide(slug, root):
    group = GROUPS[slug]
    title, advice = ADVICE[slug]
    extra = ""
    if slug in MANUFACTURER_LINKS:
        extra = f'<ul>{manufacturer_sources([slug])}</ul>'
    elif slug in retail.OIL_PAGES | {retail.COOLANT, "accumulators", KIT_ADVICE}:
        extra = f'<p><a href="{root}catalog.html#manufacturer-guides">Руководства ГАЗ, LADA и УАЗ</a></p>'
    if slug == KIT_ADVICE:
        extra += ('<p id="maintenance-vehicles">Для ВАЗ и LADA, ГАЗели и УАЗ проверим фильтры по двигателю и году выпуска. '
                  'Масло, тормозные колодки и охлаждающую жидкость подбираем по перечню работ.</p>')
    if slug == "accumulators":
        extra += ('<p id="battery-specs">Для ВАЗ и LADA, ГАЗели или УАЗ сверьте расположение клемм, '
                  'ёмкость в А·ч и пусковой ток. Измерьте длину, ширину и высоту корпуса.</p>')
    if slug == "braking-system":
        extra += "<p>Если нужна тормозная жидкость, уточните спецификацию из руководства автомобиля.</p>"
    if slug == "gaz-parts":
        extra += (DATA / "gaz-parts-details.html").read_text().strip()
    paragraphs = [group.get("intro"), group["selection"]]
    if slug == "accumulators":
        paragraphs = ["Пришлите фото этикетки аккумулятора и клемм."]
    body = "".join(f"<p>{escape(text)}</p>" for text in dict.fromkeys(paragraphs) if text)
    return f'''        <details class="tip" id="selection-advice">
          <summary>{icon("info", 19)}Что уточнить при подборе{icon("down", 17)}</summary>
          {body}
          <h2>{escape(title)}</h2>
          <p>{escape(advice)}</p>
{extra}
        </details>'''


def detail(slug, root):
    department = MEMBERSHIP[slug][0]
    children = [key for key, tags in MEMBERSHIP.items()
                if department in tags and key != slug and SECTIONS.get(department, {}).get("overview") == slug]
    related = children or list(GROUPS[slug]["related"])
    if slug == "uaz-parts":
        related.append(GEAR)
    if slug == "oil-and-air-filters":
        related.append("air-ducts-cabin-filters")
    if slug == KIT_ADVICE:
        related.append(retail.COOLANT)
    links = "\n".join(f'          <a href="{root}{group_path(other)}">{label(other)}{icon("right", 15)}</a>'
                      for other in dict.fromkeys(related) if other != slug)
    heading = {KIT_ADVICE: "Комплект для ТО ВАЗ, ГАЗ и УАЗ",
               "accumulators": "Аккумуляторы для ВАЗ, ГАЗ и УАЗ"}.get(slug, label(slug))
    css = " oils" if slug in retail.OIL_PAGES else ""
    return f'''      <div class="wrap detail{css}">
        <nav class="crumb" aria-label="Путь к группе">
          <a data-catalog-return href="{root}catalog.html#{slug}">{icon("back", 17)}<span>Каталог</span></a>
          {icon("right", 14)}
          <a data-section href="{root}catalog.html?category={department}">{DEPARTMENTS[department]}</a>
        </nav>
        <div class="headline">
          <div><h1>{heading}</h1>{stamp(slug)}</div>
          <figure>{photo(slug, root)}</figure>
        </div>
        <div id="retail-prices" class="pricetable">{retail.table(slug)}</div>
{guide(slug, root)}
        <nav class="related" aria-label="Смежные группы">
{links}
        </nav>
      </div>'''


def page(slug, home, contacts):
    index = not slug
    path = "catalog.html" if index else group_path(slug)
    root = "../" if path.startswith("catalog/") else ""
    crumbs = [("Главная", ""), ("Каталог", "catalog.html")]
    if index:
        name = "Каталог автозапчастей"
        title = "Запчасти ВАЗ, ГАЗ и УАЗ в СПб — каталог и цены | Вояж-СПб"
        meta = ("Каталог автозапчастей и цены на масла, аккумуляторы, фильтры и антифриз для ВАЗ, ГАЗ и УАЗ. "
                "Санкт-Петербург, Маршала Говорова, 10. Открыто 24/7.")
        scripts = '<script src="oil-search.js?v=2" defer></script>\n    '
        scripts += f'<script src="catalog.js?v={VERSION}" defer></script>'
    else:
        group = GROUPS[slug]
        name = group["name"]
        title, meta = search_preview(slug, group)
        if slug in ("accumulators", KIT_ADVICE):
            title = f"{name} для ВАЗ, ГАЗ и УАЗ в СПб — цены | Вояж-СПб"
        if slug == KIT_ADVICE:
            meta = "Фильтры, свечи и моторное масло для ТО ВАЗ, ГАЗ и УАЗ. Цены на отдельные расходники и подбор комплекта по двигателю и пробегу в Санкт-Петербурге."
        if slug in retail.OIL_PAGES:
            meta = group["description"] + " Минимальные цены по объёму упаковки. Вояж-СПб, Маршала Говорова, 10. Круглосуточно."
        crumbs.append((name, path))
        scripts = f'<script src="{root}group.js?v={VERSION}" defer></script>'
    schema = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": item, "item": BASE + url}
        for i, (item, url) in enumerate(crumbs, 1)
    ]}
    options = "\n".join(f'<option value="{key}">{text}</option>'
                        for key, text in {"": "Все разделы", **DEPARTMENTS}.items())
    return TEMPLATE.substitute(
        slug=slug, view="home" if index else "product", root=root, version=VERSION, scripts=scripts,
        name=escape(name), title=escape(title), meta=escape(meta), canonical=BASE + path, schema=json_script(schema),
        search_icon=icon("search", 21), clear_icon=icon("clear", 17), filter_icon=icon("filter", 17),
        down_icon=icon("down", 15), pin_icon=icon("pin", 20), options=options, contacts=contacts,
        content=listing(home) if index else detail(slug, root),
        analytics=(DATA / "analytics.html").read_text().replace('href="privacy.html"', f'href="{root}privacy.html"'),
    )


def build():
    if sum(len(s["groups"]) for s in SECTIONS.values()) + 1 != len(GROUPS):
        raise ValueError("Повторяется идентификатор группы")
    if not (ADVICE.keys() == GROUPS.keys() == MEMBERSHIP.keys()):
        raise ValueError("Не все группы связаны с разделами и рекомендациями")
    if retail.GROUPS.keys() - GROUPS.keys():
        raise ValueError("В прайсе есть неизвестные группы")
    for slug, group in GROUPS.items():
        if not (SITE / "assets/catalog" / (PICTURES.get(slug, slug) + ".jpg")).is_file():
            raise ValueError(f"Отсутствует иллюстрация для {slug}")
        if any(other not in GROUPS or other == slug for other in group["related"]):
            raise ValueError(f"Проверьте связи группы {slug}")
    home = (SITE / "index.html").read_text()
    header = HEADER.search(home)[0].replace('href="#"', 'href="index.html"').replace('href="#', 'href="index.html#')
    footer = FOOTER.search(home)[0].replace('href="#contacts"', 'href="index.html#contacts"')
    privacy = SITE / "privacy.html"
    privacy_footer = footer.replace('href="privacy.html">Конфиденциальность', 'href="index.html">На главную')
    privacy.write_text(with_layout(privacy.read_text(), header, privacy_footer))
    actions = home.split('<nav class="mobile-contact-bar"', 1)[1].split('</nav>', 1)[0]
    phone = re.search(r'href="(tel:[^"]+)"', actions)[1]
    messenger = re.search(r'href="(https://max\.ru/[^"]+)"', actions)[1]
    contacts = (f'<a class="call" href="{phone}">{icon("phone")}Позвонить</a>'
                f'<a class="max" href="{escape(messenger)}" target="_blank" rel="noopener">'
                f'{icon("chat")}<span>Написать в </span>MAX</a>')
    (SITE / "catalog").mkdir(exist_ok=True)
    (SITE / "catalog.html").write_text(page("", home, contacts))
    for slug in GROUPS:
        (SITE / group_path(slug)).write_text(page(slug, home, contacts))
    sitemap = SITE / "sitemap.xml"
    sitemap.write_text(replace_block(sitemap.read_text(), "groups",
        "\n".join(f"  <url><loc>{BASE}{group_path(slug)}</loc></url>"
                  for slug in GROUPS if slug not in {"accumulators", KIT_ADVICE})))


if __name__ == "__main__":
    build()
