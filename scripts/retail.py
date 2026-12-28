"""Цены витрины. Источник карточек и обеих версий таблиц — одни и те же строки."""
import json
import re
from html import escape, unescape
from pathlib import Path

DATA = Path(__file__).parent / 'catalog'
PRICES = json.loads((DATA / 'retail.json').read_text(encoding='utf-8'))
DATE = PRICES['date']
GROUPS = PRICES['groups']
BRANDS = PRICES['brands']
COOLANT = 'antifreeze-and-coolant'
COOLANTS = json.loads((DATA / 'coolant.json').read_text(encoding='utf-8'))
COOLANT_DATE = COOLANTS['date']
OILS = 'oils-coolant-brake-fluid'
TYPES = {'motor': 'Моторное', 'gear': 'Трансмиссионное', 'atf': 'ATF', 'other': 'Другое'}
OIL_GROUPS = {'motor': 'motor-oils', 'gear': 'transmission-oils', 'atf': 'transmission-oils', 'other': OILS}
OIL_PAGES = set(OIL_GROUPS.values())


def oil_group(kind):
    return OIL_GROUPS[kind]


def oil_grade(name, kind):
    sae = re.search(r'(?<![0-9])[0-9]{1,2}W-[0-9]{2}', name)
    if sae:
        return sae[0]
    if '2-Т' in name or '2Т' in name:
        return '2Т'
    return 'ATF' if kind == 'atf' else name


def merge_oils():
    """Объединить два прайса по товару и фасовке. При совпадении важнее свежий прайс."""
    html = (DATA / f'{OILS}-details.html').read_text(encoding='utf-8')
    head, rest = html.split('<tbody>')
    old_date = re.search(r'Цены за упаковку на (\d{2}\.\d{2}\.\d{4})', head)[1]
    items = {}
    for attrs, body in re.findall(r'<tr([^>]*)>(.*?)</tr>', rest.partition('</tbody>')[0], re.S):
        name = unescape(re.search(r'class="oil-name">([^<]+)', body)[1])
        kind = re.search(r'data-category="oil-([^"]+)"', attrs)[1]
        volume = re.search(r'data-volume="([^"]+)"', attrs)[1]
        price = int(re.search(r'<data value="(\d+)"', body)[1])
        key = (name, kind, volume)
        items[key] = min(price, items.get(key, price))
    fresh = {}
    for name, kind, volume, price in PRICES['oils']:
        key = (name, kind, volume)
        fresh[key] = min(price, fresh.get(key, price))
    items.update(fresh)
    return items, old_date


OIL_ITEMS, OIL_DATE = merge_oils()


def grade_order(grade):
    match = re.match(r'([0-9]+)W-([0-9]+)', grade)
    return (0, int(match[1]), int(match[2])) if match else (1, 0, grade)


def group_oils():
    groups = {slug: {} for slug in OIL_PAGES}
    for (name, kind, volume), price in OIL_ITEMS.items():
        sizes = groups[oil_group(kind)].setdefault(oil_grade(name, kind), {})
        sizes[volume] = min(price, sizes.get(volume, price))
    return {slug: dict(sorted(grades.items(), key=lambda pair: grade_order(pair[0])))
            for slug, grades in groups.items()}


MATRICES = group_oils()
MATRICES[COOLANT] = dict(COOLANTS['prices'])


def matrix_rows(slug):
    """Индекс одинаков в поиске, в ячейке таблицы и в строке мобильной версии."""
    for kind, sizes in MATRICES[slug].items():
        for size in sorted(sizes, key=float):
            yield kind, size, sizes[size]


def prices_for(slug):
    if slug in MATRICES:
        rows = []
        for kind, size, price in matrix_rows(slug):
            if slug == COOLANT:
                label = kind if kind == 'Тосол' else 'Антифриз ' + kind
                name = f'{label}, {size} кг'
            else:
                name = f'{kind}, {size.replace(".", ",")} л'
            rows.append([name, price, True])
        return rows
    if slug in BRANDS:
        return BRANDS[slug]
    if slug == 'maintenance-kit':
        return [r for key in ('oil-and-air-filters', 'air-ducts-cabin-filters',
                              'spark-plugs-filters', 'ignition-and-glow-plugs')
                for r in GROUPS.get(key, []) if re.search('фильтр|свечи зажигания', r[0], re.I)]
    if slug == 'spark-plugs-filters':
        return GROUPS.get(slug, []) + [r for r in GROUPS['ignition-and-glow-plugs'] if 'зажигания' in r[0]]
    return GROUPS.get(slug, [])


