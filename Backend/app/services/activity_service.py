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
        
        # Build date filter based on period
        if period == 'quarter' and quarter:
            # Calculate quarter date range
            quarter_start_month = (quarter - 1) * 3 + 1
            quarter_end_month = quarter * 3
            date_filter = f"""
                AND EXTRACT(YEAR FROM p.publication_date) = {current_year}
                AND EXTRACT(MONTH FROM p.publication_date) >= {quarter_start_month}
                AND EXTRACT(MONTH FROM p.publication_date) <= {quarter_end_month}
            """
        else:
            # Year filter (use publication_year for better data availability)
            date_filter = f"AND p.publication_year = {current_year}"
        
        # Department filter
        dept_filter = f"AND f.department = '{department}'" if department else ""
        
        query = f"""
            SELECT 
                f.scopus_id,
                f.name,
                f.department,
                COUNT(p.id) as publications_count,
                COALESCE(SUM(p.citations), 0) as citations_count,
                ROW_NUMBER() OVER (ORDER BY COUNT(p.id) DESC, SUM(p.citations) DESC) as rank
            FROM faculty f
            LEFT JOIN faculty_publications fp ON f.id = fp.faculty_id
            LEFT JOIN publications p ON fp.publication_id = p.id {date_filter}
            WHERE f.is_active = TRUE {dept_filter}
            GROUP BY f.scopus_id, f.name, f.department
            HAVING COUNT(p.id) > 0
            ORDER BY publications_count DESC, citations_count DESC
            LIMIT $1
        """
        
        try:
            results = await db.fetch(query, limit)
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
        
        query = f"""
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
                AND p.publication_year = {current_year}
            WHERE f.is_active = TRUE
            GROUP BY f.department
            ORDER BY publications_this_year DESC
        """
        
        try:
            results = await db.fetch(query)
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
