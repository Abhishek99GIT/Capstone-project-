import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from config import Config
import time
import re  # Added for dept regex
from services.cache import Cache
from utils.helpers import normalize_name, clean_text
import base64

class GitamScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AutoGenPub+/1.0 (+https://gitam.edu/capstone)"
        })

    def _requests_scrape(self, url: str):
        try:
            resp = self.session.get(url, timeout=Config.TIMEOUT)
            if resp.status_code == 200:
                return self._parse_html(resp.text)
        except:
            pass
        return None

    def _selenium_scrape(self, url: str):
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)
        try:
            driver.get(url)
            time.sleep(3)
            html = driver.page_source
            return self._parse_html(html)
        except:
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
        except:
            pass
        return ""

    def scrape(self, faculty_name: str):
        first, last = normalize_name(faculty_name)
        # Try first-last
        url = f"{Config.GITAM_BASE}/{first}-{last}"
        cache = Cache(Config.CACHE_DB)
        cached = cache.get(f"gitam_{first}_{last}")
        if cached:
            return cached

        data = self._requests_scrape(url)
        if not data:
            data = self._selenium_scrape(url)

        if data:
            cache.set(f"gitam_{first}_{last}", data)
            return data
        
        # Fallback: Try last-first
        fallback_url = f"{Config.GITAM_BASE}/{last}-{first}"
        data = self._requests_scrape(fallback_url)
        if data:
            cache.set(f"gitam_{last}_{first}", data)
            return data
        
        return None