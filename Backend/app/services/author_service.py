"""
Author Service
Aggregates author profile data from multiple sources
"""

import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime

from app.repositories.scopus.author_repository import ScopusAuthorRepository
from app.repositories.scopus.search_repository import ScopusSearchRepository
from app.repositories.scopus.abstract_repository import ScopusAbstractRepository
from app.services.scoring_service import ScoringService
from app.services.quartile_service import QuartileService
from app.core.logging_config import get_logger
from app.core.exceptions import AuthorNotFoundError

logger = get_logger(__name__)


class AuthorService:
    """
    Service for aggregating author profile data
    Orchestrates multiple repositories to build complete profile
    """
    
    def __init__(
        self,
        author_repo: Optional[ScopusAuthorRepository] = None,
        search_repo: Optional[ScopusSearchRepository] = None,
        abstract_repo: Optional[ScopusAbstractRepository] = None,
        scoring_service: Optional[ScoringService] = None,
        quartile_service: Optional[QuartileService] = None
    ):
        self.author_repo = author_repo or ScopusAuthorRepository()
        self.search_repo = search_repo or ScopusSearchRepository()
        self.abstract_repo = abstract_repo or ScopusAbstractRepository()
        self.scoring_service = scoring_service or ScoringService()
        self.quartile_service = quartile_service or QuartileService()
    
    async def get_author_profile(
        self,
        scopus_id: str,
        include_abstracts: bool = True
    ) -> Dict[str, Any]:
        """
        Get complete author profile with publications
        
        Args:
            scopus_id: Scopus author ID
            include_abstracts: Whether to fetch abstracts for top publications
        
        Returns:
            Complete profile dict
        
        Raises:
            AuthorNotFoundError: Author not found
        """
        
        logger.info(f"Fetching profile for author {scopus_id}")
        
        # Fetch author data and publications concurrently
        author_task = self.author_repo.get_author_by_id(scopus_id)
        publications_task = self.search_repo.get_all_author_publications(scopus_id)
        
        author_data, publications = await asyncio.gather(
            author_task,
            publications_task,
            return_exceptions=True
        )
        
        # Handle errors
        if isinstance(author_data, Exception):
            logger.error(f"Error fetching author data: {author_data}")
            raise AuthorNotFoundError(f"Author {scopus_id} not found")
        
        if isinstance(publications, Exception):
            logger.warning(f"Error fetching publications: {publications}")
            publications = []
        
        if not author_data:
            raise AuthorNotFoundError(f"Author {scopus_id} not found")
        
        # Extract author info
        coredata = author_data.get("coredata", {})
        profile = author_data.get("author-profile", {})
        preferred_name = profile.get("preferred-name", {})
        
        author_info = {
            "scopus_id": scopus_id,
            "name": f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip(),
            "given_name": preferred_name.get('given-name', 'N/A'),
            "surname": preferred_name.get('surname', 'N/A'),
            "orcid": coredata.get("orcid", None),
            "affiliation_current": profile.get("affiliation-current", {}).get("affiliation", {}).get("ip-doc", {}).get("afdispname", "N/A")
        }
        
        # Extract stats
        # ✅ FIX: h-index and coauthor-count are at ROOT level in ENHANCED view
        h_index = 0
        if "h-index" in author_data:
            try:
                h_index = int(author_data.get("h-index", 0) or 0)
            except (ValueError, TypeError):
                h_index = 0
        elif "h-index" in profile:
            h_index_data = profile.get("h-index", {})
            if isinstance(h_index_data, dict):
                try:
                    h_index = int(h_index_data.get("$", 0) or 0)
                except (ValueError, TypeError):
                    h_index = 0
        
        coauthor_count = 0
        if "coauthor-count" in author_data:
            try:
                coauthor_count = int(author_data.get("coauthor-count", 0) or 0)
            except (ValueError, TypeError):
                coauthor_count = 0
        elif "coauthor-count" in profile:
            coauthor_data = profile.get("coauthor-count", {})
            if isinstance(coauthor_data, dict):
                try:
                    coauthor_count = int(coauthor_data.get("$", 0) or 0)
                except (ValueError, TypeError):
                    coauthor_count = 0
        
        stats = {
            "h_index": h_index,
            "citation_count": int(coredata.get("citation-count", 0) or 0),
            "document_count": int(coredata.get("document-count", 0) or 0),
            "coauthor_count": coauthor_count,
            "publication_range": {
                "start": profile.get("publication-range", {}).get("@start", "N/A"),
                "end": profile.get("publication-range", {}).get("@end", "N/A")
            }
        }
        
        # Extract subject areas - ALSO at ROOT level in ENHANCED view!
        subject_areas_data = []
        
        # Try root level first
        if "subject-areas" in author_data:
            root_subj = author_data.get("subject-areas", {})
            if isinstance(root_subj, dict):
                subject_areas_data = root_subj.get("subject-area", [])
        # Fallback to profile
        elif "subject-areas" in profile:
            profile_subj = profile.get("subject-areas", {})
            if isinstance(profile_subj, dict):
                subject_areas_data = profile_subj.get("subject-area", [])
        
        # Handle both dict and list
        if isinstance(subject_areas_data, dict):
            subject_areas_data = [subject_areas_data]
        
        subject_areas = [
            {
                "area": area.get("$", "N/A"),
                "abbrev": area.get("@abbrev", "N/A"),
                "frequency": int(area.get("@frequency", 0))
            }
            for area in subject_areas_data[:5]  # Top 5
        ]
        
        # Process publications
        processed_pubs = await self._process_publications(
            publications,
            include_abstracts=include_abstracts
        )
        
        # Calculate recent publications (last 3 years)
        current_year = datetime.now().year
        recent_pubs = sum(
            1 for pub in processed_pubs 
            if pub.get("year") and pub["year"] >= current_year - 3
        )
        
        # Calculate AutoGenPub+ score
        score_data = self.scoring_service.calculate_score(
            h_index=stats["h_index"],
            total_citations=stats["citation_count"],
            total_publications=stats["document_count"],
            recent_publications=recent_pubs,
            total_coauthors=stats["coauthor_count"]
        )
        
        # Aggregate Quartile Data for frontend charts
        quartile_counts = {"q1": 0, "q2": 0, "q3": 0, "q4": 0, "unknown": 0}
        
        # Create a set of unique ISSNs to optimize lookups
        issns = set()
        for pub in processed_pubs:
            if pub.get("issn"): issns.add(pub["issn"])
            if pub.get("e_issn"): issns.add(pub["e_issn"])
            
        # Fetch quartiles for all unique ISSNs concurrently
        # (Though QuartileService might do its own caching/throttling)
        # For simplicity and given Scopus limits, we'll do them sequentially or in small batches if needed
        # but for now, simple loop is safer for their API keys.
        issn_to_quartile = {}
        for issn in issns:
            q = await self.quartile_service.get_quartile(issn)
            if q:
                issn_to_quartile[issn] = q.upper()

        # Map quartiles back to publications and count them
        for pub in processed_pubs:
            q = issn_to_quartile.get(pub.get("issn")) or issn_to_quartile.get(pub.get("e_issn"))
            if q:
                pub["quartile"] = q
                key = q.lower()
                if key in quartile_counts:
                    quartile_counts[key] += 1
                else:
                    quartile_counts["unknown"] += 1
            else:
                quartile_counts["unknown"] += 1
        
        # Build complete profile
        profile_data = {
            "author_info": author_info,
            "stats": stats,
            "subject_areas": subject_areas,
            "publications": processed_pubs,
            "score": score_data,
            "quartile_data": quartile_counts,
            "metadata": {
                "fetched_at": datetime.now().isoformat(),
                "publication_count": len(processed_pubs),
                "recent_publication_count": recent_pubs
            }
        }
        
        logger.info(f"Profile complete for {author_info['name']} - {len(processed_pubs)} publications, score: {score_data['score']}")
        
        return profile_data

    async def get_batch_profile_data(self, scopus_id: str) -> Dict[str, Any]:
        """
        Get lightweight profile correctly for batch mode (No publications fetch)
        """
        logger.info(f"Fetching batch profile for author {scopus_id}")

        author_data = await self.author_repo.get_author_by_id(scopus_id)
        
        if not author_data:
             raise AuthorNotFoundError(f"Author {scopus_id} not found")

        # Reuse internal logic or duplicate extraction?
        # For safety/speed, I'll duplicate the extraction logic here to avoid messing with existing flow
        # as per user request to "make new functions"
        
        coredata = author_data.get("coredata", {})
        profile = author_data.get("author-profile", {})
        preferred_name = profile.get("preferred-name", {})
        
        author_info = {
            "scopus_id": scopus_id,
            "name": f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip(),
            "given_name": preferred_name.get('given-name', 'N/A'),
            "surname": preferred_name.get('surname', 'N/A'),
            "orcid": coredata.get("orcid", None),
            "affiliation_current": profile.get("affiliation-current", {}).get("affiliation", {}).get("ip-doc", {}).get("afdispname", "N/A")
        }

        # Stats
        h_index = 0
        if "h-index" in author_data:
             h_index = int(author_data.get("h-index", 0) or 0)
        elif "h-index" in profile:
             h_data = profile.get("h-index", {})
             if isinstance(h_data, dict): h_index = int(h_data.get("$", 0) or 0)

        coauthor_count = 0
        if "coauthor-count" in author_data:
             coauthor_count = int(author_data.get("coauthor-count", 0) or 0)
        elif "coauthor-count" in profile:
             c_data = profile.get("coauthor-count", {})
             if isinstance(c_data, dict): coauthor_count = int(c_data.get("$", 0) or 0)

        stats = {
            "h_index": h_index,
            "citation_count": int(coredata.get("citation-count", 0) or 0),
            "document_count": int(coredata.get("document-count", 0) or 0),
            "coauthor_count": coauthor_count,
            "publication_range": {
                "start": profile.get("publication-range", {}).get("@start", "N/A"),
                "end": profile.get("publication-range", {}).get("@end", "N/A")
            }
        }

        # Subject Areas
        subject_areas_data = []
        if "subject-areas" in author_data:
             root_subj = author_data.get("subject-areas", {})
             if isinstance(root_subj, dict): subject_areas_data = root_subj.get("subject-area", [])
        elif "subject-areas" in profile:
             profile_subj = profile.get("subject-areas", {})
             if isinstance(profile_subj, dict): subject_areas_data = profile_subj.get("subject-area", [])
        
        if isinstance(subject_areas_data, dict): subject_areas_data = [subject_areas_data]

        subject_areas = [
            {
                "area": area.get("$", "N/A"),
                "abbrev": area.get("@abbrev", "N/A"),
                "frequency": int(area.get("@frequency", 0))
            }
            for area in subject_areas_data[:5]
        ]

        # Score - Approximate (Assume 0 recent if we don't fetch)
        # To make it slightly better, if end year is current year, assume at least 1?
        # For now, strict 0 to be safe on API limits
        recent_pubs = 0 
        
        score_data = self.scoring_service.calculate_score(
            h_index=stats["h_index"],
            total_citations=stats["citation_count"],
            total_publications=stats["document_count"],
            recent_publications=recent_pubs,
            total_coauthors=stats["coauthor_count"]
        )

        return {
            "author_info": author_info,
            "stats": stats,
            "subject_areas": subject_areas,
            "score": score_data,
            "metadata": {
                "fetched_at": datetime.now().isoformat(),
                "publication_count": stats["document_count"], # from coredata
                "recent_publication_count": recent_pubs 
            }
        }
    
    async def get_author_profile_by_id(self, scopus_id: str) -> Dict[str, Any]:
        """Get processed profile by ID (alias)"""
        return await self.get_author_profile(scopus_id)

    async def search_authors(self, name: str, affiliation: str = "gitam", include_historical: bool = False) -> List[Dict[str, Any]]:
        """Search authors by name/affiliation and return raw list"""
        return await self.author_repo.search_authors_raw(name, affiliation, include_historical=include_historical)

    async def get_author_stats_quick(self, scopus_id: str) -> Dict[str, Any]:
        """
        Get author stats without full publications (lightweight for UI)
        
        Returns:
            Basic stats dict
        """
        # Use ENHANCED view to get full profile data (METRICS view doesn't have author-profile)
        author_data = await self.author_repo.get_author_by_id(scopus_id, view="ENHANCED", use_cache=False)
        
        if not author_data:
            raise AuthorNotFoundError(f"Author {scopus_id} not found")
        
        return await self._extract_basic_stats(author_data, scopus_id)
    
    async def _extract_basic_stats(self, author_data: Dict, scopus_id: str) -> Dict[str, Any]:
        """Extract basic stats from author data"""
        coredata = author_data.get("coredata", {})
        profile = author_data.get("author-profile", {})
        preferred_name = profile.get("preferred-name", {})
        
        # Extract name properly
        given_name = preferred_name.get("given-name", "")
        surname = preferred_name.get("surname", "")
        full_name = f"{given_name} {surname}".strip()
        
        # Extract affiliation - try current affiliation first
        affiliation = "N/A"
        affil_current = profile.get("affiliation-current", {})
        if isinstance(affil_current, dict):
            affil_data = affil_current.get("affiliation", {})
            if isinstance(affil_data, dict):
                ip_doc = affil_data.get("ip-doc", {})
                affiliation = ip_doc.get("afdispname", "N/A")
        
        # Extract publication range
        pub_range = profile.get("publication-range", {})
        start_year = pub_range.get("@start", "N/A")
        end_year = pub_range.get("@end", "N/A")
        pub_range_str = f"{start_year}-{end_year}"
        
        # ✅ FIX: h-index is at ROOT level in ENHANCED view, returned as STRING
        h_index = 0
        # Try root level first (ENHANCED view)
        if "h-index" in author_data:
            try:
                h_index = int(author_data.get("h-index", 0) or 0)
            except (ValueError, TypeError):
                h_index = 0
        # Fall back to profile if not at root
        elif "h-index" in profile:
            h_index_data = profile.get("h-index", {})
            if isinstance(h_index_data, dict):
                try:
                    h_index = int(h_index_data.get("$", 0) or 0)
                except (ValueError, TypeError):
                    h_index = 0
        
        return {
            "scopus_id": scopus_id,
            "name": full_name if full_name else "N/A",
            "h_index": h_index,
            "total_citations": int(coredata.get("citation-count", 0) or 0),
            "total_publications": int(coredata.get("document-count", 0) or 0),
            "affiliation": affiliation,
            "publication_range": pub_range_str
        }
    
    async def _process_publications(
        self,
        publications: List[Dict],
        include_abstracts: bool = True,
        max_abstracts: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Process publication entries
        
        Args:
            publications: Raw publication entries
            include_abstracts: Whether to fetch abstracts
            max_abstracts: Max number of abstracts to fetch
        
        Returns:
            Processed publication list
        """
        
        processed = []
        
        for pub in publications:
            # Extract basic info
            year_str = pub.get("prism:coverDate", "")[:4]
            try:
                year = int(year_str) if year_str else None
            except:
                year = None
            
            pub_data = {
                "scopus_id": pub.get("dc:identifier", "").replace("SCOPUS_ID:", ""),
                "eid": pub.get("eid", ""),
                "title": pub.get("dc:title", "N/A"),
                "year": year,
                "journal": pub.get("prism:publicationName", "N/A"),
                "citations": int(pub.get("citedby-count", 0) or 0),
                "doi": pub.get("prism:doi", None),
                "issn": pub.get("prism:issn", None),
                "e_issn": pub.get("prism:eIssn", None),
                "quartile": None, # Will be filled if available
                "abstract": None  # Will be filled if include_abstracts=True
            }
            
            processed.append(pub_data)
        
        # Sort by citations (descending)
        processed.sort(key=lambda x: x["citations"], reverse=True)
        
        # Fetch abstracts for top publications
        if include_abstracts and processed:
            top_pubs = processed[:max_abstracts]
            scopus_ids = []
            
            for pub in top_pubs:
                # Extract Scopus ID from EID if needed
                if pub["eid"]:
                    scopus_id = self.abstract_repo.extract_scopus_id_from_eid(pub["eid"])
                    if scopus_id:
                        scopus_ids.append((pub, scopus_id))
            
            # Batch fetch abstracts
            if scopus_ids:
                ids_only = [sid for _, sid in scopus_ids]
                abstracts = await self.abstract_repo.get_abstracts_batch(ids_only)
                
                # Assign abstracts to publications
                for pub, scopus_id in scopus_ids:
                    pub["abstract"] = abstracts.get(scopus_id, "N/A")
        
        return processed
    
    async def search_by_name(
        self,
        name: str,
        affiliation: str = "gitam"
    ) -> Optional[str]:
        """
        Search for author by name
        
        Returns:
            Scopus ID if found
        """
        return await self.author_repo.search_author_by_name(name, affiliation)
