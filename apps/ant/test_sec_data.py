import unittest
import xml.etree.ElementTree as ET

from sec_data import CIK, FACTS_URL, SUBMISSIONS_URL, get_financials, get_filings, get_ownership


class SecAdapterTests(unittest.TestCase):
    def test_filings_use_index_validate_accession_and_sort_by_acceptance(self):
        payload = {"cik": 2130357, "filings": {"recent": {
            "form": ["4", "S-1", "3", "8-K"],
            "accessionNumber": ["0000000001-26-000002", "0000000001-26-000001", "bad", "0000000001-26-000003"],
            "filingDate": ["2026-11-23"] * 4, "reportDate": [""] * 4,
            "acceptanceDateTime": ["2026-11-23T10:00:00.000Z", "2026-11-23T11:00:00.000Z", "", "2026-11-23T09:00:00Z"],
            "primaryDocument": ["xslF345X06/form.xml", "a b.htm", "x.xml", "k.htm"],
            "primaryDocDescription": ["Form 4", "S-1", "3", "8-K"]}}}
        urls = []
        rows = get_filings(lambda u: urls.append(u) or payload)
        self.assertEqual(urls, [SUBMISSIONS_URL])
        self.assertEqual([x["form"] for x in rows], ["S-1", "4", "8-K"])
        self.assertEqual(rows[0]["url"], "https://www.sec.gov/Archives/edgar/data/2130357/000000000126000001/0000000001-26-000001-index.html")
        self.assertTrue(rows[0]["document_url"].endswith("/a%20b.htm"))
        with self.assertRaises(ValueError):
            get_filings(lambda _: {"cik": "0000000001"})

    def test_financials_calendar_period_latest_filed_fact_and_accession_index(self):
        facts = [
            {"start": "2026-07-01", "end": "2026-09-30", "val": 10, "fy": 2026, "fp": "Q3", "filed": "2026-11-18", "accn": "0000000001-26-000001"},
            {"start": "2026-07-01", "end": "2026-09-30", "val": 12, "fy": 2026, "fp": "Q3", "filed": "2026-11-20", "accn": "0000000001-26-000002"},
            {"start": "2026-01-01", "end": "2026-09-30", "val": 20, "fy": 2026, "fp": "Q3", "filed": "2026-11-20"},
            {"start": "2025-10-01", "end": "2026-09-30", "val": 30, "filed": "2026-11-20"},
            {"start": "2025-01-01", "end": "2025-12-31", "val": 40, "filed": "2026-02-01", "accn": "0000000001-26-000003"},
        ]
        data = {"cik": int(CIK), "facts": {"us-gaap": {"Revenues": {"units": {"USD": facts}}}}}
        urls = []
        rows = get_financials(lambda u: urls.append(u) or data)
        self.assertEqual(urls, [FACTS_URL])
        self.assertEqual([(r["period"], r["value"]) for r in rows], [("2025 FY", 40), ("2026 Q3", 12)])
        self.assertEqual(rows[1]["url"], "https://www.sec.gov/Archives/edgar/data/2130357/000000000126000002/0000000001-26-000002-index.html")
        with self.assertRaises(ValueError):
            get_financials(lambda _: {"cik": 1})

    def test_ownership_resolves_source_xml_and_transaction_footnotes(self):
        xml = '''<ownershipDocument><issuer><issuerCik>0002130357</issuerCik></issuer>
        <reportingOwner><reportingOwnerId><rptOwnerName>Dario Amodei</rptOwnerName></reportingOwnerId>
        <reportingOwnerRelationship><isDirector>1</isDirector></reportingOwnerRelationship></reportingOwner>
        <nonDerivativeTable>
        <nonDerivativeTransaction><transactionDate><value>2026-11-20</value></transactionDate><transactionCoding><transactionCode>S</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>3</value></transactionShares><transactionPricePerShare><value>83</value></transactionPricePerShare></transactionAmounts><footnoteId id="F1"/><ownershipNature><directOrIndirectOwnership><value>D</value></directOrIndirectOwnership></ownershipNature></nonDerivativeTransaction>
        <nonDerivativeTransaction><transactionDate><value>2026-11-19</value></transactionDate><transactionCoding><transactionCode>S</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>2</value></transactionShares><transactionPricePerShare><value>80</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction>
        <nonDerivativeTransaction><transactionDate><value>2026-11-18</value></transactionDate><transactionCoding><transactionCode>F</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>1</value></transactionShares><transactionPricePerShare><value>80</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction>
        </nonDerivativeTable><derivativeTable><derivativeTransaction><transactionDate><value>2026-11-17</value></transactionDate><transactionCoding><transactionCode>S</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>4</value></transactionShares><transactionPricePerShare><value>80</value></transactionPricePerShare></transactionAmounts></derivativeTransaction></derivativeTable>
        <footnotes><footnote id="F1">Sale pursuant to IPO.</footnote><footnote id="F2">Unrelated initial public offering.</footnote></footnotes></ownershipDocument>'''
        filing = {"form": "4", "accession": "0000000001-26-000001", "filed_at": "2026-11-23",
                  "document_url": "https://www.sec.gov/Archives/edgar/data/2130357/000000000126000001/xslF345X06/form4.xml"}
        fetched = []
        rows = get_ownership([filing], lambda u: fetched.append(u) or xml)
        self.assertEqual(fetched, ["https://www.sec.gov/Archives/edgar/data/2130357/000000000126000001/form4.xml"])
        self.assertEqual([r["category"] for r in rows], ["ipo_sale", "sale", "tax_withholding", "other"])
        self.assertEqual(rows[0]["amount"], 249)
        self.assertEqual(rows[1]["category"], "sale")  # unrelated footnote must not confer IPO status
        self.assertIsNone(rows[2]["amount"])  # F is not a sale
        self.assertIsNone(rows[3]["amount"])  # derivative S is not a common-share sale
        self.assertEqual(rows[0]["ownership"], "direct")

    def test_form144_is_intent_only_without_fetching_any_format(self):
        rows = get_ownership([{"form": "144", "accession": "0000000001-26-000001",
                               "document_url": "https://www.sec.gov/Archives/edgar/data/2130357/doc.html"}],
                            lambda _: self.fail("Form 144 should not need document parsing"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category"], "proposed_sale")
        self.assertIsNone(rows[0]["amount"])
        self.assertIsNone(rows[0]["shares"])

    def test_form4_missing_issuer_or_malformed_xml_raises(self):
        filing = {"form": "4", "accession": "0000000001-26-000001",
                  "document_url": "https://www.sec.gov/Archives/edgar/data/2130357/x.xml"}
        with self.assertRaises(ET.ParseError):
            get_ownership([filing], lambda _: "not xml")
        with self.assertRaises(ValueError):
            get_ownership([filing], lambda _: "<ownershipDocument/>")

    def test_foreign_issuer_xml_is_ignored(self):
        filing = {"form": "4", "accession": "0000000001-26-000001", "document_url": "https://www.sec.gov/Archives/edgar/data/2130357/x.xml"}
        rows = get_ownership([filing], lambda _: "<ownershipDocument><issuer><issuerCik>1</issuerCik></issuer></ownershipDocument>")
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
