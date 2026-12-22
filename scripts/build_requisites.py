"""Собирает одностраничную карточку ООО «ВОЯЖ-СПБ» из раздела #requisites."""

import json
import re
import subprocess
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


SITE = Path(__file__).resolve().parents[1] / "dist"
OUTPUT = SITE / "downloads" / "voyazh-spb-requisites.pdf"
FONTS = Path("/System/Library/Fonts/Supplemental")
WIDTH, HEIGHT = A4
LEFT, RIGHT, VALUE = 38, WIDTH - 38, 206
INK, MUTED, PURPLE = "#302639", "#6b6473", "#634583"
DARK, TEAL, LINE = "#352443", "#26cad3", "#ded9e4"


def logo():
    # Используем тот же SVG с маской, что и в шапке сайта.
    render = "require('sharp')('assets/logo.svg', {density:288}).png().pipe(process.stdout)"
    return ImageReader(BytesIO(subprocess.check_output(["node", "-e", render], cwd=SITE)))


def text(x, top, value, size=11, color=INK, font="Bold", url=None):
    width = pdfmetrics.stringWidth(value, font, size)
    if x + width > RIGHT + 0.1:
        raise ValueError(f"Строка вышла за поле страницы: {value}")
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font, size)
    pdf.drawString(x, HEIGHT - top, value)
    if url:
        pdf.linkURL(url, (x, HEIGHT - top - 3, x + width, HEIGHT - top + size))


def rule(top, left=LEFT, right=RIGHT, color=LINE, weight=0.55):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.line(left, HEIGHT - top, right, HEIGHT - top)


def heading(top, title):
    rule(top - 5, LEFT, LEFT + 19, TEAL, 2.5)
    text(LEFT + 28, top, title, 15)


def table(top, group):
    heading(top, group.findtext("h3"))
    y = top + 13
    for row in group.find("dl"):
        rule(y)
        text(LEFT, y + 20, row.findtext("dt"), 10.5, MUTED, "Regular")
        for line in simpleSplit(row.findtext("dd"), "Bold", 11, RIGHT - VALUE):
            text(VALUE, y + 20, line)
            y += 14
        y += 17
    return y


def draw_card(card, store):
    pdf.setTitle(f"{card.findtext('.//h2')} | {card.findtext('.//span')}")
    pdf.setAuthor(store["legalName"])
    pdf.setSubject("Банковские реквизиты и идентификаторы ЭДО")
    pdf.setCreator("Вояж-СПб")
    pdf.setFillColor(HexColor(DARK))
    pdf.rect(0, HEIGHT - 86, WIDTH, 86, stroke=0, fill=1)
    pdf.drawImage(logo(), LEFT, HEIGHT - 63, 180, 41, mask="auto")
    domain = store["url"].split("/")[2].encode("ascii").decode("idna")
    text(RIGHT - pdfmetrics.stringWidth(domain, "Bold", 13), 48, domain, 13, "#ffffff", url=store["url"])
    rule(86, 0, WIDTH, TEAL, 2)

    text(LEFT, 137, card.findtext(".//h2"), 25)
    company, bank = card.findall('.//div[@class="requisites-group"]')
    y = table(181, company)
    y = table(y + 38, bank)

    edo = card.find('.//div[@class="requisites-edo"]')
    heading(y + 38, edo.findtext("h3"))
    y += 52
    for row in edo.find("dl"):
        rule(y)
        text(LEFT, y + 19, row.findtext("dt").strip(), 11, PURPLE)
        text(LEFT, y + 33, row.findtext("dt/span"), 9, MUTED, "Regular")
        text(VALUE, y + 26, row.findtext("dd/code"), 12, INK, "Mono")
        y += 48
    if y > HEIGHT - 85:
        raise ValueError("Реквизиты не помещаются на один лист A4")

    rule(HEIGHT - 74, color=TEAL, weight=1.5)
    phone = store["telephone"][0]
    formatted = re.sub(r"^\+7-(\d{3})-", r"+7 (\1) ", phone)
    text(LEFT, HEIGHT - 44, formatted, 12, PURPLE, url="tel:" + phone.replace("-", ""))
    email = store["email"]
    text(RIGHT - pdfmetrics.stringWidth(email, "Bold", 12), HEIGHT - 44, email, 12, PURPLE, url="mailto:" + email)


if __name__ == "__main__":
    html = (SITE / "index.html").read_text(encoding="utf-8")
    card = ET.fromstring(re.search(r'<section [^>]*id="requisites".*?</section>', html, re.S)[0])
    store = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)[1])
    pdfmetrics.registerFont(TTFont("Regular", str(FONTS / "Arial.ttf")))
    pdfmetrics.registerFont(TTFont("Bold", str(FONTS / "Arial Bold.ttf")))
    pdfmetrics.registerFont(TTFont("Mono", str(FONTS / "Courier New Bold.ttf")))
    pdf = Canvas(str(OUTPUT), pagesize=A4, pageCompression=True)
    draw_card(card, store)
    pdf.save()
    print(OUTPUT)
