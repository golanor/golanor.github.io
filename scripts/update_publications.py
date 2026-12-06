#!/usr/bin/env python3
"""Regenerate data/publications.json from ORCID.

Works are listed from the public ORCID API; each DOI is resolved through
doi.org content negotiation (Crossref or DataCite) for authors, venue,
abstract and BibTeX. A preprint and its published version are merged into
one entry (the published DOI wins; the arXiv id is kept).

Hand-maintained fields (selected, code, slides, abbr, hide, ...) live in
data/publication_overrides.toml and are applied on top of fetched data.

Standard library only. Exits non-zero without writing on any fetch error.
"""

import html
import json
import re
import sys
import tomllib
import urllib.request
from pathlib import Path

ORCID_ID = "0009-0003-1911-1712"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "publications.json"
OVERRIDES = ROOT / "data" / "publication_overrides.toml"
UA = "golanor.github.io-publications-sync/1.0"

# Venue badge for common journals; anything else falls back to the
# short container title.
ABBR = {
    "physical review letters": "PRL",
    "physical review a": "PRA",
    "physical review b": "PRB",
    "physical review x": "PRX",
    "prx quantum": "PRX Quantum",
    "nature physics": "Nat. Phys.",
    "nature communications": "Nat. Commun.",
    "npj quantum information": "npj QI",
    "quantum": "Quantum",
}

ARXIV_DOI = re.compile(r"^10\.48550/arxiv\.(.+)$", re.I)


def fetch(url, accept):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def strip_tags(s):
    s = re.sub(r"<jats:title>.*?</jats:title>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def orcid_works():
    data = json.loads(
        fetch(f"https://pub.orcid.org/v3.0/{ORCID_ID}/works", "application/json")
    )
    works = []
    for group in data.get("group", []):
        s = group["work-summary"][0]  # ORCID's preferred source for the group
        ids = {}
        for g in [group] + group["work-summary"]:
            for e in (g.get("external-ids") or {}).get("external-id", []):
                ids.setdefault(e["external-id-type"], e["external-id-value"])
        pd = s.get("publication-date") or {}
        works.append(
            {
                "title": s["title"]["title"]["value"],
                "type": s.get("type"),
                "year": int(pd["year"]["value"]) if pd.get("year") else None,
                "doi": ids.get("doi"),
                "arxiv": ids.get("arxiv"),
                "journal": (s.get("journal-title") or {}).get("value"),
            }
        )
    return works


def resolve(work):
    """Build a publication entry for one ORCID work."""
    entry = {"title": work["title"], "year": work["year"], "authors": []}
    doi = work["doi"]
    if work["arxiv"]:
        entry["arxiv"] = re.sub(r"^arxiv:", "", work["arxiv"], flags=re.I)
    if not doi:
        entry["venue"] = work["journal"] or ""
        return entry

    m = ARXIV_DOI.match(doi)
    if m:
        entry["arxiv"] = m.group(1)
    else:
        entry["doi"] = doi.lower()

    csl = json.loads(
        fetch(f"https://doi.org/{doi}", "application/vnd.citationstyles.csl+json")
    )
    entry["title"] = strip_tags(csl.get("title") or work["title"])
    entry["authors"] = [
        " ".join(p for p in (a.get("given"), a.get("family")) if p).replace(
            " ", " "
        )
        or a.get("literal", "")
        for a in csl.get("author", [])
    ]
    issued = (csl.get("issued") or {}).get("date-parts") or [[None]]
    entry["year"] = issued[0][0] or work["year"]
    entry["_date"] = [x or 0 for x in (issued[0] + [0, 0])[:3]]
    if csl.get("abstract"):
        entry["abstract"] = strip_tags(csl["abstract"])

    if m:
        entry["venue"] = f"arXiv:{m.group(1)}"
        entry["abbr"] = "arXiv"
        entry["_published"] = False
    else:
        journal = csl.get("container-title") or work["journal"] or ""
        if isinstance(journal, list):
            journal = journal[0] if journal else ""
        short = csl.get("container-title-short") or journal
        if isinstance(short, list):
            short = short[0] if short else journal
        venue = journal
        if csl.get("volume"):
            venue += f" {csl['volume']}"
        locator = csl.get("article-number") or csl.get("page")
        if locator:
            venue += f", {locator}"
        entry["venue"] = venue
        entry["abbr"] = ABBR.get(journal.lower(), short)
        entry["_published"] = True

    bib = fetch(f"https://doi.org/{doi}", "application/x-bibtex").strip()
    bib = "\n".join(
        line for line in bib.splitlines()
        if not re.match(r"\s*(keywords|copyright)\s*=", line)
    )
    entry["bibtex"] = bib
    return entry


def merge(entries):
    """Collapse preprint + published versions sharing a title."""
    by_title = {}
    for e in entries:
        key = norm_title(e["title"])
        if key not in by_title:
            by_title[key] = e
            continue
        a, b = by_title[key], e
        pub, pre = (a, b) if a.get("_published") else (b, a)
        merged = dict(pre)
        merged.update({k: v for k, v in pub.items() if v})
        if pre.get("arxiv"):
            merged["arxiv"] = pre["arxiv"]
        merged["abstract"] = pub.get("abstract") or pre.get("abstract")
        if not merged["abstract"]:
            del merged["abstract"]
        by_title[key] = merged
    return list(by_title.values())


def apply_overrides(entries):
    if not OVERRIDES.exists():
        return entries
    overrides = {k.lower(): v for k, v in tomllib.loads(OVERRIDES.read_text()).items()}
    used = set()
    out = []
    for e in entries:
        keys = [k.lower() for k in (e.get("arxiv"), e.get("doi"), norm_title(e["title"])) if k]
        for k in keys:
            if k in overrides:
                e.update(overrides[k])
                used.add(k)
        if not e.pop("hide", False):
            out.append(e)
    for k in overrides.keys() - used:
        print(f"warning: override '{k}' matched no publication", file=sys.stderr)
    return out


def main():
    works = orcid_works()
    if not works:
        sys.exit("ORCID returned no works; refusing to overwrite publications")
    entries = apply_overrides(merge([resolve(w) for w in works]))
    entries.sort(
        key=lambda e: (e.get("_date") or [e["year"] or 0, 0, 0], e["title"]),
        reverse=True,
    )
    for e in entries:
        for k in [k for k in e if k.startswith("_")]:
            del e[k]
    OUT.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {len(entries)} publications to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
