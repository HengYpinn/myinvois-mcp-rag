import requests
import hashlib
import json
import os
import time
import io
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import trafilatura
from pypdf import PdfReader
from loguru import logger
from src.common.config import settings
from typing import List, Dict

class DocumentationScraper:
    def __init__(self):
        self.sitemap_url = settings.SITEMAP_URL
        self.raw_dir = settings.RAW_DIR
        self.processed_dir = settings.PROCESSED_DIR

    def fetch_sitemap_urls(self) -> List[str]:
        """Fetches all URLs from the sitemap.xml"""
        logger.info(f"Fetching sitemap from {self.sitemap_url}")
        retries = max(1, settings.HTTP_RETRIES)
        last_error = None
        for attempt in range(1, retries + 1):
            try:
                response = requests.get(
                    self.sitemap_url,
                    timeout=settings.HTTP_TIMEOUT_SECONDS
                )
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'xml')
                base_url = "https://sdk.myinvois.hasil.gov.my"
                urls = []
                for loc in soup.find_all('loc'):
                    url = loc.text
                    if url.startswith('/'):
                        url = base_url + url
                    elif not url.startswith('http'):
                        url = base_url + "/" + url
                    urls.append(url)
                
                logger.info(f"Found {len(urls)} URLs in sitemap")
                return urls
            except Exception as e:
                last_error = e
                logger.warning(
                    f"Failed to fetch sitemap (attempt {attempt}/{retries}): {e}"
                )
                if attempt < retries:
                    backoff = settings.HTTP_BACKOFF_SECONDS * (2 ** (attempt - 1))
                    time.sleep(backoff)
        logger.error(f"Failed to fetch sitemap after {retries} attempts: {last_error}")
        raise last_error

    def get_content_hash(self, text: str) -> str:
        """Returns SHA-256 hash of the text for change detection"""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    def _is_pdf_url(self, url: str) -> bool:
        path = urlparse(url).path
        return path.lower().endswith(".pdf")

    def _scrape_pdf(self, url: str) -> Dict:
        logger.info(f"Scraping PDF {url}")
        try:
            response = requests.get(
                url,
                timeout=settings.HTTP_TIMEOUT_SECONDS
            )
            response.raise_for_status()
        except Exception as e:
            logger.warning(f"Failed to download PDF {url}: {e}")
            return None

        try:
            reader = PdfReader(io.BytesIO(response.content))
        except Exception as e:
            logger.warning(f"Failed to read PDF {url}: {e}")
            return None

        text_chunks = []
        for page_index, page in enumerate(reader.pages, start=1):
            try:
                page_text = page.extract_text() or ""
            except Exception as e:
                logger.warning(
                    f"Failed to extract text from {url} page {page_index}: {e}"
                )
                continue
            page_text = page_text.strip()
            if page_text:
                text_chunks.append(page_text)

        content = "\n\n".join(text_chunks).strip()
        if not content:
            logger.warning(f"No extractable text found in PDF {url}")
            return None

        pdf_meta = reader.metadata or {}
        title = getattr(pdf_meta, "title", None)
        author = getattr(pdf_meta, "author", None)
        subject = getattr(pdf_meta, "subject", None)

        if not title:
            filename = os.path.basename(urlparse(url).path)
            title = os.path.splitext(filename)[0] if filename else "pdf_document"

        return {
            "url": url,
            "title": title,
            "content": content,
            "hash": self.get_content_hash(content),
            "metadata": {
                "author": author,
                "hostname": urlparse(url).hostname,
                "date": None,
                "categories": [],
                "tags": [],
                "subject": subject
            }
        }

    def scrape_page(self, url: str) -> Dict:
        """Scrapes a single page and returns structured data"""
        if self._is_pdf_url(url):
            return self._scrape_pdf(url)

        logger.info(f"Scraping {url}")
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            logger.warning(f"Failed to download {url}")
            return None

        result = trafilatura.extract(downloaded, output_format='json', include_links=True, include_images=False)
        if not result:
            logger.warning(f"Failed to extract content from {url}")
            return None

        data = json.loads(result)
        content = data.get('text', '')
        
        return {
            "url": url,
            "title": data.get('title', ''),
            "content": content,
            "hash": self.get_content_hash(content),
            "metadata": {
                "author": data.get('author'),
                "hostname": data.get('hostname'),
                "date": data.get('date'),
                "categories": data.get('categories', []),
                "tags": data.get('tags', [])
            }
        }

    def run(self):
        """Runs the full scraping pipeline"""
        urls = self.fetch_sitemap_urls()
        
        if not urls:
             raise ValueError("No URLs found in sitemap!")
        
        manifest_path = os.path.join(settings.DATA_DIR, "manifest.json")
        manifest = {}
        if os.path.exists(manifest_path):
            with open(manifest_path, 'r') as f:
                manifest = json.load(f)

        if manifest and len(urls) < (len(manifest) * 0.5):
            error_msg = f"Sanity Check Failed! Found {len(urls)} URLs, but manifest has {len(manifest)}. Possible partial outage."
            logger.error(error_msg)
            raise ValueError(error_msg)

        new_manifest = {}
        
        for url in urls:
            page_id = hashlib.md5(url.encode()).hexdigest()
            raw_path = os.path.join(self.raw_dir, f"{page_id}.json")
            
            scraped_data = self.scrape_page(url)
            if not scraped_data:
                continue

            current_hash = scraped_data['hash']
            previous_hash = manifest.get(url)

            if current_hash != previous_hash:
                logger.success(f"Content changed or new for {url}")
                with open(raw_path, 'w', encoding='utf-8') as f:
                    json.dump(scraped_data, f, indent=4, ensure_ascii=False)
                
                processed_name = "".join([c if c.isalnum() else "_" for c in scraped_data['title']]) + f"_{page_id[:5]}.txt"
                processed_path = os.path.join(self.processed_dir, processed_name)
                with open(processed_path, 'w', encoding='utf-8') as f:
                    f.write(f"Source URL: {url}\n")
                    f.write(f"Title: {scraped_data['title']}\n\n")
                    f.write(scraped_data['content'])
            else:
                logger.info(f"No changes for {url}")

            new_manifest[url] = current_hash

        with open(manifest_path, 'w') as f:
            json.dump(new_manifest, f, indent=4)
        
        logger.info("Scraping pipeline completed.")

if __name__ == "__main__":
    scraper = DocumentationScraper()
    scraper.run()
