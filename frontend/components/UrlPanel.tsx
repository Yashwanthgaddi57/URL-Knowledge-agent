import React, { useState, useCallback, useEffect, useRef } from 'react';
import {
  Globe,
  Loader2,
  CheckCircle2,
  XCircle,
  Search,
  ChevronDown,
  Pin,
  Clock,
  Trash2,
  AlertTriangle,
  History,
  MessageSquare,
  RefreshCw,
  ExternalLink,
  X,
} from 'lucide-react';
import { api, HistoryItem } from '../services/api';

interface RecentUrl {
  url: string;
  timestamp: Date;
  pinned?: boolean;
}

interface Toast {
  id: string;
  type: 'success' | 'error' | 'info';
  message: string;
}

interface UrlPanelProps {
  currentUrl: string;
  onUrlChange: (url: string) => void;
  isProcessing: boolean;
  onScrape: (url: string, crawl: boolean) => Promise<void>;
  onSummarize: (url: string) => Promise<void>;
  onKeywords: (url: string) => Promise<void>;
  onQuestions: (url: string) => Promise<void>;
}

function ToastItem({ toast, onDismiss }: { toast: Toast; onDismiss: (id: string) => void }) {
  useEffect(() => {
    const timer = setTimeout(() => onDismiss(toast.id), 4000);
    return () => clearTimeout(timer);
  }, [toast.id, onDismiss]);

  const bgColor = toast.type === 'success'
    ? 'bg-green-500/10 border-green-500/20 text-green-600 dark:text-green-400'
    : toast.type === 'error'
    ? 'bg-red-500/10 border-red-500/20 text-red-600 dark:text-red-400'
    : 'bg-blue-500/10 border-blue-500/20 text-blue-600 dark:text-blue-400';

  const Icon = toast.type === 'success' ? CheckCircle2 : toast.type === 'error' ? XCircle : AlertTriangle;

  return (
    <div className={`toast-enter flex items-center gap-2 px-3 py-2 rounded-lg border ${bgColor} shadow-lg`}>
      <Icon className="w-3.5 h-3.5 flex-shrink-0" />
      <span className="text-xs flex-1">{toast.message}</span>
      <button onClick={() => onDismiss(toast.id)} className="p-0.5 hover:opacity-70">
        <X className="w-3 h-3" />
      </button>
    </div>
  );
}

