"""
Gemini AI Repository
Handles AI summary generation with token management and quota handling
"""

import google.generativeai as genai
from typing import Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.constants import CacheKeys, Limits
from app.core.logging_config import get_logger
from app.core.exceptions import (
    GeminiAPIError,
    GeminiQuotaExceededError,
    ContentBlockedError,
    TokenLimitExceededError
)

logger = get_logger(__name__)

# Configure Gemini
genai.configure(api_key=settings.GEMINI_API_KEY)


class GeminiRepository:
    """
    Repository for Google Gemini API
    Provides AI summary generation with token management
    """
    
    def __init__(self, cache: Optional[CacheRepository] = None):
        self.model_name = settings.GEMINI_MODEL
        self.model = genai.GenerativeModel(self.model_name)
        self.cache = cache or CacheRepository()
        self.max_tokens = Limits.GEMINI_MAX_INPUT_TOKENS
    
    async def count_tokens(self, text: str) -> int:
        """
        Count tokens in text using Gemini's token counting API
        
        Args:
            text: Text to count tokens for
        
        Returns:
            Token count
        """
        try:
            result = self.model.count_tokens(text)
            return result.total_tokens
        except Exception as e:
            logger.error(f"Token counting error: {e}")
            # Fallback: rough estimate (4 chars per token)
            return len(text) // 4
    
    def _truncate_data(self, data: Dict[str, Any], target_tokens: int) -> Dict[str, Any]:
        """
        Truncate data to fit within token limits
        
        Priority:
        1. Keep author name, metrics, top 3 publications
        2. Truncate publication abstracts
        3. Truncate GITAM bio
        4. Reduce number of publications
        5. Remove older publications
        
        Args:
            data: Data dict to truncate
            target_tokens: Target token count
        
        Returns:
            Truncated data dict
        """
        truncated = data.copy()
        
        # Level 1: Truncate abstracts
        if "publications" in truncated:
            for pub in truncated["publications"]:
                if "abstract" in pub and len(pub["abstract"]) > 200:
                    pub["abstract"] = pub["abstract"][:200] + "..."
        
        # Level 2: Truncate GITAM bio
        if "gitam_profile" in truncated and truncated["gitam_profile"]:
            if "bio" in truncated["gitam_profile"]:
                bio = truncated["gitam_profile"]["bio"]
                if len(bio) > 300:
                    truncated["gitam_profile"]["bio"] = bio[:300] + "..."
        
        # Level 3: Reduce number of publications
        if "publications" in truncated and len(truncated["publications"]) > 10:
            truncated["publications"] = truncated["publications"][:10]
        
        # Level 4: If still too large, reduce to top 5
        if "publications" in truncated and len(truncated["publications"]) > 5:
            truncated["publications"] = truncated["publications"][:5]
        
        logger.info("Data truncated to fit token limits")
        return truncated
    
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
        publications = data.get("publications", [])[:10]  # Max 10
        gitam = data.get("gitam_profile", {})
        
        # Build publication summaries
        pub_summaries = []
        for i, pub in enumerate(publications[:5], 1):  # Top 5 with abstracts
            title = pub.get("title", "N/A")
            year = pub.get("year", "N/A")
            abstract = pub.get("abstract", "No abstract")[:150]
            pub_summaries.append(f"{i}. '{title}' ({year}): {abstract}...")
        
        prompt = f"""
Generate a detailed academic profile summary (300-400 words) for:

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

Use professional, engaging tone. Be concise but comprehensive.
"""
        return prompt
    
    def _build_comparison_prompt(self, data1: Dict[str, Any], data2: Dict[str, Any]) -> str:
        """Build prompt for faculty comparison"""
        
        name1 = data1.get("author_name", "Faculty 1")
        name2 = data2.get("author_name", "Faculty 2")
        stats1 = data1.get("stats", {})
        stats2 = data2.get("stats", {})
        score1 = data1.get("score", 0)
        score2 = data2.get("score", 0)
        
        prompt = f"""
Compare these two faculty members in 4-5 sentences:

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

Be objective and professional.
"""
        return prompt
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(GeminiQuotaExceededError),
        reraise=True
    )
    async def generate_faculty_summary(
        self,
        data: Dict[str, Any],
        use_cache: bool = True
    ) -> str:
        """
        Generate detailed faculty profile summary
        
        Args:
            data: Faculty data dict
            use_cache: Whether to use cache
        
        Returns:
            AI-generated summary text
        
        Raises:
            GeminiQuotaExceededError: Quota exceeded
            TokenLimitExceededError: Input too large
            ContentBlockedError: Content blocked by safety filters
        """
        
        # Check cache
        author_name = data.get("author_name", "unknown")
        cache_key = f"{CacheKeys.GEMINI}_summary_{author_name}"
        
        if use_cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info(f"Cache hit for Gemini summary: {author_name}")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_faculty_summary_prompt(data)
            
            # Count tokens
            token_count = await self.count_tokens(prompt)
            logger.info(f"Prompt token count: {token_count}")
            
            # Check if within limits
            if token_count > self.max_tokens:
                logger.warning(f"Token count {token_count} exceeds limit, truncating")
                data = self._truncate_data(data, self.max_tokens)
                prompt = self._build_faculty_summary_prompt(data)
                token_count = await self.count_tokens(prompt)
                
                if token_count > self.max_tokens:
                    raise TokenLimitExceededError(token_count, self.max_tokens)
            
            # Generate summary
            logger.info(f"Generating Gemini summary for {author_name}")
            response = await self.model.generate_content_async(prompt)
            
            summary = response.text.strip()
            
            # Cache result (longer TTL for AI summaries)
            if use_cache and summary:
                await self.cache.set(
                    cache_key,
                    summary,
                    ttl=settings.CACHE_TTL_GEMINI_SECONDS
                )
            
            logger.info(f"Generated summary ({len(summary)} chars)")
            return summary
        
        except Exception as e:
            error_str = str(e).lower()
            
            # Handle quota exceeded
            if "429" in error_str or "quota" in error_str or "rate limit" in error_str:
                logger.error(f"Gemini quota exceeded: {e}")
                raise GeminiQuotaExceededError(
                    "Gemini API quota exceeded",
                    retry_after=60
                )
            
            # Handle blocked content
            if "blocked" in error_str or "safety" in error_str:
                logger.error(f"Content blocked by Gemini: {e}")
                raise ContentBlockedError("Content blocked by safety filters")
            
            # Generic error
            logger.error(f"Gemini generation error: {e}")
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
        cache_key = f"{CacheKeys.GEMINI}_compare_{name1}_{name2}"
        
        if use_cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info("Cache hit for Gemini comparison")
                return cached
        
        try:
            prompt = self._build_comparison_prompt(data1, data2)
            
            logger.info(f"Generating Gemini comparison: {name1} vs {name2}")
            response = await self.model.generate_content_async(prompt)
            
            summary = response.text.strip()
            
            # Cache result
            if use_cache and summary:
                await self.cache.set(cache_key, summary, ttl=settings.CACHE_TTL_GEMINI_SECONDS)
            
            return summary
        
        except Exception as e:
            logger.error(f"Gemini comparison error: {e}")
            if "429" in str(e).lower() or "quota" in str(e).lower():
                raise GeminiQuotaExceededError("Gemini API quota exceeded")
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
