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


def group_path(slug):
    return BATTERY if slug == "accumulators" else f"catalog/{slug}.html"


def replace_block(page, name, body):
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"
    before, rest = page.split(start)
    _, after = rest.split(end)
    return f"{before}{start}\n{body}\n    {end}{after}"


def add_analytics(page):
    script = '    <script src="analytics.js?v=20261122-catalog-group-names" defer></script>'
    if script not in page:
        page = page.replace("  </head>", script + "\n  </head>")
    if 'id="analytics-banner"' not in page:
        page = page.replace("  </body>", (DATA / "analytics.html").read_text() + "  </body>")
    return page


HEADER = re.compile(r"    <header\b.*?</header>", re.S)
FOOTER = re.compile(r"    <footer\b.*?</footer>", re.S)


def with_layout(page, header, footer):
    """Разместить шапку и подвал главной на остальных страницах сайта."""
    for pattern, part in [(HEADER, header), (FOOTER, footer)]:
        page, count = pattern.subn(lambda _: part, page)
        if count != 1:
            raise ValueError("Проверьте шапку и подвал страницы")
    return page


def nested_links(fragment):
    """Относительные ссылки для карточек из dist/catalog/."""
    return re.sub(r'(href|src)="(index\.html|catalog\.html|privacy\.html|downloads/|assets/)',
                  r'\1="../\2', fragment)


def assortment_labels(home):
    """Поиск учитывает названия, под которыми детали показаны на главной."""
    labels = {}
    assortment = home.split('<div class="category-grid">')[1].split('<div class="catalog-help">')[0]
    for path, name in re.findall(r'<a href="([^"]+)">([^<]+)</a>', assortment):
        labels.setdefault(path.split("#")[0], []).append(unescape(name))
    return labels


def oil_index():
    """Собрать данные для поиска из той же таблицы, которую видит покупатель."""
    details = retail.OIL_HTML
    rows = []
    for attrs, body in re.findall(r'<tr([^>]*)>(.*?)</tr>', details.split("<tbody>")[1], re.S):
        name = re.search(r'class="oil-name">([^<]+)', body)[1]
        kind = re.search(r'class="oil-type">([^<]+)', body)[1]
        volume = re.search(r'data-volume="([^"]+)"', attrs)[1]
        price = int(re.search(r'<data value="(\d+)"', body)[1])
        rows.append([unescape(name), kind, volume, price])
    if not rows:
        raise ValueError("Не найдены строки прайса масел")
    return json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")


def render_sections(labels):
    sections = []
    for key, section in SECTIONS.items():
        cards = []
        for slug, group in section["groups"].items():
            names = " ".join(labels.get(group_path(slug), []))
            aliases = f' data-assortment="{escape(names)}"' if names else ""
            cards.append(f'''          <article class="catalog-card" id="{slug}"{aliases}>
            <img src="assets/catalog/{slug}.jpg" width="512" height="512" alt="" loading="lazy" decoding="async" />
            <div>
              <h3><a href="{group_path(slug)}">{escape(group["name"])}</a></h3>
              <p>{escape(group["description"])}</p>{retail.card_prices(slug)}
            </div>
          </article>''')
        sections.append(f'''      <section class="catalog-section" id="{key}" aria-labelledby="{key}-title">
        <h2 id="{key}-title">{escape(section["title"])}</h2>
        <div class="catalog-grid">
{chr(10).join(cards)}
        </div>
      </section>''')
    return "\n".join(sections)


def related_list(slugs):
    links = []
    for slug in slugs:
        name = escape(GROUPS[slug]["name"])
        links.append(f'''          <li><a href="../{group_path(slug)}"><img src="../assets/catalog/{slug}.jpg" width="56" height="56" alt="" loading="lazy" />{name}</a></li>''')
    return "\n".join(links)


def manufacturer_sources(slugs):
    entries = []
    for slug in slugs:
        source = MANUFACTURER_LINKS[slug]
        links = ' · '.join(f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in source["links"])
        entries.append(f'          <li><strong>{escape(source["brand"])}</strong> · {links}</li>')
    return "\n".join(entries)


