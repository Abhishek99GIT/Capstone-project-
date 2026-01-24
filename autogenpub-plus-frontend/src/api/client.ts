// src/api/client.ts
import axios from 'axios'
import type { FacultyResponse, CompareResponse } from '@/types'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1',
  timeout: 150000,
})


// Search by name → returns results array
export const searchFaculty = async (name: string) => {
  const response = await api.get(`/search?name=${encodeURIComponent(name)}`)
  return { data: response.data.results || [] }
}

// Quick stats (lightweight)
export const getQuickStats = (id: string) =>
  api.get(`/faculty/${id}/stats`)

// Direct dashboard by ID
export const getDashboard = (id: string, includeAi: boolean = true): Promise<FacultyResponse> =>
  api.get(`/faculty/${id}?include_ai=${includeAi}`)

export const getBatchDetails = (ids: string[]): Promise<any> =>
  api.post('/faculty/batch/details', { scopus_ids: ids })

export const findAuthors = (name: string, affiliation: string = 'gitam'): Promise<any> =>
  api.get(`/faculty/search?name=${encodeURIComponent(name)}&affiliation=${encodeURIComponent(affiliation)}`)

export const compareFaculty = (id1: string, id2: string): Promise<CompareResponse> =>
  api.get(`/compare?faculty1_id=${id1}&faculty2_id=${id2}`)