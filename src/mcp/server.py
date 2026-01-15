from mcp.server.fastmcp import FastMCP
from src.indexer.engine import IndexingEngine
from src.common.config import settings
import os
from loguru import logger

mcp = FastMCP("MyInvois-MCP-RAG")

engine = None

def get_engine():
    global engine
    if engine is not None:
        return engine
    try:
        engine = IndexingEngine()
        return engine
    except Exception as e:
        logger.error(f"Failed to initialize indexing engine: {e}")
        return None

@mcp.tool()
def search_docs(query: str) -> str:
    """
    Search for relevant snippets from the official MyInvois documentation.
    Use this when you need exact field names, API endpoints, or technical specifications.
    
    Args:
        query: The technical topic or keyword to search for (e.g., "TIN validation", "login token").
    """
    logger.info(f"MCP Tool: search_docs for query: {query}")
    try:
        active_engine = get_engine()
        if not active_engine:
            return "Indexing engine not initialized. Check Qdrant and API key configuration."
        query_engine = active_engine.get_query_engine()
        response = query_engine.query(query)
        
        output = []
        for node in response.source_nodes:
            output.append(f"--- SOURCE: {node.node.metadata.get('url')} ---")
            output.append(node.node.get_content())
            output.append("\n")
            
        return "\n".join(output) if output else "No relevant documentation found."
    except Exception as e:
        return f"Error searching documentation: {str(e)}"

@mcp.tool()
def ask_docs(question: str) -> str:
    """
    Ask a specific question and get a synthesized answer based on the MyInvois documentation.
    Use this for summarizing logic or explaining complex integration steps.
    
    Args:
        question: The natural language question about MyInvois integration.
    """
    logger.info(f"MCP Tool: ask_docs for question: {question}")
    try:
        active_engine = get_engine()
        if not active_engine:
            return "Indexing engine not initialized. Check Qdrant and API key configuration."
        query_engine = active_engine.get_query_engine()
        response = query_engine.query(question)
        return str(response.response)
    except Exception as e:
        return f"Error synthesizing answer: {str(e)}"

@mcp.resource("myinvois://docs/manifest")
def get_documentation_manifest() -> str:
    """
    Returns a list of all documentation pages currently indexed in the system.
    """
    processed_dir = settings.PROCESSED_DIR
    if not os.path.exists(processed_dir):
        return "No documentation has been indexed yet."
    
    files = [f for f in os.listdir(processed_dir) if f.endswith(".txt")]
    return "\n".join(files)

if __name__ == "__main__":
    mcp.run()
