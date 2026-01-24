// src/components/layout/Footer.tsx
import { Heart, Github, Mail } from 'lucide-react'

export function Footer() {
  return (
    <footer className="mt-auto border-t border-gray-200 bg-white/50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-sm text-gray-600 flex items-center gap-1">
            Made with <Heart className="w-4 h-4 text-red-500 fill-current" /> by GITAM Students
          </p>
          
          <div className="flex items-center gap-4">
            <a
              href="https://github.com/Abhishek99GIT/"
              target="_blank"
              rel="noopener noreferrer"
              className="text-gray-600 hover:text-primary-600 transition-colors"
            >
              <Github className="w-5 h-5" />
            </a>
            <a
              href="mailto:abhishekkolloju99@gmail.com"
              className="text-gray-600 hover:text-primary-600 transition-colors"
            >
              <Mail className="w-5 h-5" />
            </a>
          </div>
        </div>
      </div>
    </footer>
  )
}
