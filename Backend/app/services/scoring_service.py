"""
AutoGenPub+ Score Calculator Service
Calculates a composite score based on multiple research metrics
"""

from typing import Dict, Any, Optional
from app.core.logging_config import get_logger

logger = get_logger(__name__)


class ScoringService:
    """
    Service to calculate AutoGenPub+ Score
    
    Score Formula:
    - H-Index contribution: 40%
    - Citations per publication: 20%
    - Publication count: 23%
    - Recent activity (last 3 years): 5%
    - Co-author diversity: 12%
    
    Score range: 0-100
    """
    
    def __init__(self):
        # Weights adjusted per user request
        self.weights = {
            "h_index": 0.40,  # 40% - Most important
            "citations_per_pub": 0.20,  # 20%
            "publication_count": 0.23,  # 23% - Increased significantly
            "recent_activity": 0.05,  # 5% - Decreased significantly
            "coauthor_diversity": 0.12  # 12% - Increased a bit
        }
    
    def calculate_score(
        self,
        h_index: int,
        total_citations: int,
        total_publications: int,
        recent_publications: int,
        total_coauthors: int,
        publication_years: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Calculate AutoGenPub+ score
        
        Args:
            h_index: H-index value
            total_citations: Total citation count
            total_publications: Total publication count
            recent_publications: Publications in last 3 years
            total_coauthors: Total unique co-authors
            publication_years: List of publication years (optional)
        
        Returns:
            Dict with score and breakdown
        """
        
        # Avoid division by zero
        if total_publications == 0:
            logger.warning("No publications found, returning score of 0")
            return {
                "score": 0,
                "breakdown": {},
                "grade": "N/A"
            }
        
        # Component 1: H-Index (normalized to 0-100, max h-index: 8 - typical for faculty)
        h_index_score = min((h_index / 8) * 100, 100)
        
        # Component 2: Citations per publication (max avg: 4 - realistic average)
        citations_per_pub = total_citations / total_publications
        citations_per_pub_score = min((citations_per_pub / 4) * 100, 100)
        
        # Component 3: Publication count (normalized, max: 30 publications)
        pub_count_score = min((total_publications / 30) * 100, 100)
        
        # Component 4: Recent activity (publications in last 3 years)
        recent_ratio = recent_publications / total_publications
        recent_activity_score = min(recent_ratio * 100, 100)
        
        # Component 5: Co-author diversity (normalized, max: 60 co-authors)
        coauthor_score = min((total_coauthors / 60) * 100, 100)
        
        # Calculate weighted score
        total_score = (
            h_index_score * self.weights["h_index"] +
            citations_per_pub_score * self.weights["citations_per_pub"] +
            pub_count_score * self.weights["publication_count"] +
            recent_activity_score * self.weights["recent_activity"] +
            coauthor_score * self.weights["coauthor_diversity"]
        )
        
        # Round to integer
        final_score = round(total_score)
        
        # Determine grade
        grade = self._get_grade(final_score)
        
        breakdown = {
            "h_index_score": round(h_index_score),
            "citations_per_pub_score": round(citations_per_pub_score),
            "publication_count_score": round(pub_count_score),
            "recent_activity_score": round(recent_activity_score),
            "coauthor_diversity_score": round(coauthor_score),
            "weighted_contributions": {
                "h_index": round(h_index_score * self.weights["h_index"]),
                "citations_per_pub": round(citations_per_pub_score * self.weights["citations_per_pub"]),
                "publication_count": round(pub_count_score * self.weights["publication_count"]),
                "recent_activity": round(recent_activity_score * self.weights["recent_activity"]),
                "coauthor_diversity": round(coauthor_score * self.weights["coauthor_diversity"])
            }
        }
        
        logger.info(f"Calculated score: {final_score}/100 (Grade: {grade})")
        
        # Determine category based on grade
        category = self._get_category(grade)
        
        return {
            "score": final_score,
            "grade": grade,
            "category": category,
            "breakdown": breakdown,
            "metrics": {
                "h_index": h_index,
                "total_citations": total_citations,
                "total_publications": total_publications,
                "citations_per_publication": round(citations_per_pub, 2),
                "recent_publications": recent_publications,
                "total_coauthors": total_coauthors
            }
        }
    
    def _get_category(self, grade: str) -> str:
        """Get research category based on grade"""
        if grade in ["A+", "A"]:
            return "Exceptional Researcher"
        elif grade in ["A-", "B+"]:
            return "Outstanding Researcher"
        elif grade in ["B", "B-"]:
            return "Established Researcher"
        elif grade in ["C+", "C"]:
            return "Emerging Researcher"
        else:
            return "Early Career Researcher"
    
    def _get_grade(self, score: int) -> str:
        """
        Convert score to letter grade
        
        Args:
            score: Score (0-100)
        
        Returns:
            Grade letter (A+, A, B+, B, C+, C, D, F)
        """
        # Adjusted for more generous grading
        if score >= 85:
            return "A+"
        elif score >= 75:
            return "A"
        elif score >= 65:
            return "A-"
        elif score >= 55:
            return "B+"
        elif score >= 50:
            return "B"
        elif score >= 45:
            return "B-"
        elif score >= 40:
            return "C+"
        elif score >= 35:
            return "C"
        elif score >= 30:
            return "C-"
        elif score >= 25:
            return "D"
        else:
            return "F"
    
    def compare_scores(
        self,
        score1: Dict[str, Any],
        score2: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare two faculty scores
        
        Returns:
            Comparison dict with differential and leader
        """
        diff = score1["score"] - score2["score"]
        
        # Calculate relative percentage difference
        # Use average of both scores as baseline to avoid division by zero
        avg_score = (score1["score"] + score2["score"]) / 2
        if avg_score > 0:
            differential_pct = round(abs(diff / avg_score) * 100, 1)
        else:
            differential_pct = 0.0
        
        return {
            "score_difference": diff,
            "leader": "faculty1" if diff > 0 else "faculty2" if diff < 0 else "tie",
            "differential_percentage": differential_pct,
            "comparison_breakdown": {
                component: score1["breakdown"][component] - score2["breakdown"][component]
                for component in score1["breakdown"]
                if isinstance(score1["breakdown"][component], (int, float))
            }
        }
