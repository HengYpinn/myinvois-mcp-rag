import pytest
from src.scraper.pipeline import DocumentationScraper
import os
import io
from pypdf import PdfWriter
from pypdf.generic import NameObject, DictionaryObject, StreamObject

INTEGRATION_ENABLED = os.getenv("RUN_INTEGRATION_TESTS") == "1"
network_test = pytest.mark.skipif(
    not INTEGRATION_ENABLED,
    reason="Network-dependent test. Set RUN_INTEGRATION_TESTS=1 to enable."
)

@network_test
def test_sitemap_fetching():
    scraper = DocumentationScraper()
    urls = scraper.fetch_sitemap_urls()
    assert isinstance(urls, list)
    assert len(urls) > 0
    assert any(url.startswith("https://sdk.myinvois.hasil.gov.my/") for url in urls)

def test_content_hashing():
    scraper = DocumentationScraper()
    h1 = scraper.get_content_hash("Hello World")
    h2 = scraper.get_content_hash("Hello World")
    h3 = scraper.get_content_hash("Hello Mars")
    assert h1 == h2
    assert h1 != h3

def _build_pdf_bytes(text: str) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=144)

    font = DictionaryObject()
    font.update({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    resources = DictionaryObject()
    resources.update({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    page[NameObject("/Resources")] = resources

    stream = StreamObject()
    stream._data = f"BT /F1 24 Tf 72 72 Td ({text}) Tj ET".encode("utf-8")
    stream_ref = writer._add_object(stream)
    page[NameObject("/Contents")] = stream_ref

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()

class _FakeResponse:
    def __init__(self, content: bytes, status_code: int = 200):
        self.content = content
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

def test_scraping_pdf(monkeypatch):
    scraper = DocumentationScraper()
    pdf_bytes = _build_pdf_bytes("Hello PDF")

    def fake_get(url, timeout):
        return _FakeResponse(pdf_bytes)

    monkeypatch.setattr("src.scraper.pipeline.requests.get", fake_get)

    data = scraper.scrape_page("https://example.com/test.pdf")
    assert data is not None
    assert data["title"] == "test"
    assert "Hello PDF" in data["content"]

@network_test
def test_scraping_logic():
    scraper = DocumentationScraper()
    url = "https://sdk.myinvois.hasil.gov.my/api/07-login-as-taxpayer-system/"
    data = scraper.scrape_page(url)
    assert data is not None
    assert data['url'] == url
    assert len(data['content']) > 100
