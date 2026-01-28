// src/components/common/DownloadReport.tsx
import { Printer } from 'lucide-react'

interface DownloadReportProps {
  targetId: string 
  fileName?: string
}

export function DownloadReport({ targetId, fileName }: DownloadReportProps) {
  const handlePrint = () => {
    // Set document title temporarily for the print filename
    const originalTitle = document.title
    if (fileName) {
      document.title = fileName
    }
    
    window.print()
    
    // Restore title
    if (fileName) {
      document.title = originalTitle
    }
  }

  return (
    <>
      <style>
        {`
          @media print {
            /* Hide non-printable elements */
            body * {
              visibility: hidden;
            }
            /* Show only the target container and its children */
            #${targetId}, #${targetId} * {
              visibility: visible;
            }
            #${targetId} {
              position: absolute;
              left: 0;
              top: 0;
              width: 100%;
              margin: 0;
              padding: 0;
              background: white !important;
            }
            
            /* Hide buttons inside the report during print */
            button, a[href^="/"], .no-print {
              display: none !important;
            }

            /* Ensure background colors print */
            * {
              -webkit-print-color-adjust: exact !important;
              print-color-adjust: exact !important;
            }
            
            /* Avoid breaking charts/cards across pages */
            .card, .stat-card {
                break-inside: avoid;
                page-break-inside: avoid;
            }
          }
        `}
      </style>
      <button
        onClick={handlePrint}
        className="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors text-sm font-medium shadow-sm"
      >
        <Printer className="w-4 h-4" />
        Print Report
      </button>
    </>
  )
}

