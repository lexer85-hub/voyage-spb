#!/usr/bin/env python3
"""Собрать статический каталог из scripts/catalog/groups.json, включая страницы групп и Sitemap."""

import json
import re
from html import escape, unescape
from pathlib import Path
from string import Template

import retail
from factories import GENITIVE, display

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


CONTACTS = json.loads((DATA / "contacts.json").read_text())


def assortment_labels(home):
    """Поиск учитывает названия, под которыми детали показаны на главной."""
    labels = {}
    assortment = home.split('<div class="category-grid">')[1].split('</dialog>')[0]
    for path, name in re.findall(r'<a href="([^"]+)">([^<]+)</a>', assortment):
        labels.setdefault(path.split("#")[0], []).append(unescape(name))
    return labels


def manufacturer_sources(slugs):
    entries = []
    for slug in slugs:
        source = MANUFACTURER_LINKS[slug]
        links = ' · '.join(f'<a href="{escape(url)}">{escape(display(label))}</a>' for label, url in source["links"])
        entries.append(f'          <li><strong>{escape(display(source["brand"]))}</strong> · {links}</li>')
    return "\n".join(entries)


def search_preview(slug, group):
    """Цена в сниппете относится к конкретной строке того же открытого прайса."""
    rows = PRICES[slug]
    title = group["seo_title"] + (" в СПб — цены" if rows else " в Санкт-Петербурге") + " | Вояж-СПб"
    summary = group["seo_summary"]
    if not rows:
        return title, f"{summary} Уточните цену и наличие в «Вояж-СПб» на Маршала Говорова, 10."
    # У комплекта стоимость отдельных позиций, а не цена всего набора.
    example = {"motor-oils": "5W-30, 4 л", "transmission-oils": "75W-90, 1 л",
               "accumulators": "Аккумуляторы 60 А·ч", retail.COOLANT: "Антифриз G12, 5 кг"}
    if slug != KIT_ADVICE:
        chosen = next((row for row in rows if row[0] == example.get(slug)), rows[0])
        name, price, multiple = chosen
        amount = f"{price:,}".replace(",", " ")
        offer = f"{name} {'от ' if multiple else '— '}{amount} ₽."
        if len(summary) + len(offer) <= 120:
            summary += " " + offer
    place = ("Санкт-Петербург, Маршала Говорова, 10. Открыто 24/7."
             if len(summary) <= 105 else "СПб, Маршала Говорова, 10. 24/7.")
    return title, f"{summary} {place}"


ICONS = json.loads((DATA / "icons.json").read_text())
TEMPLATE = Template((DATA / "group.html").read_text())
VERSION = "store-20261230-3"
MOTOR, GEAR = "motor-oils", "transmission-oils"
GROUPS[KIT_ADVICE] = json.loads((DATA / "maintenance-kit.json").read_text())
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
ORDER = list(dict.fromkeys([*FIRST, *GROUPS]))
LABELS = {
    "automotive-chemicals": "Незамерзайка", "brake-pads-discs": "Колодки и диски",
    "air-ducts-cabin-filters": "Фильтры салона и воздуховоды", "spark-plugs-filters": "Свечи и фильтры для ТО",
    "clutch-components": "Сцепление", "vaz-parts": "ВАЗ и LADA", "gaz-parts": "ГАЗ и ГАЗель",
    "uaz-parts": "УАЗ", "accessories": "Инструменты", "consumables": "Смазки и герметики",
    "engine-parts": "Детали двигателя", "electrical-system": "Автоэлектрика",
    "suspension": "Рулевое управление", "body-parts": "Детали кузова",
    "transmission": "КПП, сцепление и мосты", "braking-system": "Тормозные цилиндры и тросы",
    "cooling-system": "Термостаты и бачки", "climate-system": "Детали печки",
    "exhaust-system": "Выхлопные трубы и коллекторы", "catalytic-converters": "Катализаторы и крепления",
}
PICTURES = {MOTOR: OILS, KIT_ADVICE: "oil-and-air-filters"}
PRICES = {slug: retail.prices_for(slug) for slug in GROUPS}


def group_path(slug):
    return {"accumulators": BATTERY, KIT_ADVICE: KIT}.get(slug, f"catalog/{slug}.html")


