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


class FacultyManagementService:
    """Service for managing faculty with auto-fetch from Scopus"""
    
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
