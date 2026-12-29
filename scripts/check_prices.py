#!/usr/bin/env python3
"""Сверить поисковые индексы, статические цены и их привязку на двух ширинах экрана."""
import json
import re
from collections import Counter
from html import unescape
from pathlib import Path
from xml.etree import ElementTree as ET

import retail
from factories import display

SITE = Path(__file__).resolve().parents[1] / 'dist'
ROOT = 'https://xn----btbbq3bin3i.xn--p1ai/'


def read_index(html, name):
    block = re.search(fr'<script\b[^>]*id="{name}"[^>]*>(.*?)</script>', html, re.S)
    assert block, name
    return json.loads(block[1])


def price_block(html):
    start = re.search(r'<div\b[^>]*id="retail-prices"[^>]*>', html)
    assert start and 'pricetable' in start[0]
    depth = 1
    for tag in re.finditer(r'</?div\b[^>]*>', html[start.end():]):
        depth += -1 if tag[0].startswith('</') else 1
        if not depth:
            block = html[start.start():start.end() + tag.end()]
            # Для XML-парсера логический атрибут hidden должен иметь значение.
            return ET.fromstring(re.sub(r' hidden(?=[ >])', ' hidden="hidden"', block))
    raise AssertionError('Не найден конец блока цен')


def check_price(node, name, rows, seen):
    index = int(node.attrib['data-price-index'])
    assert 0 <= index < len(rows), index
    label, price, prefix = rows[index]
    assert display(label) == name, (name, label)
    money = node.find('./strong[@class="money"]')
    assert money is not None, label
    assert money.findtext('small', '').strip() == ('от' if prefix else ''), label
    data = money.find('data')
    assert data.get('value') == str(price) and ''.join(data.text.split()) == f'{price}₽', label
    seen.append(index)


def check_matrix(block, slug, rows):
    coolant = slug == retail.COOLANT
    assert block.find('.//button') is None and block.find('.//*[@hidden]') is None, slug

    def row_name(kind, size):
        if coolant and kind != 'Тосол':
            kind = 'Антифриз ' + kind.replace('Универсальный', 'универсальный')
        return f'{kind}, {size}'

    desktop = block.find('.//div[@class="desktopMatrix"]/table')
    sizes = [' '.join(''.join(col.itertext()).split()) for col in desktop.findall('thead/tr/th')[1:]]
    seen = []
    for row in desktop.findall('tbody/tr'):
        kind = row.findtext('th')
        assert len(row.findall('td')) == len(sizes)
        for size, cell in zip(sizes, row.findall('td')):
            if cell.find('span') is not None:
                assert cell.findtext('span') == '—' and cell.find('.//data') is None
                continue
            check_price(cell, row_name(kind, size), rows, seen)
    assert seen == list(range(len(rows))), slug
    seen = []
    for grade in block.findall('.//div[@class="grade"]'):
        for node in grade.findall('./div[@class="variants"]/div'):
            size = node.findtext('span').replace('\xa0', ' ')
            check_price(node, row_name(grade.findtext('b'), size), rows, seen)
    assert seen == list(range(len(rows))), slug


def check_page(slug, html, rows):
    block = price_block(html)
    if not rows:
        assert block.find('.//data') is None and block.findtext('p'), slug
        return
    assert len({name for name, _, _ in rows}) == len(rows), slug
    assert all(type(p) is int and p > 0 and type(b) is bool for _, p, b in rows), slug
    stamp = re.search(r'<(div|p)\b[^>]*class="stamp"[^>]*>(.*?)</\1>', html, re.S)
    if slug in retail.OIL_PAGES:
        fresh = {tuple(row[:3]) for row in retail.PRICES['oils']}
        dates = {retail.DATE if key in fresh else retail.OIL_DATE
                 for key in retail.OIL_ITEMS if retail.oil_group(key[1]) == slug}
    else:
        dates = {retail.COOLANT_DATE if slug == retail.COOLANT else retail.DATE}
    assert stamp and all(date in stamp[2] for date in dates), slug
    if slug in retail.OIL_PAGES:
        assert block.find('.//*[@id="oil-prices"]') is not None
        for kind, group in retail.OIL_GROUPS.items():
            if group == slug:
                assert block.find(f'.//*[@id="oil-{kind}"]') is not None
    if slug in retail.MATRICES:
        check_matrix(block, slug, rows)
    else:
        seen = []
        for node in block.findall('./div[@class="variants"]/div'):
            check_price(node, node.findtext('span'), rows, seen)
        assert seen == list(range(len(rows))), slug


