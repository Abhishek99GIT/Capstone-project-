"""
Faculty Management Service - Auto-fetch from Scopus
Minimal input required: Scopus ID + Department
"""

from typing import Dict, Any, Optional, List
import logging
from app.repositories.scopus.author_repository import ScopusAuthorRepository
from app.repositories.postgres.faculty_repository import FacultyRepository
from app.core.exceptions import AuthorNotFoundError

logger = logging.getLogger(__name__)


import datetime
import time
from app.core import database as db
from app.services.scoring_service import ScoringService
from app.services.quartile_service import QuartileService

class FacultyManagementService:
    """Service for managing faculty with auto-fetch from Scopus"""
    
    async def sync_faculty_data(self, scopus_id: str) -> Dict[str, Any]:
        """
        Full sync of faculty data (Publications, Quartiles, Score, Metrics)
        """
        start_time = time.time()
        
        # Check if faculty exists in DB
        faculty = await self.faculty_repo.get_faculty_by_scopus_id(scopus_id)
        if not faculty:
            raise AuthorNotFoundError(f"Faculty {scopus_id} not found in database")
        
        fac_id = faculty['id']
        
        # Initialize services locally to avoid circular deps if possible, or use DI
        from app.services.author_service import AuthorService
        author_service = AuthorService()
        quartile_service = QuartileService()
        scoring_service = ScoringService()
        
        # Step 1: Fetch publications (uses rate limiter internally)
        logger.info(f"[SYNC] Fetching publications for {scopus_id}...")
        raw_pubs = await author_service.search_repo.get_all_author_publications(scopus_id)
        
        # Step 2: Save publications to DB
        logger.info(f"[SYNC] Saving {len(raw_pubs)} publications...")
        saved_count = 0
        
        for pub in raw_pubs:
            scopus_pub_id = pub.get("dc:identifier", "").replace("SCOPUS_ID:", "")
            title = pub.get("dc:title", "N/A")
            journal = pub.get("prism:publicationName", "N/A")
            doi = pub.get("prism:doi")
            issn = pub.get("prism:issn")
            e_issn = pub.get("prism:eIssn")
            date_str = pub.get("prism:coverDate", "")
            year = int(date_str[:4]) if date_str else None
            citations = int(pub.get("citedby-count", 0) or 0)
            
            pub_date = None
            if date_str:
                try:
                    pub_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                except ValueError:
                    pass
            
            pub_query = """
                INSERT INTO publications (
                    scopus_id, title, journal_name, doi, issn, e_issn, 
                    publication_date, publication_year, citations, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW())
                ON CONFLICT (scopus_id) DO UPDATE SET
                    citations = EXCLUDED.citations,
                    updated_at = NOW()
                RETURNING id
            """
            pub_db_id = await db.fetchval(
                pub_query, 
                scopus_pub_id, title, journal, doi, issn, e_issn, 
                pub_date, year, citations
            )
            
            # Link to Faculty
            await db.execute("""
                INSERT INTO faculty_publications (faculty_id, publication_id)
                VALUES ($1, $2)
                ON CONFLICT DO NOTHING
            """, fac_id, pub_db_id)
            saved_count += 1
        
        # Step 3: Update quartiles
        logger.info(f"[SYNC] Classifying quartiles...")
        await quartile_service.update_publication_quartiles(scopus_id)
        
        # Step 4: Aggregate metrics
        logger.info(f"[SYNC] Aggregating metrics...")
        metrics = await db.fetchone("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN quartile = 'Q1' THEN 1 ELSE 0 END) as q1,
                SUM(CASE WHEN quartile = 'Q2' THEN 1 ELSE 0 END) as q2,
                SUM(CASE WHEN quartile = 'Q3' THEN 1 ELSE 0 END) as q3,
                SUM(CASE WHEN quartile = 'Q4' THEN 1 ELSE 0 END) as q4,
                SUM(citations) as citations
            FROM publications p
            JOIN faculty_publications fp ON p.id = fp.publication_id
            WHERE fp.faculty_id = $1
        """, fac_id)
        
        # Calculate H-index
        all_cites = await db.fetch("""
            SELECT p.citations FROM publications p
            JOIN faculty_publications fp ON p.id = fp.publication_id
            WHERE fp.faculty_id = $1
            ORDER BY p.citations DESC
        """, fac_id)
        
        h_index = 0
        for i, row in enumerate(all_cites):
            if row['citations'] >= i + 1:
                h_index = i + 1
            else:
                break
        
        # Calculate score
        score_data = scoring_service.calculate_score(
            h_index=h_index,
            total_citations=metrics['citations'] or 0,
            total_publications=metrics['total'] or 0,
            recent_publications=0,
            total_coauthors=0
        )
        
        # Step 5: Update faculty_metrics
        # Check if metrics row exists
        existing_metrics = await db.fetchval("SELECT id FROM faculty_metrics WHERE faculty_id = $1", fac_id)
        
        if existing_metrics:
            await db.execute("""
                UPDATE faculty_metrics SET
                    h_index = $1,
                    total_citations = $2,
                    total_publications = $3,
                    q1_count = $4,
                    q2_count = $5,
                    q3_count = $6,
                    q4_count = $7,
                    autogenpub_score = $8,
                    autogenpub_grade = $9,
                    updated_at = NOW()
                WHERE faculty_id = $10
            """, h_index, metrics['citations'] or 0, metrics['total'] or 0,
                metrics['q1'] or 0, metrics['q2'] or 0, metrics['q3'] or 0, metrics['q4'] or 0,
                score_data['score'], score_data['grade'], fac_id)
        else:
            await db.execute("""
                INSERT INTO faculty_metrics (
                    faculty_id, h_index, total_citations, total_publications,
                    q1_count, q2_count, q3_count, q4_count,
                    autogenpub_score, autogenpub_grade, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, NOW())
            """, fac_id, h_index, metrics['citations'] or 0, metrics['total'] or 0,
                metrics['q1'] or 0, metrics['q2'] or 0, metrics['q3'] or 0, metrics['q4'] or 0,
                score_data['score'], score_data['grade'])
        
        # Update last_synced on faculty table
        await db.execute("""
            UPDATE faculty SET last_synced = NOW() WHERE id = $1
        """, fac_id)
        
        elapsed = time.time() - start_time
        
        return {
            "status": "success",
            "scopus_id": scopus_id,
            "name": faculty['name'],
            "publications_synced": saved_count,
            "quartiles": {
                "q1": metrics['q1'] or 0,
                "q2": metrics['q2'] or 0,
                "q3": metrics['q3'] or 0,
                "q4": metrics['q4'] or 0
            },
            "score": score_data['score'],
            "grade": score_data['grade'],
            "processing_time_seconds": round(elapsed, 2)
        }

    def __init__(self):
        self.scopus_repo = ScopusAuthorRepository()
        self.faculty_repo = FacultyRepository()
    
    
    async def fetch_and_add_faculty(
        self,
        scopus_id: str,
        department: str
    ) -> Dict[str, Any]:
        """
        Fetch faculty data from Scopus and add to database
        
        Args:
            scopus_id: Scopus Author ID
            department: Department (CSE, ECE, MECH)
            
        Returns:
            Complete faculty record with all auto-fetched data
            
        Raises:
            AuthorNotFoundError: If Scopus ID is invalid
        """
        logger.info(f"Auto-fetching faculty data for {scopus_id}")
        
        try:
            # Fetch complete author data from Scopus
            author_data = await self.scopus_repo.get_author_by_id(scopus_id, view="ENHANCED")
            
            if not author_data:
                raise AuthorNotFoundError(
                    f"Scopus ID {scopus_id} not found",
                    {"scopus_id": scopus_id}
                )
            
            # Extract core profile data
            profile = author_data.get("author-profile", {})
            preferred_name = profile.get("preferred-name", {})
            
            # Extract name
            name = f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip()
            if not name:
                # Fallback to indexed name
                name = author_data.get("coredata", {}).get("dc:author", [{}])[0].get("$", "Unknown")
            
            # Extract affiliation - nested in author-profile > affiliation-current > affiliation > ip-doc > afdispname
            affiliation_current = profile.get("affiliation-current", {})
            affiliation = "Unknown"
            if isinstance(affiliation_current, dict):
                affil_obj = affiliation_current.get("affiliation", {})
                if isinstance(affil_obj, dict):
                    ip_doc = affil_obj.get("ip-doc", {})
                    affiliation = ip_doc.get("afdispname", "Unknown")
            
            # Extract ORCID if available
            orcid = author_data.get("coredata", {}).get("orcid")
            
            # Add faculty to database with auto-fetched data
            faculty_record = await self.faculty_repo.add_faculty(
                scopus_id=scopus_id,
                name=name,
                department=department.upper(),
                given_name=preferred_name.get('given-name'),
                surname=preferred_name.get('surname'),
                orcid=orcid,
                affiliation=affiliation
            )
            
            logger.info(f"Successfully added faculty: {name} ({scopus_id}) to {department}")
            
            return faculty_record
            
        except AuthorNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error fetching/adding faculty {scopus_id}: {e}")
            raise
    
    
    async def preview_faculty(self, scopus_id: str) -> Dict[str, Any]:
        """
        Preview what data will be fetched from Scopus before adding
        
        Args:
            scopus_id: Scopus Author ID
            
        Returns:
            Preview of faculty data from Scopus
        """
        try:
            author_data = await self.scopus_repo.get_author_by_id(scopus_id, view="ENHANCED")
            
            if not author_data:
                raise AuthorNotFoundError(
                    f"Scopus ID {scopus_id} not found",
                    {"scopus_id": scopus_id}
                )
            
            # Extract preview data
            profile = author_data.get("author-profile", {})
            preferred_name = profile.get("preferred-name", {})
            coredata = author_data.get("coredata", {})
            
            name = f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip()
            
            # Get affiliation - nested in author-profile > affiliation-current > affiliation > ip-doc > afdispname
            affiliation = "Unknown"
            affiliation_current = profile.get("affiliation-current", {})
            if isinstance(affiliation_current, dict):
                affil_obj = affiliation_current.get("affiliation", {})
                if isinstance(affil_obj, dict):
                    ip_doc = affil_obj.get("ip-doc", {})
                    affiliation = ip_doc.get("afdispname", "Unknown")
            
            # Get h-index from ROOT level (not in coredata or profile!)
            h_index_str = author_data.get("h-index", "0")
            h_index = int(h_index_str) if h_index_str and str(h_index_str).isdigit() else 0
            
            # Get document count
            doc_count_str = coredata.get("document-count", "0")
            doc_count = int(doc_count_str) if doc_count_str and str(doc_count_str).isdigit() else 0
            
            # Get citation count
            citation_count_str = coredata.get("citation-count", "0")
            citation_count = int(citation_count_str) if citation_count_str and str(citation_count_str).isdigit() else 0
            
            return {
                "scopus_id": scopus_id,
                "name": name,
                "given_name": preferred_name.get('given-name'),
                "surname": preferred_name.get('surname'),
                "affiliation": affiliation,
                "orcid": coredata.get("orcid"),
                "h_index": h_index,
                "document_count": doc_count,
                "citation_count": citation_count,
                "preview": True
            }
            
        except AuthorNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error previewing faculty {scopus_id}: {e}")
            raise
    
    
    async def bulk_add_faculty(
        self,
        faculty_list: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """
        Bulk add faculty with auto-fetch from Scopus
        
        Args:
            faculty_list: List of dicts with 'scopus_id' and 'department'
            
        Returns:
            Summary of bulk operation with success/failure counts
        """
        results = {
            "total": len(faculty_list),
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for item in faculty_list:
            scopus_id = item.get("scopus_id")
            department = item.get("department")
            
            if not scopus_id or not department:
                results["failed"] += 1
                results["errors"].append({
                    "scopus_id": scopus_id,
                    "error": "Missing scopus_id or department"
                })
                continue
            
            try:
                await self.fetch_and_add_faculty(scopus_id, department)
                results["success"] += 1
                
            except AuthorNotFoundError as e:
                results["failed"] += 1
                results["errors"].append({
                    "scopus_id": scopus_id,
                    "error": f"Scopus ID not found: {str(e)}"
                })
                logger.warning(f"Failed to add {scopus_id}: Not found in Scopus")
                
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "scopus_id": scopus_id,
                    "error": str(e)
                })
                logger.error(f"Failed to add {scopus_id}: {e}")
        
        logger.info(f"Bulk add complete: {results['success']}/{results['total']} successful")
        
        return results