export default function UrlPanel({
  currentUrl,
  onUrlChange,
  isProcessing,
  onScrape,
  onSummarize,
  onKeywords,
  onQuestions,
}: UrlPanelProps) {
  const [urlInput, setUrlInput] = useState('');
  const [recentUrls, setRecentUrls] = useState<RecentUrl[]>([]);
  const [conversations, setConversations] = useState<HistoryItem[]>([]);
  const [showRecent, setShowRecent] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const [statusMessage, setStatusMessage] = useState('');
  const [showDropdown, setShowDropdown] = useState(false);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [urlSearch, setUrlSearch] = useState('');
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Fetch conversation history
  const fetchHistory = useCallback(async () => {
    setHistoryLoading(true);
    try {
      const response = await api.history(50, 0);
      setConversations(response.items);
    } catch {
      // Silently fail
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  // Load recent URLs from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem('recentUrls');
      if (saved) {
        const parsed = JSON.parse(saved);
        setRecentUrls(parsed.map((u: any) => ({
          ...u,
          timestamp: new Date(u.timestamp),
        })));
      }
    } catch {}
  }, []);

  // Save recent URLs to localStorage
  useEffect(() => {
    try {
      localStorage.setItem('recentUrls', JSON.stringify(recentUrls));
    } catch {}
  }, [recentUrls]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const addToast = (type: Toast['type'], message: string) => {
    const id = `toast-${Date.now()}`;
    setToasts(prev => [...prev, { id, type, message }]);
  };

  const removeToast = (id: string) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  };

  const handleUrlSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    const url = urlInput.trim();
    if (!url) return;

    onUrlChange(url);
    setStatus('loading');
    setStatusMessage('Scraping webpage...');

    try {
      const result = await api.scrape(url);
      if (result.status === 'success') {
        setStatus('success');
        const msg = `Indexed ${result.chunks_count} content chunk${result.chunks_count !== 1 ? 's' : ''}`;
        setStatusMessage(msg);
        addToast('success', msg);
        
        setRecentUrls(prev => {
          const filtered = prev.filter(u => u.url !== url);
          const updated = [{ url, timestamp: new Date() }, ...filtered].slice(0, 10);
          return updated;
        });
      } else {
        setStatus('error');
        const errorMsg = result.error || 'Failed to scrape URL';
        setStatusMessage(errorMsg);
        addToast('error', errorMsg);
      }
    } catch (err: any) {
      setStatus('error');
      const errorMsg = err.message || 'Failed to process URL';
      setStatusMessage(errorMsg);
      addToast('error', errorMsg);
    }
  }, [urlInput, onUrlChange, addToast]);

  const handleRecentUrlClick = (url: string) => {
    setUrlInput(url);
    onUrlChange(url);
    setShowRecent(false);
  };

  const handleHistoryClick = (item: HistoryItem) => {
    setUrlInput(item.url);
    onUrlChange(item.url);
    setShowHistory(false);
  };

  const handlePinUrl = (url: string) => {
    setRecentUrls(prev =>
      prev.map(u =>
        u.url === url ? { ...u, pinned: !u.pinned } : u
      )
    );
  };

  const handleRemoveUrl = (url: string) => {
    setRecentUrls(prev => prev.filter(u => u.url !== url));
  };

  const handleCrawl = () => {
    onScrape(urlInput.trim(), true);
    setShowDropdown(false);
    addToast('info', 'Crawling entire site...');
  };

  const handleSummarize = () => {
    onSummarize(urlInput.trim());
    setShowDropdown(false);
    addToast('info', 'Generating summary...');
  };

  const handleKeywords = () => {
    onKeywords(urlInput.trim());
    setShowDropdown(false);
    addToast('info', 'Extracting keywords...');
  };

  const handleQuestions = () => {
    onQuestions(urlInput.trim());
    setShowDropdown(false);
    addToast('info', 'Generating FAQs...');
  };

  // Filter recent URLs by search
  const filteredUrls = urlSearch
    ? recentUrls.filter(u => u.url.toLowerCase().includes(urlSearch.toLowerCase()))
    : recentUrls;

  // Sort: pinned first, then by time
  const sortedUrls = [...filteredUrls].sort((a, b) => {
    if (a.pinned && !b.pinned) return -1;
    if (!a.pinned && b.pinned) return 1;
    return b.timestamp.getTime() - a.timestamp.getTime();
  });

  return (
    <div className="flex flex-col h-full">
      {/* Toast notifications */}
      {toasts.length > 0 && (
        <div className="absolute top-2 left-2 right-2 z-50 space-y-1.5">
          {toasts.map(toast => (
            <ToastItem key={toast.id} toast={toast} onDismiss={removeToast} />
          ))}
        </div>
      )}

      {/* Header */}
      <div className="p-4 border-b border-[rgb(var(--color-border))]">
        <div className="flex items-center gap-2 mb-1">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-500/20 to-cyan-500/20 flex items-center justify-center">
            <Globe className="w-4 h-4 text-blue-500" />
          </div>
          <h2 className="text-sm font-semibold text-[rgb(var(--color-text))]">URL Input</h2>
        </div>
        <p className="text-xs text-[rgb(var(--color-text-secondary))]">
          Enter a webpage URL to analyze
        </p>
      </div>

      {/* URL Input */}
      <div className="p-4">
        <form onSubmit={handleUrlSubmit} className="space-y-3">
          <div className="relative">
            <input
              type="url"
              value={urlInput}
              onChange={(e) => {
                setUrlInput(e.target.value);
                setStatus('idle');
                setStatusMessage('');
              }}
              placeholder="https://example.com/docs"
              className="input-field pr-10 text-sm"
              disabled={isProcessing}
            />
            <div className="absolute right-3 top-1/2 -translate-y-1/2">
              {status === 'loading' ? (
                <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />
              ) : status === 'success' ? (
                <CheckCircle2 className="w-4 h-4 text-green-500" />
              ) : status === 'error' ? (
                <XCircle className="w-4 h-4 text-red-500" />
              ) : null}
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={isProcessing || !urlInput.trim()}
              className="btn-primary flex-1 text-sm"
            >
              {status === 'loading' ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Search className="w-4 h-4" />
              )}
              Scrape & Index
            </button>
            <div className="relative" ref={dropdownRef}>
              <button
                type="button"
                onClick={() => setShowDropdown(!showDropdown)}
                className="btn-secondary px-3"
                disabled={isProcessing || !urlInput.trim()}
              >
                <ChevronDown className="w-4 h-4" />
              </button>
              {showDropdown && (
                <div className="absolute right-0 mt-1 w-52 glass-card p-1 z-10 animate-slide-down shadow-xl border border-[rgb(var(--color-border))]">
                  <button
                    onClick={handleCrawl}
                    className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors flex items-center gap-2"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    Crawl entire site
                  </button>
                  <button
                    onClick={handleSummarize}
                    className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors flex items-center gap-2"
                  >
                    <Globe className="w-3.5 h-3.5" />
                    Summarize
                  </button>
                  <button
                    onClick={handleKeywords}
                    className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors flex items-center gap-2"
                  >
                    <Search className="w-3.5 h-3.5" />
                    Extract Keywords
                  </button>
                  <button
                    onClick={handleQuestions}
                    className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors flex items-center gap-2"
                  >
                    <MessageSquare className="w-3.5 h-3.5" />
                    Generate FAQs
                  </button>
                </div>
              )}
            </div>
          </div>
        </form>

        {/* Status Message */}
        {statusMessage && (
          <div className={`mt-3 flex items-center gap-2 text-xs p-2.5 rounded-lg animate-slide-down ${
            status === 'success' ? 'bg-green-500/10 text-green-600 dark:text-green-400 border border-green-500/20' :
            status === 'error' ? 'bg-red-500/10 text-red-600 dark:text-red-400 border border-red-500/20' :
            'bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20'
          }`}>
            {status === 'success' ? (
              <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
            ) : status === 'error' ? (
              <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
            ) : (
              <Loader2 className="w-3.5 h-3.5 animate-spin flex-shrink-0" />
            )}
            <span>{statusMessage}</span>
          </div>
        )}
      </div>

      {/* Current URL Display */}
      {currentUrl && (
        <div className="px-4 pb-2">
          <div className="p-2.5 rounded-xl bg-gradient-to-r from-blue-500/5 to-violet-500/5 border border-blue-500/10">
            <div className="flex items-center gap-2 mb-0.5">
              <Globe className="w-3 h-3 text-blue-500" />
              <p className="text-[10px] font-medium text-[rgb(var(--color-text-secondary))] uppercase tracking-wider">Active URL</p>
            </div>
            <p className="text-xs text-blue-500 truncate pl-5">{currentUrl}</p>
          </div>
        </div>
      )}

      {/* Scrollable sections */}
      <div className="flex-1 overflow-y-auto scrollbar-custom">
        {/* Conversation History */}
        <div className="px-4 pt-2 pb-1">
          <button
            onClick={() => {
              setShowHistory(!showHistory);
              if (!showHistory) fetchHistory();
            }}
            className="flex items-center gap-2 text-xs font-medium text-[rgb(var(--color-text-secondary))] hover:text-[rgb(var(--color-text))] transition-colors w-full"
          >
            <History className="w-3.5 h-3.5" />
            Conversation History
            <ChevronDown className={`w-3 h-3 ml-auto transition-transform ${showHistory ? 'rotate-180' : ''}`} />
          </button>

          {showHistory && (
            <div className="mt-2 space-y-1 animate-slide-down">
              {historyLoading ? (
                <div className="flex items-center gap-2 text-xs text-[rgb(var(--color-text-secondary))] py-2">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  Loading history...
                </div>
              ) : conversations.length === 0 ? (
                <p className="text-xs text-[rgb(var(--color-text-secondary))] italic py-2">No conversation history</p>
              ) : (
                conversations.slice(0, 10).map((item) => (
                  <div
                    key={item.conversation_id}
                    onClick={() => handleHistoryClick(item)}
                    className="flex items-start gap-2 p-2 rounded-lg hover:bg-[rgb(var(--color-border))]/50 transition-colors cursor-pointer group"
                  >
                    <MessageSquare className="w-3 h-3 mt-0.5 text-[rgb(var(--color-text-secondary))] flex-shrink-0" />
                    <div className="min-w-0 flex-1">
                      <p className="text-xs text-[rgb(var(--color-text))] truncate">{item.question}</p>
                      <p className="text-[10px] text-[rgb(var(--color-text-secondary))] truncate">{item.url}</p>
                    </div>
                    <ExternalLink className="w-3 h-3 text-[rgb(var(--color-text-secondary))] opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0" />
                  </div>
                ))
              )}
            </div>
          )}
        </div>

        {/* Recent URLs */}
        <div className="px-4 pt-2 pb-4">
          <button
            onClick={() => setShowRecent(!showRecent)}
            className="flex items-center gap-2 text-xs font-medium text-[rgb(var(--color-text-secondary))] hover:text-[rgb(var(--color-text))] transition-colors w-full mb-2"
          >
            <Clock className="w-3.5 h-3.5" />
            Recent URLs
            <ChevronDown className={`w-3 h-3 ml-auto transition-transform ${showRecent ? 'rotate-180' : ''}`} />
          </button>

          {showRecent && (
            <div className="animate-slide-down space-y-2">
              {/* Search input */}
              {recentUrls.length > 0 && (
                <div className="relative">
                  <Search className="w-3 h-3 absolute left-2.5 top-1/2 -translate-y-1/2 text-[rgb(var(--color-text-secondary))]" />
                  <input
                    type="text"
                    value={urlSearch}
                    onChange={(e) => setUrlSearch(e.target.value)}
                    placeholder="Filter URLs..."
                    className="w-full pl-8 pr-3 py-1.5 text-xs bg-[rgb(var(--color-surface))] border border-[rgb(var(--color-border))] rounded-lg placeholder-[rgb(var(--color-text-secondary))] focus:outline-none focus:ring-1 focus:ring-blue-500/50"
                  />
                </div>
              )}

              <div className="space-y-1 max-h-48 overflow-y-auto scrollbar-custom">
                {sortedUrls.length === 0 ? (
                  <p className="text-xs text-[rgb(var(--color-text-secondary))] italic py-1">
                    {urlSearch ? 'No matching URLs' : 'No recent URLs'}
                  </p>
                ) : (
                  sortedUrls.map((item) => (
                    <div
                      key={item.url}
                      className="flex items-center gap-2 p-2 rounded-lg hover:bg-[rgb(var(--color-border))]/50 transition-colors group cursor-pointer"
                      onClick={() => handleRecentUrlClick(item.url)}
                    >
                      <div className="flex-1 min-w-0">
                        <p className="text-xs text-[rgb(var(--color-text))] truncate">{item.url}</p>
                        <p className="text-[10px] text-[rgb(var(--color-text-secondary))]">
                          {item.timestamp.toLocaleTimeString()}
                        </p>
                      </div>
                      <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={(e) => { e.stopPropagation(); handlePinUrl(item.url); }}
                          className={`p-1 rounded hover:bg-[rgb(var(--color-border))] transition-colors ${
                            item.pinned ? 'text-blue-500' : 'text-[rgb(var(--color-text-secondary))]'
                          }`}
                        >
                          <Pin className="w-3 h-3" />
                        </button>
                        <button
                          onClick={(e) => { e.stopPropagation(); handleRemoveUrl(item.url); }}
                          className="p-1 rounded hover:bg-red-500/20 text-[rgb(var(--color-text-secondary))] hover:text-red-500 transition-colors"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
