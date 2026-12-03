"""A PubMed record's DOI must come from the article's own identifiers, never from its reference list.
Invented records only. Run: python3 -m unittest discover -s citation-library-management/tests
"""
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "references" / "citation-management" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import extract_metadata  # noqa: E402
import search_pubmed  # noqa: E402


def record(own_ids="", elocation="", ref_doi="10.9999/cited.in.references"):
    return f"""<PubmedArticleSet><PubmedArticle>
<MedlineCitation><PMID>111111</PMID><Article><Journal><Title>Journal of Invented Results</Title>
<JournalIssue><Volume>1</Volume><PubDate><Year>2021</Year></PubDate></JournalIssue></Journal>
<ArticleTitle>An invented study.</ArticleTitle>{elocation}
<AuthorList><Author><LastName>Ravenscroft</LastName><ForeName>A</ForeName></Author></AuthorList></Article></MedlineCitation>
<PubmedData><ArticleIdList><ArticleId IdType="pubmed">111111</ArticleId>{own_ids}</ArticleIdList>
<ReferenceList><Reference><ArticleIdList><ArticleId IdType="doi">{ref_doi}</ArticleId></ArticleIdList></Reference></ReferenceList>
</PubmedData></PubmedArticle></PubmedArticleSet>"""


class FakeResponse:
    status_code = 200

    def __init__(self, text):
        self.content = text.encode()


class FakeSession:
    def __init__(self, text):
        self.text = text
        self.headers = {}

    def get(self, *a, **k):
        return FakeResponse(self.text)


class SearchPubmedDoi(unittest.TestCase):
    def doi(self, xml):
        article = ET.fromstring(xml).find(".//PubmedArticle")
        return search_pubmed.PubMedSearcher()._extract_metadata_from_xml(article)["doi"]

    def test_own_article_id_wins(self):
        self.assertEqual(self.doi(record('<ArticleId IdType="doi">10.9999/own.id</ArticleId>')), "10.9999/own.id")

    def test_reference_list_doi_is_never_used(self):
        self.assertFalse(self.doi(record()))

    def test_elocation_id_is_the_fallback(self):
        loc = '<ELocationID EIdType="doi" ValidYN="Y">10.9999/from.elocation</ELocationID>'
        self.assertEqual(self.doi(record(elocation=loc)), "10.9999/from.elocation")

    def test_invalid_elocation_id_is_skipped(self):
        loc = '<ELocationID EIdType="doi" ValidYN="N">10.9999/not.valid</ELocationID>'
        self.assertFalse(self.doi(record(elocation=loc)))


class ExtractMetadataDoi(unittest.TestCase):
    def run_extract(self, xml):
        ex = extract_metadata.MetadataExtractor()
        ex.session = FakeSession(xml)
        return ex.extract_from_pmid("111111")

    def test_reference_list_doi_is_never_used(self):
        meta = self.run_extract(record())
        self.assertFalse(meta.get("doi"))

    def test_own_article_id_wins(self):
        meta = self.run_extract(record('<ArticleId IdType="doi">10.9999/own.id</ArticleId>'))
        self.assertEqual(meta["doi"], "10.9999/own.id")


if __name__ == "__main__":
    unittest.main()
