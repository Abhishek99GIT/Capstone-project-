"""
OpenAI AI Repository
Handles AI summary generation using OpenAI's GPT models
"""

import asyncio
from openai import OpenAI
from typing import Dict, Any, Optional

from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.constants import CacheKeys
from app.core.logging_config import get_logger
from app.core.exceptions import (
    GeminiAPIError,  # Reusing for consistency
    GeminiQuotaExceededError,
    ContentBlockedError
)

logger = get_logger(__name__)


class OpenAIRepository:
    """
    Repository for OpenAI API
    Provides AI summary generation matching Gemini interface
    """
    
    def __init__(self, cache: Optional[CacheRepository] = None):
        self.model_name = settings.OPENAI_MODEL
        self._client = None
        self.cache = cache or CacheRepository()
        # Anti-duplicate request protection: track pending requests
        self._pending_requests: Dict[str, asyncio.Lock] = {}
    
    @property
    def client(self):
        """Lazy-load the OpenAI client"""
        if self._client is None:
            api_key = settings.OPENAI_API_KEY
            logger.info(f"Initializing OpenAI client with model: {self.model_name}")
            logger.debug(f"API key starts with: {api_key[:10]}..." if api_key else "No API key")
            self._client = OpenAI(api_key=api_key)
        return self._client
    
    def _build_faculty_summary_prompt(self, data: Dict[str, Any]) -> str:
        """
        Build prompt for faculty profile summary
        
        Args:
            data: Faculty data dict
        
        Returns:
            Formatted prompt string
        """
        name = data.get("author_name", "Unknown")
        stats = data.get("stats", {})
        publications = data.get("publications", [])[:10]
        gitam = data.get("gitam_profile", {})
        
        # Build publication summaries
        pub_summaries = []
        for i, pub in enumerate(publications[:5], 1):
            title = pub.get("title", "N/A")
            year = pub.get("year", "N/A")
            abstract = pub.get("abstract", "No abstract")[:150]
            pub_summaries.append(f"{i}. '{title}' ({year}): {abstract}...")
        
        prompt = f"""Generate a detailed academic profile summary (300-400 words) for:

**Name:** {name}
**Metrics:**
- H-Index: {stats.get('h_index', 'N/A')}
- Total Citations: {stats.get('citation_count', 'N/A')}
- Total Publications: {stats.get('document_count', 'N/A')}
- Publication Range: {stats.get('publication_range', 'N/A')}

**Top Publications:**
{chr(10).join(pub_summaries)}

**Research Areas:** {gitam.get('expertise', []) if gitam else 'Various'}
**Bio:** {gitam.get('bio', 'N/A')[:200] if gitam else 'N/A'}

**Instructions:**
1. Start with a professional introduction (name, position, affiliation)
2. Highlight research focus areas with publication counts if possible
3. Summarize key contributions from top publications
4. Discuss impact (h-index, citations, trends)
5. Conclude with strengths and potential

Use professional, engaging tone. Be concise but comprehensive."""
        return prompt
    
    def _build_comparison_prompt(self, data1: Dict[str, Any], data2: Dict[str, Any]) -> str:
        """Build prompt for faculty comparison"""
        
        name1 = data1.get("author_name", "Faculty 1")
        name2 = data2.get("author_name", "Faculty 2")
        stats1 = data1.get("stats", {})
        stats2 = data2.get("stats", {})
        score1 = data1.get("score", 0)
        score2 = data2.get("score", 0)
        
        prompt = f"""Compare these two faculty members in 4-5 sentences:

**{name1}:**
- H-Index: {stats1.get('h_index', 'N/A')}
- Citations: {stats1.get('citation_count', 'N/A')}
- Publications: {stats1.get('document_count', 'N/A')}
- AutoGenPub Score: {score1}%

**{name2}:**
- H-Index: {stats2.get('h_index', 'N/A')}
- Citations: {stats2.get('citation_count', 'N/A')}
- Publications: {stats2.get('document_count', 'N/A')}
- AutoGenPub Score: {score2}%

**Instructions:**
1. Compare research impact (citations, h-index)
2. Compare productivity (publications, activity)
3. Note any significant differences
4. Conclude with overall leader and why

Be objective and professional."""
        return prompt
    
    async def generate_faculty_summary(
        self,
        data: Dict[str, Any],
        use_cache: bool = True
    ) -> str:
        """
        Generate detailed faculty profile summary using OpenAI
        
        Args:
            data: Faculty data dict
            use_cache: Whether to use cache
        
        Returns:
            AI-generated summary text
        """
        
        # Check cache
        author_name = data.get("author_name", "unknown")
        cache_key = f"{CacheKeys.GEMINI}_summary_{author_name}_openai"
        
        if use_cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info(f"Cache hit for OpenAI summary: {author_name}")
                return cached
        
        # Anti-duplicate protection: ensure only ONE request per cache key
        if cache_key not in self._pending_requests:
            self._pending_requests[cache_key] = asyncio.Lock()
        
        lock = self._pending_requests[cache_key]
        
        async with lock:
            # Double-check cache inside lock (another request may have completed)
            if use_cache:
                cached = await self.cache.get(cache_key)
                if cached:
                    logger.info(f"Cache hit after lock for OpenAI summary: {author_name}")
                    return cached
            
            logger.info(f"🔒 LOCK ACQUIRED - Proceeding with OpenAI request for {author_name}")
            
            try:
                # Build prompt
                prompt = self._build_faculty_summary_prompt(data)
                
                # Generate summary
                logger.info(f"🔥 SENDING OPENAI REQUEST - Faculty Summary for {author_name}")
                logger.debug(f"Model: {self.model_name}, Max Tokens: {settings.OPENAI_MAX_TOKENS}, Temp: {settings.OPENAI_TEMPERATURE}")
                
                # Wrap synchronous OpenAI call in asyncio.to_thread
                response = await asyncio.to_thread(
                    self.client.chat.completions.create,
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are an expert academic profile writer."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    temperature=settings.OPENAI_TEMPERATURE
                )
                
                summary = response.choices[0].message.content.strip()
                
                logger.info(f"✅ OPENAI RESPONSE RECEIVED - Generated summary ({len(summary)} chars)")
                
                # Cache result
                if use_cache and summary:
                    await self.cache.set(
                        cache_key,
                        summary,
                        ttl=settings.CACHE_TTL_GEMINI_SECONDS
                    )
                
                return summary
            
            except Exception as e:
                error_str = str(e).lower()
                
                # Handle quota exceeded
                if "429" in error_str or "quota" in error_str or "rate limit" in error_str:
                    logger.error(f"OpenAI quota exceeded: {e}")
                    raise GeminiQuotaExceededError(
                        "OpenAI API quota exceeded",
                        retry_after=60
                    )
                
                # Handle blocked content
                if "blocked" in error_str or "safety" in error_str:
                    logger.error(f"Content blocked by OpenAI: {e}")
                    raise ContentBlockedError("Content blocked by safety filters")
                
                # Generic error
                logger.error(f"OpenAI generation error: {e}")
                raise GeminiAPIError(f"Failed to generate summary: {e}")
    
    async def generate_comparison_summary(
        self,
        data1: Dict[str, Any],
        data2: Dict[str, Any],
        use_cache: bool = True
    ) -> str:
        """
        Generate comparison summary for two faculty members
        
        Returns:
            Comparison text
        """
        
        # Check cache
        name1 = data1.get("author_name", "f1")
        name2 = data2.get("author_name", "f2")
        cache_key = f"{CacheKeys.GEMINI}_compare_{name1}_{name2}_openai"
        
        if use_cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info("Cache hit for OpenAI comparison")
                return cached
        
        # Anti-duplicate protection
        if cache_key not in self._pending_requests:
            self._pending_requests[cache_key] = asyncio.Lock()
        
        lock = self._pending_requests[cache_key]
        
        async with lock:
            # Double-check cache inside lock
            if use_cache:
                cached = await self.cache.get(cache_key)
                if cached:
                    logger.info("Cache hit after lock for OpenAI comparison")
                    return cached
            
            logger.info(f"🔒 LOCK ACQUIRED - Proceeding with OpenAI comparison for {name1} vs {name2}")
            
            try:
                prompt = self._build_comparison_prompt(data1, data2)
                
                logger.info(f"🔥 SENDING OPENAI REQUEST - Comparison: {name1} vs {name2}")
                logger.debug(f"Model: {self.model_name}, Max Tokens: {settings.OPENAI_MAX_TOKENS}, Temp: {settings.OPENAI_TEMPERATURE}")
                
                # Wrap synchronous OpenAI call in asyncio.to_thread
                response = await asyncio.to_thread(
                    self.client.chat.completions.create,
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are an expert academic evaluator."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=settings.OPENAI_MAX_TOKENS,
                    temperature=settings.OPENAI_TEMPERATURE
                )
                
                summary = response.choices[0].message.content.strip()
                
                logger.info(f"✅ OPENAI RESPONSE RECEIVED - Comparison summary ({len(summary)} chars)")
                
                # Cache result
                if use_cache and summary:
                    await self.cache.set(cache_key, summary, ttl=settings.CACHE_TTL_GEMINI_SECONDS)
                
                return summary
            
            except Exception as e:
                logger.error(f"OpenAI comparison error: {e}")
                if "429" in str(e).lower() or "quota" in str(e).lower():
                    raise GeminiQuotaExceededError("OpenAI API quota exceeded")
                return "Comparison summary unavailable due to API error."
    
    def generate_basic_summary(self, data: Dict[str, Any]) -> str:
        """
        Generate basic non-AI summary as fallback
        
        Args:
            data: Faculty data dict
        
        Returns:
            Simple formatted summary
        """
        name = data.get("author_name", "Unknown")
        stats = data.get("stats", {})
        
        summary = f"""{name} is a researcher with {stats.get('document_count', 'N/A')} publications 
and an h-index of {stats.get('h_index', 'N/A')}. Their work has received {stats.get('citation_count', 'N/A')} 
citations. Active from {stats.get('publication_range', 'N/A')}."""
        
        return summary.replace("\n", " ").strip()
