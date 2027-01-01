#!/usr/bin/env python3
"""Deutsch/Englisch-Umschaltung und statische englische Seiten fuer Website und Berichte.

Die deutschen HTML-Seiten bleiben die Quelle. Fuer die englischen Seiten werden Textbloecke
und Attribute ueber den Uebersetzungskatalog i18n_en.json ersetzt, interne Links auf die
englischen Entsprechungen (*.en.html) umgeschrieben und ein Sprachwaehler eingefuegt.
"""
import copy
import json
import re
import sys
from pathlib import Path

from lxml import html as LH

ROOT = Path(__file__).resolve().parent
CATALOG_FILE = ROOT / "i18n_en.json"
BLOCK_TAGS = set("h1 h2 h3 h4 h5 h6 p li td th dt dd figcaption title label button option summary blockquote caption".split())
PHRASE_TAGS = set("a code strong em span br small sup sub img b i q s u kbd mark".split())
SKIP_TAGS = set("script style svg pre template noscript".split())
TRANSLATABLE_ATTRS = ("title", "alt", "placeholder", "aria-label", "data-title")
RESULT_SITE_FILES = ("index", "result", "serie-")


def inner_html(el):
    s = el.text or ""
    for ch in el:
        s += LH.tostring(ch, encoding="unicode")
    return s.strip()


def set_inner_html(el, html_str):
    frag = LH.fragment_fromstring("<div>" + html_str + "</div>")
    el.text = frag.text
    for ch in list(el):
        el.remove(ch)
    for ch in list(frag):
        frag.remove(ch)
        el.append(ch)


def iter_blocks(el, out):
    tag = el.tag
    if not isinstance(tag, str):
        return
    tag = tag.lower()
    if tag in SKIP_TAGS:
        return
    cls = el.get("class") or ""
    if el.get("id") == "doc-lang-switch" or "lang-switch" in cls.split():
        return
    if tag in BLOCK_TAGS:
        out.append(el)
        return
    child_els = [c for c in el if isinstance(c.tag, str)]
    if all((c.tag.lower() in PHRASE_TAGS) for c in child_els):
        if el.text_content().strip():
            out.append(el)
            return
    for c in el:
        iter_blocks(c, out)


def collect_blocks(doc):
    out = []
    iter_blocks(doc, out)
    return out


def has_letters(s):
    return bool(re.search(r"[A-Za-zÄÖÜäöüß]", s))


