# services/gemini.py
import google.generativeai as genai
from config import Config
from typing import Dict, Any

genai.configure(api_key=Config.GEMINI_API_KEY)

def generate_summary(data: Dict[str, Any], detailed: bool = True) -> str:
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')

        name = data.get("author_name", "Unknown")
        h_index = data.get("stats", {}).get("h_index", "N/A")
        citations = data.get("stats", {}).get("citation_count", "N/A")
        scopus_count = len(data.get("scopus_pubs", []))
        gitam_pubs = len(data.get("gitam_profile", {}).get("publications", []))
        expertise = data.get("gitam_profile", {}).get("expertise", [])
        subjects = data.get("summary", {}).get("subjects", "")[:100]  # Truncate
        bio = data.get("gitam_profile", {}).get("bio", "")[:100]  # Truncate
        top_pubs = data.get("scopus_pubs", [])[:3]  # Limit to top 3
        pub_overviews = "\n".join([f"- {p['title'][:80]} ({p['year']}): {p['abstract'][:60]}..." for p in top_pubs])
        score = data.get("summary", {}).get("autogenpub_score", 0)

        if detailed:
            prompt = f"""
            Generate a detailed academic profile (300-400 words) for {name}:

            Metrics: H-Index: {h_index}, Citations: {citations}, Pubs: {scopus_count} (Scopus) + {gitam_pubs} (GITAM)
            Expertise: {expertise or subjects}
            Bio: {bio}
            Score: {score}% (explain briefly)

            Top 3 Publications:
            {pub_overviews}

            Structure:
            - Intro (name, position, affiliation, education)
            - Research Focus (list fields from pubs, e.g., AI (5), IoT (3))
            - Publication Overviews (1 sentence each, what it's about)
            - Best Publication (recommend one, why—recency/impact)
            - Impact & Score (h-index, citations, trends)
            - Conclusion (strengths, future potential)

            Professional, engaging, concise.
            """
        else:
            prompt = f"""
            Brief comparison for {data.get('comparison', '')[:300]} (2-3 sentences).
            """

        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        return f"[Summary failed: {str(e)}]"