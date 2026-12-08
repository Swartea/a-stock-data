"""Small, dependency-free adapters for Anthropic's public SEC filings.

Network access is deliberately injected. ``fetch_json`` and ``fetch_text`` each
receive one complete HTTPS URL, making the adapters straightforward to cache,
test offline, or call from a local refresh job.
"""
from __future__ import annotations

import datetime as _dt
import re
import xml.etree.ElementTree as ET
from typing import Any, Callable
from urllib.parse import quote

CIK = "0002130357"
SUBMISSIONS_URL = f"https://data.sec.gov/submissions/CIK{CIK}.json"
FACTS_URL = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json"
ARCHIVES = "https://www.sec.gov/Archives/edgar/data/2130357/"
_ACCESSION_RE = re.compile(r"^\d{10}-\d{2}-\d{6}$")
_ACCEPTED_FORMS = {"S-1", "S-1/A", "424B4", "8-K", "10-K", "10-Q", "10-Q/A", "4", "4/A", "144"}


def _iso_day(value: Any) -> str | None:
    if not value:
        return None
    try:
        return _dt.date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def _valid_accession(value: Any) -> str | None:
    accession = str(value or "")
    return accession if _ACCESSION_RE.fullmatch(accession) else None


def _filing_url(accession: str) -> str:
    """Return the conventional SEC accession index page."""
    return f"{_filing_directory(accession)}{accession}-index.html"


def _filing_directory(accession: str) -> str:
    return f"{ARCHIVES}{accession.replace('-', '')}/"


def _timestamp(value: Any) -> _dt.datetime | None:
    if not value:
        return None
    try:
        parsed = _dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_dt.timezone.utc)
        return parsed.astimezone(_dt.timezone.utc)
    except ValueError:
        return None


def get_filings(fetch_json: Callable[[str], Any]) -> list[dict[str, Any]]:
    """Return recent important issuer filings, validating issuer and accessions."""
    data = fetch_json(SUBMISSIONS_URL)
    if not isinstance(data, dict) or str(data.get("cik", "")).zfill(10) != CIK:
        raise ValueError("SEC submissions response did not match Anthropic issuer CIK")
    recent = data.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    rows: list[tuple[_dt.datetime, int, dict[str, Any]]] = []
    for i, form in enumerate(forms):
        if form not in _ACCEPTED_FORMS:
            continue
        accession = _valid_accession((recent.get("accessionNumber") or [None] * len(forms))[i])
        if not accession:
            continue
        filed = _iso_day((recent.get("filingDate") or [None] * len(forms))[i])
        report = _iso_day((recent.get("reportDate") or [None] * len(forms))[i])
        primary = ((recent.get("primaryDocument") or [""] * len(forms))[i] or "").lstrip("/")
        title = (recent.get("primaryDocDescription") or [""] * len(forms))[i] or form
        accepted = _timestamp((recent.get("acceptanceDateTime") or [None] * len(forms))[i])
        # Submissions are normally newest first. Use acceptance time whenever it
        # parses; filing date is a stable fallback for older/incomplete records.
        sort_time = accepted or _timestamp(f"{filed}T00:00:00Z") or _dt.datetime.min.replace(tzinfo=_dt.timezone.utc)
        directory = _filing_directory(accession)
        row = {"accession": accession, "form": form, "filed_at": filed,
               "report_date": report, "title": title, "url": _filing_url(accession),
               "document_url": directory + quote(primary, safe="/-._") if primary else _filing_url(accession)}
        rows.append((sort_time, i, row))
    rows.sort(key=lambda item: (item[0], -item[1]), reverse=True)
    return [row for _, _, row in rows]


# US-GAAP facts that commonly represent sales, profit/loss, and operating income.
_CONCEPTS = [
    ("RevenueFromContractWithCustomerExcludingAssessedTax", "营业收入", "USD"),
    ("SalesRevenueNet", "营业收入", "USD"),
    ("Revenues", "营业收入", "USD"),
    ("OperatingIncomeLoss", "营业利润", "USD"),
    ("ProfitLoss", "净利润", "USD"),
    ("NetIncomeLoss", "净利润", "USD"),
    ("ComputeInfrastructureExpense", "计算基础设施费用", "USD"),
]


def _calendar_period(start: str, end: str) -> tuple[str, str] | None:
    """Accept only calendar quarters and calendar years (issuer year end is Dec)."""
    first, last = _dt.date.fromisoformat(start), _dt.date.fromisoformat(end)
    year = last.year
    if first == _dt.date(year, 1, 1) and last == _dt.date(year, 12, 31):
        return f"{year} FY", "annual"
    quarter_starts = {1: (1, 1), 2: (4, 1), 3: (7, 1), 4: (10, 1)}
    quarter_ends = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}
    for q, (month, day) in quarter_starts.items():
        if first == _dt.date(year, month, day) and last == _dt.date(year, *quarter_ends[q]):
            return f"{year} Q{q}", "quarter"
    return None


