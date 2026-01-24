"""
LLM Factory - Provider Selection
Returns appropriate LLM repository based on configuration
"""

from app.core.config import settings
from app.core.logging_config import get_logger
from app.repositories.gemini.gemini_repository import GeminiRepository
from app.repositories.openai.openai_repository import OpenAIRepository

logger = get_logger(__name__)


def get_llm_repository():
    """
    Factory function to get the configured LLM repository
    
    Returns:
        LLM repository instance (Gemini or OpenAI)
    """
    provider = settings.LLM_PROVIDER.lower()
    logger.info(f"LLM Factory: Requesting provider '{provider}'")
    
    if provider == "openai":
        api_key = settings.OPENAI_API_KEY
        if not api_key:
            logger.warning(f"⚠️ OpenAI selected but OPENAI_API_KEY is missing/empty. Falling back to Gemini.")
            return GeminiRepository()
            
        logger.info(f"✅ Using OpenAI provider (model: {settings.OPENAI_MODEL})")
        return OpenAIRepository()
    
    elif provider == "gemini":
        logger.info(f"Using Gemini provider (model: {settings.GEMINI_MODEL})")
        return GeminiRepository()
    
    else:
        logger.warning(f"Unknown LLM provider '{provider}', defaulting to Gemini")
        return GeminiRepository()
