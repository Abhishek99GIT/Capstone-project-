"""
Comparison Service
Handles comparison of two faculty members
"""

import asyncio
from typing import Dict, Any, Optional, Tuple

from app.services.author_service import AuthorService
from app.services.scoring_service import ScoringService
from app.repositories.llm_factory import get_llm_repository
from app.core.logging_config import get_logger
from app.core.exceptions import AuthorNotFoundError, GeminiQuotaExceededError

logger = get_logger(__name__)


class ComparisonService:
    """
    Service for comparing two faculty members
    """
    
    def __init__(
        self,
        author_service: Optional[AuthorService] = None,
        scoring_service: Optional[ScoringService] = None,
        llm_repo = None  # Accept any LLM repository (OpenAI or Gemini)
    ):
        self.author_service = author_service or AuthorService()
        self.scoring_service = scoring_service or ScoringService()
        # Use LLM factory to get configured provider (OpenAI or Gemini)
        self.llm_repo = llm_repo or get_llm_repository()
    
    async def compare_faculty(
        self,
        faculty1_id: str,
        faculty2_id: str,
        include_ai_summary: bool = True
    ) -> Dict[str, Any]:
        """
        Compare two faculty members
        
        Args:
            faculty1_id: First faculty Scopus ID
            faculty2_id: Second faculty Scopus ID
            include_ai_summary: Whether to generate AI comparison summary
        
        Returns:
            Comparison result dict
        """
        
        logger.info(f"Comparing faculty: {faculty1_id} vs {faculty2_id}")
        
        # Fetch both profiles concurrently
        profile1_task = self.author_service.get_author_profile(
            faculty1_id,
            include_abstracts=False  # Skip abstracts for comparison
        )
        profile2_task = self.author_service.get_author_profile(
            faculty2_id,
            include_abstracts=False
        )
        
        results = await asyncio.gather(
            profile1_task,
            profile2_task,
            return_exceptions=True
        )
        
        # Handle errors
        if isinstance(results[0], Exception):
            raise AuthorNotFoundError(f"Faculty 1 ({faculty1_id}) not found: {results[0]}")
        if isinstance(results[1], Exception):
            raise AuthorNotFoundError(f"Faculty 2 ({faculty2_id}) not found: {results[1]}")
        
        profile1, profile2 = results
        
        # Compare scores
        score_comparison = self.scoring_service.compare_scores(
            profile1["score"],
            profile2["score"]
        )
        
        # Build comparison data
        comparison = {
            "faculty1": {
                "author_info": profile1["author_info"],
                "stats": profile1["stats"],
                "score": profile1["score"]["score"],
                "grade": profile1["score"]["grade"],
                "publication_count": profile1["metadata"]["publication_count"],
                "recent_publications": profile1["metadata"]["recent_publication_count"]
            },
            "faculty2": {
                "author_info": profile2["author_info"],
                "stats": profile2["stats"],
                "score": profile2["score"]["score"],
                "grade": profile2["score"]["grade"],
                "publication_count": profile2["metadata"]["publication_count"],
                "recent_publications": profile2["metadata"]["recent_publication_count"]
            },
            "comparison": {
                "score_difference": score_comparison["score_difference"],
                "leader": score_comparison["leader"],
                "differential_percentage": score_comparison["differential_percentage"],
                "metrics_comparison": self._compare_metrics(
                    profile1["stats"],
                    profile2["stats"]
                )
            },
            "ai_summary": None
        }
        
        # Generate AI comparison summary
        if include_ai_summary:
            try:
                data1 = {
                    "author_name": profile1["author_info"]["name"],
                    "stats": profile1["stats"],
                    "score": profile1["score"]["score"]
                }
                data2 = {
                    "author_name": profile2["author_info"]["name"],
                    "stats": profile2["stats"],
                    "score": profile2["score"]["score"]
                }
                
                ai_summary = await self.llm_repo.generate_comparison_summary(data1, data2)
                comparison["ai_summary"] = ai_summary
                
            except GeminiQuotaExceededError:
                logger.warning("Gemini quota exceeded, using basic comparison")
                comparison["ai_summary"] = self._generate_basic_comparison(
                    profile1,
                    profile2,
                    score_comparison
                )
            except Exception as e:
                logger.error(f"AI summary failed: {e}")
                comparison["ai_summary"] = "AI summary unavailable."
        
        logger.info(f"Comparison complete. Leader: {score_comparison['leader']} ({score_comparison['differential_percentage']}% difference)")
        
        return comparison
    
    def _compare_metrics(
        self,
        stats1: Dict[str, Any],
        stats2: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare individual metrics
        
        Returns:
            Dict with comparisons for each metric
        """
        return {
            "h_index": {
                "faculty1": stats1["h_index"],
                "faculty2": stats2["h_index"],
                "difference": stats1["h_index"] - stats2["h_index"],
                "leader": "faculty1" if stats1["h_index"] > stats2["h_index"] else "faculty2" if stats1["h_index"] < stats2["h_index"] else "tie"
            },
            "citations": {
                "faculty1": stats1["citation_count"],
                "faculty2": stats2["citation_count"],
                "difference": stats1["citation_count"] - stats2["citation_count"],
                "leader": "faculty1" if stats1["citation_count"] > stats2["citation_count"] else "faculty2" if stats1["citation_count"] < stats2["citation_count"] else "tie"
            },
            "publications": {
                "faculty1": stats1["document_count"],
                "faculty2": stats2["document_count"],
                "difference": stats1["document_count"] - stats2["document_count"],
                "leader": "faculty1" if stats1["document_count"] > stats2["document_count"] else "faculty2" if stats1["document_count"] < stats2["document_count"] else "tie"
            },
            "coauthors": {
                "faculty1": stats1["coauthor_count"],
                "faculty2": stats2["coauthor_count"],
                "difference": stats1["coauthor_count"] - stats2["coauthor_count"],
                "leader": "faculty1" if stats1["coauthor_count"] > stats2["coauthor_count"] else "faculty2" if stats1["coauthor_count"] < stats2["coauthor_count"] else "tie"
            }
        }
    
    def _generate_basic_comparison(
        self,
        profile1: Dict,
        profile2: Dict,
        score_comparison: Dict
    ) -> str:
        """Generate basic text comparison (fallback when AI unavailable)"""
        
        name1 = profile1["author_info"]["name"]
        name2 = profile2["author_info"]["name"]
        
        diff_pct = score_comparison["differential_percentage"]
        
        # Handle tie vs clear winner
        if score_comparison["leader"] == "tie":
            leader_text = f"Both faculty are tied with equal AutoGenPub+ scores"
        else:
            leader_name = name1 if score_comparison["leader"] == "faculty1" else name2
            leader_text = f"{leader_name} leads with a {diff_pct}% higher AutoGenPub+ score"
        
        return f"""{leader_text}. 
{name1} has {profile1['stats']['h_index']} h-index and {profile1['stats']['citation_count']} citations, 
while {name2} has {profile2['stats']['h_index']} h-index and {profile2['stats']['citation_count']} citations. 
{name1} published {profile1['stats']['document_count']} papers vs {name2}'s {profile2['stats']['document_count']}."""