def selection_advice(slug, catalog_path):
    title, advice = ADVICE[slug]
    link = f'<a href="{catalog_path}#manufacturer-guides">Руководства ГАЗ, LADA и УАЗ</a>'
    sources = ""
    if slug in MANUFACTURER_LINKS:
        sources = f'''
        <ul class="catalog-detail-list">
{manufacturer_sources([slug])}
        </ul>'''
    elif slug in {OILS, "transmission-oils", "antifreeze-and-coolant", "accumulators", KIT_ADVICE}:
        sources = f'\n        <p>{link}</p>'
    return f'''      <section class="catalog-section" id="selection-advice" aria-labelledby="selection-advice-title">
        <h2 id="selection-advice-title">{escape(title)}</h2>
        <p>{escape(advice)}</p>{sources}
      </section>'''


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


def render_group(slug, group, section, layout):
    path = group_path(slug)
    crumbs = [("Главная", ""), ("Каталог", "catalog.html")]
    parent = section.get("overview")
    parent_link = ""
    if parent:
        name = GROUPS[parent]["name"]
        crumbs.append((name, group_path(parent)))
        parent_link = f'        <a href="../{group_path(parent)}">{escape(name)}</a>\n'
    crumbs.append((group["name"], path))
    schema = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": name, "item": BASE + url}
        for i, (name, url) in enumerate(crumbs, 1)
    ]}
    children = next((s["groups"] for s in SECTIONS.values() if s.get("overview") == slug), None)
    heading = escape(group.get("page_heading", group["name"]))
    detail_file = DATA / f"{slug}-details.html"
    details = detail_file.read_text().rstrip() + "\n" if detail_file.is_file() else ""
    extra_head = intro_link = ""
    if slug == "oil-and-air-filters":
        intro_link = '            <a href="air-ducts-cabin-filters.html">Салонные фильтры</a>\n'
    elif slug == "uaz-parts":
        intro_link = f'            <a href="{OILS}.html#oil-gear">Цены на трансмиссионные масла</a>\n'
    elif slug == OILS:
        extra_head = ('    <link rel="stylesheet" href="../oil-catalog.css?v=3" />\n'
                      '    <script src="../oil-search.js?v=2" defer></script>\n'
                      '    <script src="../oil-catalog.js?v=3" defer></script>\n')
        intro_link = '            <a href="#oil-prices">Масла и цены ↓</a>\n'
        intro_link += '            <a href="antifreeze-and-coolant.html#retail-prices">Антифризы и тосол</a>\n'
        details = retail.OIL_HTML
    if slug == retail.COOLANT:
        extra_head += '    <link rel="stylesheet" href="../coolant.css?v=1" />\n'
    if slug == "transmission-oils":
        intro_link += '            <a href="#retail-prices">Сравнить цены ↓</a>\n'
    prices = retail.table(slug)
    if prices and slug not in retail.OIL_PAGES:
        intro_link += '            <a href="#retail-prices">Смотреть цены ↓</a>\n'
    details = prices + details
    title, description = search_preview(slug, group)
    return layout["template"].substitute(
        name=escape(group["name"]), intro=escape(group["intro"]),
        heading=heading, details=details, extra_head=extra_head, intro_link=intro_link,
        advice=selection_advice(slug, "../catalog.html"),
        selection=escape(group["selection"]), slug=slug, canonical=BASE + path,
        title=escape(title), meta=escape(description),
        parent_link=parent_link, schema=json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c"),
        links_title="Группы в этом разделе" if children else "Смежные группы",
        related_links=related_list(children or group["related"]), toolbar=layout["toolbar"].replace('action="catalog.html"', 'action="../catalog.html"'),
        analytics=(DATA / "analytics.html").read_text().replace('href="privacy.html"', 'href="../privacy.html"'),
        header=layout["header"], footer=layout["footer"], phone=layout["phone"], messenger=layout["messenger"],
    )