def label(slug):
    return escape(display(LABELS.get(slug, GROUPS[slug]["name"])))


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
    # У бывших обзорных страниц описание охватывает весь раздел, а цены относятся к одной группе.
    overview = any(section.get("overview") == slug for section in SECTIONS.values())
    terms = group["intro"] if overview or slug == "spark-plugs-filters" else group["description"]
    names = [group["name"], terms, *aliases.get(group_path(slug), [])]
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
            <span class="item"><b>{label(slug)}</b><span class="sample">{escape(display(sample))}</span>{price}</span>
            <span class="go">{icon("arrow")}</span>
          </a>'''


def section_link(root, department):
    return (f'<a data-section href="{root}catalog.html?category={department}">'
            f'{DEPARTMENTS[department]}</a>')


def menu(slug, root, *, mobile=False):
    """Одни и те же обычные ссылки в каталоге и на страницах цен."""
    current = MEMBERSHIP[slug][0] if slug else ""
    rows = []
    for key, name in DEPARTMENTS.items():
        expanded = " open" if key == current else ""
        attributes = 'name="mobile-section"' if mobile else f'name="department" id="row-{key}"'
        rows.append(f'          <details class="section" {attributes}{expanded}>')
        rows.append(f'            <summary class="dept" data-expand="{key}">'
                    f'{icon(key, 19)}<span>{name}</span>{icon("down", 16)}</summary>')
        rows.append('            <div class="children">')
        for child in ORDER:
            if key not in MEMBERSHIP[child]:
                continue
            active = ' aria-current="page"' if child == slug and key == current else ""
            text = "Цилиндры и тросы" if child == "braking-system" else label(child)
            rows.append(f'              <a class="child" data-child="{child}" data-from="{key}"'
                        f' href="{root}{group_path(child)}"{active}>{text}</a>')
        rows += ['            </div>', '          </details>']
    return "\n".join(rows)


def layout(root="", *, home=False, privacy=False):
    """Общая навигация, настройки аналитики и ссылки для страниц на обоих уровнях."""
    options = "\n".join(f'<option value="{key}">{text}</option>'
                        for key, text in {"": "Все разделы", **DEPARTMENTS}.items())
    fields = dict(root=root, version=VERSION, options=options,
                  address="#contacts" if home else "/#contacts",
                  search_icon=icon("search", 21), clear_icon=icon("clear", 17),
                  filter_icon=icon("filter", 17), down_icon=icon("down", 15),
                  privacy_link=('<a href="/">На главную</a>' if privacy else
                                f'<a href="{root}privacy.html">Конфиденциальность</a>'))
    fields.update({key: escape(url) for key, url in CONTACTS.items()})
    fields.update({"ico_" + name: icon(name, 20) for name in ICONS})
    for part in ("header", "footer"):
        fields[part] = Template((DATA / (part + ".html")).read_text()).substitute(fields).strip()
    fields["site_assets"] = (f'<link rel="stylesheet" href="{root}shared.css?v={VERSION}" />\n    '
                             f'<script src="{root}shared.js?v={VERSION}" defer></script>')
    fields["analytics"] = (DATA / "analytics.html").read_text().replace('href="privacy.html"', f'href="{root}privacy.html"')
    return fields


def mobile_menu():
    return ('<nav class="mobile-sections" aria-label="Разделы каталога">\n'
            + menu("", "", mobile=True) + '\n        </nav>')


def landing():
    # Ссылки на марки уже размещены над карточками разделов.
    sections = "\n".join(
        f'<a href="catalog.html?category={key}">{photo(SECTIONS[key]["overview"], lazy=True)}'
        f'<span>{escape(name)}</span></a>'
        for key, name in DEPARTMENTS.items() if key != "brands"
    )
    return Template((DATA / "home.html").read_text()).substitute(layout(home=True), sections=sections)


def listing(home):
    aliases = assortment_labels(home)
    names = {name: display(name) for rows in PRICES.values() for name, *_ in rows if name != display(name)}
    cards = "\n".join(card(slug, aliases, i >= 6) for i, slug in enumerate(ORDER))
    return f'''        <section class="gridMain">
          <div class="title"><h1>Каталог автозапчастей</h1><span id="catalog-status" class="num" role="status">{len(GROUPS)} групп</span></div>
          <button id="reset-filters" type="button" class="reset" hidden>Сбросить поиск</button>
          <div class="empty" hidden>
            {icon("search", 28)}<h2>Ничего не нашли</h2><p>Попробуйте другое название или уточните цену и наличие по телефону или в MAX.</p>
            <button class="dark" id="search-all" type="button" hidden>Искать во всех разделах</button>
            <button class="dark" id="show-coolant" type="button" hidden>Все фасовки антифризов</button>
          </div>
          {mobile_menu()}
          <div class="cards">
{cards}
          </div>
          <p class="legend">Цены ориентировочные. Стоимость и наличие уточните перед поездкой.</p>
          <details class="tip" id="manufacturer-guides">
            <summary>{icon("info")}Руководства автозаводов{icon("down")}</summary>
            <ul>{manufacturer_sources(MANUFACTURER_LINKS)}</ul>
          </details>
        </section>
      <script type="application/json" id="price-labels">{json_script(names)}</script>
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
    heading, advice = ADVICE[slug]
    extra = ""
    if slug in MANUFACTURER_LINKS:
        extra = f'<ul>{manufacturer_sources([slug])}</ul>'
    elif slug in retail.OIL_PAGES | {retail.COOLANT, "accumulators", KIT_ADVICE}:
        extra = f'<p><a href="{root}catalog.html#manufacturer-guides">Руководства автозаводов</a></p>'
    if slug == KIT_ADVICE:
        extra += ('<p id="maintenance-vehicles">Цены указаны за отдельные позиции. '
                  'Для расчёта стоимости комплекта уточните количество фильтров, свечей и канистр масла.</p>')
    if slug == "accumulators":
        extra += ('<p id="battery-specs">Сверьте расположение клемм, '
                  'ёмкость в А·ч и пусковой ток. Измерьте длину, ширину и высоту корпуса.</p>')
    if slug == "braking-system":
        extra += "<p>Если нужна тормозная жидкость, уточните спецификацию из руководства автомобиля.</p>"
    if slug == "gaz-parts":
        extra += (DATA / "gaz-parts-details.html").read_text().strip()
    links = "".join(
        f'<a href="{root}{group_path(other)}"><span>{label(other)}</span>{icon("right", 17)}</a>'
        for other in GROUPS[slug]["related"]
    )
    return f'''        <section class="note">
          <h2>{escape(heading)}</h2>
          <p>{escape(advice)}</p>
{extra}
        </section>
        <nav class="related" aria-labelledby="related-title">
          <h2 id="related-title">Другие группы каталога</h2>
          <div>{links}</div>
        </nav>'''


