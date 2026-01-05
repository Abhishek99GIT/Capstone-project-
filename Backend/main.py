# main.py
import logging
from logging.handlers import RotatingFileHandler
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from services.scopus import ScopusService
from services.gitam_scraper import GitamScraper
from services.gemini import generate_summary
from models.schemas import DashboardResponse, ChartData, GitamProfile
from config import Config
import asyncio
import requests
import google.generativeai as genai
import os

# === LOGGING SETUP ===
os.makedirs('logs', exist_ok=True)
logger = logging.getLogger('AutoGenPub')
logger.setLevel(logging.INFO)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# File handler (rotating)
file_handler = RotatingFileHandler('logs/autogenpub.log', maxBytes=5*1024*1024, backupCount=5)
file_handler.setLevel(logging.INFO)

# Formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
file_handler.setFormatter(formatter)

# Add handlers
logger.addHandler(console_handler)
logger.addHandler(file_handler)

# === Gemini Setup ===
genai.configure(api_key=Config.GEMINI_API_KEY)

# === Rate Limiter ===
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(
    title="AutoGenPub+ Pro",
    description="AI-Powered Faculty Research Dashboard with Detailed Summaries & Comparison",
    version="2.2",
    openapi_url="/openapi.json",
    docs_url="/docs"
)
app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)

# === Services ===
scopus = ScopusService()
scraper = GitamScraper()

logger.info("AutoGenPub+ Pro backend starting...")

# === HOME ===
@app.get("/")
def home():
    logger.info("Home endpoint accessed")
    return {
        "message": "AutoGenPub+ Pro Backend",
        "docs": "/docs",
        "endpoints": {
            "search": "/search?name=...",
            "dashboard": "/dashboard?scopus_id=... or ?faculty_name=...",
            "compare": "/compare?faculty1_id=...&faculty2_id=... or names"
        }
    }

# === SEARCH: Find scopus_id by name ===
@app.get("/search")
async def search_author(name: str = Query(..., description="e.g., Sudeepthi Govathoti")):
    logger.info(f"Search requested for: {name}")
    try:
        # 1. Try Scopus
        author_data = await asyncio.to_thread(scopus._search_author_by_name, name)
        if author_data:
            author_id = author_data["coredata"]["dc:identifier"].replace("AUTHOR_ID:", "")
            profile = author_data.get("author-profile", {})
            preferred_name = profile.get("preferred-name", {})
            full_name = f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip()
            logger.info(f"Scopus search success for {name}")
            return {
                "scopus_id": author_id,
                "name": full_name or name,
                "source": "Scopus"
            }

        # 2. Semantic Scholar fallback for ID
        logger.warning(f"Scopus fallback to Semantic Scholar for {name}")
        query = name.replace(" ", "+")
        url = f"https://api.semanticscholar.org/graph/v1/author/search?query={query}&limit=1"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200 and resp.json().get("data"):
            ss_author_id = resp.json()["data"][0]["authorId"]
            pub_url = f"https://api.semanticscholar.org/graph/v1/author/{ss_author_id}?fields=externalIds"
            pub_resp = requests.get(pub_url, timeout=10)
            if pub_resp.status_code == 200:
                scopus_id = pub_resp.json().get("externalIds", {}).get("Scopus")
                if scopus_id:
                    logger.info(f"Semantic Scholar fallback success for {name}")
                    return {
                        "scopus_id": scopus_id,
                        "name": name,
                        "source": "Semantic Scholar"
                    }

        logger.error(f"Search failed for {name}")
        raise HTTPException(404, "Author not found in Scopus or Semantic Scholar")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search exception for {name}: {str(e)}")
        raise HTTPException(500, f"Search failed: {str(e)}")

# === DASHBOARD: Full profile ===
@app.get("/dashboard", response_model=DashboardResponse)
@limiter.limit(Config.RATE_LIMIT)
async def dashboard(
    request: Request,
    faculty_name: str = Query(None),
    scopus_id: str = Query(None),
    fallback: bool = Query(True)
):
    logger.info(f"Dashboard requested: name={faculty_name}, id={scopus_id}")
    warnings = []

    if not faculty_name and not scopus_id:
        raise HTTPException(400, "Either 'faculty_name' or 'scopus_id' is required")

    # Simplified: Let service handle search/fallback
    scopus_data = await asyncio.to_thread(
        scopus.get_full_profile, scopus_id, faculty_name or "Unknown", fallback
    )
    if not scopus_data:
        raise HTTPException(404, "No data found")
    logger.info(f"Data loaded for {scopus_data['author_name']}: {len(scopus_data['publications'])} pubs")

    # Detect fallback
    if scopus_data.get("source") == "semanticscholar":
        warnings.append("Scopus profile not found; used Semantic Scholar fallback (limited metrics)")

    gitam_profile_dict = None
    if faculty_name:
        try:
            gitam_raw = await asyncio.to_thread(scraper.scrape, faculty_name)
            if gitam_raw and gitam_raw.get("name", "N/A") != "N/A":
                gitam_profile_dict = gitam_raw
                logger.info(f"GITAM profile loaded for {faculty_name}")
            else:
                warnings.append("GITAM profile not found")
        except Exception as e:
            warnings.append(f"GITAM scrape failed: {str(e)}")
            logger.error(f"GITAM scrape error for {faculty_name}: {str(e)}")

    # AutoGenPub+ Score
    try:
        autogenpub_score = scopus.calculate_autogenpub_score(scopus_data)
        logger.info(f"AutoGenPub+ Score calculated: {autogenpub_score}%")
    except Exception as e:
        autogenpub_score = 0
        warnings.append(f"Score calculation failed: {str(e)}")
        logger.error(f"Score calculation error: {str(e)}")

    # Detailed Gemini Summary
    gemini_input = {
        "author_name": scopus_data["author_name"],
        "stats": scopus_data["stats"],
        "scopus_pubs": [p.dict() for p in scopus_data["publications"]],
        "gitam_profile": gitam_profile_dict or {},
        "summary": scopus_data["summary"]
    }
    try:
        gemini_summary = generate_summary(gemini_input, detailed=True)
        logger.info(f"Gemini summary generated for {scopus_data['author_name']}")
    except Exception as e:
        gemini_summary = "Detailed AI summary unavailable."
        warnings.append(f"Gemini failed: {str(e)}")
        logger.error(f"Gemini error for {scopus_data['author_name']}: {str(e)}")

    # Chart Data (basic; citation_trend empty as citedby not fetched)
    years = {}
    for pub in scopus_data["publications"]:
        year = int(pub.year) if pub.year and pub.year.isdigit() else 0
        if year > 0:
            years[year] = years.get(year, 0) + 1

    expertise_list = gitam_profile_dict.get("expertise", []) if gitam_profile_dict else []

    chart = ChartData(
        years=sorted(years.keys()),
        pub_count=[years.get(y, 0) for y in sorted(years.keys())],
        expertise_cloud=[
            {"text": exp, "value": 50 + len(exp)} for exp in expertise_list
        ],
        citation_trend=[]  # TODO: Fetch citedby-count in COMPLETE view for trends
    )

    gitam_model = GitamProfile(**gitam_profile_dict) if gitam_profile_dict else None

    return DashboardResponse(
        author_name=scopus_data["author_name"],
        summary={**scopus_data["summary"], "autogenpub_score": autogenpub_score},
        stats=scopus_data["stats"],
        scopus_pubs=scopus_data["publications"],
        gitam_profile=gitam_model,
        gemini_summary=gemini_summary,
        charts=chart,
        warnings=warnings
    )


