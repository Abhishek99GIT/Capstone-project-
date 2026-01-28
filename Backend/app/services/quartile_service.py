"""
Quartile Classification Service
Uses Scopus Serial Title API to get journal quartile data
"""

from typing import Optional, Dict, Any
from datetime import datetime
import logging
import httpx
from app.core.config import settings
from app.core import database as db

logger = logging.getLogger(__name__)


class QuartileService:
    """Service for journal quartile classification using Scopus Serial Title API"""
    
    def __init__(self):
        self.headers = settings.scopus_headers
        self.base_url = "https://api.elsevier.com/content/serial/title"
    
    
    async def get_journal_data(self, issn: str) -> Optional[Dict[str, Any]]:
        """
        Fetch journal data from Scopus Serial Title API
        
        Args:
            issn: Journal ISSN (with or without hyphen)
            
        Returns:
            Dict with journal data including quartile, SJR, CiteScore
        """
        # Check cache first
        cached = await self._get_from_cache(issn)
        if cached:
            logger.debug(f"Cache hit for ISSN {issn}")
            return cached
        
        # Fetch from Scopus API
        try:
            url = f"{self.base_url}/issn/{issn.replace('-', '')}"
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=self.headers)
                
                if response.status_code != 200:
                    logger.warning(f"Scopus API returned {response.status_code} for ISSN {issn}")
                    return None
                
                data = response.json()
                entry = data.get('serial-metadata-response', {}).get('entry', [{}])[0]
                
                if not entry:
                    return None
                
                # Extract journal data
                journal_data = self._extract_journal_data(entry, issn)
                
                # Cache the data
                await self._save_to_cache(journal_data)
                
                logger.info(f"Fetched and cached journal data for ISSN {issn}")
                return journal_data
                
        except httpx.TimeoutException:
            logger.error(f"Timeout fetching journal data for ISSN {issn}")
            return None
        except Exception as e:
            logger.error(f"Error fetching journal data for ISSN {issn}: {e}")
            return None
    
    
    def _extract_journal_data(self, entry: Dict[str, Any], issn: str) -> Dict[str, Any]:
        """Extract relevant data from Scopus API response"""
        
        # Extract SJR data
        sjr_list = entry.get('SJRList', {}).get('SJR', [])
        latest_sjr = None
        if sjr_list and isinstance(sjr_list, list):
            # Get most recent year
            latest = max(sjr_list, key=lambda x: int(x.get('@year', 0)))
            latest_sjr = float(latest.get('$', 0))
        
        # Extract SNIP data
        snip_list = entry.get('SNIPList', {}).get('SNIP', [])
        latest_snip = None
        if snip_list and isinstance(snip_list, list):
            latest = max(snip_list, key=lambda x: int(x.get('@year', 0)))
            latest_snip = float(latest.get('$', 0))
        
        # Extract CiteScore data
        citescore_list = entry.get('citeScoreYearInfoList', {}).get('citeScoreYearInfo', [])
        latest_citescore = None
        if citescore_list and isinstance(citescore_list, list):
            latest = max(citescore_list, key=lambda x: int(x.get('@year', 0)))
            latest_citescore = float(latest.get('citeScore', 0))
        
        # Determine quartile (simplified - using SJR ranges)
        quartile = self._calculate_quartile(latest_sjr)
        
        return {
            'source_id': entry.get('source-id'),
            'journal_name': entry.get('dc:title'),
            'issn': issn,
            'e_issn': entry.get('prism:eIssn'),
            'publisher': entry.get('dc:publisher'),
            'sjr_score': latest_sjr,
            'snip_score': latest_snip,
            'cite_score': latest_citescore,
            'quartile': quartile,
            'coverage_start_year': int(entry.get('coverageStartYear', 0)) if entry.get('coverageStartYear') else None,
            'coverage_end_year': int(entry.get('coverageEndYear', 0)) if entry.get('coverageEndYear') else None
        }
    
    
    def _calculate_quartile(self, sjr: Optional[float]) -> Optional[str]:
        """
        Calculate quartile based on SJR score
        Simplified version - in production, would use subject-specific percentiles
        """
        if sjr is None:
            return None
        
        # Rough quartile thresholds (these are approximate)
        if sjr >= 1.5:
            return 'Q1'
        elif sjr >= 0.8:
            return 'Q2'
        elif sjr >= 0.4:
            return 'Q3'
        else:
            return 'Q4'
    
    
    async def _get_from_cache(self, issn: str) -> Optional[Dict[str, Any]]:
        """Get journal data from cache"""
        query = """
            SELECT * FROM journals 
            WHERE issn = $1 
            AND last_updated > NOW() - INTERVAL '30 days'
            LIMIT 1
        """
        result = await db.fetchone(query, issn)
        return dict(result) if result else None
    
    
    async def _save_to_cache(self, journal_data: Dict[str, Any]):
        """Save journal data to cache"""
        query = """
            INSERT INTO journals (
                source_id, journal_name, issn, e_issn, publisher,
                sjr_score, snip_score, cite_score, quartile,
                coverage_start_year, coverage_end_year, last_updated
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, NOW())
            ON CONFLICT (issn) WHERE issn IS NOT NULL
            DO UPDATE SET
                source_id = EXCLUDED.source_id,
                journal_name = EXCLUDED.journal_name,
                e_issn = EXCLUDED.e_issn,
                publisher = EXCLUDED.publisher,
                sjr_score = EXCLUDED.sjr_score,
                snip_score = EXCLUDED.snip_score,
                cite_score = EXCLUDED.cite_score,
                quartile = EXCLUDED.quartile,
                coverage_start_year = EXCLUDED.coverage_start_year,
                coverage_end_year = EXCLUDED.coverage_end_year,
                last_updated = NOW()
        """
        
        await db.execute(
            query,
            journal_data.get('source_id'),
            journal_data.get('journal_name'),
            journal_data.get('issn'),
            journal_data.get('e_issn'),
            journal_data.get('publisher'),
            journal_data.get('sjr_score'),
            journal_data.get('snip_score'),
            journal_data.get('cite_score'),
            journal_data.get('quartile'),
            journal_data.get('coverage_start_year'),
            journal_data.get('coverage_end_year')
        )
    
    
    async def get_quartile(self, issn: str) -> Optional[str]:
        """
        Get just the quartile for a journal
        Fast method - returns cached value if available
        """
        journal_data = await self.get_journal_data(issn)
        return journal_data.get('quartile') if journal_data else None
    
    
    async def update_publication_quartiles(self, scopus_id: str):
        """
        Update quartile data for all publications by a faculty member
        Called after fetching new publications from Scopus
        """
        # Get all publications for this faculty
        query = """
            SELECT DISTINCT p.id, p.issn 
            FROM publications p
            JOIN faculty_publications fp ON p.id = fp.publication_id
            JOIN faculty f ON fp.faculty_id = f.id
            WHERE f.scopus_id = $1 AND p.issn IS NOT NULL AND p.quartile IS NULL
        """
        
        publications = await db.fetch(query, scopus_id)
        
        updated_count = 0
        for pub in publications:
            quartile = await self.get_quartile(pub['issn'])
            if quartile:
                update_query = "UPDATE publications SET quartile = $1 WHERE id = $2"
                await db.execute(update_query, quartile, pub['id'])
                updated_count += 1
        
        logger.info(f"Updated quartile data for {updated_count} publications")
        return updated_count
