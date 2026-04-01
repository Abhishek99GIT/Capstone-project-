# 🚀 AutoGenPub+ Pro
### Next-Gen AI-Powered Research Intelligence System

![Project Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge&logo=git)
![License](https://img.shields.io/badge/License-Proprietary-blue?style=for-the-badge)
![Tech Stack](https://img.shields.io/badge/Stack-AI--Driven-blueviolet?style=for-the-badge)

---

## 🌟 The AI-First Research Hub

**AutoGenPub+ Pro** is a cutting-edge academic analytics platform that transcends traditional data tracking. It is a centralized **Intelligence Hub** designed to revolutionize how institutions interpret research impact through the power of Artificial Intelligence.

By integrating advanced Large Language Models (LLMs), the system doesn't just display numbers—it **synthesizes meaning**. It automates the extraction of complex research patterns, providing a qualitative narrative alongside quantitative metrics.

## 🎯 Impact & AI Vision

In the modern academic landscape, data without context is noise. AutoGenPub+ Pro transforms this noise into a clear research strategy:

*   **🧠 Deep AI Synthesis**: Utilizing state-of-the-art LLMs (Gemini 2.5) to analyze years of research abstracts and instantly generate comprehensive profile summaries.
*   **⚡ Automated Intelligence**: Replace manual literature reviews and profile assessments with AI-driven qualitative evaluations.
*   **📊 Narrative Benchmarking**: Go beyond simple metrics; use AI to understand the *thematic influence* of a researcher compared to their peers.
*   **📈 Intelligent Growth Tracking**: Predictive visualization of research trajectory powered by historical data and pattern recognition.

## 🛠️ Intelligent Tech Stack

Built with a high-performance, asynchronous architecture focused on massive data synthesis and AI integration.

### **Intelligence Layer (The Brain)**
*   **Advanced LLM Integration**: Deep integration with **Gemini 2.5 Flash** and **OpenAI GPT** models for semantic analysis and text generation.
*   **Pattern Recognition**: Custom algorithms to identify emerging research themes and collaboration clusters.

### **Backend (The Engine)**
*   **Python 3.13** & **FastAPI**: Asynchronous core capable of handling heavy AI inference and data retrieval concurrently.
*   **Robust Data Piping**: Fail-safe retry logic and data validation to ensure reliable AI inputs.

### **Frontend (The Interface)**
*   **React 19** & **Vite**: Modern UI framework for real-time data response.
*   **TailwindCSS**: Elegant glassmorphic design that puts data and AI insights front and center.
*   **Integrated Visuals**: Dynamic charts and AI breakdown cards for intuitive understanding.

## ✨ Key AI-Driven Features

1.  **🤖 AI Faculty Profile Summary**: One-click generation of professional research summaries detailing expertise, impact, and future potential.
2.  **🆚 Smart Comparison Matrix**: Side-by-side AI analysis of two researchers, highlighting unique strengths and collaborative potential.
3.  **📦 AI-Enhanced Batch Processing**: Process entire departments with AI-generated labels and impact categorization.
4.  **� Intelligent Global Search**: Semantic search capabilities to locate researchers across global databases based on keywords and affiliation.
5.  **📑 Insightful Reporting**: Professional PDF/Excel exports that include both raw data and high-level AI summaries.

---

<p align="center">
  <i>Developed for the 7th Semester Capstone Project • GITAM University</i>
</p>

---

## ?? Setup & Quick Start

### Prerequisites
- Python 3.11+ and Node.js 18+
- PostgreSQL running on `localhost:5432`
- Scopus API key and Gemini API key

### 1. Database Setup (first time only)
```powershell
psql -U postgres -c "CREATE DATABASE autogenpub_db;"
psql -U postgres -d autogenpub_db -f Backend/database/schema.sql
cd Backend && python populate_faculty.py
```

### 2. Backend
```powershell
cd Backend
python -m venv venv_backend
.\venv_backend\Scripts\Activate
pip install -r requirements.txt
pip install pydantic-settings httpx asyncpg
uvicorn app.main:app --host localhost --port 8000 --reload
```

### 3. Frontend (new terminal)
```powershell
cd autogenpub-plus-frontend && npm install && npm run dev
```

- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Frontend**: http://localhost:5173
