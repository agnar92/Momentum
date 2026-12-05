from momentum import segmenty


def test_parser_extracts_segment_revenue_and_operating_income_with_provenance():
    xml = b"""<?xml version="1.0"?>
    <xbrl xmlns="http://www.xbrl.org/2003/instance"
          xmlns:us-gaap="http://fasb.org/us-gaap/2025"
          xmlns:ex="http://example.com/taxonomy"
          xmlns:xbrldi="http://xbrl.org/2006/xbrldi">
      <context id="cloud">
        <entity><identifier scheme="http://www.sec.gov/CIK">1</identifier>
          <segment><xbrldi:explicitMember dimension="ex:OperatingSegmentsAxis">ex:Cloud</xbrldi:explicitMember></segment>
        </entity>
        <period><startDate>2024-01-01</startDate><endDate>2024-12-31</endDate></period>
      </context>
      <context id="consolidated">
        <entity><identifier scheme="http://www.sec.gov/CIK">1</identifier></entity>
        <period><startDate>2024-01-01</startDate><endDate>2024-12-31</endDate></period>
      </context>
      <unit id="usd"><measure>iso4217:USD</measure></unit>
      <us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax contextRef="cloud" unitRef="usd" decimals="-3">125000</us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax>
      <us-gaap:OperatingIncomeLoss contextRef="cloud" unitRef="usd" decimals="-3">32000</us-gaap:OperatingIncomeLoss>
      <us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax contextRef="consolidated" unitRef="usd">500000</us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax>
    </xbrl>"""
    report = segmenty.parse_instance(
        xml, filing_url="https://www.sec.gov/Archives/example.xml",
        accession="0000000001-24-000001", form="10-K", filed="2025-02-01",
    )
    assert report["status"] == "available"
    assert report["fact_count"] == 2
    assert len(report["segments"]) == 1
    segment = report["segments"][0]
    assert segment["axis"] == "OperatingSegmentsAxis"
    assert segment["member"] == "Cloud"
    assert {fact["metric"] for fact in segment["facts"]} == {"revenue", "operating_income"}
    assert all(fact["unit"] == "USD" for fact in segment["facts"])
    assert report["source"]["accession"] == "0000000001-24-000001"


def test_parser_rejects_contexts_with_multiple_dimensions():
    xml = b"""<xbrl xmlns="http://www.xbrl.org/2003/instance"
      xmlns:us-gaap="http://fasb.org/us-gaap/2025"
      xmlns:ex="http://example.com/taxonomy"
      xmlns:xbrldi="http://xbrl.org/2006/xbrldi">
      <context id="mixed"><entity><identifier scheme="x">1</identifier><segment>
        <xbrldi:explicitMember dimension="ex:OperatingSegmentsAxis">ex:Cloud</xbrldi:explicitMember>
        <xbrldi:explicitMember dimension="ex:ProductAxis">ex:Platform</xbrldi:explicitMember>
      </segment></entity><period><startDate>2024-01-01</startDate><endDate>2024-12-31</endDate></period></context>
      <us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax contextRef="mixed">10</us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax>
    </xbrl>"""
    report = segmenty.parse_instance(xml)
    assert report["status"] == "no_segment_data"
    assert report["segments"] == []


def test_parser_reports_invalid_xml_without_raising():
    report = segmenty.parse_instance(b"<not-xml")
    assert report["status"] == "parse_error"
    assert report["segments"] == []


def test_instance_document_prefers_extracted_inline_xbrl_instance():
    index = {
        "directory": {"item": [
            {"name": "sample.htm", "type": "text.gif"},
            {"name": "sample_htm.xml", "type": "text.gif"},
            {"name": "sample.xsd", "type": "text.gif"},
            {"name": "sample_cal.xml", "type": "text/xml"},
            {"name": "FilingSummary.xml", "type": "text/xml"},
        ]}
    }
    assert segmenty._instance_document(index, "sample.htm") == "sample_htm.xml"


