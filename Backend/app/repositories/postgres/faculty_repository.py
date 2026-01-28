"""
Faculty Repository - CRUD operations for faculty table
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
from app.core import database as db

logger = logging.getLogger(__name__)


class FacultyRepository:
    """Repository for faculty database operations"""
    
    async def add_faculty(
        self,
        scopus_id: str,
        name: str,
        department: str,
        given_name: Optional[str] = None,
        surname: Optional[str] = None,
        orcid: Optional[str] = None,
        email: Optional[str] = None,
        designation: Optional[str] = None,
        affiliation: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Add a new faculty member
        
        Returns:
            Dict with faculty data
        """
        query = """
            INSERT INTO faculty (
                scopus_id, name, department, given_name, surname,
                orcid, email, designation, affiliation
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (scopus_id) DO UPDATE SET
                name = EXCLUDED.name,
                department = EXCLUDED.department,
                given_name = EXCLUDED.given_name,
                surname = EXCLUDED.surname,
                orcid = EXCLUDED.orcid,
                email = EXCLUDED.email,
                designation = EXCLUDED.designation,
                affiliation = EXCLUDED.affiliation
            RETURNING *
        """
        
        result = await db.fetchone(
            query,
            scopus_id, name, department, given_name, surname,
            orcid, email, designation, affiliation
        )
        
        logger.info(f"Added/updated faculty: {name} ({scopus_id})")
        return dict(result) if result else None
    
    
    async def get_faculty_by_scopus_id(self, scopus_id: str) -> Optional[Dict[str, Any]]:
        """Get faculty by Scopus ID"""
        query = "SELECT * FROM faculty WHERE scopus_id = $1 AND is_active = TRUE"
        result = await db.fetchone(query, scopus_id)
        return dict(result) if result else None
    
    
    async def get_faculty_by_id(self, faculty_id: int) -> Optional[Dict[str, Any]]:
        """Get faculty by database ID"""
        query = "SELECT * FROM faculty WHERE id = $1 AND is_active = TRUE"
        result = await db.fetchone(query, faculty_id)
        return dict(result) if result else None
    
    
    async def get_all_faculty(
        self,
        department: Optional[str] = None,
        active_only: bool = True
    ) -> List[Dict[str, Any]]:
        """Get all faculty, optionally filtered by department"""
        
        if department:
            query = """
                SELECT * FROM faculty 
                WHERE department = $1 AND is_active = $2
                ORDER BY name
            """
            results = await db.fetch(query, department, active_only)
        else:
            query = """
                SELECT * FROM faculty 
                WHERE is_active = $1
                ORDER BY department, name
            """
            results = await db.fetch(query, active_only)
        
        return [dict(r) for r in results]
    
    
    async def update_last_synced(self, scopus_id: str):
        """Update last_synced timestamp"""
        query = """
            UPDATE faculty 
            SET last_synced = NOW()
            WHERE scopus_id = $1
        """
        await db.execute(query, scopus_id)
    
    
    async def delete_faculty(self, scopus_id: str, soft_delete: bool = True):
        """Delete faculty (soft delete by default)"""
        if soft_delete:
            query = "UPDATE faculty SET is_active = FALSE WHERE scopus_id = $1"
        else:
            query = "DELETE FROM faculty WHERE scopus_id = $1"
        
        await db.execute(query, scopus_id)
        logger.info(f"Deleted faculty: {scopus_id} (soft={soft_delete})")
    
    
    async def bulk_add_faculty(self, faculty_list: List[Dict[str, Any]]) -> int:
        """
        Bulk add faculty members
        
        Args:
            faculty_list: List of dicts with faculty data
            
        Returns:
            Number of faculty added
        """
        count = 0
        for faculty in faculty_list:
            try:
                await self.add_faculty(**faculty)
                count += 1
            except Exception as e:
                logger.error(f"Error adding faculty {faculty.get('scopus_id')}: {e}")
        
        logger.info(f"Bulk added {count}/{len(faculty_list)} faculty")
        return count
    
    
    async def get_faculty_count(self, department: Optional[str] = None) -> int:
        """Get count of faculty"""
        if department:
            query = "SELECT COUNT(*) FROM faculty WHERE department = $1 AND is_active = TRUE"
            return await db.fetchval(query, department)
        else:
            query = "SELECT COUNT(*) FROM faculty WHERE is_active = TRUE"
            return await db.fetchval(query)
    
    async def get_faculty_stats(self) -> Dict[str, Any]:
        """
        Get faculty statistics for admin dashboard
        
        Returns:
            Dict with total counts and breakdowns by department
        """
        query = """
        SELECT 
            COUNT(*) as total_faculty,
            COUNT(CASE WHEN department = 'CSE' THEN 1 END) as cse_count,
            COUNT(CASE WHEN department = 'ECE' THEN 1 END) as ece_count,
            COUNT(CASE WHEN department = 'MECH' THEN 1 END) as mech_count,
            COUNT(CASE WHEN is_active = true THEN 1 END) as active_count
        FROM faculty
        """
        
        row = await db.fetchone(query)
        
        return {
            "total_faculty": row['total_faculty'],
            "active_faculty": row['active_count'],
            "by_department": {
                "CSE": row['cse_count'],
                "ECE": row['ece_count'],
                "MECH": row['mech_count']
            }
        }