def build():
    ids = [slug for section in SECTIONS.values() for slug in section["groups"]]
    if len(ids) != len(GROUPS):
        raise ValueError("Идентификатор группы повторяется в нескольких разделах")
    if set(ADVICE) != set(GROUPS) | {KIT_ADVICE}:
        raise ValueError("Проверьте рекомендации по группам каталога и комплекту ТО")
    for slug, group in GROUPS.items():
        if not (SITE / "assets/catalog" / (slug + ".jpg")).is_file():
            raise ValueError(f"Отсутствует иллюстрация группы {slug}")
        if any(other not in GROUPS or other == slug for other in group["related"]):
            raise ValueError(f"Проверьте связи группы {slug}")
    if retail.GROUPS.keys() - GROUPS.keys():
        raise ValueError("Проверьте соответствие прайса разделам каталога")
    home = (SITE / "index.html").read_text()
    header = HEADER.search(home)[0].replace('href="#"', 'href="index.html"')
    header = header.replace('href="#', 'href="index.html#')
    footer = FOOTER.search(home)[0].replace('href="#contacts"', 'href="index.html#contacts"')
    # Ссылки для быстрого звонка и MAX берём из мобильной панели главной.
    actions = footer.split('<nav class="mobile-contact-bar"', 1)[1]
    privacy = SITE / "privacy.html"
    privacy_footer = footer.replace('href="privacy.html">Конфиденциальность', 'href="index.html">На главную')
    privacy.write_text(with_layout(privacy.read_text(), header, privacy_footer))

    index = SITE / "catalog.html"
    html = with_layout(add_analytics(index.read_text()), header, footer)
    html = replace_block(html, "catalog-groups", render_sections(assortment_labels(home)))
    html = replace_block(html, "oil-index", f'    <script type="application/json" id="oil-index">{oil_index()}</script>')
    options = ['            <option value="">Все категории</option>'] + [
        f'            <option value="{key}">{escape(section["title"])}</option>'
        for key, section in SECTIONS.items()
    ]
    html = replace_block(html, "category-options", "\n".join(options))
    html = replace_block(html, "manufacturer-guides", f'''      <aside class="catalog-section" id="manufacturer-guides" aria-labelledby="manufacturer-guides-title">
        <h2 id="manufacturer-guides-title">Руководства ГАЗ, LADA и УАЗ</h2>
        <p>В руководстве для своей модели и года выпуска можно сверить допуски и заправочные объёмы. Список работ для очередного ТО ищите в сервисной книжке, а номера деталей — в каталоге запчастей для нужной модификации.</p>
        <ul class="catalog-detail-list">
{manufacturer_sources(MANUFACTURER_LINKS)}
        </ul>
      </aside>''')
    html = replace_block(html, "prices-date", '      <p class="catalog-caption price-date">Цены ориентировочные. Откройте группу, чтобы сравнить варианты и посмотреть дату прайса.</p>')
    index.write_text(html)
    # Одна панель поиска на всех страницах. В карточке форма открывает каталог по GET.
    toolbar = html.split("<!-- catalog-toolbar:start -->\n")[1].split("\n    <!-- catalog-toolbar:end -->")[0]
    toolbar = toolbar.replace('class="catalog-tools" hidden', 'class="catalog-tools"')
    toolbar, count = re.subn(r'<button class="catalog-reset"[^>]*>.*?</button>',
                             '<button class="group-submit" type="submit">Найти</button>', toolbar)
    assert count == 1, "Проверьте разметку кнопки формы каталога"
    layout = dict(template=Template((DATA / "group.html").read_text()), toolbar=toolbar,
                  header=nested_links(header), footer=nested_links(footer),
                  phone=re.search(r'href="(tel:[^"]+)"', actions)[1],
                  messenger=re.search(r'href="(https://max\.ru/[^"]+)"', actions)[1])
    (SITE / "catalog").mkdir(exist_ok=True)
    for section in SECTIONS.values():
        for slug, group in section["groups"].items():
            if slug != "accumulators":
                (SITE / group_path(slug)).write_text(render_group(slug, group, section, layout))
    for path, slug in [(BATTERY, "accumulators"), (KIT, KIT_ADVICE)]:
        page = SITE / path
        html = with_layout(add_analytics(page.read_text()), header, footer)
        html = replace_block(html, "group-toolbar", toolbar)
        html = replace_block(html, "retail", retail.table(slug).rstrip())
        page.write_text(replace_block(html, "selection-advice", selection_advice(slug, "catalog.html")))
    sitemap = SITE / "sitemap.xml"
    sitemap.write_text(replace_block(sitemap.read_text(), "groups",
        "\n".join(f"  <url><loc>{BASE}{group_path(slug)}</loc></url>"
                  for slug in GROUPS if slug != "accumulators")))


if __name__ == "__main__":
    build()
