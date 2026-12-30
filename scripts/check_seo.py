#!/usr/bin/env python3
"""Сверить карту сайта, тексты и переходы по собранным HTML без запуска JavaScript."""
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import urljoin
from xml.etree import ElementTree

from build_catalog import BASE, GROUPS, SITE, group_path


class Preview(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = defaultdict(list)
        self.capture = ""
        self.related = False

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if tag in {"title", "h1"}:
            self.capture = tag
            self.fields[tag].append("")
        if tag == "link" and info.get("rel") == "canonical":
            self.fields["canonical"].append(info.get("href", ""))
        if tag == "meta":
            key = info.get("property") or info.get("name")
            self.fields[key].append(info.get("content", ""))
        if tag == "nav":
            self.related = "related" in info.get("class", "").split()
        if tag == "a" and self.related:
            self.fields["related"].append(info.get("href", ""))

    def handle_data(self, text):
        if self.capture:
            self.fields[self.capture][-1] += text

    def handle_endtag(self, tag):
        if self.capture == tag:
            self.capture = ""
        if tag == "nav":
            self.related = False


def main():
    xml = ElementTree.parse(SITE / "sitemap.xml")
    urls = [e.text for e in xml.iterfind(".//{*}loc")]
    groups = {BASE + group_path(s): s for s in GROUPS}
    expected = {BASE, BASE + "catalog.html", *groups}
    assert set(urls) == expected and len(urls) == len(expected), "Проверьте состав Sitemap"
    seen = {}
    links = 0
    for url in urls + [BASE + "privacy.html"]:
        file = SITE / (url.removeprefix(BASE) or "index.html")
        page = Preview()
        page.feed(file.read_text(encoding="utf-8"))
        fields = page.fields
        for key in ("title", "h1", "description"):
            assert len(fields[key]) == 1, (url, key)
            text = " ".join(fields[key][0].lower().split())
            assert text and (key, text) not in seen, (url, key, seen.get((key, text)))
            seen[key, text] = url
        assert fields["canonical"] == [url], (url, "canonical")
        if url not in expected:
            continue
        for value in fields["robots"] + fields["googlebot"] + fields["yandex"]:
            assert not {"none", "noindex"} & set(value.lower().replace(",", " ").split()), url
        assert fields["og:url"] == [url], (url, "og:url")
        assert len(fields["og:image"]) == 1, (url, "og:image")
        image = fields["og:image"][0]
        assert image.startswith(BASE) and (SITE / image[len(BASE):]).is_file(), (url, image)
        if url in groups:
            targets = [urljoin(url, link) for link in fields["related"]]
            wanted = [BASE + group_path(slug) for slug in GROUPS[groups[url]]["related"]]
            assert targets == wanted and url not in targets, (url, targets)
            assert len(targets) == len(set(targets)) >= 3, url
            links += len(targets)
    print(f"SEO проверено. Групп {len(groups)}, связей {links}, адресов Sitemap {len(urls)}.")


if __name__ == "__main__":
    main()
