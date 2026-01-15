from src.scraper.pipeline import DocumentationScraper
from loguru import logger

def main():
    logger.info("Starting MyInvois Sync Process")
    
    scraper = DocumentationScraper()
    scraper.run()
    
    from src.indexer.engine import IndexingEngine
    engine = IndexingEngine()
    engine.index_documents()
    
    logger.info("Sync process completed successfully.")

if __name__ == "__main__":
    main()
