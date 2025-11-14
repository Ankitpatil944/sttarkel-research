import React, { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link, useLocation, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { Sparkles, ArrowRight } from 'lucide-react'
import DocumentUpload from './components/DocumentUpload'
import DocumentList from './components/DocumentList'
import ChatInterface from './components/ChatInterface'
import ResearchTools from './components/ResearchTools'
import AcademicSearch from './components/AcademicSearch'
import './App.css'

function AppContent() {
  const [selectedDocuments, setSelectedDocuments] = useState([])
  const [refreshTrigger, setRefreshTrigger] = useState(0)
  const [activeTab, setActiveTab] = useState('documents')
  const location = useLocation()
  const navigate = useNavigate()

  // Animated word rotation for heading
  const words = ["Analyzes", "Summarizes", "Researches"]
  const [currentWordIndex, setCurrentWordIndex] = useState(0)

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentWordIndex((prevIndex) => (prevIndex + 1) % words.length)
    }, 2500)
    return () => clearInterval(interval)
  }, [words.length])

  // Sync active tab with route
  useEffect(() => {
    const path = location.pathname
    if (path === '/') setActiveTab('documents')
    else if (path === '/search') setActiveTab('search')
    else if (path === '/chat') setActiveTab('chat')
    else if (path === '/research') setActiveTab('research')
    else if (path === '/paper') setActiveTab('paper')
  }, [location.pathname])

  const handleTabChange = (tab) => {
    setActiveTab(tab)
    if (tab === 'documents') navigate('/')
    else if (tab === 'search') navigate('/search')
    else if (tab === 'chat') navigate('/chat')
    else if (tab === 'research') navigate('/research')
    else if (tab === 'paper') navigate('/paper')
  }

  const handleUploadSuccess = () => {
    setRefreshTrigger(prev => prev + 1)
  }

  return (
    <div className="app">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-content">
          <motion.div
            className="hero-badge-container"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            <Sparkles className="hero-sparkle" />
            <span>AI-Powered Research Assistant</span>
          </motion.div>

          <motion.h1
            className="hero-title"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
          >
            <span className="hero-title-blue">Research Assistant That </span>
            <span className="hero-title-rotating">
              <AnimatePresence mode="wait">
                <motion.span
                  key={currentWordIndex}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  transition={{ duration: 0.5 }}
                  className="hero-title-blue"
                >
                  {words[currentWordIndex]}
                </motion.span>
              </AnimatePresence>
            </span>
          </motion.h1>

          <motion.div
            className="hero-buttons"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.7 }}
          >
            <motion.button
              className="button hero-button-primary"
              onClick={() => handleTabChange('documents')}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.5, delay: 0.8 }}
            >
              Get Started
              <ArrowRight className="hero-arrow" />
            </motion.button>
          </motion.div>
        </div>
      </section>

      {/* Toggle Options */}
      <div className="toggle-section">
        <div className="toggle-container">
          <button
            className={`toggle-button ${activeTab === 'documents' ? 'active' : ''}`}
            onClick={() => handleTabChange('documents')}
          >
            Documents
          </button>
          <button
            className={`toggle-button ${activeTab === 'search' ? 'active' : ''}`}
            onClick={() => handleTabChange('search')}
          >
            Search Papers
          </button>
          <button
            className={`toggle-button ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => handleTabChange('chat')}
          >
            Chat
          </button>
          <button
            className={`toggle-button ${activeTab === 'research' ? 'active' : ''}`}
            onClick={() => handleTabChange('research')}
          >
            Research Tools
          </button>
          <button
            className={`toggle-button ${activeTab === 'paper' ? 'active' : ''}`}
            onClick={() => handleTabChange('paper')}
          >
            Make Your Research Paper
          </button>
        </div>
      </div>

      <main className="main-content">
        <Routes>
          <Route
            path="/"
            element={
              <div className="documents-page">
                <DocumentUpload onUploadSuccess={handleUploadSuccess} />
                <DocumentList
                  key={refreshTrigger}
                  selectedDocuments={selectedDocuments}
                  setSelectedDocuments={setSelectedDocuments}
                />
              </div>
            }
          />
          <Route
            path="/search"
            element={<AcademicSearch />}
          />
          <Route
            path="/chat"
            element={
              <ChatInterface selectedDocuments={selectedDocuments} />
            }
          />
          <Route
            path="/research"
            element={
              <ResearchTools selectedDocuments={selectedDocuments} />
            }
          />
          <Route
            path="/paper"
            element={
              <ResearchTools selectedDocuments={selectedDocuments} initialTab="paper" />
            }
          />
        </Routes>
      </main>
    </div>
  )
}

function App() {
  return (
    <Router>
      <AppContent />
    </Router>
  )
}

export default App

