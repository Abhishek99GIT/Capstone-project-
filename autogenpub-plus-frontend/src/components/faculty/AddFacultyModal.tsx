import { useState } from 'react'
import { Plus, X, Loader2, Check } from 'lucide-react'
import { quickAddFaculty, previewFaculty } from '@/api/client'

interface AddFacultyModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  defaultDepartment?: string
}

const DEPARTMENTS = ['CSE', 'ECE', 'MECH', 'CIVIL', 'EEE', 'CSBS', 'Other']

export function AddFacultyModal({ isOpen, onClose, onSuccess, defaultDepartment = 'CSE' }: AddFacultyModalProps) {
  const [scopusId, setScopusId] = useState('')
  const [department, setDepartment] = useState(defaultDepartment)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  // Preview state
  const [previewData, setPreviewData] = useState<any>(null)

  if (!isOpen) return null

  const handlePreview = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!scopusId.trim()) return

    setLoading(true)
    setError('')
    
    try {
      const cleanId = scopusId.replace(/[^0-9]/g, '')
      if (!cleanId) throw new Error('Invalid Scopus ID')
      
      const res = await previewFaculty(cleanId)
      setPreviewData(res.data)
      setScopusId(cleanId) // Ensure clean ID is used
    } catch (err: any) {
      console.error('Preview error:', err)
      setError(err.response?.data?.detail || 'Failed to preview faculty. Check ID.')
    } finally {
      setLoading(false)
    }
  }

  const handleConfirm = async () => {
    setLoading(true)
    setError('')
    setSuccess(false)

    try {
      // Call API
      await quickAddFaculty(scopusId, department)

      // Handle success
      setSuccess(true)
      setTimeout(() => {
        setSuccess(false)
        setPreviewData(null)
        setScopusId('')
        onSuccess?.()
        onClose()
      }, 1500)

    } catch (err: any) {
      console.error('Add faculty error:', err)
      setError(err.response?.data?.detail || 'Failed to add faculty.')
    } finally {
      setLoading(false)
    }
  }

  const reset = () => {
    setPreviewData(null)
    setError('')
    setScopusId('')
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md mx-4 overflow-hidden animate-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Plus className="w-5 h-5 text-primary-600" />
            Add Faculty
          </h2>
          <button 
            onClick={onClose}
            className="p-1 hover:bg-gray-100 rounded-full transition-colors"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6">
          {!previewData ? (
            <form onSubmit={handlePreview} className="space-y-4">
              {/* Scopus ID Input */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Scopus Author ID
                </label>
                <input
                  type="text"
                  value={scopusId}
                  onChange={(e) => setScopusId(e.target.value)}
                  placeholder="e.g. 57201234567"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition-all"
                  autoFocus
                />
                <p className="text-xs text-gray-500 mt-1">
                  Enter the numerical Scopus ID from the author's profile URL.
                </p>
              </div>

              {/* Department Selection */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Department
                </label>
                <select
                  value={department}
                  onChange={(e) => setDepartment(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 outline-none"
                >
                  {DEPARTMENTS.map(dept => (
                    <option key={dept} value={dept}>{dept}</option>
                  ))}
                </select>
              </div>

              {/* Error Message */}
              {error && (
                <div className="p-3 bg-red-50 text-red-600 text-sm rounded-lg">
                  {error}
                </div>
              )}

              {/* Actions */}
              <div className="flex gap-3 mt-6">
                <button
                  type="button"
                  onClick={() => {
                  reset()
                  onClose()
                }}
                  className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg font-medium transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading || !scopusId}
                  className="flex-1 px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg font-medium transition-colors flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Fetching...
                    </>
                  ) : (
                    'Preview'
                  )}
                </button>
              </div>
            </form>
          ) : (
            <div className="space-y-4">
              <div className="p-4 bg-gray-50 rounded-lg border border-gray-100">
                <h3 className="font-semibold text-gray-900 text-lg">{previewData.name}</h3>
                <div className="text-sm text-gray-600 mt-1 space-y-1">
                  <p><span className="font-medium">Department:</span> {department}</p>
                  <p><span className="font-medium">Affiliation:</span> {previewData.affiliation}</p>
                  <p><span className="font-medium">Scopus ID:</span> {previewData.scopus_id}</p>
                  <div className="flex gap-4 mt-2 text-xs text-gray-500">
                     <span>Docs: {previewData.document_count}</span>
                     <span>Citations: {previewData.citation_count}</span>
                     <span>H-Index: {previewData.h_index}</span>
                  </div>
                </div>
              </div>

               {/* Error Message */}
               {error && (
                <div className="p-3 bg-red-50 text-red-600 text-sm rounded-lg">
                  {error}
                </div>
              )}

              {/* Success Message */}
              {success && (
                <div className="p-3 bg-green-50 text-green-700 text-sm rounded-lg flex items-center gap-2">
                  <Check className="w-4 h-4" />
                  Faculty added & synced successfully!
                </div>
              )}

              <div className="flex gap-3 mt-6">
                <button
                  type="button"
                  onClick={() => setPreviewData(null)}
                  disabled={loading || success}
                  className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg font-medium transition-colors"
                >
                  Back
                </button>
                <button
                  type="button"
                  onClick={handleConfirm}
                  disabled={loading || success}
                  className="flex-1 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium transition-colors flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Syncing...
                    </>
                  ) : (
                    'Confirm & Add'
                  )}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
