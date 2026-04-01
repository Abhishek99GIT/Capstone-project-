"""
Activity Service
Compute faculty and department rankings based on recent publication activity
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from app.core import database as db

logger = logging.getLogger(__name__)


class ActivityService:
    """Service for computing time-based activity rankings"""
    
    async def get_activity_rankings(
        self,
        period: str = 'year',
        year: Optional[int] = None,
        quarter: Optional[int] = None,
        department: Optional[str] = None,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Get faculty rankings based on publication activity for a given period.
        
        Args:
            period: 'year' or 'quarter'
            year: Target year (defaults to current year)
            quarter: Quarter number 1-4 (required if period='quarter')
            department: Optional department filter
            limit: Maximum results
            
        Returns:
            Dict with rankings and metadata
        """
        current_year = year or datetime.now().year

        # Build parameterized query dynamically
        # Base params: always have current_year and limit
        # Department is optional — added as an extra param if present
        if department:
            dept_clause = "AND f.department = $2"
            limit_placeholder = "$3"
            base_params: list = [current_year, department, limit]
        else:
            dept_clause = ""
            limit_placeholder = "$2"
            base_params = [current_year, limit]

        # Quarter period: filter by both year and month range using parameterized values
        if period == 'quarter' and quarter:
            quarter_start_month = (quarter - 1) * 3 + 1
            quarter_end_month = quarter * 3

            if department:
                # params: $1=year, $2=department, $3=q_start, $4=q_end, $5=limit
                query = f"""
                    SELECT
                        f.scopus_id,
                        f.name,
                        f.department,
                        COUNT(p.id) as publications_count,
                        COALESCE(SUM(p.citations), 0) as citations_count,
                        ROW_NUMBER() OVER (
                            ORDER BY COUNT(p.id) DESC, COALESCE(SUM(p.citations), 0) DESC
                        ) as rank
                    FROM faculty f
                    LEFT JOIN faculty_publications fp ON f.id = fp.faculty_id
                    LEFT JOIN publications p ON fp.publication_id = p.id
                        AND EXTRACT(YEAR FROM p.publication_date) = $1
                        AND EXTRACT(MONTH FROM p.publication_date) >= $3
                        AND EXTRACT(MONTH FROM p.publication_date) <= $4
                    WHERE f.is_active = TRUE AND f.department = $2
                    GROUP BY f.scopus_id, f.name, f.department
                    HAVING COUNT(p.id) > 0
                    ORDER BY publications_count DESC, citations_count DESC
                    LIMIT $5
                """
                params = [current_year, department, quarter_start_month, quarter_end_month, limit]
            else:
                # params: $1=year, $2=q_start, $3=q_end, $4=limit
                query = """
                    SELECT
                        f.scopus_id,
                        f.name,
                        f.department,
                        COUNT(p.id) as publications_count,
                        COALESCE(SUM(p.citations), 0) as citations_count,
                        ROW_NUMBER() OVER (
                            ORDER BY COUNT(p.id) DESC, COALESCE(SUM(p.citations), 0) DESC
                        ) as rank
                    FROM faculty f
                    LEFT JOIN faculty_publications fp ON f.id = fp.faculty_id
                    LEFT JOIN publications p ON fp.publication_id = p.id
                        AND EXTRACT(YEAR FROM p.publication_date) = $1
                        AND EXTRACT(MONTH FROM p.publication_date) >= $2
                        AND EXTRACT(MONTH FROM p.publication_date) <= $3
                    WHERE f.is_active = TRUE
                    GROUP BY f.scopus_id, f.name, f.department
                    HAVING COUNT(p.id) > 0
                    ORDER BY publications_count DESC, citations_count DESC
                    LIMIT $4
                """
                params = [current_year, quarter_start_month, quarter_end_month, limit]
        else:
            # Year period
            query = f"""
                SELECT
                    f.scopus_id,
                    f.name,
                    f.department,
                    COUNT(p.id) as publications_count,
                    COALESCE(SUM(p.citations), 0) as citations_count,
                    ROW_NUMBER() OVER (
                        ORDER BY COUNT(p.id) DESC, COALESCE(SUM(p.citations), 0) DESC
                    ) as rank
                FROM faculty f
                LEFT JOIN faculty_publications fp ON f.id = fp.faculty_id
                LEFT JOIN publications p ON fp.publication_id = p.id
                    AND p.publication_year = $1
                WHERE f.is_active = TRUE {dept_clause}
                GROUP BY f.scopus_id, f.name, f.department
                HAVING COUNT(p.id) > 0
                ORDER BY publications_count DESC, citations_count DESC
                LIMIT {limit_placeholder}
            """
            params = base_params

        try:
            results = await db.fetch(query, *params)
            rankings = [
                {
                    "rank": int(r['rank']),
                    "scopus_id": r['scopus_id'],
                    "name": r['name'],
                    "department": r['department'],
                    "publications_count": int(r['publications_count']),
                    "citations_count": int(r['citations_count'])
                }
                for r in results
            ]
            
            return {
                "period": period,
                "year": current_year,
                "quarter": quarter if period == 'quarter' else None,
                "department": department,
                "rankings": rankings,
                "total_count": len(rankings)
            }
        except Exception as e:
            logger.error(f"Error fetching activity rankings: {e}")
            raise
    
    
    async def get_department_activity_comparison(
        self,
        year: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Compare departments by publication activity for a given year.
        
        Args:
            year: Target year (defaults to current year)
            
        Returns:
            Dict with department activity comparison
        """
        current_year = year or datetime.now().year
        
        # Fully parameterized — year as $1
        query = """
            SELECT
                f.department,
                COUNT(DISTINCT f.id) as faculty_count,
                COUNT(p.id) as publications_this_year,
                ROUND(
                    COUNT(p.id)::DECIMAL / NULLIF(COUNT(DISTINCT f.id), 0),
                    2
                ) as avg_per_faculty
            FROM faculty f
            LEFT JOIN faculty_publications fp ON f.id = fp.faculty_id
            LEFT JOIN publications p ON fp.publication_id = p.id
                AND p.publication_year = $1
            WHERE f.is_active = TRUE
            GROUP BY f.department
            ORDER BY publications_this_year DESC
        """
        
        try:
            results = await db.fetch(query, current_year)
            departments = []
            
            for idx, r in enumerate(results, 1):
                departments.append({
                    "department": r['department'],
                    "faculty_count": int(r['faculty_count']),
                    "publications_this_year": int(r['publications_this_year']),
                    "avg_per_faculty": float(r['avg_per_faculty'] or 0),
                    "rank": idx
                })
            
            return {
                "year": current_year,
                "departments": departments,
                "total_departments": len(departments)
            }
        except Exception as e:
            logger.error(f"Error fetching department activity comparison: {e}")
            raise
    
    
    async def get_faculty_timeline(
        self,
        scopus_id: str
    ) -> Dict[str, Any]:
        """
        Get publication timeline for a specific faculty member.
        
        Args:
            scopus_id: Faculty Scopus ID
            
        Returns:
            Dict with yearly publication breakdown
        """
        # Already fully parameterized — no changes needed
        query = """
            SELECT
                p.publication_year as year,
                COUNT(p.id) as count,
                COALESCE(SUM(p.citations), 0) as citations
            FROM faculty f
            JOIN faculty_publications fp ON f.id = fp.faculty_id
            JOIN publications p ON fp.publication_id = p.id
            WHERE f.scopus_id = $1
                AND p.publication_year IS NOT NULL
            GROUP BY p.publication_year
            ORDER BY p.publication_year DESC
        """
        
        try:
            results = await db.fetch(query, scopus_id)
            yearly_breakdown = [
                {
                    "year": int(r['year']),
                    "count": int(r['count']),
                    "citations": int(r['citations'])
                }
                for r in results
            ]
            
            # Find most productive year
            most_productive = max(yearly_breakdown, key=lambda x: x['count']) if yearly_breakdown else None
            
            return {
                "scopus_id": scopus_id,
                "yearly_breakdown": yearly_breakdown,
                "total_years": len(yearly_breakdown),
                "most_productive_year": most_productive['year'] if most_productive else None
            }
        except Exception as e:
            logger.error(f"Error fetching faculty timeline: {e}")
            raise
