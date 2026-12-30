#!/usr/bin/env python3
"""Проверка локальных ресурсов, якорей и разметки без сторонних библиотек."""

import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "dist"
errors = []


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.references = []
        self.aria_references = []
        self.h1_count = 0
        self.json_blocks = []
        self.json_buffer = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        self.h1_count += tag == "h1"
        for name in ("href", "src"):
            if attrs.get(name):
                self.references.append(attrs[name])
        for name in ("aria-controls", "aria-labelledby"):
            self.aria_references.extend(attrs.get(name, "").split())
        if tag == "img" and "alt" not in attrs:
            errors.append(f"Изображение без alt: {attrs.get('src')}")
        if tag == "iframe" and not attrs.get("title"):
            errors.append("Внешний iframe без названия title")
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.json_buffer = []

    def handle_data(self, data):
        if self.json_buffer is not None:
            self.json_buffer.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.json_buffer is not None:
            self.json_blocks.append("".join(self.json_buffer))
            self.json_buffer = None


def check_reference(reference, source):
    url = urlsplit(reference)
    if url.scheme or url.netloc:
        return
    if url.path:
        path = SITE / (unquote(url.path.lstrip("/")) or "index.html")
        if not path.is_file():
            errors.append(f"{source}: отсутствует {url.path}")
    elif url.fragment and unquote(url.fragment) not in parser.ids:
        errors.append(f"{source}: отсутствует якорь #{url.fragment}")


def check_contacts(path, max_url):
    html = path.read_text()
    mobile = "tel:+79657745112"
    city = "tel:+78127472670"
    source = path.relative_to(SITE)
    for phone, body in re.findall(r'<a\b[^>]*href="(tel:[^"]+)"[^>]*>(.*?)</a>', html, re.S):
        label = re.sub(r"<[^>]*>", "", body).strip()
        expected = city if "(812)" in label else mobile
        if phone != expected:
            errors.append(f"{source}: ссылка «{label}» должна вести на {expected}")

    bars = re.findall(r'<nav class="mobile-contact-bar"[^>]*>(.*?)</nav>', html, re.S)
    if len(bars) != 1 or re.findall(r'href="([^"]+)"', bars[0]) != [mobile, max_url]:
        errors.append(f"{source}: проверьте закреплённые кнопки звонка и MAX")


parser = SiteParser()
parser.feed((SITE / "index.html").read_text())
profile = next((url for url in parser.references if url.startswith("https://max.ru/u/")), None)
for page in [*SITE.glob("*.html"), *(SITE / "catalog").glob("*.html")]:
    if not page.name.startswith(("google", "yandex_")):
        check_contacts(page, profile)
for identifier, count in Counter(parser.ids).items():
    if count > 1:
        errors.append(f"Повторяется id: {identifier}")
if parser.h1_count != 1:
    errors.append(f"Ожидался один H1, найдено: {parser.h1_count}")
for identifier in parser.aria_references:
    if identifier not in parser.ids:
        errors.append(f"ARIA ссылается на отсутствующий id: {identifier}")
for reference in parser.references:
    check_reference(reference, "HTML")
for stylesheet in ('catalog.css', 'shared.css', 'home.css'):
    for reference in re.findall(r"url\([\"']?([^\s)'\"]+)", (SITE / stylesheet).read_text()):
        check_reference(reference, stylesheet)
if len(parser.json_blocks) != 1:
    errors.append("Ожидался один блок JSON-LD магазина")
for block in parser.json_blocks:
    try:
        data = json.loads(block)
        if data.get("@type") != "AutoPartsStore":
            errors.append("В JSON-LD указан неверный тип организации")
    except json.JSONDecodeError as error:
        errors.append(f"Ошибка JSON-LD: {error}")

if errors:
    print("Проверка не пройдена:\n" + "\n".join(f"- {error}" for error in errors))
    raise SystemExit(1)
print("OK: локальные ресурсы, якоря, ID, ARIA, изображения, iframe, JSON-LD, телефоны и панель связи.")
print("Внешние сервисы и поведение интерфейса проверяются отдельно в браузере.")
