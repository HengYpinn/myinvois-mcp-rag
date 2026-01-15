from src.indexer.engine import IndexingEngine
import sys

def test_retrieval():
    try:
        engine = IndexingEngine()
        query_engine = engine.get_query_engine()
        query = "login token"
        print(f"Testing retrieval for: {query}")
        response = query_engine.query(query)
        print("Success!")
        for node in response.source_nodes:
            print(f"Node Score: {node.score}")
            print(f"Text Snippet: {node.node.get_content()[:200]}...")
            print(f"Source: {node.node.metadata.get('file_path')}")
            print("-" * 20)
    except Exception as e:
        import traceback
        print(f"Err: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    test_retrieval()
