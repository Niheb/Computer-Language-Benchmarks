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

ROOT = Path(__file__).resolve().parents[1]
CATALOG_FILE = ROOT / "data" / "i18n_en.json"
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
            "header.site .wrap{position:relative}\nheader.site .lang-switch{position:absolute;right:1rem;top:.9rem;z-index:5}\n"
            ".lang-switch a.active{background:rgba(255,255,255,.2);border-color:rgba(255,255,255,.8)}\n"
            ".doc-lang-wrap .lang-switch a{color:#1b2733;border-color:#cbd5e1;background:#fff}\n"
            ".doc-lang-wrap .lang-switch a.active{background:#0e6f78;color:#fff;border-color:#0e6f78}\n"
            "#doc-lang-switch{position:fixed;top:12px;right:14px;z-index:9999;background:rgba(255,255,255,.95);"
            "padding:4px 6px;border-radius:8px;box-shadow:0 2px 10px rgba(15,35,50,.16)}\n"
            "#doc-lang-switch a{color:#17324f;border-color:#cbd5e1;background:#fff}\n"
            "#doc-lang-switch a.active{background:#0e6f78;color:#fff;border-color:#0e6f78}\n</style>")


def doc_style_snippet():
    return """<style id="doc-pro-theme">
html body { max-width:none; margin:0; padding:0; background:#f3f5f7; color:#15232f;
  font-family:"Inter","Source Sans 3",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  line-height:1.65; font-size:16px; -webkit-font-smoothing:antialiased; }
body > #header, body > #content, body > #footer { max-width:1240px; margin-left:auto; margin-right:auto;
  padding-left:1.75rem; padding-right:1.75rem; box-sizing:border-box; }
#header { padding-top:2.2rem; padding-bottom:.4rem; }
#header h1 { font-size:clamp(1.7rem,2.5vw,2.15rem); font-weight:700; letter-spacing:-.02em; line-height:1.2;
  color:#0d2b3e; border-left:5px solid #0e6f78; padding-left:.85rem; margin:0 0 .55rem; }
#header .details { color:#5e6f7e; font-size:.84rem; padding-left:.95rem; }
#toc { background:#fff; border:1px solid #dde4ea; border-radius:10px; padding:1rem 1.3rem;
  margin:1.35rem 0 0; box-shadow:0 1px 3px rgba(15,35,50,.06); }
#toc #toctitle { color:#0d2b3e; font-weight:700; font-size:1.05rem; margin-bottom:.35rem; }
#toc ul { list-style:none; margin:.15rem 0; padding-left:1.05rem; }
#toc > ul { padding-left:0; }
#toc li { margin:.12rem 0; }
#toc a { color:#0e6f78; }
#content { background:#fff; border:1px solid #dde4ea; border-radius:10px; box-shadow:0 1px 3px rgba(15,35,50,.06);
  padding:1.6rem 1.9rem 2.6rem; margin-top:1.2rem; margin-bottom:2.5rem; }
#content h2 { font-size:1.42rem; font-weight:700; letter-spacing:-.015em; color:#0d2b3e;
  border-left:4px solid #0e6f78; border-bottom:1px solid #dde4ea; padding:.05rem 0 .4rem .7rem; margin:2rem 0 .9rem; }
#content h3 { font-size:1.1rem; font-weight:650; color:#0d2b3e; margin:1.5rem 0 .5rem; }
#content h4, #content h5 { color:#18394a; margin:1.2rem 0 .4rem; }
#content p { margin:.55rem 0 .85rem; }
#content a { color:#0e6f78; text-decoration:none; }
#content a:hover { text-decoration:underline; }
#content code { background:#eef2f6; color:#19394c; padding:.08em .34em; border-radius:4px; font-size:.88em;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace; }
#content pre { background:#f6f8fa; border:1px solid #dde4ea; border-radius:8px; padding:.8rem .95rem; overflow:auto; }
#content pre code { background:transparent; padding:0; }
#content table.tableblock { border-collapse:collapse; width:100%; font-size:.85rem; margin:.8rem 0 1.4rem;
  font-variant-numeric:tabular-nums; }
#content table.tableblock th { background:#eef3f6; color:#18394a; border:1px solid #dde4ea; padding:.45rem .6rem;
  font-size:.74rem; text-transform:uppercase; letter-spacing:.04em; }
#content table.tableblock td { border:1px solid #e4eaef; padding:.4rem .6rem; }
#content table.tableblock tr:nth-child(even) td { background:#f8fafb; }
#content .admonitionblock td.content { background:#eef6fb; border:1px solid #c9dfee; border-left:4px solid #3a8dbf;
  border-radius:8px; padding:.7rem .9rem; }
#content .imageblock img { max-width:100%; height:auto; }
#footer { border-top:1px solid #dde4ea; color:#5e6f7e; font-size:.82rem; padding-top:1.1rem; padding-bottom:2rem; }
.lang-switch{display:inline-flex;gap:.3rem;align-items:center;font:600 .76rem/1.2 system-ui,sans-serif}
.lang-switch a{padding:.25rem .55rem;border:1px solid #cbd5e1;border-radius:6px;text-decoration:none;background:#fff;color:#17324f}
.lang-switch a.active{background:#0e6f78;color:#fff;border-color:#0e6f78}
#doc-lang-switch{position:fixed;top:12px;right:14px;z-index:9999;background:rgba(255,255,255,.95);
  padding:4px 6px;border-radius:8px;box-shadow:0 2px 10px rgba(15,35,50,.16)}
@media (max-width:760px) {
  body > #header, body > #content, body > #footer { padding-left:1rem; padding-right:1rem; }
  #content { padding:1.1rem 1rem 1.8rem; }
}
@media print {
  html body { background:#fff; }
  body > #header, body > #content, body > #footer { max-width:none; padding:0; }
  #content { border:0; box-shadow:none; padding:0; margin:0; }
  #toc, #doc-lang-switch { display:none !important; }
}
</style>"""


