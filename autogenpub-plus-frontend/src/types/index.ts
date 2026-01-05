// src/types/index.ts
export interface Publication {
  title: string
  authors: string
  year: string
  journal: string
  doi: string
  abstract: string
}

export interface FacultyStats {
  h_index: string
  citation_count: string
  document_count: string
  coauthor_count?: string
  publication_range?: string
}

export interface FacultySummary {
  subjects: string
  autogenpub_score: number
}

export interface GitamProfile {
  name: string
  position: string
  department: string
  bio: string
  education: string
  expertise: string[]
  books: string[]
  publications: string[]
  url: string
  photo: string
}

export interface FacultyData {
  author_name: string
  summary: FacultySummary
  stats: FacultyStats
  scopus_pubs: Publication[]
  gitam_profile: GitamProfile | null
  gemini_summary: string
  charts: {
    years: number[]
    pub_count: number[]
    expertise_cloud: { text: string; value: number }[]  // Fixed: added
    citation_trend: { year: number; citations: number }[]  // Fixed: added example
  }
}

export interface SearchResponse {
  data: {
    scopus_id: string
    name: string
    source: string
  }[]
}

export interface FacultyResponse {
  data: FacultyData
}

export interface CompareFaculty {
  name: string
  score: number
  stats: FacultyStats
  top_publication: Publication | null
  subjects: string
}

export interface CompareScores {
  faculty1_score: number
  faculty2_score: number
  differential: number
  leader: 'Faculty 1' | 'Faculty 2' | 'Tie'
}

export interface CompareResponse {
  data: {
    faculty1: CompareFaculty
    faculty2: CompareFaculty
    scores: CompareScores
    gemini_comparison: string
    warnings: string[]
  }
}