# === COMPARE: Two Faculty Side-by-Side ===
@app.get("/compare")
async def compare_faculty(
    faculty1_name: str = Query(None, description="First faculty name (optional if id provided)"),
    faculty1_id: str = Query(None, description="First faculty ID (optional if name provided)"),
    faculty2_name: str = Query(None, description="Second faculty name (optional if id provided)"),
    faculty2_id: str = Query(None, description="Second faculty ID (optional if name provided)"),
    fallback: bool = Query(True)
):
    """Compare two faculty: Returns merged data, differential scores, and Gemini comparison."""
    logger.info(f"Compare requested: f1={faculty1_name or faculty1_id}, f2={faculty2_name or faculty2_id}")
    warnings = []

    if not (faculty1_name or faculty1_id):
        raise HTTPException(400, "Faculty 1: Provide name or id")
    if not (faculty2_name or faculty2_id):
        raise HTTPException(400, "Faculty 2: Provide name or id")

    # Get Data for Faculty 1
    data1 = await asyncio.to_thread(scopus.get_full_profile, faculty1_id, faculty1_name, fallback)
    if not data1:
        raise HTTPException(404, "Faculty 1 not found")
    logger.info(f"F1 loaded: {data1['author_name']}")

    # Get Data for Faculty 2
    data2 = await asyncio.to_thread(scopus.get_full_profile, faculty2_id, faculty2_name, fallback)
    if not data2:
        raise HTTPException(404, "Faculty 2 not found")
    logger.info(f"F2 loaded: {data2['author_name']}")

    # Calculate Scores
    score1 = scopus.calculate_autogenpub_score(data1)
    score2 = scopus.calculate_autogenpub_score(data2)
    differential = score1 - score2
    logger.info(f"Scores: F1={score1}%, F2={score2}%, Diff={differential}")

    # Gemini Comparison (consistent model)
    try:
        top1 = data1["publications"][0].dict() if data1["publications"] else {"title": "N/A"}
        top2 = data2["publications"][0].dict() if data2["publications"] else {"title": "N/A"}
        comparison_prompt = f"""
        Compare Faculty 1 ({data1['author_name']}, Score: {score1}%, H-Index: {data1['stats']['h_index']}, Fields: {data1['summary']['subjects'][:80]}..., Top Pub: {top1['title'][:60]})

        vs Faculty 2 ({data2['author_name']}, Score: {score2}%, H-Index: {data2['stats']['h_index']}, Fields: {data2['summary']['subjects'][:80]}..., Top Pub: {top2['title'][:60]})

        4 sentences: 1. Impact (citations/h-index comparison). 2. Volume/Diversity (pubs/subjects). 3. Recent Activity (trends). 4. Overall Leader & why.
        Professional tone.
        """

        model = genai.GenerativeModel(Config.GEMINI_MODEL)
        response = model.generate_content(comparison_prompt)
        comparison_summary = response.text.strip()
        logger.info("Gemini comparison generated")
    except Exception as e:
        comparison_summary = "Comparison summary unavailable."
        warnings.append(f"Gemini comparison failed: {str(e)}")
        logger.error(f"Gemini compare error: {str(e)}")

    return {
        "faculty1": {
            "name": data1["author_name"],
            "score": score1,
            "stats": data1["stats"],
            "top_publication": data1["publications"][0].dict() if data1["publications"] else None,
            "subjects": data1["summary"]["subjects"]
        },
        "faculty2": {
            "name": data2["author_name"],
            "score": score2,
            "stats": data2["stats"],
            "top_publication": data2["publications"][0].dict() if data2["publications"] else None,
            "subjects": data2["summary"]["subjects"]
        },
        "scores": {
            "faculty1_score": score1,
            "faculty2_score": score2,
            "differential": differential,
            "leader": "Faculty 1" if differential > 0 else "Faculty 2" if differential < 0 else "Tie"
        },
        "gemini_comparison": comparison_summary,
        "warnings": warnings
    }