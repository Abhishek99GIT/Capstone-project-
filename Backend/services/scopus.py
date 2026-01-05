# services/scopus.py
import requests
import time
import logging
from typing import Optional, List, Dict, Any
from config import Config
from models.schemas import Publication
from services.cache import Cache

logger = logging.getLogger('AutoGenPub')

class ScopusService:
    def __init__(self):
        self.headers = {
            "X-ELS-APIKey": Config.SCOPUS_API_KEY,
            "Accept": "application/json"
        }
        self.cache = Cache(Config.CACHE_DB)

    def _get_author_data(self, scopus_id: str) -> Optional[Dict]:
        cache_key = f"scopus_author_{scopus_id}"
        cached = self.cache.get(cache_key)
        if cached:
            logger.debug(f"Cache hit for author {scopus_id}")
            return cached

        url = f"https://api.elsevier.com/content/author/author_id/{scopus_id}?view=ENHANCED"
        for attempt in range(3):
            try:
                resp = requests.get(url, headers=self.headers, timeout=Config.TIMEOUT)
                if resp.status_code == 200:
                    data = resp.json().get("author-retrieval-response", [{}])[0]
                    self.cache.set(cache_key, data)
                    return data
            except Exception as e:
                logger.error(f"Author API exception (attempt {attempt+1}): {str(e)}")
                time.sleep(1)
        return None

    def _search_author_by_name(self, name: str) -> Optional[Dict]:
        search_url = f"https://api.elsevier.com/content/search/scopus?query=AUTH(\"{name}\") AND AFFIL(gitam)&count=10"
        try:
            resp = requests.get(search_url, headers=self.headers, timeout=Config.TIMEOUT)
            if resp.status_code != 200:
                return None
            entries = resp.json().get("search-results", {}).get("entry", [])
            for entry in entries:
                author_id = entry.get("dc:identifier", "").replace("AUTHOR_ID:", "")
                if not author_id:
                    continue
                author_data = self._get_author_data(author_id)
                if author_data:
                    affils = author_data.get("author-profile", {}).get("affiliation-history", {}).get("affiliation", [])
                    if isinstance(affils, dict):
                        affils = [affils]
                    if any("gitam" in str(a.get("ip-doc", {}).get("afdispname", "")).lower() for a in affils):
                        return author_data
        except Exception as e:
            logger.error(f"Name search error: {str(e)}")
        return None

    def _fetch_all_publications(self, author_id: str, total_docs: int) -> List[Dict]:
        entries = []
        start = 0
        count = 25
        while len(entries) < total_docs:
            url = f"https://api.elsevier.com/content/search/scopus?query=AU-ID({author_id})&count={count}&start={start}&view=COMPLETE"
            try:
                resp = requests.get(url, headers=self.headers, timeout=Config.TIMEOUT)
                if resp.status_code != 200:
                    break
                data = resp.json().get("search-results", {})
                new_entries = data.get("entry", [])
                entries.extend(new_entries)
                if len(new_entries) < count:
                    break
                start += count
                time.sleep(0.4)
            except Exception as e:
                logger.error(f"Pub fetch error: {str(e)}")
                break
        return entries

    def _get_abstract(self, doc_id: str) -> str:
        url = f"https://api.elsevier.com/content/abstract/scopus_id/{doc_id}?view=FULL"
        try:
            resp = requests.get(url, headers=self.headers, timeout=Config.TIMEOUT)
            if resp.status_code == 200:
                abstract = resp.json().get("abstracts-retrieval-response", {}) \
                                 .get("coredata", {}) \
                                 .get("dc:description")
                return abstract or "No abstract available"
        except:
            pass
        return "N/A"

    def _compute_h_index(self, entries: List[Dict]) -> int:
        """Compute h-index from actual citation counts (most reliable method)"""
        citations = []
        for entry in entries:
            cited = entry.get("citedby-count")
            if cited is None:
                continue
            try:
                if isinstance(cited, dict):
                    count = int(cited.get("$", 0))
                else:
                    count = int(cited)
                citations.append(count)
            except (ValueError, TypeError):
                continue
        
        citations.sort(reverse=True)
        h = 0
        for i in range(1, len(citations) + 1):
            if citations[i - 1] >= i:
                h = i
            else:
                break
        logger.info(f"Computed h-index = {h} from {len(citations)} publications")
        return h

    def _approximate_coauthors(self, entries: List[Dict], author_name: str) -> int:
        coauthors = set()
        for entry in entries:
            for author in entry.get("author", []):
                name = f"{author.get('given-name', '')} {author.get('surname', '')}".strip()
                if name and name.lower() != author_name.lower():
                    coauthors.add(name)
        return len(coauthors)

    def calculate_autogenpub_score(self, scopus_data: Dict[str, Any]) -> int:
        stats = scopus_data.get("stats", {})
        pubs = scopus_data.get("publications", [])
        subjects = scopus_data.get("summary", {}).get("subjects", "")

        pub_count = len(pubs)
        recency_bonus = 1.0
        if pubs:
            recent_year = 2025
            years = [int(p.year) for p in pubs if p.year.isdigit()]
            if years:
                avg_year = sum(years) / len(years)
                recency_bonus = min(1.3, max(0.8, (recent_year - avg_year + 6) / 10))

        pub_score = min(40, pub_count * 2.2 * recency_bonus)

        h_index = int(stats.get("h_index", 0)) if stats.get("h_index", "0").isdigit() else 0
        citations = int(stats.get("citation_count", 0)) if str(stats.get("citation_count", 0)).isdigit() else 0
        impact_score = min(30, (h_index * 6) + (citations / 12))

        unique_subjects = len(set(s.split(", ") for s in [subjects] if s)) if subjects else 0
        diversity_score = min(20, unique_subjects * 2.5)

        coauthors = int(stats.get("coauthor_count", 0)) if str(stats.get("coauthor_count", 0)).isdigit() else 0
        network_score = min(10, coauthors / 8)

        total = int(pub_score + impact_score + diversity_score + network_score)
        return min(100, total)

    def get_full_profile(self, scopus_id: Optional[str], faculty_name: str, fallback: bool = True) -> Optional[Dict]:
        logger.info(f"Getting full profile: id={scopus_id}, name={faculty_name}")
        author_data = None
        if scopus_id:
            author_data = self._get_author_data(scopus_id)
        else:
            author_data = self._search_author_by_name(faculty_name)

        if not author_data and fallback:
            logger.warning("Falling back to Semantic Scholar")
            pubs = self._semantic_scholar_fallback(faculty_name)
            return {
                "author_name": faculty_name,
                "summary": {"name": faculty_name, "subjects": "N/A", "orcid": "N/A"},
                "stats": {"h_index": "N/A", "citation_count": "N/A", "document_count": str(len(pubs)), "coauthor_count": "N/A", "publication_range": "N/A"},
                "publications": pubs,
                "affiliations": [{"name": "N/A", "city": "N/A", "country": "N/A", "org_url": "N/A"}],
                "source": "semanticscholar"
            }

        if not author_data:
            return None

        profile = author_data.get("author-profile", {})
        preferred_name = profile.get("preferred-name", {})
        given = preferred_name.get('given-name', '') if preferred_name else ''
        surname = preferred_name.get('surname', '') if preferred_name else ''
        author_name = f"{given} {surname}".strip() or faculty_name or "Unknown"
        logger.info(f"Author name: {author_name}")

        author_id = scopus_id or author_data.get("coredata", {}).get("dc:identifier", "").replace("AUTHOR_ID:", "")
        total_docs = int(author_data.get("coredata", {}).get("document-count", 0)) or 0
        entries = self._fetch_all_publications(author_id, total_docs)

        # CRITICAL FIX: Compute h-index from actual citations
        h_index_api = profile.get("h-index", {}).get("$")
        if h_index_api and str(h_index_api).isdigit():
            h_index = str(h_index_api)
        else:
            h_index = str(self._compute_h_index(entries))
            logger.info(f"H-index computed from citations: {h_index}")

        # Co-author approximation if missing
        coauthor_count = profile.get("coauthor-count", {}).get("$", "")
        if not coauthor_count or not str(coauthor_count).isdigit():
            coauthor_count = str(self._approximate_coauthors(entries, author_name))

        stats = {
            "h_index": h_index,
            "citation_count": author_data.get("coredata", {}).get("citation-count", "0"),
            "document_count": author_data.get("coredata", {}).get("document-count", "0"),
            "coauthor_count": coauthor_count,
            "publication_range": f"{profile.get('publication-range', {}).get('@start', 'N/A')}–{profile.get('publication-range', {}).get('@end', 'N/A')}"
        }

        subject_areas = profile.get("subject-areas", {}).get("subject-area", [])
        subjects = ", ".join([area.get("$", "") for area in subject_areas if area.get("$")])

        publications = []
        for i, entry in enumerate(entries):
            authors = ", ".join([
                f"{a.get('given-name', '')} {a.get('surname', '')}".strip()
                for a in entry.get("author", [])
            ]) or entry.get("dc:creator", "")

            pub = Publication(
                title=entry.get("dc:title", "N/A"),
                authors=authors,
                year=entry.get("prism:coverDate", "N/A")[:4],
                journal=entry.get("prism:publicationName", "N/A"),
                doi=entry.get("prism:doi", "N/A"),
                abstract="N/A"
            )
            if i < 10:
                eid = entry.get("eid", "")
                if eid and "2-s2.0-" in eid:
                    doc_id = eid.split("2-s2.0-")[-1]
                    pub.abstract = self._get_abstract(doc_id)
            publications.append(pub)

        affiliations = []
        aff_history = profile.get("affiliation-history", {}).get("affiliation", [])
        if isinstance(aff_history, dict):
            aff_history = [aff_history]
        for aff in aff_history:
            info = aff.get("ip-doc", {})
            address = info.get("address", {})
            affiliations.append({
                "name": info.get("afdispname", "Unknown"),
                "city": address.get("city", "N/A"),
                "country": address.get("country", "N/A"),
                "org_url": info.get("org-URL", "N/A")
            })

        return {
            "author_name": author_name,
            "summary": {"name": author_name, "subjects": subjects, "orcid": author_data.get("coredata", {}).get("orcid", "N/A")},
            "stats": stats,
            "publications": publications,
            "affiliations": affiliations or [{"name": "N/A", "city": "N/A", "country": "N/A", "org_url": "N/A"}]
        }

    def _semantic_scholar_fallback(self, author_name: str) -> List[Publication]:
        # (unchanged - kept for completeness)
        try:
            query = author_name.replace(" ", "+")
            url = f"https://api.semanticscholar.org/graph/v1/author/search?query={query}&limit=1"
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200 and resp.json().get("data"):
                author_id = resp.json()["data"][0]["authorId"]
                pub_url = f"https://api.semanticscholar.org/graph/v1/author/{author_id}/papers?limit=50"
                pub_resp = requests.get(pub_url, timeout=10)
                if pub_resp.status_code == 200:
                    papers = pub_resp.json().get("data", [])
                    return [Publication(
                        title=p.get("title", "N/A"),
                        authors=", ".join([a.get("name", "") for a in p.get("authors", [])]),
                        year=str(p.get("year", "N/A")),
                        journal=p.get("venue", "N/A"),
                        doi=p.get("externalIds", {}).get("DOI", "N/A"),
                        abstract=p.get("abstract", "No abstract available")
                    ) for p in papers]
        except Exception as e:
            logger.error(f"Semantic Scholar fallback failed: {e}")
        return []