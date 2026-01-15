import os
from loguru import logger
from qdrant_client import QdrantClient, AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams
from llama_index.core import (
    VectorStoreIndex, 
    SimpleDirectoryReader, 
    StorageContext,
    Settings as LlamaSettings
)
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.core.query_engine import RetrieverQueryEngine
from src.common.config import settings
from src.indexer.providers import build_embedding, build_llm

class IndexingEngine:
    def __init__(self):
        LlamaSettings.embed_model = build_embedding()
        LlamaSettings.llm = build_llm()
        LlamaSettings.chunk_size = settings.CHUNK_SIZE
        LlamaSettings.chunk_overlap = settings.CHUNK_OVERLAP

        self.client = QdrantClient(
            host=settings.QDRANT_HOST, 
            port=settings.QDRANT_PORT
        )
        self.aclient = AsyncQdrantClient(
            host=settings.QDRANT_HOST, 
            port=settings.QDRANT_PORT
        )
        
        self.vector_store = QdrantVectorStore(
            client=self.client, 
            aclient=self.aclient,
            collection_name=settings.QDRANT_COLLECTION
        )
        self.storage_context = StorageContext.from_defaults(vector_store=self.vector_store)

    def _reset_collection(self):
        if not settings.RECREATE_COLLECTION_ON_INDEX:
            return
        try:
            embedding = LlamaSettings.embed_model
            vector_size = len(embedding.get_text_embedding("dimension probe"))
            logger.info(f"Recreating collection: {settings.QDRANT_COLLECTION}")
            self.client.recreate_collection(
                collection_name=settings.QDRANT_COLLECTION,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
            )
        except Exception as e:
            logger.error(f"Failed to reset collection {settings.QDRANT_COLLECTION}: {e}")
            raise

    def index_documents(self):
        """Loads documents from processed directory and indexes them"""
        logger.info(f"Loading documents from {settings.PROCESSED_DIR}")
        
        if not os.path.exists(settings.PROCESSED_DIR) or not os.listdir(settings.PROCESSED_DIR):
            logger.warning("No processed documents found to index.")
            return

        self._reset_collection()

        from llama_index.core import Document
        documents = []
        for filename in os.listdir(settings.PROCESSED_DIR):
            if filename.endswith(".txt"):
                path = os.path.join(settings.PROCESSED_DIR, filename)
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        text = f.read()
                        metadata = {"file_name": filename}
                        if text.startswith("Source URL:"):
                            lines = text.split("\n", 3)
                            if len(lines) >= 3:
                                metadata["url"] = lines[0].replace("Source URL: ", "").strip()
                                metadata["title"] = lines[1].replace("Title: ", "").strip()
                                text = lines[3].strip() if len(lines) > 3 else ""
                        documents.append(Document(text=text, metadata=metadata))
                except Exception as e:
                    logger.error(f"Failed to load document {filename}: {e}")
        
        logger.info(f"Loaded {len(documents)} documents. Starting indexing...")

        index = VectorStoreIndex.from_documents(
            documents,
            storage_context=self.storage_context,
            show_progress=True
        )
        
        logger.success(f"Successfully indexed documents into collection: {settings.QDRANT_COLLECTION}")
        return index

    def get_query_engine(self, streaming: bool = False):
        """Returns a query engine for the index"""
        index = VectorStoreIndex.from_vector_store(
            vector_store=self.vector_store
        )
        return index.as_query_engine(
            similarity_top_k=5,
            streaming=streaming
        )

if __name__ == "__main__":
    engine = IndexingEngine()
    engine.index_documents()
