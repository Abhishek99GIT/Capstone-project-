from pydantic import BaseModel
from typing import List, Dict, Optional, Any

class Publication(BaseModel):
    title: str
    authors: str
    year: str
    journal: str
    doi: str
    abstract: str

class GitamProfile(BaseModel):
    name: str
    position: str
    department: str
    bio: str
    education: str
    expertise: List[str]
    books: List[str]
    publications: List[str]
    url: str
    photo: str = ""

    class Config:
        from_attributes = True  # Allows .dict()

class ChartData(BaseModel):
    years: List[int]
    pub_count: List[int]
    expertise_cloud: List[Dict[str, Any]]  # Fixed: Any for mixed str/int
    citation_trend: List[Dict[str, Any]]  # Fixed: Any for {year: int}

class DashboardResponse(BaseModel):
    author_name: str
    summary: Dict
    stats: Dict
    scopus_pubs: List[Publication]
    gitam_profile: Optional[GitamProfile]
    gemini_summary: str
    charts: ChartData
    warnings: List[str]