"""
GITAM Faculty Web Scraper
Scrapes faculty profiles from GITAM University website
"""

import requests
from bs4 import BeautifulSoup
import time
import re
import base64

# Optional selenium import (only needed for fallback scraping)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

from app.core.config import settings
from app.repositories.cache.cache_repository import CacheRepository
from app.utils.helpers import normalize_name, clean_text
from app.core.logging_config import get_logger

logger = get_logger(__name__)


class GitamScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AutoGenPub+/2.0 (+https://gitam.edu/capstone)"
        })
        self.cache = CacheRepository()

    def _requests_scrape(self, url: str):
        try:
            resp = self.session.get(url, timeout=settings.GITAM_TIMEOUT)
            if resp.status_code == 200:
                return self._parse_html(resp.text)
        except Exception as e:
            logger.error(f"Requests scrape failed for {url}: {e}")
        return None

    def _selenium_scrape(self, url: str):
        """Selenium-based scraping (fallback when requests fail)"""
        if not SELENIUM_AVAILABLE:
            logger.warning("Selenium not available, skipping selenium scrape")
            return None
            
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)
        try:
            driver.get(url)
            time.sleep(3)
            html = driver.page_source
            return self._parse_html(html)
        except Exception as e:
            logger.error(f"Selenium scrape failed for {url}: {e}")
            return None
        finally:
            driver.quit()

    def _parse_html(self, html: str):
        soup = BeautifulSoup(html, 'html.parser')
        # Fixed: Parse dept from text containing "Department"
        dept_elem = soup.find(string=re.compile(r"Department.*", re.I))
        department = clean_text(dept_elem.parent.get_text() if dept_elem and dept_elem.parent else "N/A")
        if "Computer Science" in department:  # Fallback if parse fails
            department = "Computer Science and Engineering"
        
        expertise_lis = soup.select(".expertise li") or soup.find_all("li", string=re.compile(r"Semigroups|AI|IoT", re.I))  # Graceful fallback
        books_lis = soup.select(".authored-books li") or []  # Empty if none
        pubs_lis = soup.select(".research-publications li") or soup.find_all("li", string=re.compile(r"Journal|DOI", re.I))  # Graceful
        
        return {
            "name": clean_text(soup.find("h1").get_text()) if soup.find("h1") else "N/A",
            "position": clean_text(soup.find("h3").get_text()) if soup.find("h3") else "N/A",
            "department": department,
            "bio": clean_text(soup.find("p").get_text()) if soup.find("p") else "N/A",
            "education": self._get_section(soup, "Education"),
            "expertise": [clean_text(li.get_text()).replace("Check Icon", "").strip() for li in expertise_lis],
            "books": [clean_text(li.get_text()).replace("Check Icon", "").strip() for li in books_lis],
            "publications": [clean_text(li.get_text()) for li in pubs_lis],
            "url": soup.find("meta", {"property": "og:url"})["content"] if soup.find("meta", {"property": "og:url"}) else "N/A",
            "photo": self._get_photo(soup)
        }

    def _get_section(self, soup, header_text: str) -> str:
        header = soup.find(string=lambda t: header_text in t if t else False)
        if header:
            p = header.find_next("p")
            return clean_text(p.get_text()) if p else "N/A"
        return "N/A"

    def _get_photo(self, soup):
        """Extract faculty photo as base64."""
        img = soup.find("img", alt="profile photo") or soup.find("img", class_="faculty-photo") or soup.find("img", class_="profile-img")
        if not img or not img.get("src"):
            return ""
        
        try:
            # Handle relative URLs
            src = img["src"]
            if src.startswith("/"):
                src = "https://www.gitam.edu" + src
            resp = self.session.get(src, timeout=5)
            if resp.status_code == 200:
                img_data = base64.b64encode(resp.content).decode('utf-8')
                return f"data:image/jpeg;base64,{img_data}"  # Assume jpeg; fallback png
        except Exception as e:
            logger.error(f"Photo extraction failed: {e}")
        return ""

    async def scrape(self, faculty_name: str):
        """
        Scrape GITAM faculty profile
        
        Args:
            faculty_name: Full name of faculty member
            
        Returns:
            Dict with faculty profile data or None if not found
        """
        first, last = normalize_name(faculty_name)
        
        # Check cache first
        cache_key = f"gitam_{first}_{last}"
        cached = await self.cache.get(cache_key)
        if cached:
            logger.info(f"Cache hit for GITAM profile: {faculty_name}")
            return cached

        # Try first-last URL format
        url = f"{settings.GITAM_BASE_URL}/{first}-{last}"
        logger.info(f"Scraping GITAM profile: {url}")
        
        data = self._requests_scrape(url)
        if not data:
            data = self._selenium_scrape(url)

        if data:
            await self.cache.set(cache_key, data, ttl=settings.CACHE_TTL_SECONDS)
            logger.info(f"Successfully scraped GITAM profile for {faculty_name}")
            return data
        
        # Fallback: Try last-first URL format
        fallback_url = f"{settings.GITAM_BASE_URL}/{last}-{first}"
        logger.info(f"Trying fallback URL: {fallback_url}")
        
        data = self._requests_scrape(fallback_url)
        if data:
            cache_key_fallback = f"gitam_{last}_{first}"
            await self.cache.set(cache_key_fallback, data, ttl=settings.CACHE_TTL_SECONDS)
            logger.info(f"Successfully scraped GITAM profile (fallback) for {faculty_name}")
            return data
        
        logger.warning(f"GITAM profile not found for {faculty_name}")
        return None