def get_financials(fetch_json: Callable[[str], Any]) -> list[dict[str, Any]]:
    """Normalize companyfacts to comparable calendar-quarter and annual values.

    YTD, non-calendar durations, and instant facts are excluded. For a metric
    and period, retain the latest filed fact and link to its SEC accession index.
    """
    data = fetch_json(FACTS_URL)
    if not isinstance(data, dict) or str(data.get("cik", "")).zfill(10) != CIK:
        raise ValueError("SEC companyfacts response did not match Anthropic issuer CIK")
    usgaap = data.get("facts", {}).get("us-gaap", {})
    best: dict[tuple[str, str, str], tuple[tuple[str, int], dict[str, Any]]] = {}
    for priority, (concept, label, unit_name) in enumerate(_CONCEPTS):
        unit_map = usgaap.get(concept, {}).get("units", {})
        for unit, facts in unit_map.items():
            if unit_name == "USD" and unit != "USD":
                continue
            for fact in facts:
                end, start = _iso_day(fact.get("end")), _iso_day(fact.get("start"))
                if not start or not end or not isinstance(fact.get("val"), (int, float)):
                    continue
                period = _calendar_period(start, end)
                if not period:
                    continue
                period_name, duration = period
                filed = _iso_day(fact.get("filed"))
                filed_rank = filed or "0000-00-00"
                # Concept ordering breaks same-day alias ties deterministically.
                rank = (filed_rank, -priority)
                key = (label, start, end)
                accession = _valid_accession(fact.get("accn"))
                row = {"label": label, "period": period_name, "period_end": end,
                       "value": int(fact["val"]), "unit": "USD", "duration": duration,
                       "as_of": filed,
                       "url": _filing_url(accession) if accession else FACTS_URL,
                       "basis": "GAAP"}
                if key not in best or rank > best[key][0]:
                    best[key] = (rank, row)
    out = [entry[1] for entry in best.values()]
    out.sort(key=lambda r: (r["period_end"], r["label"], r["duration"]))
    return out


def _text(node: ET.Element, path: str) -> str | None:
    found = node.find(path)
    return (found.text or "").strip() if found is not None else None


def _form4_source_url(rendered_url: str) -> str:
    # SEC's XSL-rendered Form 4 is useful to people, but parsing the source XML
    # avoids relying on transformed markup. Keep document_url untouched for UI.
    return re.sub(r"/xslF345X06/", "/", rendered_url, count=1)


def get_ownership(filings: list[dict[str, Any]], fetch_text: Callable[[str], str]) -> list[dict[str, Any]]:
    """Read bounded Form 4/144 documents; classify transactions conservatively."""
    out: list[dict[str, Any]] = []
    relevant = [f for f in filings if f.get("form") in {"4", "4/A", "144"}][ :30]
    for filing in relevant:
        url = filing.get("document_url")
        if not isinstance(url, str) or not url.startswith("https://www.sec.gov/Archives/edgar/data/2130357/"):
            continue
        accession = _valid_accession(filing.get("accession"))
        # Form 144 reports a proposed sale, irrespective of whether the supplied
        # primary document is XML, HTML, or another SEC rendering.
        if filing.get("form") == "144":
            out.append({"key": f"{accession or 'unknown'}:144", "accession": accession,
                        "name": filing.get("title") or "Form 144 申报人", "role": "内部人/关联方申报",
                        "date": filing.get("report_date"), "filed_at": filing.get("filed_at"),
                        "category": "proposed_sale", "code": "144", "shares": None,
                        "price": None, "amount": None, "url": url,
                        "note": "Form 144 表示拟议出售，不代表已成交。", "ownership": None})
            continue
        root = ET.fromstring(fetch_text(_form4_source_url(url)))
        issuer = _text(root, ".//issuer/issuerCik")
        if not issuer:
            raise ValueError("Malformed Form 4: issuer CIK is missing")
        if not issuer.isdigit() or str(int(issuer)) != str(int(CIK)):
            continue
        owner = root.find(".//reportingOwner")
        name = _text(owner, "reportingOwnerId/rptOwnerName") if owner is not None else None
        role = []
        if owner is not None:
            rel = owner.find("reportingOwnerRelationship")
            if rel is not None:
                if _text(rel, "isDirector") == "1": role.append("董事")
                if _text(rel, "isOfficer") == "1": role.append(_text(rel, "officerTitle") or "高管")
        footnotes = {f.attrib.get("id", ""): (f.text or "") for f in root.findall(".//footnote")}
        tx_specs = (("nonDerivativeTable", "nonDerivativeTransaction", "direct", False),
                    ("derivativeTable", "derivativeTransaction", "indirect", True))
        for table, tx_name, fallback_ownership, derivative in tx_specs:
            for tx in root.findall(f".//{table}/{tx_name}"):
                code = _text(tx, "transactionCoding/transactionCode")
                date = _iso_day(_text(tx, "transactionDate/value"))
                if not date:
                    raise ValueError("Malformed Form 4 transaction: transaction date is missing or invalid")
                shares_text = _text(tx, "transactionAmounts/transactionShares/value")
                price_text = _text(tx, "transactionAmounts/transactionPricePerShare/value")
                try: shares = int(float(shares_text)) if shares_text else None
                except ValueError: shares = None
                try: price = float(price_text) if price_text else None
                except ValueError: price = None
                refs = [n.attrib.get("id", "") for n in tx.findall(".//footnoteId")]
                foot = " ".join(footnotes[ref] for ref in refs if ref in footnotes)
                is_sale = code == "S" and not derivative
                if code == "F": category = "tax_withholding"
                elif is_sale:
                    category = "ipo_sale" if re.search(r"\bIPO\b|initial public offering", foot, re.I) else "sale"
                elif code == "144": category = "proposed_sale"
                else: category = "other"
                own = _text(tx, "ownershipNature/directOrIndirectOwnership/value")
                out.append({"key": f"{accession or filing.get('accession')}:{date}:{code}:{len(out)}",
                            "accession": accession or filing.get("accession"), "name": name or "未披露",
                            "role": "、".join(role) or "内部人", "date": date,
                            "filed_at": filing.get("filed_at"), "category": category, "code": code,
                            "shares": shares, "price": price,
                            "amount": round(shares * price) if is_sale and shares is not None and price is not None else None,
                            "url": url, "note": foot[:500] or None,
                            "ownership": "direct" if own == "D" else "indirect" if own == "I" else fallback_ownership})
    return out