def check_oils(oils):
    """Индекс указывает на минимум за тот же объём и класс, а не на цену отдельной марки."""
    assert len(oils) == len(retail.OIL_ITEMS)
    known = {}
    minima = {}
    types = {v: k for k, v in retail.TYPES.items()}
    for name, kind, size, price, slug, index in oils:
        code = types.get(kind, kind)
        assert slug == retail.oil_group(code) and type(index) is int and index >= 0
        known[name, code, size] = price
        label = f'{retail.oil_grade(name, code)}, {size.replace(".", ",")} л'
        assert retail.prices_for(slug)[index][0] == label, (slug, name)
        minima[slug, index] = min(price, minima.get((slug, index), price))
    assert known == retail.OIL_ITEMS
    assert minima == {(slug, i): p for slug in retail.OIL_PAGES
                      for i, (_, p, _) in enumerate(retail.prices_for(slug))}


def check_menu(html, groups, current=None):
    """Каждая ссылка в меню должна вести на исходную карточку из того же раздела."""
    panel = html.split('<nav id="departments"', 1)[1].split('</nav>', 1)[0]
    sections = re.findall(r'data-expand="([^"]+)"', panel)
    assert len(sections) == len(set(sections)) and set(sections) == {row[1] for row in groups}
    links = re.findall(r'data-child="([^"]+)" data-from="([^"]+)" href="([^"]+)"', panel)
    assert Counter((key, dep, path.removeprefix('../')) for key, dep, path in links) == Counter(groups)
    selected = re.findall(r'data-child="([^"]+)"[^>]*aria-current="page"', panel)
    assert selected == ([current] if current else []), current
    if current:
        assert html.index('<section id="selection-advice"') < html.index('id="retail-prices"'), current


def check_assortment(prices):
    """Ссылка с главной не должна начать показывать другую деталь после обновления прайса."""
    home = (SITE / 'index.html').read_text(encoding='utf-8')
    grid = home.split('<div class="category-grid">')[1].split('</dialog>')[0]
    links = {unescape(name): url for url, name in re.findall(r'<a href="([^"]+)">([^<]+)</a>', grid)}
    for name in ('Тормозные барабаны', 'Шаровые опоры', 'Замки зажигания', 'Тормозные трубки', 'Салонные фильтры'):
        assert '#price-' in links[name], name
    for name in ('Штуцеры тормозных трубок', 'Тормозные жидкости'):
        assert links[name] == '#catalog-help', name
    for name, url in links.items():
        path, _, index = url.partition('#price-')
        if index:
            row = prices[Path(path).stem][int(index)][0]
            assert name.removeprefix('Вакуумные ').lower() in row.lower(), (name, url, row)


def main():
    urls = {el.text for el in ET.parse(SITE / 'sitemap.xml').iterfind('.//{*}loc')}
    index = (SITE / 'catalog.html').read_text(encoding='utf-8')
    oils, prices = read_index(index, 'oil-index'), read_index(index, 'price-index')
    check_oils(oils)
    check_assortment(prices)
    groups = json.loads((retail.DATA / 'groups.json').read_text(encoding='utf-8'))
    slugs = [slug for section in groups.values() for slug in section['groups']] + ['maintenance-kit']
    assert len(set(slugs)) == len(slugs) and set(prices) == set(slugs)
    assert prices == {slug: retail.prices_for(slug) for slug in slugs}
    paths = {'accumulators': 'akkumulyatory.html', 'maintenance-kit': 'komplekt-dlya-to.html'}
    cards = re.findall(r'<a class="card" id="([^"]+)" href="([^"]+)" data-sections="([^"]+)"', index)
    branches = [(slug, section, path) for slug, path, tags in cards for section in tags.split()]
    check_menu(index, branches)
    titles, descriptions = [], []
    for slug in slugs:
        path = paths.get(slug, f'catalog/{slug}.html')
        assert ROOT + path in urls, path
        card = re.search(fr'<a\b[^>]*\bid="{re.escape(slug)}"[^>]*>', index)
        assert card and 'card' in card[0] and f'href="{path}' in card[0], path
        text = (SITE / path).read_text(encoding='utf-8')
        assert f'rel="canonical" href="{ROOT}{path}"' in text and 'noindex' not in text.lower(), path
        html = re.sub(r'<script\b.*?</script>', '', text, flags=re.S)
        assert len(re.findall(r'<h1\b', html)) == 1, path
        titles.append(unescape(re.search(r'<title>([^<]+)</title>', html)[1]))
        descriptions.append(unescape(re.search(r'<meta name="description" content="([^"]+)"', html)[1]))
        check_menu(html, branches, slug)
        check_page(slug, html, prices[slug])
    for values in (titles, descriptions):
        assert len(set(values)) == len(slugs), [s for s, n in Counter(values).items() if n > 1]
    print('Проверено групп:', len(slugs), 'строк цен:', sum(map(len, prices.values())),
          'масел с фасовками:', len(oils), 'сводных цен масел:', sum(len(prices[s]) for s in retail.OIL_PAGES),
          'цен на антифризы и тосол:', len(prices[retail.COOLANT]), 'адресов в карте сайта:', len(urls))


if __name__ == '__main__':
    main()