def likely_german(s):
    words = ["der","die","das","den","dem","des","und","oder","mit","für","von","je","zum","zur","im","in","am","an","auf","aus","bei","als","ist","sind",
             "wird","werden","wurde","wurden","nicht","nur","auch","sich","dass","wie","eine","einer","eines","einem","einen","keine","kein","über",
             "unter","nach","vor","durch","gegen","zwischen","alle","allen","beim","vom","mehr","weniger","etwa","rund","bzw","ca","Rang","Variante",
             "Sprache","Sprachen","Zeit","Speicher","Quellen","Methodik","Übersicht","Skalierung","Energie","Codezeilen","Entwicklung","Gesamtstand",
             "Compilezeiten","Parallelität","Stabilität","Messreihe","Messreihen","Benchmark-Filter","Alle","Nur","Sortieren","Export","exportieren",
             "Benutzerhandbuch","Erzeugt","Geschwindigkeit","Effizienz","Lösung","Läufe","Kerne","verfügbar","Daten","Anzahl","Summe","Wahrscheinlichkeit",
             "Verteilung","Rangfolge","Platz","Gewicht","Gewichte","Zeile","Zeilen","Wert","Werte","Optimierung","Runde","Anteil","Ergebnis",
             "Geometrisches","Mittel","Kaltstart","Streuung","Anstieg","Gewählt","Bootstrap-KI","KI","Verbrauch","Benchmark-spezifisch","spezifisch",
             "allgemein","Median","Faktor","Größe","Leistung","Durchlauf","Durchläufe","Abschnitt","Kapitel","Tabelle","Diagramm","Varianten",
             "Original","optimiert","unkomprimiert","kompiliert","gespart","Steigerung","Unterschied","Abstand","Bezug","Referenz","Hinweis","Annahme",
             "Einschränkung","Bewertung","Erkenntnis","Fazit","Mittelwert","Streuung","Lauf","Text","Schritt","Schritte","Datei","Dateien",
             "Laufzeit","Laufzeiten","Laufzeitfaktor","Laufzeitgewinne","Laufzeitunterschiede","Compilezeit","Compilezeiten","Speicherbedarf",
             "Speicherverbrauch","Speichergewinne","Optimierungsgewinn","Optimierungsgewinne","Optimierungsmaßnahmen","Optimierungsmatrix",
             "Optimierungspotenzial","Optimierungsdurchgang","Äquivalenz","Abweichung","Abweichungen","Ausgangsmessung","Zwischenstand",
             "Erweiterung","Übertragung","Vorsprünge","Fassung","Fassungen","Vergleich","Vergleiche","Herkunft","Verifikation",
             "Reproduzierbarkeit","Zuverlässigkeit","Genauigkeit","Ausführung","Ablauf","Messung","Messungen","Messlauf","Messläufe",
             "Messumgebung","Umgebung","Ergebnisdatei","Rohdaten","Schätzung","Ausblick","Zusammenfassung","Kernaussagen","Gewinner",
             "Spezialisten","Korrelation","Korrelationen","Rangkorrelation","Kompilierung","Werkzeuge","Voraussetzungen","Verzeichnisstruktur",
             "Schnellstart","Fehlerbehebung","Lizenz","Anhang","Runde","Runden","Gewinne","Gewinn","Verlust","Verluste","Ausreißer",
             "Geschwindigkeit","Speichereffizienz","Output-Token","Output-Tokens","Kaltstart","Kaltstart-Latenz","Latenz","Durchsatz","vorher","nachher","unoptimiert","optimiertes","unoptimiertes","Erweiterung","gebaut","beschleunigt","Beschleunigung","Gespart","gespart","Faktor","gegenüber","Werte","Mittel","Zeitfaktor","Laufzeitfaktor"]
    if re.search(r"[äöüßÄÖÜ]", s):
        return True
    return bool(re.search(r"\b(" + "|".join(words) + r")\b", s, re.I))


def extract_sources(files):
    blocks, attrs = {}, {}
    for f in files:
        doc = LH.fromstring(f.read_text(encoding="utf-8"))
        for el in collect_blocks(doc):
            inner = inner_html(el)
            txt = " ".join(el.text_content().split())
            if not txt or not has_letters(txt):
                continue
            if re.fullmatch(r"[\d\s.,%×±–—:/()\-]+", txt):
                continue
            if likely_german(txt):
                blocks[inner] = txt
        for el in doc.iter():
            if not isinstance(el.tag, str):
                continue
            for a in TRANSLATABLE_ATTRS:
                v = el.get(a)
                if v and likely_german(v):
                    attrs[v] = v
    return blocks, attrs


def translate_document(doc, catalog):
    blocks = catalog.get("blocks", {})
    attrs = catalog.get("attrs", {})
    for el in collect_blocks(doc):
        inner = inner_html(el)
        if inner in blocks:
            set_inner_html(el, blocks[inner])
    for el in doc.iter():
        if not isinstance(el.tag, str):
            continue
        for a in TRANSLATABLE_ATTRS:
            v = el.get(a)
            if v is not None and v in attrs:
                el.set(a, attrs[v])


def target_en_name(path):
    name = Path(path).name
    if name.endswith(".en.html"):
        return path
    return Path(path).with_name(name[:-5] + ".en.html")


def target_de_name(path):
    name = Path(path).name
    if name.endswith(".en.html"):
        return Path(path).with_name(name[:-8] + ".html")
    return path


def is_result_html(href):
    base = href.split("#", 1)[0].split("?", 1)[0]
    if not base.endswith(".html"):
        return False
    name = Path(base).name
    return name in ("index.html", "result.html", "benchmark_results.html", "BENUTZERHANDBUCH.html") or name.startswith("serie-")


