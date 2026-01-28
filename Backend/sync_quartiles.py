"""
Long-Term Syncer: Quartiles & Publications
==========================================

This script implements the complete data pipeline for faculty metrics:
1. Fetches ALL publications for each faculty from Scopus (metadata only, no abstracts)
2. Saves publications to the local PostgreSQL database
3. Links publications to faculty
4. Classifies journals into Quartiles (Q1-Q4) using Scopus Serial Title API
5. Updates faculty_metrics with precise counts

Run this to fix "0" values in quartile charts.
"""

import asyncio
import sys
sys.path.insert(0, '.')

from app.core import database as db
from app.services.author_service import AuthorService
from app.services.quartile_service import QuartileService
from app.services.scoring_service import ScoringService

async def sync_quartiles():
    print("=" * 60)
    print("🔄 LONG-TERM SYNC: PUBLICATIONS & QUARTILES")
    print("=" * 60)
    
    # Initialize services
    await db.create_pool()
    author_service = AuthorService()
    quartile_service = QuartileService()
    scoring_service = ScoringService()
    
    # Get all faculty
    faculty_list = await db.fetch("SELECT * FROM faculty WHERE is_active = TRUE ORDER BY department, name")
    print(f"📋 Found {len(faculty_list)} faculty members\n")
    
    for idx, faculty in enumerate(faculty_list, 1):
        fac_id = faculty['id']
        scopus_id = faculty['scopus_id']
        name = faculty['name']
        
        print(f"[{idx}/{len(faculty_list)}] Processing {name} ({scopus_id})...")
        
        try:
            # 1. Fetch raw publications (Metadata only, fast)
            print(f"   ⬇️  Fetching publications...")
            raw_pubs = await author_service.search_repo.get_all_author_publications(scopus_id)
            
            # 2. Save to Database
            print(f"   💾 Saving {len(raw_pubs)} publications to DB...")
            saved_count = 0
            
            for pub in raw_pubs:
                # Extract identifiers
                scopus_pub_id = pub.get("dc:identifier", "").replace("SCOPUS_ID:", "")
                title = pub.get("dc:title", "N/A")
                journal = pub.get("prism:publicationName", "N/A")
                doi = pub.get("prism:doi")
                issn = pub.get("prism:issn")
                e_issn = pub.get("prism:eIssn")
                date_str = pub.get("prism:coverDate", "")
                year = int(date_str[:4]) if date_str else None
                citations = int(pub.get("citedby-count", 0) or 0)
                
                # Convert date string to date object for asyncpg
                import datetime
                pub_date = None
                if date_str:
                    try:
                        pub_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                    except ValueError:
                        pass
                
                # Insert Publication
                # We use ON CONFLICT to update citations if it already exists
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
            
            # 3. Update Quartiles
            print(f"   📊 Classifying quartiles (check cache/API)...")
            updated_q = await quartile_service.update_publication_quartiles(scopus_id)
            
            # 4. Re-calculate Metrics from DB
            print(f"   🧮 Aggregating metrics...")
            
            metrics = await db.fetchone("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN quartile = 'Q1' THEN 1 ELSE 0 END) as q1,
                    SUM(CASE WHEN quartile = 'Q2' THEN 1 ELSE 0 END) as q2,
                    SUM(CASE WHEN quartile = 'Q3' THEN 1 ELSE 0 END) as q3,
                    SUM(CASE WHEN quartile = 'Q4' THEN 1 ELSE 0 END) as q4,
                    SUM(citations) as citations,
                    MAX(citations) as max_citations
                FROM publications p
                JOIN faculty_publications fp ON p.id = fp.publication_id
                WHERE fp.faculty_id = $1
            """, fac_id)
            
            # Simple H-index calc from DB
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
            
            # Calculate Score
            score_data = scoring_service.calculate_score(
                h_index=h_index,
                total_citations=metrics['citations'] or 0,
                total_publications=metrics['total'] or 0,
                recent_publications=0, # Simplifying for now
                total_coauthors=0
            )
            
            # 5. Update Faculty Metrics Table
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
            """, 
                h_index, 
                metrics['citations'] or 0, 
                metrics['total'] or 0,
                metrics['q1'] or 0, 
                metrics['q2'] or 0, 
                metrics['q3'] or 0, 
                metrics['q4'] or 0,
                score_data['score'],
                score_data['grade'],
                fac_id
            )
            
            print(f"   ✅ Done! Q1:{metrics['q1']} Q2:{metrics['q2']} Q3:{metrics['q3']} Q4:{metrics['q4']}")
            
            # Rate limiting sleep
            await asyncio.sleep(1.0)
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()

    await db.close_pool()
    print("\n✅ Sync Complete! Quartiles are now populated.")

if __name__ == "__main__":
    asyncio.run(sync_quartiles())
