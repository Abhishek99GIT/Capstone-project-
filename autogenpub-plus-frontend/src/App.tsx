// src/App.tsx
import { lazy, Suspense, useState } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Header } from '@/components/layout/Header'
import { Footer } from '@/components/layout/Footer'
import { Sidebar, SidebarToggle } from '@/components/layout/Sidebar'
import { Loader2 } from 'lucide-react'

// Lazy load pages for code splitting
const Home = lazy(() => import('@/pages/Home').then(module => ({ default: module.Home })))
const FacultyProfile = lazy(() => import('@/pages/FacultyProfile').then(module => ({ default: module.FacultyProfile })))
const Compare = lazy(() => import('@/pages/Compare').then(module => ({ default: module.Compare })))
const BatchReport = lazy(() => import('@/pages/BatchReport').then(module => ({ default: module.BatchReport })))
const ScopusSearch = lazy(() => import('@/pages/ScopusSearch').then(module => ({ default: module.ScopusSearch })))
const DepartmentDashboard = lazy(() => import('@/pages/DepartmentDashboard').then(module => ({ default: module.DepartmentDashboard })))
const DeanComparison = lazy(() => import('@/pages/DeanComparison').then(module => ({ default: module.DeanComparison })))
const AdminPanel = lazy(() => import('@/pages/AdminPanel').then(module => ({ default: module.AdminPanel })))
const NotFound = lazy(() => import('@/pages/NotFound').then(module => ({ default: module.NotFound })))

// Loading fallback
const PageLoader = () => (
  <div className="flex items-center justify-center min-h-[50vh]">
    <Loader2 className="w-8 h-8 animate-spin text-primary-500" />
  </div>
)

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true)

  return (
    <BrowserRouter>
      <div className="min-h-screen flex flex-col">
        <Header />
        
        {/* Sidebar */}
        <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        {!sidebarOpen && <SidebarToggle onClick={() => setSidebarOpen(true)} />}
        
        {/* Main content - shifts right when sidebar is open */}
        <main className={`flex-1 transition-all duration-300 ${sidebarOpen ? 'ml-72' : 'ml-0'}`}>
          <Suspense fallback={<PageLoader />}>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/faculty/:scopusId" element={<FacultyProfile />} />
              <Route path="/compare" element={<Compare />} />
              <Route path="/batch" element={<BatchReport />} />
              <Route path="/tools/scopus-search" element={<ScopusSearch />} />
              <Route path="/department/:deptCode" element={<DepartmentDashboard />} />
              <Route path="/dean-comparison" element={<DeanComparison />} />
              <Route path="/admin" element={<AdminPanel />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </main>
        
        <Footer />
      </div>
    </BrowserRouter>
  )
}