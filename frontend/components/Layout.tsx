import React, { useState, useEffect } from 'react';
import { Moon, Sun, Menu, X, Github, Globe, Database, Zap } from 'lucide-react';
import UrlPanel from './UrlPanel';
import ChatPanel from './ChatPanel';
import { api } from '../services/api';

interface LayoutProps {
  children?: React.ReactNode;
}

export default function Layout({}: LayoutProps) {
  const [theme, setTheme] = useState<'light' | 'dark'>('dark');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [currentUrl, setCurrentUrl] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [backendInfo, setBackendInfo] = useState<{
    indexed_urls: number;
    llm_provider: string;
    status: string;
  } | null>(null);
  const [isMobile, setIsMobile] = useState(false);

  // Check if mobile
  useEffect(() => {
    const check = () => setIsMobile(window.innerWidth < 768);
    check();
    window.addEventListener('resize', check);
    return () => window.removeEventListener('resize', check);
  }, []);

  // Fetch backend status periodically
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const status = await api.status();
        setBackendInfo({
          indexed_urls: status.indexed_urls,
          llm_provider: status.llm_provider,
          status: status.status,
        });
      } catch {
        setBackendInfo(null);
      }
    };
    fetchStatus();
    const interval = setInterval(fetchStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  // Close mobile sidebar when URL is set
  useEffect(() => {
    if (currentUrl && isMobile) {
      setMobileSidebarOpen(false);
    }
  }, [currentUrl, isMobile]);

  const toggleTheme = () => {
    setTheme(prev => prev === 'dark' ? 'light' : 'dark');
    document.documentElement.classList.toggle('dark');
  };

  const handleScrape = async (url: string, crawl: boolean) => {
    setCurrentUrl(url);
    setIsProcessing(true);
    try {
      await api.scrape(url, crawl);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSummarize = async (url: string) => {
    setCurrentUrl(url);
    setIsProcessing(true);
    try {
      await api.summarize(url);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleKeywords = async (url: string) => {
    setCurrentUrl(url);
    setIsProcessing(true);
    try {
      await api.keywords(url);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleQuestions = async (url: string) => {
    setCurrentUrl(url);
    setIsProcessing(true);
    try {
      await api.questions(url);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="h-screen flex flex-col bg-[rgb(var(--color-bg))]">
      {/* Top Navigation */}
      <header className="flex items-center justify-between px-3 md:px-4 py-2 border-b border-[rgb(var(--color-border))] bg-[rgb(var(--color-surface))]/50 backdrop-blur-xl z-30">
        <div className="flex items-center gap-2 md:gap-3">
          {/* Mobile menu toggle */}
          {isMobile && (
            <button
              onClick={() => setMobileSidebarOpen(!mobileSidebarOpen)}
              className="p-1.5 rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors"
            >
              {mobileSidebarOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>
          )}
          {/* Desktop sidebar toggle */}
          {!isMobile && (
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-1.5 rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors"
            >
              <Menu className="w-4 h-4" />
            </button>
          )}
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-500 to-violet-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <svg className="w-4 h-4 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10" />
                <path d="M12 6v6l4 2" />
              </svg>
            </div>
            <div>
              <h1 className="text-sm font-semibold text-[rgb(var(--color-text))]">
                URL Knowledge Assistant
              </h1>
              <p className="text-[10px] text-[rgb(var(--color-text-secondary))] hidden sm:block">
                AI-powered Web Q&A
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 md:gap-2">
          {/* Backend status badge (desktop) */}
          {backendInfo && !isMobile && (
            <div className="hidden md:flex items-center gap-2 px-2.5 py-1 rounded-lg bg-[rgb(var(--color-surface))] border border-[rgb(var(--color-border))]">
              <span className={`w-1.5 h-1.5 rounded-full ${backendInfo.status === 'healthy' ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
              <span className="text-[10px] text-[rgb(var(--color-text-secondary))]">
                {backendInfo.indexed_urls.toLocaleString()} pages
              </span>
            </div>
          )}
          <button
            onClick={toggleTheme}
            className="p-2 rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors text-[rgb(var(--color-text-secondary))] hover:text-[rgb(var(--color-text))]"
            title="Toggle theme"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            className="p-2 rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors text-[rgb(var(--color-text-secondary))] hover:text-[rgb(var(--color-text))]"
          >
            <Github className="w-4 h-4" />
          </a>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden relative">
        {/* Mobile overlay */}
        {isMobile && mobileSidebarOpen && (
          <div
            className="fixed inset-0 bg-black/50 z-40"
            onClick={() => setMobileSidebarOpen(false)}
          />
        )}

        {/* Left Panel - URL Input */}
        <div className={`${
          isMobile
            ? `fixed left-0 top-0 h-full w-80 z-50 transition-transform duration-300 ${
                mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
              }`
            : `${sidebarOpen ? 'w-80' : 'w-0'} transition-all duration-300`
        } border-r border-[rgb(var(--color-border))] overflow-hidden flex-shrink-0 bg-[rgb(var(--color-bg))]`}>
          <UrlPanel
            currentUrl={currentUrl}
            onUrlChange={setCurrentUrl}
            isProcessing={isProcessing}
            onScrape={handleScrape}
            onSummarize={handleSummarize}
            onKeywords={handleKeywords}
            onQuestions={handleQuestions}
          />
        </div>

        {/* Right Panel - Chat */}
        <div className="flex-1 flex flex-col overflow-hidden">
          <ChatPanel url={currentUrl} />
        </div>
      </div>

      {/* Bottom Status Bar (mobile) */}
      {isMobile && backendInfo && (
        <div className="flex items-center justify-between px-4 py-1.5 border-t border-[rgb(var(--color-border))] bg-[rgb(var(--color-surface))]/50 text-[10px] text-[rgb(var(--color-text-secondary))]">
          <div className="flex items-center gap-2">
            <Database className="w-3 h-3" />
            <span>{backendInfo.indexed_urls.toLocaleString()} indexed</span>
          </div>
          <div className="flex items-center gap-1">
            <Zap className="w-3 h-3" />
            <span className="truncate max-w-[120px]">{backendInfo.llm_provider.split(':')[0]}</span>
          </div>
          <span className={`w-1.5 h-1.5 rounded-full ${backendInfo.status === 'healthy' ? 'bg-green-500' : 'bg-red-500'}`} />
        </div>
      )}
    </div>
  );
}
