from __future__ import annotations

from src.common.config import settings


def _get_gemini_key() -> str:
    return settings.GOOGLE_API_KEY or settings.GEMINI_API_KEY


def build_llm():
    provider = settings.LLM_PROVIDER.strip().lower()

    if provider == "gemini":
        from llama_index.llms.google_genai import GoogleGenAI

        api_key = _get_gemini_key()
        if not api_key:
            raise ValueError("GOOGLE_API_KEY (or GEMINI_API_KEY) is required for LLM_PROVIDER=gemini")
        model = settings.LLM_MODEL or "models/gemini-2.5-flash"
        return GoogleGenAI(model=model, api_key=api_key)

    if provider == "openai":
        from llama_index.llms.openai import OpenAI

        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for LLM_PROVIDER=openai")
        model = settings.LLM_MODEL or "gpt-4o-mini"
        return OpenAI(model=model, api_key=settings.OPENAI_API_KEY)

    if provider == "anthropic":
        from llama_index.llms.anthropic import Anthropic

        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is required for LLM_PROVIDER=anthropic")
        model = settings.LLM_MODEL or "claude-3-5-sonnet-latest"
        return Anthropic(model=model, api_key=settings.ANTHROPIC_API_KEY)

    if provider == "ollama":
        from llama_index.llms.ollama import Ollama

        model = settings.LLM_MODEL or "llama3"
        return Ollama(model=model, base_url=settings.OLLAMA_BASE_URL)

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.LLM_PROVIDER}")


def build_embedding():
    provider = settings.EMBEDDING_PROVIDER.strip().lower()

    if provider == "fastembed":
        from llama_index.embeddings.fastembed import FastEmbedEmbedding

        model = settings.EMBEDDING_MODEL or "BAAI/bge-small-en-v1.5"
        return FastEmbedEmbedding(model_name=model)

    if provider == "openai":
        from llama_index.embeddings.openai import OpenAIEmbedding

        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for EMBEDDING_PROVIDER=openai")
        model = settings.EMBEDDING_MODEL or "text-embedding-3-small"
        return OpenAIEmbedding(model=model, api_key=settings.OPENAI_API_KEY)

    if provider == "ollama":
        from llama_index.embeddings.ollama import OllamaEmbedding

        model = settings.EMBEDDING_MODEL or "nomic-embed-text"
        return OllamaEmbedding(model_name=model, base_url=settings.OLLAMA_BASE_URL)

    raise ValueError(f"Unsupported EMBEDDING_PROVIDER: {settings.EMBEDDING_PROVIDER}")
