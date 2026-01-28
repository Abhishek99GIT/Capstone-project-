"""
Department Metrics Service
Calculate and aggregate department-level metrics
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from app.core import database as db

logger = logging.getLogger(__name__)


class DepartmentService:
    """Service for calculating department-level metrics and rankings"""
    
    async def get_department_metrics(self, department: str) -> Dict[str, Any]:
        """
        Get aggregated metrics for a department
        
        Returns:
            Dict with department stats, faculty count, avg metrics, etc.
        """
        # Get faculty count
        faculty_count = await db.fetchval(
            "SELECT COUNT(*) FROM faculty WHERE department = $1 AND is_active = TRUE",
            department
        )
        
        if faculty_count == 0:
            return {
                'department': department,
                'total_faculty': 0,
                'metrics': {}
            }
        
        # Get aggregated metrics
        query = """
            SELECT 
                COUNT(f.id) as total_faculty,
                ROUND(AVG(fm.h_index), 2) as avg_h_index,
                ROUND(AVG(fm.autogenpub_score), 2) as avg_score,
                SUM(fm.total_publications) as total_publications,
                SUM(fm.total_citations) as total_citations,
                SUM(fm.q1_count) as q1_publications,
                SUM(fm.q2_count) as q2_publications,
                SUM(fm.q3_count) as q3_publications,
                SUM(fm.q4_count) as q4_publications,
                SUM(fm.recent_publications) as recent_publications
            FROM faculty f
            LEFT JOIN faculty_metrics fm ON f.id = fm.faculty_id
            WHERE f.department = $1 AND f.is_active = TRUE
        """
        
        result = await db.fetchone(query, department)
        
        metrics = {
            'department': department,
            'total_faculty': int(result['total_faculty'] or 0),
            'avg_h_index': float(result['avg_h_index'] or 0),
            'avg_autogenpub_score': float(result['avg_score'] or 0),
            'total_publications': int(result['total_publications'] or 0),
            'total_citations': int(result['total_citations'] or 0),
            'q1_publications': int(result['q1_publications'] or 0),
            'q2_publications': int(result['q2_publications'] or 0),
            'q3_publications': int(result['q3_publications'] or 0),
            'q4_publications': int(result['q4_publications'] or 0),
            'recent_publications': int(result['recent_publications'] or 0),
            'quartile_distribution': self._calculate_quartile_distribution(result),
            'updated_at': datetime.now()
        }
        
        # Update department_stats table
        await self._update_department_stats(metrics)
        
        return metrics
    
    
    def _calculate_quartile_distribution(self, result: Dict) -> Dict[str, Any]:
        """Calculate quartile distribution percentages"""
        total = (
            (result['q1_publications'] or 0) +
            (result['q2_publications'] or 0) +
            (result['q3_publications'] or 0) +
            (result['q4_publications'] or 0)
        )
        
        if total == 0:
            return {'Q1': 0, 'Q2': 0, 'Q3': 0, 'Q4': 0}
        
        return {
            'Q1': round((result['q1_publications'] or 0) / total * 100, 1),
            'Q2': round((result['q2_publications'] or 0) / total * 100, 1),
            'Q3': round((result['q3_publications'] or 0) / total * 100, 1),
            'Q4': round((result['q4_publications'] or 0) / total * 100, 1)
        }
    
    
    async def _update_department_stats(self, metrics: Dict[str, Any]):
        """Update department_stats table with latest metrics"""
        query = """
            INSERT INTO department_stats (
                department, total_faculty, avg_h_index, avg_autogenpub_score,
                total_publications, total_citations, q1_publications,
                q2_publications, q3_publications, q4_publications,
                recent_publications, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, NOW())
            ON CONFLICT (department) DO UPDATE SET
                total_faculty = EXCLUDED.total_faculty,
                avg_h_index = EXCLUDED.avg_h_index,
                avg_autogenpub_score = EXCLUDED.avg_autogenpub_score,
                total_publications = EXCLUDED.total_publications,
                total_citations = EXCLUDED.total_citations,
                q1_publications = EXCLUDED.q1_publications,
                q2_publications = EXCLUDED.q2_publications,
                q3_publications = EXCLUDED.q3_publications,
                q4_publications = EXCLUDED.q4_publications,
                recent_publications = EXCLUDED.recent_publications,
                updated_at = NOW()
        """
        
        await db.execute(
            query,
            metrics['department'],
            metrics['total_faculty'],
            metrics['avg_h_index'],
            metrics['avg_autogenpub_score'],
            metrics['total_publications'],
            metrics['total_citations'],
            metrics['q1_publications'],
            metrics['q2_publications'],
            metrics['q3_publications'],
            metrics['q4_publications'],
            metrics['recent_publications']
        )
    
    
    async def get_department_rankings(
        self,
        department: str,
        sort_by: str = 'h_index',
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get faculty rankings within a department
        
        Args:
            department: Department code (CSE, ECE, MECH)
            sort_by: Metric to sort by (h_index, autogenpub_score, recent_publications)
            limit: Max number of results
        """
        # Validate sort_by
        valid_sorts = {
            'h_index': 'fm.h_index',
            'autogenpub_score': 'fm.autogenpub_score',
            'score': 'fm.autogenpub_score',
            'recent_publications': 'fm.recent_publications',
            'recent_activity': 'fm.recent_publications',
            'total_publications': 'fm.total_publications',
            'total_citations': 'fm.total_citations'
        }
        
        sort_column = valid_sorts.get(sort_by, 'fm.h_index')
        
        query = f"""
            SELECT 
                f.id,
                f.scopus_id,
                f.name,
                f.designation,
                COALESCE(fm.h_index, 0) as h_index,
                COALESCE(fm.total_citations, 0) as total_citations,
                COALESCE(fm.total_publications, 0) as total_publications,
                COALESCE(fm.autogenpub_score, 0) as autogenpub_score,
                fm.autogenpub_grade,
                COALESCE(fm.recent_publications, 0) as recent_publications,
                COALESCE(fm.q1_count, 0) as q1_count,
                COALESCE(fm.q2_count, 0) as q2_count,
                COALESCE(fm.q3_count, 0) as q3_count,
                COALESCE(fm.q4_count, 0) as q4_count,
                ROW_NUMBER() OVER (ORDER BY COALESCE({sort_column}, 0) DESC) as rank
            FROM faculty f
            LEFT JOIN faculty_metrics fm ON f.id = fm.faculty_id
            WHERE f.department = $1 AND f.is_active = TRUE
            ORDER BY COALESCE({sort_column}, 0) DESC
            LIMIT $2
        """
        
        results = await db.fetch(query, department, limit)
        return [dict(r) for r in results]
    
    
    async def get_top_performers(
        self,
        department: Optional[str] = None,
        metric: str = 'h_index',
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get top performing faculty across institution or within department
        
        Args:
            department: Optional department filter
            metric: Metric to rank by
            limit: Number of results
        """
        valid_metrics = {
            'h_index': 'fm.h_index',
            'score': 'fm.autogenpub_score',
            'recent': 'fm.recent_publications',
            'citations': 'fm.total_citations'
        }
        
        sort_column = valid_metrics.get(metric, 'fm.h_index')
        
        if department:
            where_clause = "WHERE f.department = $1 AND f.is_active = TRUE"
            results = await db.fetch(f"""
                SELECT 
                    f.scopus_id, f.name, f.department, f.designation,
                    fm.h_index, fm.total_citations, fm.autogenpub_score,
                    fm.recent_publications, fm.q1_count
                FROM faculty f
                JOIN faculty_metrics fm ON f.id = fm.faculty_id
                {where_clause}
                ORDER BY {sort_column} DESC
                LIMIT $2
            """, department, limit)
        else:
            results = await db.fetch(f"""
                SELECT 
                    f.scopus_id, f.name, f.department, f.designation,
                    fm.h_index, fm.total_citations, fm.autogenpub_score,
                    fm.recent_publications, fm.q1_count
                FROM faculty f
                JOIN faculty_metrics fm ON f.id = fm.faculty_id
                WHERE f.is_active = TRUE
                ORDER BY {sort_column} DESC
                LIMIT $1
            """, limit)
        
        return [dict(r) for r in results]
    
    
    async def get_all_departments_comparison(self) -> List[Dict[str, Any]]:
        """Get comparison metrics for all departments"""
        departments = ['CSE', 'ECE', 'MECH']
        
        comparison = []
        for dept in departments:
            metrics = await self.get_department_metrics(dept)
            comparison.append(metrics)
        
        # Sort by average score
        comparison.sort(key=lambda x: x.get('avg_autogenpub_score', 0), reverse=True)
        
        return comparison
    
    
    async def get_recent_publications_feed(
        self,
        department: str,
        days: int = 90,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get recent publications from department faculty
        
        Args:
            department: Department code
            days: Look back period in days
            limit: Max results
        """
        query = """
            SELECT 
                p.title,
                p.journal_name,
                p.publication_year,
                p.quartile,
                p.citations,
                f.name as faculty_name,
                f.scopus_id
            FROM publications p
            JOIN faculty_publications fp ON p.id = fp.publication_id
            JOIN faculty f ON fp.faculty_id = f.id
            WHERE f.department = $1 
                AND f.is_active = TRUE
                AND p.publication_date >= CURRENT_DATE - INTERVAL '%s days'
            ORDER BY p.publication_date DESC
            LIMIT $2
        """
        
        results = await db.fetch(query.replace('%s', str(days)), department, limit)
        return [dict(r) for r in results]
