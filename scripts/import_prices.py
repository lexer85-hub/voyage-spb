#!/usr/bin/env python3
"""Подготовить открытый прайс из проверенного трёхколоночного Excel. Исходник хранить вне сайта."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from price_electrical import RULES as ELECTRICAL
from price_comfort import RULES as COMFORT
from price_mechanics import RULES as MECHANICS
from price_extra_body import RULES as BODY
from price_extra_mechanics import RULES as EXTRA

RULES = {}
for block in (ELECTRICAL, MECHANICS, COMFORT, BODY, EXTRA):
    for slug, rules in block.items():
        RULES.setdefault(slug, []).extend(rules)

# Цены для марок считаем только по строкам с прямым указанием марки или индекса ГАЗели.
BRANDS = {
    'vaz-parts': re.compile(r'\bВАЗ\b', re.I),
    'gaz-parts': re.compile(r'\b(?:ГАЗель|3302)\b', re.I),
    'uaz-parts': re.compile(r'\bУАЗ\b', re.I),
}
EXAMPLES = {
    'Масляные фильтры', 'Ступичные подшипники', 'Водяные насосы', 'Передние амортизаторы',
    'Передние тормозные колодки, комплект', 'Тормозные диски', 'Радиаторы охлаждения',
    'Комплекты сцепления', 'Задние тормозные колодки, комплект',
}

TARGET = Path(__file__).resolve().parents[1] / 'scripts' / 'catalog' / 'retail.json'
# Пропускаем служебные строки, упаковку и помеченные для уточнения позиции.
SKIP = re.compile(r'^(?:яя|\*|предоплата\b|пакет(?: средний |$)|бланк-доверенности$)', re.I)
NOTE = re.compile(r'\s+(?:стоит очень редко.*|очень редко|встречается редко|почти не ставят|почти не используется)$', re.I)
# Только проверенные фасовки. Не подбираем допуски и типы по похожим названиям.
# Ключ — написание в экспорте, значение — подпись в таблице, тип и объём в литрах.
OILS = {
    'Масло бытовое 100 мл.': ('Бытовое', 'other', '0.1'),
    'Масло ВМГЗ 10 л.': ('ВМГЗ', 'other', '10'),
    'Масло И-20 5л.': ('И-20', 'other', '5'),
    'Масло И-20 10 л.': ('И-20', 'other', '10'),
    'Масло М-8 10 л.': ('М-8', 'motor', '10'),
    'Масло марка А 10 л.': ('Марка А', 'other', '10'),
    'Масло промывочное 4 л.': ('Промывочное', 'other', '4'),
    'Масло промывочное 5 л.': ('Промывочное', 'other', '5'),
    'Масло ТЭП-15 10 л.': ('ТЭП-15', 'gear', '10'),
    'Масло.Castrol EDGE Titanium FST 10w60 синт. 1 л.': ('Castrol EDGE Titanium FST 10W-60 синтетическое', 'motor', '1'),
    'Масло.Castrol Magnatec 5w40 4 л. синт.': ('Castrol Magnatec 5W-40 синтетическое', 'motor', '4'),
    'Масло.Castrol Magnatec 10w40 1 л. п / синт. Дизель': ('Castrol Magnatec 10W-40 полусинтетическое Дизель', 'motor', '1'),
    'Масло.Castrol Magnatec 10w40 4 л. п / синт. Дизель': ('Castrol Magnatec 10W-40 полусинтетическое Дизель', 'motor', '4'),
    'Масло.Mannol Elite 4 л. 5w40 синт.': ('Mannol Elite 5W-40 синтетическое', 'motor', '4'),
    'Масло.Mobil ATF 220 D II 1 л.': ('Mobil ATF 220 D II', 'atf', '1'),
    'Масло.Rolf Energy 10W40 4 л. SL / CF': ('Rolf Energy 10W-40 SL / CF', 'motor', '4'),
    'Масло.Shell Helix HX7 + Diesel 4 л. 10w40': ('Shell Helix HX7+ Diesel 10W-40', 'motor', '4'),
    'Масло.ZIC Х5 10w40 п / синт. 4 л.': ('ZIC Х5 10W-40 полусинтетическое', 'motor', '4'),
    'Масло.ZIC Х9 5w30 синт. 4 л.': ('ZIC Х9 5W-30 синтетическое', 'motor', '4'),
}


def read_prices(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active
    stamp = datetime.strptime(sheet.title, 'В наличии %d.%m.%Y').strftime('%d.%m.%Y')
    it = iter(sheet.values)
    if next(it) != ('Наименование', 'Единица измерения', 'Розничная цена, ₽'):
        raise ValueError('Ожидается выгрузка наименований, единиц и розничных цен')
    excluded, oils = [], []
    buckets = [(slug, label, re.compile(pattern, re.I), [])
               for slug, rules in RULES.items() for label, pattern in rules]
    for row_no, (value, unit, price) in enumerate(it, 2):
        name = NOTE.sub('', ' '.join((value or '').split()))
        if SKIP.search(name) or re.search(r'\b(?:2(?:-?й)?|второй) сорт\b|уценк|некомплект', name, re.I):
            excluded.append(row_no)
            continue
        if not name or unit != 'шт.' or type(price) not in (int, float) or not 0 < price < 10**7 or int(price) != price:
            raise ValueError(f'Проверить единицу измерения и цену в строке {row_no}')
        if re.search(r'[@<>]|https?:|договор[ау]?\b|возмещени|оплат[аыу]\b|плат[её]ж|\+7[\s(]', name, re.I):
            raise ValueError(f'Нужна проверка наименования в строке {row_no}')
        if name in OILS:
            oils.append([*OILS[name], int(price)])
            continue
        if re.match(r'^Масло[. ]', name):
            raise ValueError(f'Проверить тип и фасовку масла в строке {row_no}')
        found = [bucket for bucket in buckets if bucket[2].match(name)]
        if len(found) > 1:
            raise ValueError(f'Проверить пересечение в строке {row_no}: {[r[1] for r in found]}')
        if found:
            found[0][3].append((int(price), name))
    workbook.close()
    print('Исключены строки:', excluded)
    groups = {}
    for slug, label, pattern, items in buckets:
        if not items:
            raise ValueError(f'Нет подходящих позиций. Проверьте раздел перед обновлением: {label}')
        price, cheapest = min(items)
        print(f'{label} [{len(items)}] {price} — {cheapest}')
        groups.setdefault(slug, []).append([label, price, len(items) > 1])
    brands = {}
    for key, pattern in BRANDS.items():
        brand_rows = []
        for _, label, _, items in buckets:
            if label in EXAMPLES:
                offers = [price for price, name in items if pattern.search(name)]
                if len(offers) >= 2:
                    brand_rows.append([label, min(offers), True])
        if not brand_rows:
            raise ValueError(f'Нет данных для марки {key}')
        brands[key] = brand_rows
    print('Групп:', len(groups), 'Видов товаров:', sum(map(len, groups.values())),
          'Строк прайса:', sum(len(r[3]) for r in buckets), 'Масла:', len(oils))
    if not oils:
        raise ValueError('Нет данных для обновления масел')
    return dict(date=stamp, groups=groups, brands=brands, oils=oils)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--write', action='store_true', help='Заменить данные после проверки')
    args = parser.parse_args()
    result = read_prices(args.source)
    if args.write:
        TARGET.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
