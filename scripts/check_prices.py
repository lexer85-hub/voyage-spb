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


for slug in [*retail.GROUPS, 'maintenance-kit']:
    path = {'accumulators': 'akkumulyatory.html', 'maintenance-kit': 'komplekt-dlya-to.html'}.get(slug, f'catalog/{slug}.html')
    text = page(path)
    section = text.split('id="retail-prices"', 1)[1].split('</section>', 1)[0]
    assert retail.DATE in section and 'hidden' not in section, path
    expected = retail.prices_for(slug)
    assert prices(section) == expected and expected, path
    assert len({name for name, _, _ in expected}) == len(expected), path
    assert all(price > 0 for _, price, _ in expected), path
    assert f'href="{path}' in index, path

html = page(f'catalog/{retail.OILS}.html')
body = html.split('<tbody>')[1].split('</tbody>')[0]
assert 'hidden' not in body and retail.DATE in html
assert len(oils) == body.count('class="oil-price"') == len({tuple(row[:3]) for row in oils})
for name, kind, volume, price in retail.PRICES['oils']:
    assert [name, retail.TYPES[kind], volume, price] in oils, name
print('OK. Групп с прайсами без масел и ТО:', len(retail.GROUPS), 'строк:', sum(map(len, retail.GROUPS.values())),
      'масел с фасовками:', len(oils), 'адресов в карте сайта:', len(urls))
