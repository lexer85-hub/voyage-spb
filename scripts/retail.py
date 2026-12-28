"""Статическая разметка цен. В открытом прайсе только отобранные подписи и минимумы."""
import json
import re
from html import escape, unescape
from pathlib import Path

DATA = Path(__file__).parent / 'catalog'
PRICES = json.loads((DATA / 'retail.json').read_text(encoding='utf-8'))
DATE = PRICES['date']
COOLANT = 'antifreeze-and-coolant'
COOLANTS = json.loads((DATA / 'coolant.json').read_text(encoding='utf-8'))
COOLANT_DATE = COOLANTS['date']
GROUPS = PRICES['groups']
OILS = 'oils-coolant-brake-fluid'
TYPES = {'motor': 'Моторное', 'gear': 'Трансмиссионное', 'atf': 'ATF', 'other': 'Другое'}


def money(price, variants):
    amount = f'{price:,}'.replace(',', '\xa0')
    prefix = 'от ' if variants else ''
    return f'{prefix}<data value="{price}">{amount} ₽</data>'


def merge_oils():
    """Одна строка на сочетание названия, типа и фасовки. При совпадении берём новый прайс."""
    html = (DATA / f'{OILS}-details.html').read_text()
    head, rest = html.split('<tbody>')
    _, tail = rest.split('</tbody>')
    old_date = re.search(r'Цены за упаковку на (\d{2}\.\d{2}\.\d{4})', head)[1]
    head = head.replace(f'Цены за упаковку на {old_date}. Перед покупкой уточните цену в магазине.',
                        f'Цены за упаковку по прайсам от {old_date} и {DATE}. Наличие и цену уточните перед поездкой.')
    head = head.replace('<option value="oil-atf">ATF</option>', '<option value="oil-atf">ATF</option>\n'
                        '                    <option value="oil-other">Другие</option>')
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
    if set(k for _, k, _ in items) - TYPES.keys():
        raise ValueError('Неизвестный тип масла')
    lines = []
    for kind, label in TYPES.items():
        anchor = f' id="oil-{kind}"'
        for (name, k, volume), price in items.items():
            if k != kind:
                continue
            lines.append(f'''              <tr{anchor} data-category="oil-{kind}" data-volume="{volume}">
                <th scope="row"><span class="oil-name">{escape(name)}</span><span class="oil-type-small">{label}</span></th>
                <td class="oil-type">{label}</td>
                <td class="oil-volume">{volume.replace('.', ',')} л</td>
                <td class="oil-price">{money(price, True)}</td>
              </tr>''')
            anchor = ''
    return head + '<tbody>\n' + '\n'.join(lines) + '\n            </tbody>' + tail, items, old_date


OIL_HTML, OIL_ITEMS, OIL_DATE = merge_oils()
BRANDS = PRICES['brands']
OIL_PAGES = {OILS, 'transmission-oils'}


def oil_examples(kind, grades):
    result = []
    for grade, volume in grades:
        values = [price for (name, code, size), price in OIL_ITEMS.items()
                  if code == kind and size == volume and re.search(r'\b' + grade + r'\b', name, re.I)]
        if values:
            product = 'Жидкость для АКПП' if kind == 'atf' else TYPES[kind] + ' масло'
            result.append([f'{product} {grade}, {volume} л', min(values), True])
    return result


MOTOR = oil_examples('motor', [('5W-30', '4'), ('5W-40', '4'), ('10W-40', '4'), ('15W-40', '5')])
GEAR = oil_examples('gear', [(grade, '1') for grade in ('75W-85', '75W-90', '80W-85', '80W-90', '85W-90')])
ATF = oil_examples('atf', [('ATF', '1'), ('ATF', '4')])


def coolant_groups():
    for kind, sizes in COOLANTS['prices']:
        label = kind if kind == 'Тосол' else 'Антифриз ' + kind
        yield label, sorted(sizes.items(), key=lambda item: int(item[0]))


def coolant_section():
    lines = []
    for label, sizes in coolant_groups():
        entries = ''.join(f'<div><dt>{kg} кг</dt><dd>{money(price, True)}</dd></div>' for kg, price in sizes)
        lines.append(f'          <section><h3>{escape(label)}</h3><dl>{entries}</dl></section>')
    return f'''      <section class="catalog-section retail" id="retail-prices" aria-labelledby="retail-heading">
        <h2 id="retail-heading">Цены за канистру</h2>
        <div class="coolant-list">
{chr(10).join(lines)}
        </div>
        <p>Прайс от {escape(COOLANT_DATE)}. Для каждой фасовки указана минимальная цена. Она зависит от производителя. Перед поездкой уточните цену и наличие.</p>
      </section>
'''