def selection(slug):
    lines = []
    for text in GROUPS[slug]["selection"]:
        line = escape(display(text))
        if slug == "brake-pads-discs":
            for prefix in ("Для дисков", "Для колодок"):
                if line.startswith(prefix):
                    line = f"<b>{prefix}</b>" + line[len(prefix):]
        lines.append(f"<span>{line}</span>")
    return "".join(lines)


def detail(slug, root):
    department = MEMBERSHIP[slug][0]
    heading = {KIT_ADVICE: "Комплект для ТО отечественных автомобилей",
               "accumulators": "Аккумуляторы для отечественных автомобилей"}.get(slug, label(slug))
    if slug in MANUFACTURER_LINKS:
        factory = {"vaz-parts": "ВАЗ", "gaz-parts": "ГАЗ", "uaz-parts": "УАЗ"}[slug]
        heading = "Запчасти для моделей " + GENITIVE[factory]
    intro = escape(display(GROUPS[slug]["intro"]))
    if slug == KIT_ADVICE:
        intro += f' <a href="{root}{group_path(MOTOR)}">Подобрать моторное масло по вязкости и объёму</a>.'
    return f'''        <nav class="crumbs" aria-label="Путь к группе">
          <a data-catalog-return href="{root}catalog.html#{slug}"><span>Весь каталог</span></a>
          {icon("right", 14)}
          {section_link(root, department)}
        </nav>
        <section class="hero">
          <figure>{photo(slug, root)}</figure>
          <div class="copy">
            <h1>{heading}</h1>
            <p class="intro">{intro}</p>
            <section id="selection-advice" class="advice">
              <h2>Что уточнить при подборе</h2>
              <p>{selection(slug)}</p>
            </section>
          </div>
        </section>
        <div class="pricebox">
{stamp(slug)}
          <div id="retail-prices" class="pricetable">{retail.table(slug)}</div>
        </div>
{guide(slug, root)}'''


