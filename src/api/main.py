from fastapi import FastAPI, Query, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import List, Optional
import time
from loguru import logger
from src.indexer.engine import IndexingEngine
from src.common.config import settings

engine = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine
    try:
        engine = IndexingEngine()
        logger.info("Retrieval API started and connected to Qdrant.")
        yield
    except Exception as e:
        logger.error(f"Failed to initialize indexing engine: {e}")
        yield
    finally:
        pass

app = FastAPI(
    title="MyInvois MCP RAG API",
    description="API for retrieving accurate MyInvois documentation snippets.",
    version="1.0.0",
    lifespan=lifespan
)

class SearchResult(BaseModel):
    text: str
    source_url: Optional[str]
    score: float
    metadata: dict

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    answer: Optional[str] = None
    processing_time_ms: float

@app.get("/search", response_model=SearchResponse)
async def search(q: str = Query(..., description="The search query")):
    if not engine:
        raise HTTPException(status_code=500, detail="Indexing engine not initialized")
    
    start_time = time.time()
    try:
        query_engine = engine.get_query_engine()
        response = await query_engine.aquery(q)
        
        results = []
        for node in response.source_nodes:
            results.append(SearchResult(
                text=node.node.get_content(),
                source_url=node.node.metadata.get('url'),
                score=node.score or 0.0,
                metadata=node.node.metadata
            ))
            
        processing_time = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=q,
            results=results,
            processing_time_ms=processing_time
        )
    except Exception as e:
        import traceback
        logger.error(f"Search failed for query '{q}': {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ask", response_model=SearchResponse)
async def ask(q: str = Query(..., description="The question to ask the configured LLM")):
    if not engine:
        raise HTTPException(status_code=500, detail="Indexing engine not initialized")
    
    start_time = time.time()
    try:
        query_engine = engine.get_query_engine()
        response = await query_engine.aquery(q)
        
        results = []
        for node in response.source_nodes:
            results.append(SearchResult(
                text=node.node.get_content(),
                source_url=node.node.metadata.get('url'),
                score=node.score or 0.0,
                metadata=node.node.metadata
            ))
            
        processing_time = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=q,
            results=results,
            answer=str(response.response),
            processing_time_ms=processing_time
        )
    except Exception as e:
        import traceback
        logger.error(f"Ask failed for query '{q}': {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status")
async def status():
    return {
        "status": "online",
        "collection": settings.QDRANT_COLLECTION,
        "qdrant_host": settings.QDRANT_HOST
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