def prices_for(slug):
    if slug == COOLANT:
        return [[f'{label}, {kg} кг', price, True] for label, sizes in coolant_groups() for kg, price in sizes]
    if slug in BRANDS:
        return BRANDS[slug]
    if slug == OILS:
        return MOTOR
    if slug == 'transmission-oils':
        return GEAR + ATF
    if slug == 'maintenance-kit':
        return [r for key in ('oil-and-air-filters', 'air-ducts-cabin-filters',
                              'spark-plugs-filters', 'ignition-and-glow-plugs')
                for r in GROUPS.get(key, []) if re.search('фильтр|свечи зажигания', r[0], re.I)]
    if slug == 'spark-plugs-filters':
        return GROUPS.get(slug, []) + [r for r in GROUPS['ignition-and-glow-plugs'] if 'зажигания' in r[0]]
    return GROUPS.get(slug, [])


def card_prices(slug):
    rows = prices_for(slug) if slug == COOLANT else GROUPS.get(slug)
    if not rows:
        return ''
    # На карточке одна подписанная цена. Поиск показывает совпадение, а не случайный минимум.
    ordered = sorted(rows, key=lambda row: row[1]) if slug == 'accumulators' else rows
    lines = [f'              <span{"" if i == 0 else " hidden"}><span>{escape(n)}</span>'
             f'<strong>{money(p, more)}</strong></span>'
             for i, (n, p, more) in enumerate(ordered)]
    return '\n              <div class="price-sample">\n' + '\n'.join(lines) + '\n              </div>'


def table(slug):
    if slug == COOLANT:
        return coolant_section()
    rows = prices_for(slug)
    if not rows:
        return ''
    heading = {'automotive-chemicals': 'Цены на незамерзайку для стёкол',
               'vaz-parts': 'Цены на запчасти ВАЗ и LADA',
               'gaz-parts': 'Цены на запчасти для ГАЗели',
               'uaz-parts': 'Цены на запчасти УАЗ',
               OILS: 'Моторные масла по вязкости',
               'transmission-oils': 'Масла для коробки передач и жидкости ATF',
               'maintenance-kit': 'Цены на отдельные товары для ТО',
               'accumulators': 'Цены по ёмкости аккумулятора'}.get(slug, 'Ориентировочные цены')
    date = f'Прайс от {escape(DATE)}.'
    note = 'Цена зависит от модели и производителя. Перед поездкой уточните наличие и стоимость.'
    if slug in BRANDS:
        note = 'Это минимальные цены для разных моделей. Для точного подбора назовите модель, двигатель и год выпуска.'
    if slug in OIL_PAGES:
        date = f'Прайсы от {OIL_DATE} и {DATE}.'
        note = 'Цена за упаковку. Сверьте вязкость и допуски с руководством автомобиля.'
    if slug == 'maintenance-kit':
        note = 'Цены указаны за отдельные товары. Стоимость комплекта зависит от автомобиля и перечня работ.'
    if slug == 'automotive-chemicals':
        note = 'Цена за канистру указанного объёма. Перед поездкой уточните цену и наличие.'
    oil_link = ''
    if slug in BRANDS:
        oil_link = ' <a href="../catalog.html">Все группы запчастей и цены</a>'
    if slug == 'transmission-oils':
        oil_link = f' <a href="{OILS}.html#oil-gear">Сравнить фасовки</a> · <a href="{OILS}.html#oil-atf">Жидкости ATF</a>'
    if slug in ('maintenance-kit', 'spark-plugs-filters', 'oil-and-air-filters'):
        prefix = 'catalog/' if slug == 'maintenance-kit' else ''
        oil_link = f' <a href="{prefix}{OILS}.html#oil-prices">Выбрать масло по вязкости и объёму</a>'
    lines = [f'            <tr><th scope="row">{escape(n)}</th><td>{money(p, more)}</td></tr>'
             for n, p, more in rows]
    return f'''      <section class="catalog-section retail" id="retail-prices" aria-labelledby="retail-heading">
        <h2 id="retail-heading">{heading}</h2>
        <table aria-labelledby="retail-heading">
          <tbody>
{chr(10).join(lines)}
          </tbody>
        </table>
        <p>{date} {note}{oil_link}</p>
      </section>
'''
