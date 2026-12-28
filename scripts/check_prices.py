#!/usr/bin/env python3
"""Сверить опубликованные в HTML названия, суммы и пометки «от» с открытым прайсом."""
import json
import re
from html import unescape
from pathlib import Path
from xml.etree import ElementTree

import retail

SITE = Path(__file__).resolve().parents[1] / 'dist'
ROOT = 'https://xn----btbbq3bin3i.xn--p1ai/'
urls = {el.text for el in ElementTree.parse(SITE / 'sitemap.xml').iterfind('.//{*}loc')}
index = (SITE / 'catalog.html').read_text()
oils = json.loads(re.search(r'id="oil-index">([^<]+)</script>', index)[1])


def page(path):
    assert ROOT + path in urls, path
    html = (SITE / path).read_text()
    assert f'rel="canonical" href="{ROOT}{path}"' in html and 'noindex' not in html.lower(), path
    return re.sub(r'<script\b.*?</script>', '', html, flags=re.S)


def prices(html):
    rows = []
    for name, prefix, price, printed in re.findall(
            r'<tr><th scope="row">([^<]+)</th><td>(от )?<data value="(\d+)">([^<]+)</data></td></tr>', html):
        assert ''.join(printed.split()) == price + '₽'
        rows.append([unescape(name), int(price), bool(prefix)])
    return rows


groups = json.loads((retail.DATA / 'groups.json').read_text())
titles, descriptions = set(), set()
for section in groups.values():
    for slug in section['groups']:
        path = 'akkumulyatory.html' if slug == 'accumulators' else f'catalog/{slug}.html'
        text = page(path)
        assert f'href="{path}"' in index and text.count('<h1>') == 1, path
        title = re.search('<title>([^<]+)</title>', text)[1]
        desc = re.search('<meta name="description" content="([^"]+)"', text)[1]
        assert title not in titles and desc not in descriptions, path
        titles.add(title)
        descriptions.add(desc)
        assert bool(retail.prices_for(slug)) == ('id="retail-prices"' in text), path
print('Группы с уникальными заголовками, описаниями и ссылками:', len(titles))

for slug in [*retail.GROUPS, *retail.BRANDS, *retail.OIL_PAGES, 'maintenance-kit']:
    path = {'accumulators': 'akkumulyatory.html', 'maintenance-kit': 'komplekt-dlya-to.html'}.get(slug, f'catalog/{slug}.html')
    text = page(path)
    section = text.split('id="retail-prices"', 1)[1].split('</section>', 1)[0]
    assert retail.DATE in section and 'hidden' not in section, path
    expected = retail.prices_for(slug)
    assert prices(section) == expected and expected, path
    assert len({name for name, _, _ in expected}) == len(expected), path
    assert all(price > 0 for _, price, _ in expected), path
    assert f'href="{path}' in index, path

coolant = page(f'catalog/{retail.COOLANT}.html')
assert retail.COOLANT_DATE in coolant
offers = []
for label, body in re.findall(r'<section><h3>([^<]+)</h3><dl>(.*?)</dl></section>', coolant):
    for kg, price in re.findall(r'<dt>(\d+) кг</dt><dd>от <data value="(\d+)">', body):
        offers.append([f'{label}, {kg} кг', int(price), True])
assert offers == retail.prices_for(retail.COOLANT) and offers
print('Цены на антифризы и тосол по фасовкам:', len(offers))
html = page(f'catalog/{retail.OILS}.html')
body = html.split('data-oil-table')[1].split('<tbody>')[1].split('</tbody>')[0]
assert 'hidden' not in body and retail.DATE in html
assert len(oils) == body.count('class="oil-price"') == len({tuple(row[:3]) for row in oils})
for name, kind, volume, price in retail.PRICES['oils']:
    assert [name, retail.TYPES[kind], volume, price] in oils, name
print('OK. Групп с ценами из основного прайса:', len(retail.GROUPS), 'строк:', sum(map(len, retail.GROUPS.values())),
      'масел с фасовками:', len(oils), 'адресов в карте сайта:', len(urls))
