-- ============================================================================
-- AutoGenPub+ Pro - PostgreSQL Database Schema
-- Version: 2.0
-- Created: January 27, 2026
-- Database: autogenpub_db
-- ============================================================================

-- Drop existing tables if recreating (careful in production!)
DROP TABLE IF EXISTS api_cache CASCADE;
DROP TABLE IF EXISTS department_stats CASCADE;
DROP TABLE IF EXISTS search_history CASCADE;
DROP TABLE IF EXISTS journals CASCADE;
DROP TABLE IF EXISTS subject_areas CASCADE;
DROP TABLE IF EXISTS faculty_publications CASCADE;
DROP TABLE IF EXISTS publications CASCADE;
DROP TABLE IF EXISTS faculty_metrics CASCADE;
DROP TABLE IF EXISTS faculty CASCADE;

-- ============================================================================
-- 1. FACULTY TABLE (Core faculty database)
-- ============================================================================
CREATE TABLE faculty (
    id SERIAL PRIMARY KEY,
    scopus_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    given_name VARCHAR(100),
    surname VARCHAR(100),
    orcid VARCHAR(50),
    email VARCHAR(255),
    department VARCHAR(50) NOT NULL,
    designation VARCHAR(100),
    affiliation VARCHAR(500),
    added_at TIMESTAMP DEFAULT NOW(),
    last_synced TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    CONSTRAINT chk_department CHECK (department IN ('CSE', 'ECE', 'MECH'))
);

-- Indexes for performance
CREATE INDEX idx_faculty_department ON faculty(department);
CREATE INDEX idx_faculty_scopus_id ON faculty(scopus_id);
CREATE INDEX idx_faculty_active ON faculty(is_active);

COMMENT ON TABLE faculty IS 'Core faculty database with Scopus IDs';
COMMENT ON COLUMN faculty.last_synced IS 'Last time data was fetched from Scopus';


-- ============================================================================
-- 2. FACULTY METRICS (Pre-computed for instant rankings)
-- ============================================================================
CREATE TABLE faculty_metrics (
    id SERIAL PRIMARY KEY,
    faculty_id INTEGER REFERENCES faculty(id) ON DELETE CASCADE,
    h_index INTEGER DEFAULT 0,
    total_citations INTEGER DEFAULT 0,
    total_publications INTEGER DEFAULT 0,
    coauthor_count INTEGER DEFAULT 0,
    recent_publications INTEGER DEFAULT 0,
    publication_range_start INTEGER,
    publication_range_end INTEGER,
    autogenpub_score INTEGER DEFAULT 0,
    autogenpub_grade VARCHAR(5),
    q1_count INTEGER DEFAULT 0,
    q2_count INTEGER DEFAULT 0,
    q3_count INTEGER DEFAULT 0,
    q4_count INTEGER DEFAULT 0,
    unclassified_count INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(faculty_id)
);

-- Indexes for rankings
CREATE INDEX idx_metrics_faculty ON faculty_metrics(faculty_id);
CREATE INDEX idx_metrics_score ON faculty_metrics(autogenpub_score DESC);
CREATE INDEX idx_metrics_hindex ON faculty_metrics(h_index DESC);

COMMENT ON TABLE faculty_metrics IS 'Cached metrics for fast rankings';


