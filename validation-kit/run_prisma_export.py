#!/usr/bin/env python3
"""Reproducible multi-database PRISMA 2020 search exporter for Elsevier IST.

Executes real, documented, zero-auth open API queries against four authoritative
scholarly indexes covering 2020-01-01 through 2026-11-21:
  1. OpenAlex (full 10-cluster Boolean title+abstract query, English)
  2. arXiv API (full 10-cluster Boolean cs.SE/cs.CL/cs.LG/cs.CR query)
  3. OpenAIRE Research Graph v2 (focused title queries, type=publication)
  4. Crossref DOI Registry (ACM, IEEE, Elsevier, Springer top-ranked harvest)

Saves exact query logs, timestamps, and raw JSON records into:
  validation-kit/prisma_audit/raw/
"""
import datetime as dt
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "prisma_audit" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "IST-Secondary-Study-PRISMA/1.0 (mailto:liangyunhao22@mails.ucas.ac.cn)"}
CUTOFF_START = "2020-01-01"
CUTOFF_END = "2026-11-21"


def http_get(url: str, timeout: int = 30, retries: int = 3, sleep_on_retry: float = 4.0) -> str:
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="ignore")
        except Exception as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(sleep_on_retry * (attempt + 1))
    raise RuntimeError(f"GET failed after {retries} tries: {url} -> {last_err}")


def reconstruct_abstract(inv_idx):
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    pos_word = []
    for w, positions in inv_idx.items():
        for p in positions:
            pos_word.append((p, w))
    pos_word.sort()
    return " ".join(w for _, w in pos_word)


def export_openalex():
    q_oa = (
        '("large language model" OR "large language models" OR "LLM" OR "LLMs" OR "coding agent" OR "code LLM") '
        'AND ("unit test generation" OR "test case generation" OR "software test generation" OR "automated test generation" '
        'OR "test oracle" OR "assertion generation" OR "property-based testing" OR "metamorphic relation" '
        'OR "bug reproduction" OR "fuzz driver" OR "LLM fuzzing" OR "regression test generation" '
        'OR "test suite generation" OR "acceptance test" OR "GUI test" OR "API test generation" OR "mock generation" '
        'OR "test co-evolution" OR "test migration" OR "test verifier")'
    )
    filt = f"title_and_abstract.search:({q_oa}),from_publication_date:{CUTOFF_START},to_publication_date:{CUTOFF_END},language:en"
    records = []
    page = 1
    total_reported = None
    while page <= 12:
        params = urllib.parse.urlencode({
            "filter": filt,
            "per-page": 200,
            "page": page,
            "select": "id,doi,title,publication_year,publication_date,type,primary_location,authorships,abstract_inverted_index",
        })
        url = f"https://api.openalex.org/works?{params}"
        data = json.loads(http_get(url))
        if total_reported is None:
            total_reported = data["meta"]["count"]
        results = data.get("results", [])
        if not results:
            break
        for w in results:
            doi = (w.get("doi") or "").replace("https://doi.org/", "").strip().lower()
            loc = w.get("primary_location") or {}
            src = loc.get("source") or {}
            venue = src.get("display_name") or ""
            host = src.get("host_organization_name") or ""
            landing = loc.get("landing_page_url") or ""
            authors = [((a.get("author") or {}).get("display_name") or "") for a in (w.get("authorships") or [])[:5]]
            records.append({
                "source_db": "OpenAlex",
                "source_id": w.get("id") or "",
                "doi": doi,
                "arxiv_id": "",
                "title": (w.get("title") or "").strip(),
                "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
                "year": w.get("publication_year"),
                "pub_date": w.get("publication_date") or "",
                "doc_type": w.get("type") or "",
                "venue": venue,
                "publisher": host,
                "url": landing or w.get("doi") or w.get("id") or "",
                "authors": "; ".join(a for a in authors if a),
            })
        if page * 200 >= total_reported:
            break
        page += 1
        time.sleep(0.5)
    out = RAW_DIR / "openalex_raw.json"
    out.write_text(json.dumps({
        "source_db": "OpenAlex",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "query": filt,
        "total_reported": total_reported,
        "fetched_count": len(records),
        "records": records,
    }, indent=2), encoding="utf-8")
    print(f"[OpenAlex] reported={total_reported}, fetched={len(records)}")
    return len(records)