def page(slug, home):
    index = not slug
    path = "catalog.html" if index else group_path(slug)
    root = "../" if path.startswith("catalog/") else ""
    crumbs = [("Главная", ""), ("Каталог", "catalog.html")]
    if index:
        name = "Каталог автозапчастей"
        title = "Запчасти ВАЗ, ГАЗ и УАЗ в СПб — каталог и цены | Вояж-СПб"
        meta = ("Каталог автозапчастей и цены на масла, аккумуляторы, фильтры и антифриз для ВАЗ, ГАЗ и УАЗ. "
                "Санкт-Петербург, Маршала Говорова, 10. Открыто 24/7.")
        scripts = f'<script src="oil-search.js?v={VERSION}" defer></script>\n    '
        scripts += f'<script src="catalog.js?v={VERSION}" defer></script>'
    else:
        group = GROUPS[slug]
        title, meta = search_preview(slug, group)
        name = group["name"]
        crumbs.append((unescape(label(slug)), path))
        scripts = f'<script src="{root}group.js?v={VERSION}" defer></script>'
    schema = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": item, "item": BASE + url}
        for i, (item, url) in enumerate(crumbs, 1)
    ]}
    return TEMPLATE.substitute(
        layout(root), slug=slug, view="home" if index else "product", scripts=scripts,
        social_image=BASE + ("assets/storefront.jpg" if index else f"assets/catalog/{PICTURES.get(slug, slug)}.jpg"),
        name=escape(name), image_alt=escape(name) if index else label(slug),
        title=escape(title), meta=escape(meta), canonical=BASE + path, schema=json_script(schema),
        view_class="overview" if index else "detail-view", menu=menu(slug, root), count=len(GROUPS),
        menu_icon=icon("menu", 19), grid_icon=icon("grid", 19), close_icon=icon("clear", 22),
        trail='<a href="catalog.html">Весь каталог</a>' if index else section_link(root, MEMBERSHIP[slug][0]),
        content=listing(home) if index else detail(slug, root),
    )


def build():
    if sum(len(s["groups"]) for s in SECTIONS.values()) + 1 != len(GROUPS):
        raise ValueError("Повторяется идентификатор группы")
    if not (ADVICE.keys() == GROUPS.keys() == MEMBERSHIP.keys()):
        raise ValueError("Не все группы связаны с разделами и рекомендациями")
    if retail.GROUPS.keys() - GROUPS.keys():
        raise ValueError("В прайсе есть неизвестные группы")
    for slug, group in GROUPS.items():
        lines = group.get("selection")
        if not group.get("intro") or not isinstance(lines, list) or not lines or not all(lines):
            raise ValueError(f"Нет описания или рекомендаций для группы {slug}")
        if not (SITE / "assets/catalog" / (PICTURES.get(slug, slug) + ".jpg")).is_file():
            raise ValueError(f"Отсутствует иллюстрация для {slug}")
        if len(set(group["related"])) < 3 or any(other not in GROUPS or other == slug for other in group["related"]):
            raise ValueError(f"Проверьте связи группы {slug}")
    home = landing()
    privacy = Template((DATA / "privacy.html").read_text()).substitute(layout(privacy=True))
    (SITE / "index.html").write_text(home)
    (SITE / "privacy.html").write_text(privacy)
    (SITE / "catalog").mkdir(exist_ok=True)
    (SITE / "catalog.html").write_text(page("", home))
    for slug in GROUPS:
        (SITE / group_path(slug)).write_text(page(slug, home))
    sitemap = SITE / "sitemap.xml"
    sitemap.write_text(replace_block(sitemap.read_text(), "groups",
        "\n".join(f"  <url><loc>{BASE}{group_path(slug)}</loc></url>"
                  for slug in GROUPS if slug not in {"accumulators", KIT_ADVICE})))


if __name__ == "__main__":
    build()