-- ============================================================================
-- 3. PUBLICATIONS
-- ============================================================================
CREATE TABLE publications (
    id SERIAL PRIMARY KEY,
    scopus_id VARCHAR(100) UNIQUE NOT NULL,
    eid VARCHAR(100) UNIQUE,
    title TEXT NOT NULL,
    journal_name VARCHAR(500),
    issn VARCHAR(20),
    e_issn VARCHAR(20),
    doi VARCHAR(255),
    publication_year INTEGER,
    publication_date DATE,
    volume VARCHAR(50),
    issue VARCHAR(50),
    page_range VARCHAR(100),
    citations INTEGER DEFAULT 0,
    abstract TEXT,
    keywords TEXT,
    quartile VARCHAR(5),
    is_scopus_indexed BOOLEAN DEFAULT TRUE,
    added_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_pub_scopus_id ON publications(scopus_id);
CREATE INDEX idx_pub_year ON publications(publication_year DESC);
CREATE INDEX idx_pub_quartile ON publications(quartile);
CREATE INDEX idx_pub_issn ON publications(issn);


-- ============================================================================
-- 4. FACULTY_PUBLICATIONS (Many-to-many relationship)
-- ============================================================================
CREATE TABLE faculty_publications (
    id SERIAL PRIMARY KEY,
    faculty_id INTEGER REFERENCES faculty(id) ON DELETE CASCADE,
    publication_id INTEGER REFERENCES publications(id) ON DELETE CASCADE,
    author_position INTEGER,
    is_corresponding_author BOOLEAN DEFAULT FALSE,
    added_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(faculty_id, publication_id)
);

CREATE INDEX idx_fp_faculty ON faculty_publications(faculty_id);
CREATE INDEX idx_fp_publication ON faculty_publications(publication_id);


-- ============================================================================
-- 5. SUBJECT AREAS
-- ============================================================================
CREATE TABLE subject_areas (
    id SERIAL PRIMARY KEY,
    faculty_id INTEGER REFERENCES faculty(id) ON DELETE CASCADE,
    area_name VARCHAR(255) NOT NULL,
    abbreviation VARCHAR(10),
    frequency INTEGER DEFAULT 0,
    added_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_subject_faculty ON subject_areas(faculty_id);


-- ============================================================================
-- 6. JOURNALS (Scopus Serial Title API Cache)
-- ============================================================================
CREATE TABLE journals (
    id SERIAL PRIMARY KEY,
    source_id VARCHAR(50),
    journal_name VARCHAR(500) NOT NULL,
    issn VARCHAR(20),
    e_issn VARCHAR(20),
    publisher VARCHAR(255),
    sjr_score DECIMAL(10, 4),
    snip_score DECIMAL(10, 4),
    cite_score DECIMAL(10, 4),
    quartile VARCHAR(5),
    subject_quartiles JSONB,
    coverage_start_year INTEGER,
    coverage_end_year INTEGER,
    last_updated TIMESTAMP DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_journal_issn_unique ON journals(issn) WHERE issn IS NOT NULL;
CREATE INDEX idx_journal_name ON journals(journal_name);

COMMENT ON TABLE journals IS 'Cached journal data from Scopus Serial Title API';


-- ============================================================================
-- 7. SEARCH HISTORY (Deduplication built-in)
-- ============================================================================
CREATE TABLE search_history (
    id SERIAL PRIMARY KEY,
    search_type VARCHAR(50) NOT NULL,
    search_query TEXT,
    scopus_id VARCHAR(50),
    faculty_id INTEGER REFERENCES faculty(id) ON DELETE SET NULL,
    metadata JSONB,
    searched_at TIMESTAMP DEFAULT NOW()
);

-- Deduplicate: Same query within 1 hour = 1 record
CREATE UNIQUE INDEX idx_search_dedupe ON search_history(
    search_type, 
    COALESCE(scopus_id, search_query), 
    DATE_TRUNC('hour', searched_at)
);

CREATE INDEX idx_search_recent ON search_history(searched_at DESC);

COMMENT ON TABLE search_history IS 'Track all searches with automatic deduplication';


-- ============================================================================
-- 8. DEPARTMENT STATS (Aggregated metrics)
-- ============================================================================
CREATE TABLE department_stats (
    id SERIAL PRIMARY KEY,
    department VARCHAR(50) NOT NULL,
    total_faculty INTEGER DEFAULT 0,
    avg_h_index DECIMAL(10, 2),
    avg_autogenpub_score DECIMAL(10, 2),
    total_publications INTEGER DEFAULT 0,
    total_citations INTEGER DEFAULT 0,
    q1_publications INTEGER DEFAULT 0,
    q2_publications INTEGER DEFAULT 0,
    q3_publications INTEGER DEFAULT 0,
    q4_publications INTEGER DEFAULT 0,
    recent_publications INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(department)
);


-- ============================================================================
-- 9. API CACHE (Replace SQLite)
-- ============================================================================
CREATE TABLE api_cache (
    id SERIAL PRIMARY KEY,
    cache_key VARCHAR(500) UNIQUE NOT NULL,
    cache_value JSONB NOT NULL,
    ttl INTEGER DEFAULT 3600,
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP NOT NULL
);

CREATE INDEX idx_cache_key ON api_cache(cache_key);
CREATE INDEX idx_cache_expiry ON api_cache(expires_at);


-- ============================================================================
-- Initial Data
-- ============================================================================

-- Seed departments in department_stats
INSERT INTO department_stats (department, total_faculty) VALUES
    ('CSE', 0),
    ('ECE', 0),
    ('MECH', 0)
ON CONFLICT (department) DO NOTHING;


-- ============================================================================
-- Database Info
-- ============================================================================

SELECT 'Database schema created successfully!' as status;
SELECT 'Total tables: ' || COUNT(*) as table_count 
FROM information_schema.tables 
WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