def rewrite_links_en(doc):
    for a in doc.xpath("//a[@href]"):
        href = a.get("href")
        if not href or href.startswith(("http://", "https://", "mailto:", "#")):
            continue
        if is_result_html(href):
            path, _, frag = href.partition("#")
            base = path[:-5] + ".en.html"
            a.set("href", base + (("#" + frag) if frag else ""))


def rewrite_links_de(doc):
    # fuer deutsche Seiten bleibt alles deutsch; nur falls .en.html Links versehentlich drin sind
    for a in doc.xpath("//a[@href]"):
        href = a.get("href")
        if href and href.endswith(".en.html"):
            a.set("href", href[:-8] + ".html")


def style_snippet():
    return ("<style>\n.lang-switch{display:inline-flex;gap:.35rem;align-items:center;font:600 .78rem/1.2 system-ui,sans-serif}\n"
            ".lang-switch a{padding:.28rem .55rem;border:1px solid rgba(255,255,255,.45);border-radius:6px;color:inherit;text-decoration:none}\n"
            ".lang-switch a.active{background:rgba(255,255,255,.2);border-color:rgba(255,255,255,.8)}\n"
            "header.site .wrap{position:relative}\nheader.site .lang-switch{position:absolute;right:1rem;top:.9rem;z-index:5}\n"
            ".doc-lang-wrap .lang-switch a{color:#1b2733;border-color:#cbd5e1;background:#fff}\n"
            ".doc-lang-wrap .lang-switch a.active{background:#1f4e79;color:#fff;border-color:#1f4e79}\n"
            "#doc-lang-switch{position:fixed;top:10px;right:12px;z-index:9999;background:rgba(255,255,255,.94);"
            "padding:4px 6px;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.18)}\n"
            "#doc-lang-switch a{color:#1b2733;border-color:#cbd5e1;background:#fff}\n"
            "#doc-lang-switch a.active{background:#1f4e79;color:#fff;border-color:#1f4e79}\n</style>")


def make_switch(en_page, active_lang, doc_mode=False):
    if active_lang == "de":
        links = (f'<a href="{en_page}" lang="en" hreflang="en">English</a>'
                 f'<a href="#" class="active" aria-current="true">Deutsch</a>')
    else:
        links = (f'<a href="#" class="active" aria-current="true">English</a>'
                 f'<a href="{make_de_href(en_page)}" lang="de" hreflang="de">Deutsch</a>')
    cls = "lang-switch doc-lang-wrap" if doc_mode else "lang-switch"
    return f'<div class="{cls}">{links}</div>'


def make_de_href(en_page):
    # en_page ist relativ zum aktuellen Dokument (z.B. index.en.html oder ../index.en.html)
    return en_page[:-8] + ".html" if en_page.endswith(".en.html") else en_page


def inject_switch(doc, en_href, active_lang, doc_mode=False):
    # vorhandene Switches entfernen
    for e in doc.xpath("//*[contains(concat(' ', normalize-space(@class), ' '), ' lang-switch ')]"):
        p = e.getparent()
        if p is not None:
            p.remove(e)
    node = LH.fragment_fromstring(make_switch(en_href, active_lang, doc_mode))
    if doc_mode:
        node.set("id", "doc-lang-switch")
        if not doc.xpath("//style[contains(., '.lang-switch')]"):
            head = doc.find("head")
            if head is not None:
                head.append(LH.fragment_fromstring(style_snippet()))
        body = doc.find("body")
        if body is not None:
            body.insert(0, node)
            body.insert(0, LH.fromstring("<div></div>"))
    else:
        # im Header oben rechts einfuegen; davor CSS ergaenzen
        head = doc.find("head")
        if head is not None and not doc.xpath("//style[contains(., '.lang-switch')]"):
            head.append(LH.fragment_fromstring(style_snippet()))
        header = doc.xpath("//header[contains(@class,'site')]/div[contains(@class,'wrap')]")
        if header:
            header[0].insert(0, node)
        else:
            body = doc.find("body")
            if body is not None:
                body.insert(0, node)


