"""Dane segmentowe z wymiarowych faktów XBRL w raportach SEC.

Company Facts agreguje standardowe fakty dla całej jednostki i pomija wymiary.
Ten moduł pobiera oryginalną instancję XBRL z SEC Archives, zachowuje pełny
kontekst faktu i pochodzenie. Nie zgaduje mapowania ani nie sumuje faktów.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import threading
import time
import xml.etree.ElementTree as ET

import requests


REVENUE_HINTS = ("revenue", "salesrevenue", "netsales", "turnover", "salestotal")
SEGMENT_RESULT_HINTS = ("segmentprofitloss", "segmentprofit", "segmentloss", "reportablesegmentprofitloss")
OPERATING_HINTS = (
    "operatingincomeloss", "operatingincome", "profitlossfromoperatingactivities",
    "operatingprofitloss", "operatingprofit",
)
SEGMENT_AXIS_HINTS = (
    "segment", "product", "geographical", "geographic", "businessline",
    "operatingsegment", "reportablesegment", "regionaxis", "region",
)
ANNUAL_FORMS = {"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"}
_CACHE_DAYS = 7
PARSER_VERSION = 4
_REQUEST_LOCK = threading.Lock()
_LAST_REQUEST = 0.0


def _local(name):
    return name.rsplit("}", 1)[-1].split(":")[-1]


def _period(context):
    period = next((node for node in context if _local(node.tag) == "period"), None)
    if period is None:
        return None, None
    start = next((node.text for node in period if _local(node.tag) == "startDate"), None)
    end = next((node.text for node in period if _local(node.tag) == "endDate"), None)
    instant = next((node.text for node in period if _local(node.tag) == "instant"), None)
    return (start, end) if end else (None, instant)


def _dimensions(context):
    found = []
    for node in context.iter():
        kind = _local(node.tag)
        if kind not in {"explicitMember", "typedMember"}:
            continue
        axis = node.attrib.get("dimension")
        if not axis:
            continue
        if kind == "explicitMember":
            member = _local(node.text.strip()) if node.text else None
        else:
            member = "".join(node.itertext()).strip() or None
        axis_local = _local(axis)
        if any(hint in axis_local.lower() for hint in SEGMENT_AXIS_HINTS):
            found.append({"axis": axis_local, "member": member, "kind": kind})
    return found


def _classify(concept):
    name = re.sub(r"[^a-z0-9]", "", concept.lower())
    if any(hint in name for hint in OPERATING_HINTS):
        return "operating_income"
    if any(hint in name for hint in SEGMENT_RESULT_HINTS):
        return "segment_result"
    if any(hint in name for hint in REVENUE_HINTS) and not any(
        bad in name for bad in ("cost", "expense", "deferred", "contractasset", "return")
    ):
        return "revenue"
    return None


def parse_instance(xml_content, filing_url="", accession="", form="", filed=""):
    """Parsuje fakty segmentowe z XML instancji XBRL.

    Zwraca fakty z dokładnie jednym wymiarem segmentowym i bez dodatkowych
    wymiarów. Wartość źródłowa jest zachowana jako tekst, bez utraty precyzji.
    """
    try:
        root = ET.fromstring(xml_content)
    except (ET.ParseError, TypeError, ValueError):
        return {
            "version": 1, "status": "parse_error", "segments": [],
            "source": {"url": filing_url, "accession": accession, "form": form, "filed": filed},
        }

    contexts = {}
    for node in root.iter():
        if _local(node.tag) == "context" and node.attrib.get("id"):
            dims = _dimensions(node)
            start, end = _period(node)
            contexts[node.attrib["id"]] = {
                "start": start, "end": end, "dimensions": dims,
                "dimension_count": sum(
                    1 for child in node.iter()
                    if _local(child.tag) in {"explicitMember", "typedMember"}
                ),
            }

    units = {}
    for node in root.iter():
        if _local(node.tag) == "unit" and node.attrib.get("id"):
            measures = [
                _local(child.text.strip()) for child in node.iter()
                if _local(child.tag) == "measure" and child.text
            ]
            if measures:
                units[node.attrib["id"]] = "/".join(measures)

    facts = []
    for node in root.iter():
        context_ref = node.attrib.get("contextRef")
        if not context_ref or context_ref not in contexts:
            continue
        context = contexts[context_ref]
        if len(context["dimensions"]) != 1 or context["dimension_count"] != 1:
            continue
        kind = _classify(_local(node.tag))
        if not kind or context["end"] is None:
            continue
        raw_value = (node.text or "").strip()
        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(value):
            continue
        unit_ref = node.attrib.get("unitRef")
        facts.append({
            "metric": kind,
            "concept": _local(node.tag),
            "value": value,
            "value_source": raw_value,
            "unit": units.get(unit_ref),
            "unit_ref": unit_ref,
            "start": context["start"],
            "end": context["end"],
            "axis": context["dimensions"][0]["axis"],
            "member": context["dimensions"][0]["member"],
            "decimals": node.attrib.get("decimals"),
            "context_ref": context_ref,
        })

    groups = {}
    for fact in facts:
        key = (fact["axis"], fact["member"])
        group = groups.setdefault(key, {
            "axis": fact["axis"], "member": fact["member"], "facts": [],
        })
        group["facts"].append(fact)

    for group in groups.values():
        group["facts"].sort(key=lambda fact: (fact["end"], fact["metric"], fact["concept"]))

    source = {"url": filing_url, "accession": accession, "form": form, "filed": filed}
    return {
        "version": 1,
        "status": "available" if groups else "no_segment_data",
        "segments": sorted(groups.values(), key=lambda item: (item["axis"], item["member"] or "")),
        "fact_count": len(facts),
        "source": source,
        "limitations": [
            "Parser obejmuje wyłącznie rozpoznane osie segmentowe i fakty z pojedynczym wymiarem.",
            "Nie sumuje faktów ani nie rozstrzyga konfliktów między tagami standardowymi i własnymi emitenta.",
            "Dane wymagają kontroli z tabelą segmentową i notami w oryginalnym 10-K/20-F.",
        ],
    }


def _sec_get(url, headers, timeout=60, tries=3):
    """Wspólny limit żądań SEC; retry tylko dla błędów przejściowych."""
    global _LAST_REQUEST
    for attempt in range(tries):
        with _REQUEST_LOCK:
            wait = 0.12 - (time.monotonic() - _LAST_REQUEST)
            if wait > 0:
                time.sleep(wait)
            _LAST_REQUEST = time.monotonic()
        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            if response.status_code == 404:
                return None
            if response.status_code == 403:
                return None
            if response.status_code == 429 or response.status_code >= 500:
                time.sleep(min(2 ** attempt, 8))
                continue
            response.raise_for_status()
            return response
        except requests.RequestException:
            if attempt + 1 == tries:
                return None
            time.sleep(min(2 ** attempt, 8))
    return None


def _instance_document(index_data, primary_document):
    """Wybierz instancję, nie schemat, linkbase ani FilingSummary."""
    items = (index_data.get("directory") or {}).get("item") or []
    names = [item.get("name", "") for item in items if item.get("name")]
    primary = os.path.basename(primary_document or "")
    stem = re.sub(r"\.(htm|html)$", "", primary, flags=re.I)
    excluded = ("_cal.xml", "_def.xml", "_lab.xml", "_pre.xml", ".xsd")
    candidates = [
        name for name in names
        if name.lower().endswith(".xml")
        and name.lower() != "filingsummary.xml"
        and not name.lower().endswith(excluded)
    ]
    preferred = [
        name for name in candidates
        if name.lower() in {f"{stem}_htm.xml".lower(), f"{stem}.xml".lower()}
    ]
    if len(preferred) == 1:
        return preferred[0]
    if len(candidates) == 1:
        return candidates[0]
    return None


def pobierz_spolke(ticker, cik, cache_dir=None, headers=None, years=3, force=False):
    """Pobierz ostatnie roczne instancje XBRL dla spółki.

    Cache zbiorczy jest ważny 7 dni; pliki źródłowe są cache'owane per accession. W przypadku braku jednoznacznego pliku instancji
    lub błędu SEC zwracany jest jawny status zamiast zgadywania źródła.
    """
    headers = headers or {"User-Agent": "Fundamenta research bot admin@example.com"}
    cache_path = os.path.join(cache_dir, f"{ticker}.segmenty.json") if cache_dir else None
    if cache_path and not force and os.path.exists(cache_path):
        try:
            if time.time() - os.path.getmtime(cache_path) < _CACHE_DAYS * 86400:
                with open(cache_path, encoding="utf-8") as handle:
                    cached = json.load(handle)
                if cached.get("parser_version") == PARSER_VERSION:
                    return cached
        except (OSError, ValueError):
            pass

    result = {
        "version": 1, "parser_version": PARSER_VERSION, "status": "unavailable", "ticker": ticker, "cik": int(cik),
        "reports": [], "segments": [], "coverage": {"reports_found": 0, "reports_parsed": 0},
    }
    submissions_url = f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"
    response = _sec_get(submissions_url, headers)
    if response is None:
        result["reason"] = "submissions_unavailable"
    else:
        try:
            recent = response.json().get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            accessions = recent.get("accessionNumber", [])
            dates = recent.get("filingDate", [])
            primary_docs = recent.get("primaryDocument", [])
            report_dates = recent.get("reportDate") or [""] * len(forms)
            latest_by_period = {}
            for form, accession, filed, primary, report_date in zip(forms, accessions, dates, primary_docs, report_dates):
                if form not in ANNUAL_FORMS:
                    continue
                period_key = report_date or filed[:4]
                candidate = (filed, form, accession, primary, report_date)
                if period_key not in latest_by_period or filed > latest_by_period[period_key][0]:
                    latest_by_period[period_key] = candidate
            filings = sorted(latest_by_period.values(), reverse=True)
            selected = filings[:max(1, int(years))]
            result["coverage"]["reports_found"] = len(selected)
            cik_dir = str(int(cik))
            report_cache_dir = os.path.join(cache_dir, "segmenty", ticker) if cache_dir else None
            if report_cache_dir:
                os.makedirs(report_cache_dir, exist_ok=True)
            for filed, form, accession, primary, report_date in selected:
                report_cache = os.path.join(report_cache_dir, accession + f".v{PARSER_VERSION}.json") if report_cache_dir else None
                parsed = None
                if report_cache and os.path.exists(report_cache):
                    try:
                        with open(report_cache, encoding="utf-8") as handle:
                            parsed = json.load(handle)
                    except (OSError, ValueError):
                        parsed = None
                if parsed is None:
                    accession_dir = accession.replace("-", "")
                    base = f"https://www.sec.gov/Archives/edgar/data/{cik_dir}/{accession_dir}"
                    index_response = _sec_get(f"{base}/index.json", headers)
                    if index_response is None:
                        result["reports"].append({
                            "accession": accession, "filed": filed, "form": form,
                            "status": "index_unavailable",
                        })
                        continue
                    try:
                        document = _instance_document(index_response.json(), primary)
                    except (ValueError, TypeError):
                        document = None
                    if not document:
                        result["reports"].append({
                            "accession": accession, "filed": filed, "form": form,
                            "status": "instance_not_identified",
                        })
                        continue
                    instance_url = f"{base}/{document}"
                    instance_response = _sec_get(instance_url, headers)
                    if instance_response is None:
                        result["reports"].append({
                            "accession": accession, "filed": filed, "form": form,
                            "document": document, "status": "instance_unavailable",
                        })
                        continue
                    parsed = parse_instance(
                        instance_response.content, filing_url=instance_url,
                        accession=accession, form=form, filed=filed,
                    )
                    parsed["document"] = document
                    if report_cache and parsed.get("status") in {"available", "no_segment_data"}:
                        with open(report_cache, "w", encoding="utf-8") as handle:
                            json.dump(parsed, handle, ensure_ascii=False, separators=(",", ":"))
                result["reports"].append(parsed)
                if parsed.get("status") in {"available", "no_segment_data"}:
                    result["coverage"]["reports_parsed"] += 1
            by_segment = {}
            for report in result["reports"]:
                if report.get("status") != "available":
                    continue
                for segment in report.get("segments", []):
                    key = (segment.get("axis"), segment.get("member"))
                    target = by_segment.setdefault(key, {
                        "axis": key[0], "member": key[1], "facts": [],
                    })
                    for fact in segment.get("facts", []):
                        target["facts"].append({**fact, "accession": report["source"]["accession"],
                                                "filing_url": report["source"]["url"],
                                                "filed": report["source"]["filed"]})
            for segment in by_segment.values():
                segment["facts"].sort(key=lambda fact: (fact.get("end") or "", fact["metric"]))
            result["segments"] = sorted(
                by_segment.values(), key=lambda item: (item["axis"] or "", item["member"] or "")
            )
            result["status"] = ("available" if result["segments"] else
                                "no_segment_data" if result["coverage"]["reports_parsed"] else "unavailable")
        except (KeyError, TypeError, ValueError) as error:
            result["reason"] = f"invalid_sec_response: {error}"

    result["fetched_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    if cache_path:
        os.makedirs(cache_dir, exist_ok=True)
        temp_path = cache_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, separators=(",", ":"))
        os.replace(temp_path, cache_path)
    return result


def pobierz_wiele(tickers, mapa, cache_dir=None, headers=None, years=3, log=print, workers=3):
    """Pobieranie segmentów z ograniczoną równoległością i cache 7-dniowym."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    eligible = [(ticker, mapa[ticker]) for ticker in tickers if ticker in mapa]
    out = {}
    with ThreadPoolExecutor(max_workers=max(1, min(int(workers), 4))) as pool:
        futures = {
            pool.submit(pobierz_spolke, ticker, cik, cache_dir, headers, years): ticker
            for ticker, cik in eligible
        }
        for future in as_completed(futures):
            ticker = futures[future]
            try:
                out[ticker] = future.result()
            except Exception as error:  # pojedyncza spółka nie może przerwać całego generatora
                out[ticker] = {
                    "version": 1, "status": "error", "ticker": ticker,
                    "reason": str(error), "reports": [], "segments": [],
                }
            if len(out) % 25 == 0:
                log(f"SEC segmenty: {len(out)}/{len(eligible)}")
    return out