def has_doc_theme(doc):
    return bool(doc.xpath("//style[@id='doc-pro-theme']"))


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
        head = doc.find("head")
        if head is not None and not has_doc_theme(doc):
            head.append(LH.fragment_fromstring(doc_style_snippet()))
        body = doc.find("body")
        if body is not None:
            body.insert(0, node)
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
    # German benchmark report -> English translation with language switcher
    de_name, en_name = "benchmark_results.html", "benchmark_results.en.html"
    de_path = ROOT / "docs" / de_name
    if de_path.exists():
        text = de_path.read_text(encoding="utf-8")
        doc_de = LH.fromstring(text)
        doc_de.set("lang", "de")
        doc_en = copy.deepcopy(doc_de)
        doc_en.set("lang", "en")
        translate_document(doc_en, catalog)
        rewrite_links_en(doc_en)
        inject_switch(doc_en, en_name, "en", doc_mode=True)
        (ROOT / "docs" / en_name).write_text(serialize_doc(doc_en, text), encoding="utf-8")
        rewrite_links_de(doc_de)
        inject_switch(doc_de, en_name, "de", doc_mode=True)
        de_path.write_text(serialize_doc(doc_de, text), encoding="utf-8")
    # The user manual is English-only; keep BENUTZERHANDBUCH.en.html as an alias
    hb = ROOT / "docs" / "BENUTZERHANDBUCH.html"
    if hb.exists():
        text = hb.read_text(encoding="utf-8")
        doc = LH.fromstring(text)
        doc.set("lang", "en")
        out = serialize_doc(doc, text)
        hb.write_text(out, encoding="utf-8")
        (ROOT / "docs" / "BENUTZERHANDBUCH.en.html").write_text(out, encoding="utf-8")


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
        docs = [ROOT / "docs" / "benchmark_results.html"]
        files = result_files + [p for p in docs if p.exists()]
        blocks, attrs = extract_sources(files)
        (ROOT / "data" / "i18n_sources.json").write_text(json.dumps({"blocks": blocks, "attrs": attrs}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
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