def export_arxiv():
    q_ax = (
        '(cat:cs.SE OR cat:cs.CL OR cat:cs.LG OR cat:cs.CR) AND ('
        'ti:"test generation" OR ti:"unit test" OR ti:"test oracle" OR ti:"test suite" '
        'OR ti:"assertion generation" OR ti:"property-based" OR ti:"metamorphic" '
        'OR ti:"fuzz" OR ti:"bug reproduction" OR ti:"regression test" OR ti:"test case" '
        'OR ti:"GUI test" OR ti:"API test" OR ti:"mock" '
        'OR abs:"unit test generation" OR abs:"automated test generation" OR abs:"test oracle generation" OR abs:"software test generation"'
        ') AND (abs:"large language model" OR abs:"LLM" OR abs:"coding agent" OR ti:"LLM" OR ti:"large language model")'
    )
    ns = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/", "ax": "http://arxiv.org/schemas/atom"}
    records = []
    start = 0
    total_reported = None
    while True:
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({
            "search_query": q_ax,
            "start": start,
            "max_results": 100,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        })
        xml_text = http_get(url, timeout=40)
        root = ET.fromstring(xml_text)
        if total_reported is None:
            tr = root.find("os:totalResults", ns)
            total_reported = int(tr.text) if tr is not None and tr.text else 0
        entries = root.findall("a:entry", ns)
        if not entries:
            break
        for e in entries:
            eid = (e.findtext("a:id", "", ns) or "").strip()
            m = re.search(r"arxiv\.org/abs/([0-9]{4}\.[0-9]{4,5})", eid)
            aid = m.group(1) if m else eid.split("/")[-1]
            pub = (e.findtext("a:published", "", ns) or "")[:10]
            title = re.sub(r"\s+", " ", (e.findtext("a:title", "", ns) or "").strip())
            summary = re.sub(r"\s+", " ", (e.findtext("a:summary", "", ns) or "").strip())
            doi = (e.findtext("ax:doi", "", ns) or "").strip().lower()
            authors = [a.findtext("a:name", "", ns) or "" for a in e.findall("a:author", ns)[:5]]
            cats = [c.attrib.get("term", "") for c in e.findall("a:category", ns)]
            records.append({
                "source_db": "arXiv",
                "source_id": eid,
                "doi": doi,
                "arxiv_id": aid,
                "title": title,
                "abstract": summary,
                "year": int(pub[:4]) if len(pub) >= 4 and pub[:4].isdigit() else None,
                "pub_date": pub,
                "doc_type": "preprint",
                "venue": "arXiv:" + ",".join(cats[:3]),
                "publisher": "arXiv",
                "url": eid,
                "authors": "; ".join(a for a in authors if a),
            })
        start += len(entries)
        if start >= total_reported or start >= 1200:
            break
        time.sleep(3.1)  # Polite arXiv API rate limit (<=1 req / 3s)
    # Apply strict study date window [2020-01-01, 2026-11-21]
    in_window = [r for r in records if r["pub_date"] and CUTOFF_START <= r["pub_date"] <= CUTOFF_END]
    out = RAW_DIR / "arxiv_raw.json"
    out.write_text(json.dumps({
        "source_db": "arXiv",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "query": q_ax,
        "total_reported_all_dates": total_reported,
        "fetched_count_all_dates": len(records),
        "in_window_count": len(in_window),
        "records": in_window,
    }, indent=2), encoding="utf-8")
    print(f"[arXiv] reported_all={total_reported}, fetched={len(records)}, in_window={len(in_window)}")
    return len(in_window)


