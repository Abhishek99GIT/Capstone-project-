import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Loader2, FileSpreadsheet, AlertCircle, CheckCircle2, FileText } from 'lucide-react'
import { getBatchDetails } from '@/api/client'
import * as XLSX from 'xlsx'

export function BatchReport() {
  const [inputIds, setInputIds] = useState('')
  const [results, setResults] = useState<any[]>([])
  const [failedIds, setFailedIds] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleProcess = async () => {
    // Parse IDs (split by newline or comma)
    const ids = inputIds
      .split(/[\n,]/)
      .map(id => id.trim())
      .filter(id => id.length > 0)
    
    if (ids.length === 0) {
      setError('Please enter at least one Scopus ID.')
      return
    }

    setLoading(true)
    setError('')
    setResults([])
    setFailedIds([])

    try {
      const response = await getBatchDetails(ids)
      setResults(response.data.results)
      setFailedIds(response.data.failed_ids)
    } catch (err: any) {
      console.error(err)
      setError(err.message || 'Batch processing failed.')
    } finally {
      setLoading(false)
    }
  }

  // Prepare data for export
  const getExportData = () => {
    return results.map(r => ({
        Name: r.author_info.name,
        'Scopus ID': r.author_info.scopus_id,
        Affiliation: r.author_info.affiliation_current,
        'H-Index': r.stats.h_index,
        Citations: r.stats.citation_count,
        Publications: r.stats.document_count,
        'Citations/Pub': r.stats.document_count > 0 ? (r.stats.citation_count / r.stats.document_count).toFixed(2) : '0',
        'Co-authors': r.stats.coauthor_count,
        'Pub Range': `${r.stats.publication_range.start}-${r.stats.publication_range.end}`,
        Score: r.score.score,
        'Subject Areas': r.subject_areas.map((s: any) => s.area).join('; ')
    }))
  }

  const handleExportCSV = () => {
    if (results.length === 0) return
    
    const data = getExportData()
    const worksheet = XLSX.utils.json_to_sheet(data)
    const csvOutput = XLSX.utils.sheet_to_csv(worksheet)
    
    const blob = new Blob([csvOutput], { type: 'text/csv;charset=utf-8;' })
    const link = document.createElement('a')
    const url = URL.createObjectURL(blob)
    link.setAttribute('href', url)
    link.setAttribute('download', `faculty_batch_report_${new Date().toISOString().slice(0, 10)}.csv`)
    link.style.visibility = 'hidden'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }

  const handleExportXLSX = () => {
        if (results.length === 0) return

        const data = getExportData()
        const worksheet = XLSX.utils.json_to_sheet(data)
        const workbook = XLSX.utils.book_new()
        XLSX.utils.book_append_sheet(workbook, worksheet, "Faculty Report")
        
        // Adjust column widths
        const wscols = [
            { wch: 25 }, // Name
            { wch: 15 }, // ID
            { wch: 30 }, // Affiliation
            { wch: 10 }, // H-Index
            { wch: 10 }, // Citations
            { wch: 12 }, // Pubs
            { wch: 12 }, // Cit/Pub
            { wch: 12 }, // Co-authors
            { wch: 12 }, // Range
            { wch: 8 },  // Score
            { wch: 50 }  // Subjects
        ]
        worksheet['!cols'] = wscols

        XLSX.writeFile(workbook, `faculty_batch_report_${new Date().toISOString().slice(0, 10)}.xlsx`)
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      <Link to="/" className="inline-flex items-center gap-2 text-gray-600 hover:text-primary-600 mb-6 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        Back to Home
      </Link>

      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
          <FileSpreadsheet className="w-8 h-8 text-primary-600" />
          Batch Faculty Report
        </h1>
        <p className="text-gray-600 mt-2">
          Generate reports for multiple faculty members at once. Paste Scopus IDs below.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-8">
        {/* Input Section */}
        <div className="lg:col-span-1 space-y-4">
          <div className="card p-6 bg-white shadow-md">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Scopus IDs (one per line)
            </label>
            <textarea
              className="w-full h-64 p-3 border rounded-lg focus:ring-2 focus:ring-primary-500 font-mono text-sm"
              placeholder={'57200277800\n57194553200\n...'}
              value={inputIds}
              onChange={(e) => setInputIds(e.target.value)}
              disabled={loading}
            />
            <div className="mt-4 flex justify-between items-center">
              <span className="text-xs text-gray-500">
                {inputIds.split('\n').filter(x => x.trim()).length} IDs detected
              </span>
              <button
                onClick={handleProcess}
                disabled={loading || !inputIds.trim()}
                className="btn-primary flex items-center gap-2"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                Generate Report
              </button>
            </div>
            {error && (
              <div className="mt-4 p-3 bg-error-50 text-error-600 rounded-lg text-sm flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {error}
              </div>
            )}
          </div>
          
          {/* Failed IDs Handling */}
          {failedIds.length > 0 && (
             <div className="card p-4 bg-error-50 border border-error-100">
                <h3 className="font-bold text-error-700 text-sm mb-2">Failed IDs ({failedIds.length})</h3>
                <div className="bg-white p-2 rounded border border-error-200 text-xs font-mono text-error-600 max-h-32 overflow-y-auto">
                    {failedIds.join('\n')}
                </div>
             </div>
          )}
        </div>

        {/* Results Section */}
        <div className="lg:col-span-2">
          <div className="card bg-white shadow-md overflow-hidden flex flex-col h-full">
             <div className="p-4 border-b border-gray-100 flex justify-between items-center bg-gray-50">
                <h2 className="font-bold text-gray-700">Results ({results.length})</h2>
                <div className="flex gap-2">
                    <button
                        onClick={handleExportCSV}
                        disabled={results.length === 0}
                        className="text-sm border border-gray-300 bg-white px-3 py-1.5 rounded-lg hover:bg-gray-50 text-gray-700 flex items-center gap-2 disabled:opacity-50"
                    >
                        <FileText className="w-4 h-4" />
                        CSV
                    </button>
                    <button
                        onClick={handleExportXLSX}
                        disabled={results.length === 0}
                        className="text-sm border border-green-600 bg-green-50 px-3 py-1.5 rounded-lg hover:bg-green-100 text-green-700 flex items-center gap-2 disabled:opacity-50 font-medium"
                    >
                        <FileSpreadsheet className="w-4 h-4" />
                        Excel
                    </button>
                </div>
             </div>
             
             <div className="overflow-x-auto flex-1">
                 {results.length === 0 ? (
                     <div className="h-64 flex flex-col items-center justify-center text-gray-400">
                         {loading ? (
                             <>
                                <Loader2 className="w-8 h-8 animate-spin mb-2 text-primary-400" />
                                <p>Processing batch...</p>
                             </>
                         ) : (
                             <>
                                <FileSpreadsheet className="w-12 h-12 mb-2 opacity-20" />
                                <p>No results yet. Enter IDs to start.</p>
                             </>
                         )}
                     </div>
                 ) : (
                     <table className="w-full text-sm text-left">
                         <thead className="bg-gray-50 text-gray-600 font-medium border-b border-gray-200">
                             <tr>
                                 <th className="px-4 py-3">Name</th>
                                 {/* 6 Metric Columns */}
                                 <th className="px-4 py-3 text-center">H-Index</th>
                                 <th className="px-4 py-3 text-center">Docs</th>
                                 <th className="px-4 py-3 text-center">Citations</th>
                                 <th className="px-4 py-3 text-center">Co-authors</th>
                                 <th className="px-4 py-3 text-center">Range</th>
                                 <th className="px-4 py-3 text-center">Score</th>
                             </tr>
                         </thead>
                         <tbody className="divide-y divide-gray-100">
                             {results.map((r, idx) => (
                                 <tr key={idx} className="hover:bg-gray-50 transition-colors">
                                     <td className="px-4 py-3 font-medium text-gray-900">
                                         <Link to={`/faculty/${r.author_info.scopus_id}`} target="_blank" className="hover:text-primary-600 hover:underline">
                                             {r.author_info.name}
                                         </Link>
                                         <div className="text-xs text-gray-400 font-mono truncate max-w-[150px]" title={r.author_info.affiliation_current}>
                                            {r.author_info.affiliation_current}
                                         </div>
                                     </td>
                                     <td className="px-4 py-3 text-center font-bold text-gray-700">{r.stats.h_index}</td>
                                     <td className="px-4 py-3 text-center text-gray-600">{r.stats.document_count}</td>
                                     <td className="px-4 py-3 text-center text-gray-600">{r.stats.citation_count.toLocaleString()}</td>
                                     <td className="px-4 py-3 text-center text-gray-600">{r.stats.coauthor_count}</td>
                                     <td className="px-4 py-3 text-center text-gray-500 text-xs whitespace-nowrap">
                                        {r.stats.publication_range.start}-{r.stats.publication_range.end}
                                     </td>
                                     <td className="px-4 py-3 text-center">
                                         <span className={`inline-block px-2 py-0.5 rounded text-xs font-bold ${
                                             r.score.score >= 80 ? 'bg-success-100 text-success-700' :
                                             r.score.score >= 60 ? 'bg-primary-100 text-primary-700' :
                                             'bg-warning-100 text-warning-700'
                                         }`}>
                                             {r.score.score}
                                         </span>
                                     </td>
                                 </tr>
                             ))}
                         </tbody>
                     </table>
                 )}
             </div>
          </div>
        </div>
      </div>
    </div>
  )
}
