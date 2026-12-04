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