def serialize_doc(doc, original_text):
    doctype = ""
    m = re.match(r"\s*(<!DOCTYPE[^>]*>)", original_text, re.I)
    if m:
        doctype = m.group(1) + "\n"
    out = LH.tostring(doc, encoding="unicode", method="html")
    if doctype and not out.lstrip().lower().startswith("<!doctype"):
        out = doctype + out
    return out


def process_result_site(outdir, catalog):
    outdir = Path(outdir)
    pages = sorted([p for p in outdir.glob("*.html") if not p.name.endswith(".en.html")])
    per_page = {}
    for p in pages:
        text = p.read_text(encoding="utf-8")
        doc_de = LH.fromstring(text)
        # Englische Kopie zuerst aus dem unveraenderten deutschen Dokument
        doc_en = copy.deepcopy(doc_de)
        doc_en.set("lang", "en")
        translate_document(doc_en, catalog)
        rewrite_links_en(doc_en)
        en_name = target_en_name(p.name)
        en_href = en_name.name
        inject_switch(doc_en, make_de_href(en_href), "en", doc_mode=False)
        (outdir / en_name).write_text(serialize_doc(doc_en, text), encoding="utf-8")
        # Deutsche Seite mit Sprachwaehler (DE aktiv)
        rewrite_links_de(doc_de)
        inject_switch(doc_de, en_href, "de", doc_mode=False)
        p.write_text(serialize_doc(doc_de, text), encoding="utf-8")
        per_page[p.name] = en_name.name
    # result.html / result.en.html sind Kopien der Startseite
    if (outdir / "index.html").exists():
        (outdir / "result.html").write_text((outdir / "index.html").read_text(encoding="utf-8"), encoding="utf-8")
    if (outdir / "index.en.html").exists():
        (outdir / "result.en.html").write_text((outdir / "index.en.html").read_text(encoding="utf-8"), encoding="utf-8")
    return per_page


def process_docs(catalog):
    pairs = [("benchmark_results.html", "benchmark_results.en.html"),
             ("BENUTZERHANDBUCH.html", "BENUTZERHANDBUCH.en.html")]
    for de_name, en_name in pairs:
        de_path = ROOT / de_name
        if not de_path.exists():
            continue
        text = de_path.read_text(encoding="utf-8")
        doc_de = LH.fromstring(text)
        doc_de.set("lang", "de")
        doc_en = copy.deepcopy(doc_de)
        doc_en.set("lang", "en")
        translate_document(doc_en, catalog)
        rewrite_links_en(doc_en)
        inject_switch(doc_en, en_name, "en", doc_mode=True)
        (ROOT / en_name).write_text(serialize_doc(doc_en, text), encoding="utf-8")
        rewrite_links_de(doc_de)
        inject_switch(doc_de, en_name, "de", doc_mode=True)
        de_path.write_text(serialize_doc(doc_de, text), encoding="utf-8")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--extract", action="store_true", help="Quelltexte fuer Katalog extrahieren")
    ap.add_argument("--site", action="store_true", help="Website-Seiten uebersetzen")
    ap.add_argument("--docs", action="store_true", help="Bericht und Handbuch uebersetzen")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if args.extract:
        result_files = sorted(p for p in (ROOT / "results").glob("*.html") if not p.name.endswith(".en.html"))
        docs = [ROOT / "benchmark_results.html", ROOT / "BENUTZERHANDBUCH.html"]
        files = result_files + [p for p in docs if p.exists()]
        blocks, attrs = extract_sources(files)
        (ROOT / "i18n_sources.json").write_text(json.dumps({"blocks": blocks, "attrs": attrs}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Quellen:", len(blocks), "Bloecke,", len(attrs), "Attribute")
        return
    if not CATALOG_FILE.exists():
        print("Kein Katalog i18n_en.json vorhanden")
        return 1
    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    if args.all or args.site:
        mapping = process_result_site(ROOT / "results", catalog)
        print("Website-Seiten uebersetzt:", len(mapping))
    if args.all or args.docs:
        process_docs(catalog)
        print("Bericht/Handbuch uebersetzt")


if __name__ == "__main__":
    raise SystemExit(main())