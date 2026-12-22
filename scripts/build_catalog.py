#!/usr/bin/env python3
"""Собрать статический каталог из scripts/catalog/groups.json, включая страницы групп и Sitemap."""

import json
import re
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "dist"
DATA = ROOT / "scripts/catalog"
BASE = "https://xn----btbbq3bin3i.xn--p1ai/"
BATTERY = "akkumulyatory.html"
KIT = "komplekt-dlya-to.html"
OILS = "oils-coolant-brake-fluid"
SECTIONS = json.loads((DATA / "groups.json").read_text())
GROUPS = {slug: group for section in SECTIONS.values() for slug, group in section["groups"].items()}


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


FOOTER = re.compile(r"    <footer\b.*?</footer>", re.S)


def with_footer(page, footer):
    """Обновить общий подвал вместе с закреплёнными кнопками без клиентского JS."""
    page, count = FOOTER.subn(lambda _: footer, page)
    if count != 1:
        raise ValueError("На странице должен быть ровно один подвал")
    return page


def render_sections():
    sections = []
    for key, section in SECTIONS.items():
        cards = []
        for slug, group in section["groups"].items():
            cards.append(f'''          <article class="catalog-card" id="{slug}">
            <img src="assets/catalog/{slug}.jpg" width="512" height="512" alt="" loading="lazy" decoding="async" />
            <div>
              <h3><a href="{group_path(slug)}">{escape(group["name"])}</a></h3>
              <p>{escape(group["description"])}</p>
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
    if slug == OILS:
        extra_head = ('    <link rel="stylesheet" href="../oil-catalog.css?v=3" />\n'
                      '    <script src="../oil-catalog.js?v=2" defer></script>\n')
        intro_link = '            <a href="#oil-prices">Масла и цены ↓</a>\n'
    return layout["template"].substitute(
        name=escape(group["name"]), description=escape(group["description"]),
        heading=heading, details=details, extra_head=extra_head, intro_link=intro_link,
        selection=escape(group["selection"]), slug=slug, canonical=BASE + path,
        meta=escape(group["description"] + " Уточните цену и наличие в «Вояж-СПб» на Маршала Говорова, 10."),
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
    for slug, group in GROUPS.items():
        if not (SITE / "assets/catalog" / (slug + ".jpg")).is_file():
            raise ValueError(f"Отсутствует иллюстрация группы {slug}")
        if any(other not in GROUPS or other == slug for other in group["related"]):
            raise ValueError(f"Проверьте связи группы {slug}")
    home = (SITE / "index.html").read_text()
    footer = FOOTER.search(home)[0].replace('href="#contacts"', 'href="index.html#contacts"')
    # Ссылки для быстрого звонка и MAX берём из мобильной панели главной.
    actions = footer.split('<nav class="mobile-contact-bar"', 1)[1]
    nested_footer = re.sub(r'(href|src)="(index\.html|privacy\.html|downloads/|assets/)', r'\1="../\2', footer)
    privacy = SITE / "privacy.html"
    privacy_footer = footer.replace('href="privacy.html">Конфиденциальность', 'href="index.html">На главную')
    privacy.write_text(with_footer(privacy.read_text(), privacy_footer))

    index = SITE / "catalog.html"
    html = with_footer(add_analytics(index.read_text()), footer)
    html = replace_block(html, "catalog-groups", render_sections())
    options = ['            <option value="">Все категории</option>'] + [
        f'            <option value="{key}">{escape(section["title"])}</option>'
        for key, section in SECTIONS.items()
    ]
    html = replace_block(html, "category-options", "\n".join(options))
    index.write_text(html)
    # Одна панель поиска на всех страницах. В карточке форма открывает каталог по GET.
    toolbar = html.split("<!-- catalog-toolbar:start -->\n")[1].split("\n    <!-- catalog-toolbar:end -->")[0]
    toolbar = toolbar.replace('class="catalog-tools" hidden', 'class="catalog-tools"')
    toolbar, count = re.subn(r'<button class="catalog-reset"[^>]*>.*?</button>',
                             '<button class="group-submit" type="submit">Найти</button>', toolbar)
    assert count == 1, "Проверьте разметку кнопки формы каталога"
    header = re.search(r"    <header\b.*?</header>", html, re.S)[0]
    layout = dict(template=Template((DATA / "group.html").read_text()), toolbar=toolbar,
                  header=header.replace('href="./"', 'href="../"').replace('src="assets/', 'src="../assets/'),
                  footer=nested_footer,
                  phone=re.search(r'href="(tel:[^"]+)"', actions)[1],
                  messenger=re.search(r'href="(https://max\.ru/[^"]+)"', actions)[1])
    (SITE / "catalog").mkdir(exist_ok=True)
    for section in SECTIONS.values():
        for slug, group in section["groups"].items():
            if slug != "accumulators":
                (SITE / group_path(slug)).write_text(render_group(slug, group, section, layout))
    for path in [BATTERY, KIT]:
        page = SITE / path
        html = with_footer(add_analytics(page.read_text()), footer)
        page.write_text(replace_block(html, "group-toolbar", toolbar))
    sitemap = SITE / "sitemap.xml"
    sitemap.write_text(replace_block(sitemap.read_text(), "groups",
        "\n".join(f"  <url><loc>{BASE}{group_path(slug)}</loc></url>"
                  for slug in GROUPS if slug != "accumulators")))


if __name__ == "__main__":
    build()