def _annual_fact_index(facts):
    """Wybierz jednoznaczny fakt roczny na koniec okresu i metrykę."""
    grouped = {}
    for fact in facts:
        start, end = fact.get("start"), fact.get("end")
        if not start or not end:
            continue
        try:
            days = (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days
        except ValueError:
            continue
        if not 330 <= days <= 400:
            continue
        unit = fact.get("unit")
        if not unit or not re.fullmatch(r"[A-Z]{3}", unit):
            continue
        key = (fact["metric"], end, unit)
        grouped.setdefault(key, []).append(fact)

    chosen, ambiguous = {}, []
    for key, candidates in grouped.items():
        latest_filed = max((x.get("filed") or "") for x in candidates)
        candidates = [x for x in candidates if (x.get("filed") or "") == latest_filed]
        values = {x.get("value_source", str(x.get("value"))) for x in candidates}
        if len(values) != 1:
            ambiguous.append({"metric": key[0], "end": key[1], "unit": key[2],
                              "reason": "conflicting_facts", "concepts": sorted({x.get("concept", "") for x in candidates})})
            continue
        # Identyczne wartości z różnych tagów nie tworzą podwójnego przychodu.
        chosen[key] = sorted(candidates, key=lambda x: (x.get("concept") or "", x.get("accession") or ""))[0]
    return chosen, ambiguous


def _subset_matches_target(values, target, tolerance=0.005):
    """Czy co najmniej dwa składniki sumują się do wartości nadrzędnej."""
    if target <= 0 or len(values) < 2:
        return False
    states = {0.0: []}
    for index, value in enumerate(values):
        if value is None or value <= 0:
            continue
        additions = {}
        for total, chosen in states.items():
            new_total = round(total + value, 4)
            if new_total > target * (1 + tolerance):
                continue
            candidate = chosen + [index]
            best_existing = states.get(new_total, [])
            best_added = additions.get(new_total, [])
            if len(candidate) > max(len(best_existing), len(best_added)):
                additions[new_total] = candidate
        for total, chosen in additions.items():
            if total not in states or len(chosen) > len(states[total]):
                states[total] = chosen
    return any(
        len(chosen) >= 2 and abs(total - target) / target <= tolerance
        for total, chosen in states.items()
    )


def _mark_segment_rollups(segments):
    """Oznacz duplikaty i agregaty nadrzędne, nie usuwając surowych danych."""
    for index, segment in enumerate(segments):
        if segment.get("redundant"):
            continue
        for previous in segments[:index]:
            if previous.get("axis") != segment.get("axis"):
                continue
            left = {row["year"]: row for row in previous.get("series", [])}
            right = {row["year"]: row for row in segment.get("series", [])}
            common = [
                (left[year], right[year])
                for year in left.keys() & right.keys()
                if left[year].get("unit") == right[year].get("unit")
            ]
            if len(common) < 2:
                continue
            same = all(
                abs(a["revenue"] - b["revenue"]) / max(abs(a["revenue"]), abs(b["revenue"]), 1)
                <= 0.001
                for a, b in common
            )
            if same:
                segment["redundant"] = True
                segment["redundant_of"] = previous.get("member")
                break

    for segment in segments:
        if segment.get("redundant") or len(segment.get("series", [])) < 2:
            continue
        sibling_rows = [
            item for item in segments
            if item is not segment and item.get("axis") == segment.get("axis")
            and not item.get("redundant")
        ]
        matched_years = 0
        for row in segment["series"]:
            siblings = []
            for sibling in sibling_rows:
                match = next(
                    (candidate for candidate in sibling.get("series", [])
                     if candidate.get("year") == row.get("year")
                     and candidate.get("unit") == row.get("unit")),
                    None,
                )
                if match:
                    siblings.append(match["revenue"])
            if _subset_matches_target(siblings, row["revenue"]):
                matched_years += 1
        if matched_years >= 2:
            segment["rollup"] = True


def _revenue_partition(members, year):
    """Wybierz najbardziej szczegółowy zestaw udziałów, który pokrywa całość."""
    candidates = []
    for item in members:
        row = next(
            (entry for entry in item.get("series", [])
             if entry.get("year") == year and entry.get("revenue_share") is not None),
            None,
        )
        if row and row.get("revenue_share", 0) > 0:
            candidates.append((item, row["revenue_share"]))
    states = {0.0: []}
    for index, (_, share) in enumerate(candidates):
        additions = {}
        for total, chosen in states.items():
            new_total = round(total + share, 4)
            if new_total > 1.05:
                continue
            candidate = chosen + [index]
            best_existing = states.get(new_total, [])
            best_added = additions.get(new_total, [])
            if len(candidate) > max(len(best_existing), len(best_added)):
                additions[new_total] = candidate
        for total, chosen in additions.items():
            if total not in states or len(chosen) > len(states[total]):
                states[total] = chosen
    valid = [
        (total, chosen) for total, chosen in states.items()
        if 0.95 <= total <= 1.05 and len(chosen) >= 2
    ]
    if not valid:
        return None
    total, chosen = min(valid, key=lambda item: (abs(item[0] - 1), -len(item[1])))
    return [(candidates[index][0], candidates[index][1]) for index in chosen], total


def podsumowanie(report, consolidated_history=None):
    """Przygotuj bezpieczne serie segmentów do JSON i wykresów.

    Liczy marżę z operating income albo osobno oznaczonego wyniku segmentu,
    tylko przy zgodnej walucie i okresie. Udział w przychodach pokazuje wyłącznie
    przy zgodnym okresie i USD w historii skonsolidowanej. Nie estymuje wzrostu organicznego.
    """
    report = report or {}
    status = report.get("status", "unavailable")
    result = {
        "version": 1,
        "status": status,
        "ticker": report.get("ticker"),
        "coverage": report.get("coverage") or {},
        "fetched_at": report.get("fetched_at"),
        "reports": [
            {k: item.get(k) for k in ("accession", "filed", "form", "document", "status")}
            for item in report.get("reports", [])
        ],
        "segments": [],
        "limitations": [
            "Wykres obejmuje wyłącznie roczne fakty XBRL z jednoznacznym pojedynczym wymiarem segmentowym.",
            "Marża jest liczona z operating income lub osobno oznaczonego wyniku segmentu, tylko przy zgodnej walucie i okresie.",
            "Udział w przychodach jest pokazywany tylko przy zgodności daty końca roku i USD z historią skonsolidowaną.",
            "Dane segmentowe nie rozdzielają automatycznie wzrostu organicznego, wpływu FX ani przejęć.",
        ],
    }
    if status != "available":
        result["reason"] = report.get("reason")
        return result

    consolidated = {}
    for row in (consolidated_history or {}).get("y", []):
        if len(row) > 1 and row[0] and row[1] is not None:
            consolidated[str(row[0])] = float(row[1])

    for segment in report.get("segments", []):
        facts, ambiguous = _annual_fact_index(segment.get("facts", []))
        by_end = {}
        for (metric, end, unit), fact in facts.items():
            by_end.setdefault(end, {})[(metric, unit)] = fact
        series = []
        for end in sorted(by_end):
            values = by_end[end]
            revenues = [(unit, fact) for (metric, unit), fact in values.items() if metric == "revenue"]
            operating = [(unit, fact) for (metric, unit), fact in values.items() if metric == "operating_income"]
            if len(revenues) != 1:
                continue
            unit, revenue_fact = revenues[0]
            op_fact = next((fact for op_unit, fact in operating if op_unit == unit), None)
            segment_result_fact = next((fact for (metric, result_unit), fact in values.items()
                                         if metric == "segment_result" and result_unit == unit), None)
            profit_fact = op_fact or segment_result_fact
            revenue = float(revenue_fact["value"])
            op_income = float(op_fact["value"]) if op_fact else None
            segment_result = float(segment_result_fact["value"]) if segment_result_fact else None
            if revenue <= 0:
                continue
            total_revenue = consolidated.get(end) if unit == "USD" else None
            share = revenue / total_revenue if total_revenue and total_revenue > 0 else None
            if share is not None and not 0 < share <= 1.05:
                share = None
            source_facts = [revenue_fact] + ([profit_fact] if profit_fact else [])
            series.append({
                "date": end,
                "year": end[:4],
                "unit": unit,
                "revenue": revenue,
                "operating_income": op_income,
                "segment_result": segment_result,
                "profit_metric": profit_fact["metric"] if profit_fact else None,
                "profit_margin": float(profit_fact["value"]) / revenue if profit_fact else None,
                "operating_margin": op_income / revenue if op_income is not None else None,
                "revenue_share": share,
                "sources": sorted({fact.get("filing_url") for fact in source_facts if fact.get("filing_url")}),
                "concepts": sorted({fact.get("concept") for fact in source_facts if fact.get("concept")}),
            })
        # Nie wolno liczyć CAGR na szeregu, który zmienił walutę raportowania.
        currencies = {row["unit"] for row in series}
        if len(currencies) > 1:
            latest_currency = series[-1]["unit"]
            series = [row for row in series if row["unit"] == latest_currency]
        cagr = None
        cagr_period = None
        if len(series) >= 2 and all(series[i + 1]["year"] == str(int(series[i]["year"]) + 1)
                                   for i in range(len(series) - 1)):
            first, last = series[0], series[-1]
            days = (dt.date.fromisoformat(last["date"]) - dt.date.fromisoformat(first["date"])).days
            if first["revenue"] > 0 and last["revenue"] > 0 and days > 0:
                cagr = (last["revenue"] / first["revenue"]) ** (365.25 / days) - 1
                cagr_period = {"from": first["year"], "to": last["year"], "years": round(days / 365.25, 2)}
        share_rows = [x for x in series if x["revenue_share"] is not None]
        share_change_pp = (
            (share_rows[-1]["revenue_share"] - share_rows[0]["revenue_share"]) * 100
            if len(share_rows) >= 2 else None
        )
        share_change_period = (
            {"from": share_rows[0]["year"], "to": share_rows[-1]["year"]}
            if len(share_rows) >= 2 else None
        )
        result["segments"].append({
            "axis": segment.get("axis"),
            "member": segment.get("member"),
            "series": series,
            "revenue_cagr": cagr,
            "cagr_period": cagr_period,
            "share_change_pp": share_change_pp,
            "share_change_period": share_change_period,
            "ambiguous": ambiguous,
            "years_available": len(series),
        })

    result["segments"].sort(key=lambda x: (x.get("axis") or "", x.get("member") or ""))
    _mark_segment_rollups(result["segments"])

    concentration = []
    axes = sorted({x.get("axis") for x in result["segments"] if x.get("axis")})
    for axis in axes:
        members = [x for x in result["segments"] if x.get("axis") == axis]
        years = sorted({
            row["year"] for item in members for row in item.get("series", [])
            if row.get("revenue_share") is not None
        }, reverse=True)
        for year in years:
            partition = _revenue_partition(members, year)
            if not partition:
                continue
            shares, total = partition
            top_member, top_share = max(shares, key=lambda x: x[1])
            concentration.append({
                "axis": axis, "year": year, "segments": len(shares),
                "share_total": total,
                "hhi": sum((value / total) ** 2 for _, value in shares) * 10000,
                "top_segment": top_member.get("member"),
                "top_segment_share": top_share,
                "members": [item.get("member") for item, _ in shares],
            })
            break
    result["concentration"] = concentration
    result["status"] = "available" if any(x["series"] for x in result["segments"]) else "insufficient_comparable_data"
    return result
