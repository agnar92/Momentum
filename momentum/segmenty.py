"""Konserwatywny parser wymiarowych faktów XBRL z instancji pojedynczego filing.

SEC companyfacts agreguje fakty bez wymiarów i nie wystarcza do analizy segmentów.
Ten moduł przyjmuje surową instancję XBRL XML (nie HTML 10-K), zachowuje
kontekst, wymiar, okres i pochodzenie. Nie zgaduje mapowania niejednoznacznych
osi ani nie sumuje segmentów.
"""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET


REVENUE_HINTS = ("revenue", "salesrevenue", "turnover")
OPERATING_HINTS = ("operatingincomeloss", "profitlossfromoperatingactivities")
SEGMENT_AXIS_HINTS = (
    "segment", "productorservice", "geographical", "geographic",
    "businessline", "operatingsegment", "reportablesegment", "regionaxis",
)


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
        member = _local(node.text.strip()) if kind == "explicitMember" and node.text else None
        if kind == "typedMember":
            member = "".join((child.text or "") for child in node.iter() if child is not node).strip() or None
        axis_local = _local(axis)
        if any(hint in axis_local.lower() for hint in SEGMENT_AXIS_HINTS):
            found.append({"axis": axis_local, "member": member, "kind": kind})
    return found


def _classify(concept):
    name = concept.lower()
    if any(hint in name for hint in OPERATING_HINTS):
        return "operating_income"
    if any(hint in name for hint in REVENUE_HINTS) and not any(
        bad in name for bad in ("cost", "expense", "deferred", "contractasset")
    ):
        return "revenue"
    return None


def parse_instance(xml_content, filing_url="", accession="", form="", filed=""):
    """Parsuje fakty segmentowe z XML instancji XBRL.

    Zwraca wyłącznie fakty z dokładnie jednym rozpoznanym wymiarem segmentowym
    i bez dodatkowych wymiarów. Takie ograniczenie ogranicza ryzyko mieszania
    osi produktu, geografii, klasy akcji i innych przekrojów.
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
            measures = [_local(child.text.strip()) for child in node.iter()
                        if _local(child.tag) == "measure" and child.text]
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
        try:
            value = float((node.text or "").strip())
        except (TypeError, ValueError):
            continue
        if not math.isfinite(value):
            continue
        unit_ref = node.attrib.get("unitRef")
        facts.append({
            "metric": kind,
            "concept": _local(node.tag),
            "value": value,
            "unit": units.get(unit_ref),
            "unit_ref": unit_ref,
            "start": context["start"],
            "end": context["end"],
            "axis": context["dimensions"][0]["axis"],
            "member": context["dimensions"][0]["member"],
            "decimals": node.attrib.get("decimals"),
            "context_ref": context_ref,
        })

    # Grupowanie wyłącznie po jawnej osi i członku; zachowujemy fakty i źródła,
    # ponieważ różne tagi lub konteksty nie powinny być automatycznie sumowane.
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
