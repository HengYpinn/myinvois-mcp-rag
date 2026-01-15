import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    # Global Config
    APP_NAME: str = "MyInvois MCP RAG"
    GOOGLE_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # Qdrant Config
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION: str = "myinvois_docs"
    RECREATE_COLLECTION_ON_INDEX: bool = True

    # Scraping Config
    SITEMAP_URL: str = "https://sdk.myinvois.hasil.gov.my/sitemap.xml"
    DATA_DIR: str = "data"
    RAW_DIR: str = os.path.join(DATA_DIR, "raw")
    PROCESSED_DIR: str = os.path.join(DATA_DIR, "processed")
    HTTP_TIMEOUT_SECONDS: int = 20
    HTTP_RETRIES: int = 3
    HTTP_BACKOFF_SECONDS: float = 1.0

    # LlamaIndex Config
    CHUNK_SIZE: int = 1024
    CHUNK_OVERLAP: int = 128

    # Model Selection
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = ""
    EMBEDDING_PROVIDER: str = "fastembed"
    EMBEDDING_MODEL: str = ""

settings = Settings()

# Ensure directories exist
os.makedirs(settings.RAW_DIR, exist_ok=True)
os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