def export_openaire():
    subqueries = [
        "test generation large language model",
        "unit test generation LLM",
        "test oracle large language model",
        "test case generation LLM",
        "property-based testing LLM",
        "fuzzing large language model",
        "bug reproduction LLM",
    ]
    seen_ids = set()
    records = []
    sub_counts = {}
    for sq in subqueries:
        page = 1
        sq_hits = 0
        while page <= 5:
            params = urllib.parse.urlencode({
                "mainTitle": sq,
                "type": "publication",
                "fromPublicationDate": CUTOFF_START,
                "toPublicationDate": CUTOFF_END,
                "pageSize": 100,
                "page": page,
            })
            url = f"https://api.openaire.eu/graph/v2/researchProducts?{params}"
            data = json.loads(http_get(url, timeout=30))
            if page == 1:
                sq_hits = int(data.get("header", {}).get("numFound") or 0)
            results = data.get("results") or []
            if not results:
                break
            for item in results:
                oid = item.get("id") or ""
                if oid in seen_ids:
                    continue
                seen_ids.add(oid)
                pids = item.get("pids") or []
                doi = ""
                aid = ""
                for p in pids:
                    scheme = (p.get("scheme") or "").lower()
                    val = (p.get("value") or "").strip()
                    if scheme == "doi" and not doi:
                        doi = val.lower()
                    elif scheme == "arxiv" and not aid:
                        aid = val
                title = re.sub(r"\s+", " ", (item.get("mainTitle") or "").strip())
                descs = item.get("descriptions") or []
                abstract = re.sub(r"\s+", " ", " ".join(str(d) for d in descs[:2])).strip()
                pub_date = (item.get("publicationDate") or "")[:10]
                authors = [(a.get("fullName") or "") for a in (item.get("authors") or [])[:5]]
                pub_name = item.get("publisher") or ""
                container = (item.get("container") or {}).get("name") or ""
                records.append({
                    "source_db": "OpenAIRE",
                    "source_id": oid,
                    "doi": doi,
                    "arxiv_id": aid,
                    "title": title,
                    "abstract": abstract[:2500],
                    "year": int(pub_date[:4]) if len(pub_date) >= 4 and pub_date[:4].isdigit() else None,
                    "pub_date": pub_date,
                    "doc_type": item.get("type") or "publication",
                    "venue": container,
                    "publisher": pub_name,
                    "url": f"https://doi.org/{doi}" if doi else f"https://explore.openaire.eu/search/publication?pid={oid}",
                    "authors": "; ".join(a for a in authors if a),
                })
            if page * 100 >= sq_hits:
                break
            page += 1
            time.sleep(0.4)
        sub_counts[sq] = sq_hits
        time.sleep(0.5)
    out = RAW_DIR / "openaire_raw.json"
    out.write_text(json.dumps({
        "source_db": "OpenAIRE Graph v2",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "subqueries": sub_counts,
        "unique_fetched_count": len(records),
        "records": records,
    }, indent=2), encoding="utf-8")
    print(f"[OpenAIRE] subqueries={sub_counts}, unique_fetched={len(records)}")
    return len(records)


def export_crossref():
    publishers = [
        ("ACM", "320"),
        ("IEEE", "263"),
        ("Elsevier", "78"),
        ("Springer", "297"),
    ]
    q = "unit test generation large language model test oracle software testing"
    records = []
    pub_counts = {}
    for pname, member in publishers:
        url = "https://api.crossref.org/works?" + urllib.parse.urlencode({
            "filter": f"member:{member},from-pub-date:{CUTOFF_START},until-pub-date:{CUTOFF_END}",
            "query.title": q,
            "rows": 150,
            "select": "DOI,title,published,container-title,type,author,publisher,abstract",
        })
        data = json.loads(http_get(url, timeout=35))
        items = data.get("message", {}).get("items", [])
        pub_counts[pname] = len(items)
        for it in items:
            doi = (it.get("DOI") or "").strip().lower()
            tlist = it.get("title") or []
            title = re.sub(r"\s+", " ", (tlist[0] if tlist else "").strip())
            abs_raw = it.get("abstract") or ""
            abstract = re.sub(r"<[^>]+>", " ", abs_raw)
            abstract = re.sub(r"\s+", " ", abstract).strip()
            parts = ((it.get("published") or {}).get("date-parts") or [[None]])[0]
            yr = parts[0] if parts else None
            pdate = "-".join(f"{int(x):02d}" for x in parts if x is not None) if parts and parts[0] else ""
            ct = (it.get("container-title") or [""])[0]
            auths = []
            for a in (it.get("author") or [])[:5]:
                nm = " ".join(x for x in [a.get("given", ""), a.get("family", "")] if x).strip()
                if nm:
                    auths.append(nm)
            records.append({
                "source_db": "Crossref",
                "source_id": doi,
                "doi": doi,
                "arxiv_id": "",
                "title": title,
                "abstract": abstract[:2500],
                "year": yr,
                "pub_date": pdate,
                "doc_type": it.get("type") or "",
                "venue": ct,
                "publisher": pname,
                "url": f"https://doi.org/{doi}" if doi else "",
                "authors": "; ".join(auths),
            })
        time.sleep(0.5)
    out = RAW_DIR / "crossref_raw.json"
    out.write_text(json.dumps({
        "source_db": "Crossref (ACM/IEEE/Elsevier/Springer)",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "query_title": q,
        "top_k_per_publisher": 150,
        "publisher_fetched": pub_counts,
        "fetched_count": len(records),
        "records": records,
    }, indent=2), encoding="utf-8")
    print(f"[Crossref] publishers={pub_counts}, fetched={len(records)}")
    return len(records)


def main():
    c_oa = export_openalex()
    c_ax = export_arxiv()
    c_aire = export_openaire()
    c_cr = export_crossref()
    print(f"\n=== RAW EXPORT COMPLETE === Total={c_oa + c_ax + c_aire + c_cr} (OpenAlex={c_oa}, arXiv={c_ax}, OpenAIRE={c_aire}, Crossref={c_cr})")


if __name__ == "__main__":
    main()
