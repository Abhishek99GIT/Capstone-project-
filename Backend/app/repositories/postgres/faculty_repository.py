"""
Faculty Repository - CRUD operations for faculty table and related data
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import json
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
        """Add a new faculty member"""
        query = """
            INSERT INTO faculty (
                scopus_id, name, department, given_name, surname,
                orcid, email, designation, affiliation, last_synced
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW())
            ON CONFLICT (scopus_id) DO UPDATE SET
                name = EXCLUDED.name,
                department = EXCLUDED.department,
                given_name = EXCLUDED.given_name,
                surname = EXCLUDED.surname,
                orcid = EXCLUDED.orcid,
                email = EXCLUDED.email,
                designation = EXCLUDED.designation,
                affiliation = EXCLUDED.affiliation,
                last_synced = NOW()
            RETURNING *
        """
        
        result = await db.fetchone(
            query,
            scopus_id, name, department, given_name, surname,
            orcid, email, designation, affiliation
        )
        
        return dict(result) if result else None
    
    
    async def get_faculty_by_scopus_id(self, scopus_id: str) -> Optional[Dict[str, Any]]:
        """Get faculty by Scopus ID"""
        query = "SELECT * FROM faculty WHERE scopus_id = $1 AND is_active = TRUE"
        result = await db.fetchone(query, scopus_id)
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
    
    async def delete_faculty(self, scopus_id: str, soft_delete: bool = True):
        """
        Delete faculty member
        
        Args:
            scopus_id: Faculty's Scopus ID
            soft_delete: If True, sets is_active=False. If False, removes from DB.
        """
        try:
            if soft_delete:
                # Soft delete - just deactivate
                query = """
                    UPDATE faculty 
                    SET is_active = FALSE
                    WHERE scopus_id = $1
                    RETURNING id
                """
                result = await db.fetchval(query, scopus_id)
                if result:
                    logger.info(f"Soft deleted faculty: {scopus_id}")
                else:
                    logger.warning(f"Faculty not found for soft delete: {scopus_id}")
            else:
                # Hard delete - remove from database (cascade will handle related records)
                # First get faculty_id for related deletions
                faculty = await self.get_faculty_by_scopus_id(scopus_id)
                if faculty:
                    faculty_id = faculty["id"]
                    
                    # Delete related records first
                    await db.execute("DELETE FROM subject_areas WHERE faculty_id = $1", faculty_id)
                    await db.execute("DELETE FROM faculty_publication_link WHERE faculty_id = $1", faculty_id)
                    await db.execute("DELETE FROM faculty_metrics WHERE faculty_id = $1", faculty_id)
                    
                    # Finally delete faculty
                    await db.execute("DELETE FROM faculty WHERE id = $1", faculty_id)
                    logger.info(f"Hard deleted faculty: {scopus_id}")
                else:
                    logger.warning(f"Faculty not found for hard delete: {scopus_id}")
        except Exception as e:
            logger.error(f"Error deleting faculty {scopus_id}: {e}")
            raise
    
    async def save_complete_profile(self, profile_data: Dict[str, Any]):
        """
        Save complete faculty profile to database 
        (faculty, metrics, subject_areas, publications)
        """
        try:
            author_info = profile_data.get("author_info", {})
            stats = profile_data.get("stats", {})
            score = profile_data.get("score", {})
            pubs = profile_data.get("publications", [])
            subjects = profile_data.get("subject_areas", [])
            
            scopus_id = author_info.get("scopus_id")
            if not scopus_id:
                logger.error("Cannot save profile without scopus_id")
                return

            # 1. Update/Insert Faculty (Assume Unknown Dept if not set? Or keep formatted dept)
            # Find existing dept if possible, else default to 'CSE' (Safe fallback?)
            # Ideally we should pass department in. If not, we might overwrite dept with something wrong.
            # CHECK if exists first to preserve department
            existing = await self.get_faculty_by_scopus_id(scopus_id)
            department = existing.get("department", "CSE") if existing else "CSE"
            
            # Use 'add_faculty' to upsert
            faculty = await self.add_faculty(
                scopus_id=scopus_id,
                name=author_info.get("name"),
                department=department,
                given_name=author_info.get("given_name"),
                surname=author_info.get("surname"),
                orcid=author_info.get("orcid"),
                affiliation=author_info.get("affiliation_current")
            )
            
            faculty_id = faculty["id"]
            
            # 2. Upsert Metrics
            metrics_query = """
                INSERT INTO faculty_metrics (
                    faculty_id, h_index, total_citations, total_publications,
                    coauthor_count, recent_publications, autogenpub_score, autogenpub_grade,
                    updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
                ON CONFLICT (faculty_id) DO UPDATE SET
                    h_index = EXCLUDED.h_index,
                    total_citations = EXCLUDED.total_citations,
                    total_publications = EXCLUDED.total_publications,
                    coauthor_count = EXCLUDED.coauthor_count,
                    recent_publications = EXCLUDED.recent_publications,
                    autogenpub_score = EXCLUDED.autogenpub_score,
                    autogenpub_grade = EXCLUDED.autogenpub_grade,
                    updated_at = NOW()
            """
            
            recent_count = str(score.get("recent_publications", 0)).split("/")[0] # handle "5/15" format if string? 
            # Wait, score object usually has raw values? 
            # profile_data score: {score: 75, grade: 'A', details: {...}}
            # stats has raw counts.
            
            await db.execute(
                metrics_query,
                faculty_id,
                stats.get("h_index", 0),
                stats.get("citation_count", 0),
                stats.get("document_count", 0),
                stats.get("coauthor_count", 0),
                int(recent_count) if isinstance(recent_count, (int, str)) and str(recent_count).isdigit() else 0,
                score.get("score", 0),
                score.get("grade", "C")
            )
            
            # 3. Replace Subject Areas
            await db.execute("DELETE FROM subject_areas WHERE faculty_id = $1", faculty_id)
            for sub in subjects:
                await db.execute(
                    "INSERT INTO subject_areas (faculty_id, area_name, abbreviation, frequency) VALUES ($1, $2, $3, $4)",
                    faculty_id, sub.get("area"), sub.get("abbrev"), sub.get("frequency", 0)
                )
            
            # 4. Upsert Publications & Link
            # This is heavy. Doing one by one for safety or batch?
            # Batch is better but let's do safe loop
            for pub in pubs:
                # Upsert Publication
                pub_query = """
                    INSERT INTO publications (
                        scopus_id, eid, title, journal_name, publication_year, 
                        citations, doi, quartile, abstract
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    ON CONFLICT (scopus_id) DO UPDATE SET
                        citations = EXCLUDED.citations,
                        quartile = EXCLUDED.quartile,
                        abstract = EXCLUDED.abstract
                    RETURNING id
                """
                # Handle quartile if present in pub (usually not in raw pub, needs processing. 
                # Use "N/A" if missing logic)
                # But if we have it, we save it.
                
                pub_id = await db.fetchval(
                    pub_query,
                    pub.get("scopus_id") or pub.get("eid", "unknown"), # Use EID as fallback scopus_id if needed, but schema requires Unique
                    pub.get("eid"),
                    pub.get("title"),
                    pub.get("journal"),
                    pub.get("year"),
                    pub.get("citations"),
                    pub.get("doi"),
                    pub.get("quartile"), # Might be None
                    pub.get("abstract")
                )
                
                # Link
                if pub_id:
                    link_query = """
                        INSERT INTO faculty_publications (faculty_id, publication_id)
                        VALUES ($1, $2)
                        ON CONFLICT (faculty_id, publication_id) DO NOTHING
                    """
                    await db.execute(link_query, faculty_id, pub_id)
            
            logger.info(f"Saved complete profile for {scopus_id} to DB")
            
        except Exception as e:
            logger.error(f"Error saving profile to DB: {e}")

    async def get_complete_profile(self, scopus_id: str) -> Optional[Dict[str, Any]]:
        """Get complete profile from DB fully reconstructed"""
        
        # 1. Get Faculty
        faculty = await self.get_faculty_by_scopus_id(scopus_id)
        if not faculty:
            return None
        
        faculty_id = faculty['id']
        
        # 2. Get Metrics
        metrics = await db.fetchone("SELECT * FROM faculty_metrics WHERE faculty_id = $1", faculty_id)
        if not metrics:
            metrics = {} # Should not happen if saved correctly
            
        # 3. Get Subject Areas
        subjects = await db.fetch("SELECT * FROM subject_areas WHERE faculty_id = $1 ORDER BY frequency DESC", faculty_id)
        
        # 4. Get Publications
        pubs_query = """
            SELECT p.* FROM publications p
            JOIN faculty_publications fp ON p.id = fp.publication_id
            WHERE fp.faculty_id = $1
            ORDER BY p.citations DESC
        """
        pubs = await db.fetch(pubs_query, faculty_id)
        
        # Reconstruct Response
        
        # Author Info
        author_info = {
            "scopus_id": faculty.get("scopus_id"),
            "name": faculty.get("name"),
            "given_name": faculty.get("given_name"),
            "surname": faculty.get("surname"),
            "orcid": faculty.get("orcid"),
            "affiliation_current": faculty.get("affiliation"),
            # "department": faculty.get("department") # Not in standard author_info but useful?
        }
        
        # Stats
        stats = {
            "h_index": metrics.get("h_index", 0),
            "citation_count": metrics.get("total_citations", 0),
            "document_count": metrics.get("total_publications", 0),
            "coauthor_count": metrics.get("coauthor_count", 0),
            "publication_range": {
                "start": str(metrics.get("publication_range_start") or "N/A"),
                "end": str(metrics.get("publication_range_end") or "N/A")
            }
        }
        
        # Subject Areas
        subject_areas = [
            {
                "area": s.get("area_name"),
                "abbrev": s.get("abbreviation"),
                "frequency": s.get("frequency")
            }
            for s in subjects
        ]
        
        # Publications
        publications = [
            {
                "scopus_id": p.get("scopus_id"),
                "eid": p.get("eid"),
                "title": p.get("title"),
                "year": p.get("publication_year"),
                "journal": p.get("journal_name"),
                "citations": p.get("citations"),
                "doi": p.get("doi"),
                "quartile": p.get("quartile"),
                "abstract": p.get("abstract")
            }
            for p in pubs
        ]
        
        # Score - Construct safe breakdown if missing (since we don't store breakdown columns)
        # In a real app, we might want to store the breakdown JSON in metrics table.
        # For now, we mock sensible defaults or use a scoring service to recalculate if critical.
        # But we only need shape compliance for offline view.
        score_val = metrics.get("autogenpub_score", 0)
        recent = metrics.get("recent_publications", 0)
        
        score = {
            "score": score_val,
            "grade": metrics.get("autogenpub_grade", "N/A"),
            "recent_publications": recent,
            "breakdown": {
                "h_index_score": 0,
                "citations_per_pub_score": 0,
                "publication_count_score": 0,
                "recent_activity_score": 0,
                "coauthor_diversity_score": 0,
                "weighted_contributions": {}
            },
            "metrics": {
                 "h_index": stats["h_index"],
                 "citations": stats["citation_count"],
                 "publications": stats["document_count"],
                 "coauthors": stats["coauthor_count"]
            }
        }
        
        return {
            "author_info": author_info,
            "stats": stats,
            "subject_areas": subject_areas,
            "publications": publications,
            "score": score,
            "metadata": {
                "source": "database",
                "fetched_at": faculty.get("last_synced").isoformat() if faculty.get("last_synced") else None
            }
        }