def money(price, variants=True):
    amount = f'{price:,}'.replace(',', '\xa0')
    prefix = '<small>от </small>' if variants else ''
    return f'<strong class="money">{prefix}<data value="{price}">{amount} ₽</data></strong>'


def line(index, name, price, variants=True):
    return f'<div data-price-index="{index}"><span>{escape(name)}</span>{money(price, variants)}</div>'


def neat(kind):
    return 'Универсальный' if kind == 'универсальный' else kind


def litres(size):
    return size.replace('.', ',') + ' л'


def pressed(active):
    return 'true' if active else 'false'


def matrix(slug):
    coolant = slug == COOLANT
    entries = MATRICES[slug]
    indices = {(kind, size): i for i, (kind, size, _) in enumerate(matrix_rows(slug))}
    sizes = sorted({size for _, size in indices}, key=float)
    current = '5' if '5' in sizes else sizes[0]
    selected = next((k for k in ('G12+', *entries) if current in entries.get(k, {})), None)
    if coolant:
        heading, css = 'Тип жидкости', 'matrix'
    else:
        heading, css = 'Тип масла', 'matrix oilsTable'
    head = [f'<th scope="col">{heading}</th>']
    for size in sizes:
        if coolant:
            head.append(f'<th scope="col" class="{"marked" if size == current else ""}">'
                        f'<button type="button" data-mass="{size}" aria-pressed="{pressed(size == current)}">'
                        f'{size} кг</button></th>')
        else:
            head.append(f'<th scope="col">{litres(size)}</th>')
    rows = []
    for kind, prices in entries.items():
        label = escape(neat(kind))
        attrs = ''
        if coolant:
            attrs = f' data-kind="{escape(kind)}" class="{"chosen" if kind == selected else ""}"'
        cells = [f'<th scope="row">{label}</th>']
        for size in sizes:
            marked = ' class="marked"' if coolant and size == current else ''
            if size not in prices:
                cells.append(f'<td{marked}><span aria-label="Нет цены">—</span></td>')
                continue
            index = indices[kind, size]
            price = prices[size]
            if coolant:
                active = pressed(kind == selected and size == current)
                cells.append(f'<td{marked}><button type="button" data-choose="{escape(kind)}|{size}" '
                             f'data-price-index="{index}" aria-pressed="{active}" '
                             f'aria-label="{label}, {size} кг, от {price} рублей">{money(price)}</button></td>')
            else:
                cells.append(f'<td data-price-index="{index}">{money(price)}</td>')
        rows.append(f'<tr{attrs}>{"".join(cells)}</tr>')
    desktop = (f'<div class="desktopMatrix"><table class="{css}"><thead><tr>{"".join(head)}</tr></thead>'
               f'<tbody>{"".join(rows)}</tbody></table>'
               '<p class="legend">Прочерк означает, что для этой фасовки нет цены в прайсе.</p></div>')
    if coolant:
        buttons = ''.join(f'<button type="button" data-mass="{s}" aria-pressed="{pressed(s == current)}">'
                          f'{s} кг</button>' for s in sizes)
        weights = []
        for size in sizes:
            hidden = '' if size == current else ' hidden'
            items = ''.join(line(indices[kind, size], neat(kind), prices[size])
                            for kind, prices in entries.items() if size in prices)
            weights.append(f'<div class="variants" data-weight="{size}"{hidden}>{items}</div>')
        mobile = ('<div class="mobileMatrix"><b class="micro">Вес канистры</b>'
                  f'<div class="pills weights">{buttons}</div>{"".join(weights)}</div>')
        return desktop + mobile

    grades = []
    for kind, prices in entries.items():
        items = ''.join(line(indices[kind, size], litres(size), prices[size])
                        for size in sorted(prices, key=float))
        grades.append(f'<div class="grade"><b>{escape(kind)}</b><div class="variants">{items}</div></div>')
    mobile = f'<div class="mobileMatrix oilGrouped">{"".join(grades)}</div>'
    # Старые ссылки работают на обеих ширинах экрана, вне скрываемых таблиц.
    anchors = ''.join(f'<span id="oil-{kind}"></span>' for kind in OIL_GROUPS if oil_group(kind) == slug)
    return f'<div id="oil-prices">{anchors}{desktop}{mobile}</div>'


def table(slug):
    rows = prices_for(slug)
    if not rows:
        return '<p class="blank">Цену и наличие уточните в магазине.</p>'
    if slug in MATRICES:
        return matrix(slug)
    items = ''.join(line(i, name, price, variants) for i, (name, price, variants) in enumerate(rows))
    return f'<div class="variants">{items}</div>'
