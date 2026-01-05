// src/api/client.ts
import axios from 'axios'
import type { FacultyResponse, CompareResponse } from '@/types'

const api = axios.create({
  baseURL: '/api',
  timeout: 150000,
})


// Search by name → returns array
export const searchFaculty = (name: string): Promise<{ data: { scopus_id: string; name: string }[] }> =>
  api.get(`/search?name=${encodeURIComponent(name)}`)

// Direct dashboard by ID
export const getDashboard = (id: string): Promise<FacultyResponse> =>
  api.get(`/dashboard?scopus_id=${id}`)

export const compareFaculty = (id1: string, id2: string): Promise<CompareResponse> =>
  api.get(`/compare?faculty1_id=${id1}&faculty2_id=${id2}`)