def test_summary_calculates_segment_margin_and_usd_share_only_with_matching_period():
    raw = {
        "status": "available",
        "ticker": "TEST",
        "coverage": {"reports_found": 2, "reports_parsed": 2},
        "reports": [{"accession": "a1", "filed": "2025-02-01", "form": "10-K",
                     "status": "available", "source": {"url": "https://www.sec.gov/a1"}}],
        "segments": [{
            "axis": "OperatingSegmentsAxis", "member": "Cloud",
            "facts": [
                {"metric": "revenue", "value": 125.0, "value_source": "125", "unit": "USD",
                 "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                 "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
                 "filing_url": "https://www.sec.gov/a1"},
                {"metric": "operating_income", "value": 25.0, "value_source": "25", "unit": "USD",
                 "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                 "concept": "OperatingIncomeLoss", "filing_url": "https://www.sec.gov/a1"},
            ],
        }],
    }
    result = segmenty.podsumowanie(raw, {"y": [["2024-12-31", 500.0]]})
    row = result["segments"][0]["series"][0]
    assert result["status"] == "available"
    assert row["operating_margin"] == 0.2
    assert row["revenue_share"] == 0.25
    assert row["sources"] == ["https://www.sec.gov/a1"]


def test_summary_does_not_estimate_share_when_currency_or_period_does_not_match():
    raw = {
        "status": "available", "reports": [],
        "segments": [{
            "axis": "ProductAxis", "member": "Hardware",
            "facts": [{
                "metric": "revenue", "value": 90.0, "value_source": "90", "unit": "EUR",
                "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                "concept": "SalesRevenueNet", "filing_url": "https://www.sec.gov/a1",
            }],
        }],
    }
    result = segmenty.podsumowanie(raw, {"y": [["2024-12-31", 500.0]]})
    row = result["segments"][0]["series"][0]
    assert row["revenue_share"] is None
    assert row["operating_margin"] is None


def test_sec_fetch_pipeline_selects_instance_and_keeps_source(monkeypatch):
    xml = b"""<xbrl xmlns="http://www.xbrl.org/2003/instance"
      xmlns:us-gaap="http://fasb.org/us-gaap/2025"
      xmlns:ex="http://example.com/taxonomy"
      xmlns:xbrldi="http://xbrl.org/2006/xbrldi">
      <context id="cloud"><entity><identifier scheme="x">1</identifier><segment>
        <xbrldi:explicitMember dimension="ex:OperatingSegmentsAxis">ex:Cloud</xbrldi:explicitMember>
      </segment></entity><period><startDate>2024-01-01</startDate><endDate>2024-12-31</endDate></period></context>
      <unit id="usd"><measure>iso4217:USD</measure></unit>
      <us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax contextRef="cloud" unitRef="usd">125</us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax>
    </xbrl>"""
    class Response:
        def __init__(self, data=None, content=b""):
            self._data, self.content = data, content
        def json(self):
            return self._data
    def fake_get(url, headers, timeout=60, tries=3):
        if "/submissions/" in url:
            return Response({"filings": {"recent": {
                "form": ["10-K", "10-K/A"], "accessionNumber": ["0000000001-25-000001", "0000000001-25-000002"],
                "filingDate": ["2025-02-01", "2025-03-01"], "primaryDocument": ["sample.htm", "sample_amend.htm"],
                "reportDate": ["2024-12-31", "2024-12-31"],
            }}})
        if url.endswith("/index.json"):
            return Response({"directory": {"item": [
                {"name": "sample_htm.xml", "type": "text/xml"},
                {"name": "sample_cal.xml", "type": "text/xml"},
            ]}})
        if url.endswith("/sample_htm.xml"):
            return Response(content=xml)
        raise AssertionError(url)
    monkeypatch.setattr(segmenty, "_sec_get", fake_get)
    result = segmenty.pobierz_spolke("TEST", 1, headers={"User-Agent": "test"}, years=1)
    assert result["status"] == "available"
    assert result["coverage"]["reports_found"] == 1
    assert result["coverage"]["reports_parsed"] == 1
    assert result["reports"][0]["source"]["accession"] == "0000000001-25-000002"
    assert result["segments"][0]["member"] == "Cloud"
    assert result["segments"][0]["facts"][0]["filing_url"].endswith("/sample_htm.xml")


def test_summary_calculates_segment_cagr_and_hhi_only_for_complete_revenue_mix():
    facts = []
    for metric, rows in {
        "revenue": [("2023-01-01", "2023-12-31", 300), ("2024-01-01", "2024-12-31", 360)],
        "operating_income": [("2023-01-01", "2023-12-31", 60), ("2024-01-01", "2024-12-31", 90)],
    }.items():
        for start, end, value in rows:
            facts.append({
                "metric": metric, "value": float(value), "value_source": str(value), "unit": "USD",
                "start": start, "end": end, "filed": end[:4] + "-02-01",
                "concept": "RevenueFromContractWithCustomerExcludingAssessedTax" if metric == "revenue" else "OperatingIncomeLoss",
                "filing_url": "https://www.sec.gov/example",
            })
    hardware = []
    for start, end, value in [("2023-01-01", "2023-12-31", 200), ("2024-01-01", "2024-12-31", 140)]:
        hardware.append({
            "metric": "revenue", "value": float(value), "value_source": str(value), "unit": "USD",
            "start": start, "end": end, "filed": end[:4] + "-02-01",
            "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
            "filing_url": "https://www.sec.gov/example",
        })
    raw = {
        "status": "available", "reports": [],
        "segments": [
            {"axis": "OperatingSegmentsAxis", "member": "Cloud", "facts": facts},
            {"axis": "OperatingSegmentsAxis", "member": "Hardware", "facts": hardware},
        ],
    }
    result = segmenty.podsumowanie(raw, {"y": [["2023-12-31", 500.0], ["2024-12-31", 500.0]]})
    cloud = next(x for x in result["segments"] if x["member"] == "Cloud")
    assert abs(cloud["revenue_cagr"] - 0.2) < 0.001
    assert cloud["share_change_pp"] == 12.0
    assert cloud["share_change_period"] == {"from": "2023", "to": "2024"}
    assert result["concentration"][0]["year"] == "2024"
    assert round(result["concentration"][0]["hhi"]) == 5968
    assert result["concentration"][0]["top_segment"] == "Cloud"
    assert result["concentration"][0]["segments"] == 2


def test_summary_does_not_calculate_concentration_when_segments_do_not_cover_total():
    raw = {
        "status": "available", "reports": [],
        "segments": [{
            "axis": "OperatingSegmentsAxis", "member": "Cloud",
            "facts": [{
                "metric": "revenue", "value": 100.0, "value_source": "100", "unit": "USD",
                "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
                "filing_url": "https://www.sec.gov/example",
            }],
        }],
    }
    result = segmenty.podsumowanie(raw, {"y": [["2024-12-31", 500.0]]})
    assert result["concentration"] == []


def test_custom_segment_result_is_not_mislabeled_as_operating_income():
    raw = {
        "status": "available", "reports": [],
        "segments": [{
            "axis": "OperatingSegmentsAxis", "member": "Services",
            "facts": [
                {"metric": "revenue", "value": 100.0, "value_source": "100", "unit": "USD",
                 "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                 "concept": "RevenueFromContractWithCustomerExcludingAssessedTax"},
                {"metric": "segment_result", "value": 20.0, "value_source": "20", "unit": "USD",
                 "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                 "concept": "SegmentProfitLoss"},
            ],
        }],
    }
    result = segmenty.podsumowanie(raw)
    row = result["segments"][0]["series"][0]
    assert row["profit_metric"] == "segment_result"
    assert row["profit_margin"] == 0.2
    assert row["operating_margin"] is None


def test_custom_segment_profit_tag_is_classified_separately():
    assert segmenty._classify("SegmentProfitLoss") == "segment_result"
    assert segmenty._classify("OperatingIncomeLoss") == "operating_income"
    assert segmenty._classify("NetSales") == "revenue"


def test_summary_rejects_non_currency_units_for_revenue():
    raw = {
        "status": "available", "reports": [],
        "segments": [{
            "axis": "OperatingSegmentsAxis", "member": "Odd",
            "facts": [{
                "metric": "revenue", "value": 100.0, "value_source": "100", "unit": "pure",
                "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
            }],
        }],
    }
    result = segmenty.podsumowanie(raw)
    assert result["status"] == "insufficient_comparable_data"
    assert result["segments"][0]["series"] == []


def test_summary_never_calculates_cagr_across_currency_change():
    raw = {
        "status": "available", "reports": [],
        "segments": [{
            "axis": "OperatingSegmentsAxis", "member": "Global",
            "facts": [
                {"metric": "revenue", "value": 100.0, "value_source": "100", "unit": "USD",
                 "start": "2023-01-01", "end": "2023-12-31", "filed": "2024-02-01",
                 "concept": "RevenueFromContractWithCustomerExcludingAssessedTax"},
                {"metric": "revenue", "value": 120.0, "value_source": "120", "unit": "EUR",
                 "start": "2024-01-01", "end": "2024-12-31", "filed": "2025-02-01",
                 "concept": "RevenueFromContractWithCustomerExcludingAssessedTax"},
            ],
        }],
    }
    result = segmenty.podsumowanie(raw)
    segment = result["segments"][0]
    assert len(segment["series"]) == 1
    assert segment["series"][0]["unit"] == "EUR"
    assert segment["revenue_cagr"] is None


def test_summary_selects_non_overlapping_detailed_product_mix():
    raw_segments = []
    members = {
        "ProductMember": [75, 75, 75],
        "ServiceMember": [25, 25, 25],
        "IPhoneMember": [50, 50, 50],
        "IPadMember": [10, 10, 10],
        "MacMember": [10, 10, 10],
        "WearablesMember": [5, 5, 5],
    }
    for member, values in members.items():
        facts = []
        for year, value in zip((2023, 2024, 2025), values):
            facts.append({
                "metric": "revenue", "value": float(value), "value_source": str(value),
                "unit": "USD", "start": f"{year}-01-01", "end": f"{year}-12-31",
                "filed": f"{year + 1}-02-01",
                "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
            })
        raw_segments.append({
            "axis": "ProductOrServiceAxis", "member": member, "facts": facts,
        })
    history = {"y": [[f"{year}-12-31", 100.0] for year in (2023, 2024, 2025)]}
    result = segmenty.podsumowanie(
        {"status": "available", "reports": [], "segments": raw_segments}, history,
    )
    selected = {
        item["member"] for item in result["segments"]
        if item.get("revenue_mix_selected")
    }
    assert selected == {
        "ServiceMember", "IPhoneMember", "IPadMember", "MacMember", "WearablesMember",
    }
    assert result["concentration"][0]["year"] == "2025"
    assert result["concentration"][0]["segments"] == 5
    assert round(result["concentration"][0]["hhi"]) == 3350
    assert result["concentration"][0]["share_total"] == 1.0


def test_summary_ignores_empty_members_when_selecting_segment_mix():
    raw_segments = []
    for member, value in (
        ("CorporateAndSupportMember", None),
        ("WalmartUSMember", 68),
        ("WalmartInternationalMember", 19),
        ("SamsClubUSMember", 13),
    ):
        facts = []
        if value is not None:
            for year in (2024, 2025):
                facts.append({
                    "metric": "revenue", "value": float(value), "value_source": str(value),
                    "unit": "USD", "start": f"{year}-01-01", "end": f"{year}-12-31",
                    "filed": f"{year + 1}-02-01",
                    "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
                })
        raw_segments.append({"axis": "StatementBusinessSegmentsAxis", "member": member, "facts": facts})
    history = {"y": [["2024-12-31", 100.0], ["2025-12-31", 100.0]]}
    result = segmenty.podsumowanie(
        {"status": "available", "reports": [], "segments": raw_segments}, history,
    )
    assert result["concentration"][0]["segments"] == 3
    assert result["concentration"][0]["year"] == "2025"
    assert set(result["concentration"][0]["members"]) == {
        "WalmartUSMember", "WalmartInternationalMember", "SamsClubUSMember",
    }
    corporate = next(x for x in result["segments"] if x["member"] == "CorporateAndSupportMember")
    assert corporate["series"] == []
    assert corporate["revenue_mix_selected"] is False


def test_summary_preserves_nested_sec_filing_provenance():
    raw = {
        "status": "available",
        "reports": [{
            "status": "available",
            "document": "sample_htm.xml",
            "source": {
                "accession": "0000000001-25-000001",
                "filed": "2025-02-01",
                "form": "10-K",
                "url": "https://www.sec.gov/Archives/example.xml",
            },
        }],
        "segments": [],
    }
    result = segmenty.podsumowanie(raw)
    assert result["reports"][0] == {
        "accession": "0000000001-25-000001",
        "filed": "2025-02-01",
        "form": "10-K",
        "document": "sample_htm.xml",
        "status": "available",
        "url": "https://www.sec.gov/Archives/example.xml",
    }
