import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Send,
  Loader2,
  Trash2,
  Download,
  MessageSquare,
  ChevronDown,
  Sparkles,
  Globe,
  Lightbulb,
  FileText,
  ListChecks,
} from 'lucide-react';
import ChatMessage from './ChatMessage';
import { useChat } from '../hooks/useChat';
import { api } from '../services/api';

interface ChatPanelProps {
  url: string;
}

const EXAMPLE_PROMPTS = [
  { icon: FileText, text: 'Summarize the main points of this page' },
  { icon: ListChecks, text: 'List all key features mentioned' },
  { icon: Lightbulb, text: 'What are the pros and cons?' },
  { icon: Globe, text: 'Find related external resources' },
];

function SkeletonMessage() {
  return (
    <div className="flex gap-3 animate-slide-up">
      <div className="flex-shrink-0 w-8 h-8 rounded-xl bg-gradient-to-br from-violet-500/30 to-purple-600/30 skeleton-pulse" />
      <div className="flex-1 max-w-[85%]">
        <div className="message-ai p-4 space-y-3">
          <div className="h-3 skeleton-pulse bg-[rgb(var(--color-border))] rounded-full w-3/4" />
          <div className="h-3 skeleton-pulse bg-[rgb(var(--color-border))] rounded-full w-1/2" />
          <div className="h-3 skeleton-pulse bg-[rgb(var(--color-border))] rounded-full w-5/6" />
          <div className="h-3 skeleton-pulse bg-[rgb(var(--color-border))] rounded-full w-2/3" />
        </div>
      </div>
    </div>
  );
}

export default function ChatPanel({ url }: ChatPanelProps) {
  const {
    messages,
    isProcessing,
    error,
    currentUrl,
    askQuestion,
    clearChat,
    removeMessage,
  } = useChat();

  const [question, setQuestion] = useState('');
  const [showScrollBtn, setShowScrollBtn] = useState(false);
  const [backendStatus, setBackendStatus] = useState<{
    status: string;
    indexed_urls: number;
    llm_provider: string;
  } | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  // Fetch backend status
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const status = await api.status();
        setBackendStatus(status);
      } catch {
        setBackendStatus(null);
      }
    };
    fetchStatus();
    const interval = setInterval(fetchStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (!showScrollBtn) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, showScrollBtn]);

  // Auto-resize textarea
  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
      inputRef.current.style.height = Math.min(inputRef.current.scrollHeight, 120) + 'px';
    }
  }, [question]);

  // Track scroll position for scroll-to-bottom button
  const handleScroll = useCallback(() => {
    if (!messagesContainerRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = messagesContainerRef.current;
    const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
    setShowScrollBtn(!isNearBottom);
  }, []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    setShowScrollBtn(false);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const targetUrl = url || currentUrl;
    if (!targetUrl.trim()) return;
    
    askQuestion(targetUrl, question);
    setQuestion('');
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleExamplePrompt = (prompt: string) => {
    const targetUrl = url || currentUrl;
    if (!targetUrl.trim()) return;
    askQuestion(targetUrl, prompt);
  };

  const handleExportChat = () => {
    const text = messages.map(m => {
      const prefix = m.type === 'user' ? 'You' : 'AI';
      return `[${m.timestamp.toLocaleTimeString()}] ${prefix}:\n${m.content}\n`;
    }).join('\n---\n\n');
    
    const blob = new Blob([text], { type: 'text/plain' });
    const downloadUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = downloadUrl;
    a.download = `chat-export-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(downloadUrl);
  };

  const hasActiveUrl = !!(url || currentUrl);

  return (
    <div className="flex flex-col h-full relative">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[rgb(var(--color-border))] bg-[rgb(var(--color-surface))]/30">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-violet-500/20 to-purple-600/20 flex items-center justify-center">
            <MessageSquare className="w-4 h-4 text-violet-500" />
          </div>
          <h2 className="text-sm font-semibold text-[rgb(var(--color-text))]">Chat</h2>
          {messages.length > 0 && (
            <span className="text-[11px] text-[rgb(var(--color-text-secondary))] bg-[rgb(var(--color-border))]/50 px-2 py-0.5 rounded-full">
              {messages.length}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          {messages.length > 0 && (
            <>
              <button
                onClick={handleExportChat}
                className="p-1.5 rounded-lg hover:bg-[rgb(var(--color-border))] transition-colors text-[rgb(var(--color-text-secondary))] hover:text-[rgb(var(--color-text))]"
                title="Export chat"
              >
                <Download className="w-3.5 h-3.5" />
              </button>
              <button
                onClick={clearChat}
                className="p-1.5 rounded-lg hover:bg-red-500/10 transition-colors text-[rgb(var(--color-text-secondary))] hover:text-red-500"
                title="Clear chat"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </>
          )}
        </div>
      </div>

      {/* Messages */}
      <div
        ref={messagesContainerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto scrollbar-custom"
      >
        <div className="p-4 space-y-4">
          {messages.length === 0 ? (
            /* Welcome / Empty State */
            <div className="flex flex-col items-center justify-center min-h-[60vh] text-center px-6">
              {/* Animated gradient orb */}
              <div className="relative mb-6">
                <div className="w-24 h-24 rounded-full bg-gradient-to-br from-blue-500/20 via-violet-500/20 to-purple-600/20 gradient-pulse blur-xl absolute inset-0" />
                <div className="w-24 h-24 rounded-2xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-2xl shadow-blue-500/30 flex items-center justify-center relative">
                  <Sparkles className="w-10 h-10 text-white" />
                </div>
              </div>

              <h3 className="text-lg font-semibold bg-gradient-to-r from-blue-400 to-violet-400 gradient-text mb-2">
                Ask about any webpage
              </h3>
              <p className="text-sm text-[rgb(var(--color-text-secondary))] max-w-md mb-6 leading-relaxed">
                {hasActiveUrl
                  ? 'Start asking questions about the current webpage. The AI will answer based only on the page content.'
                  : 'Enter a URL in the sidebar to get started, then ask questions about its content.'}
              </p>

              {/* Example prompts (only when a URL is active) */}
              {hasActiveUrl && (
                <div className="w-full max-w-lg space-y-2">
                  <p className="text-xs text-[rgb(var(--color-text-secondary))] font-medium mb-3">
                    Try asking:
                  </p>
                  {EXAMPLE_PROMPTS.map((item, index) => (
                    <button
                      key={index}
                      onClick={() => handleExamplePrompt(item.text)}
                      className="w-full flex items-center gap-3 p-3 rounded-xl border border-[rgb(var(--color-border))] bg-[rgb(var(--color-surface))]/50 hover:bg-[rgb(var(--color-border))]/50 transition-all duration-200 group text-left"
                    >
                      <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500/10 to-violet-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                        <item.icon className="w-4 h-4 text-blue-500" />
                      </div>
                      <span className="text-sm text-[rgb(var(--color-text))] group-hover:text-blue-500 transition-colors">
                        {item.text}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : (
            messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
                onRemove={removeMessage}
              />
            ))
          )}

          {/* Loading skeleton */}
          {isProcessing && <SkeletonMessage />}

          {/* Error message */}
          {error && (
            <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-sm text-red-600 dark:text-red-400 animate-slide-up flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
              {error}
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Scroll-to-bottom button */}
      {showScrollBtn && (
        <button
          onClick={scrollToBottom}
          className="absolute bottom-24 left-1/2 -translate-x-1/2 p-2 rounded-full bg-[rgb(var(--color-surface))] border border-[rgb(var(--color-border))] shadow-lg hover:shadow-xl transition-all duration-200 hover:scale-110 active:scale-95 z-10"
          title="Scroll to bottom"
        >
          <ChevronDown className="w-4 h-4 text-[rgb(var(--color-text))]" />
        </button>
      )}

      {/* Input */}
      <div className="p-3 border-t border-[rgb(var(--color-border))] bg-[rgb(var(--color-surface))]/30">
        <form onSubmit={handleSubmit} className="flex gap-2">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={hasActiveUrl ? "Ask a question about this webpage..." : "Enter a URL in the sidebar first..."}
              disabled={!hasActiveUrl}
              rows={1}
              className="input-field resize-none pr-10 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={isProcessing || !question.trim() || !hasActiveUrl}
            className="btn-primary px-4 min-w-[44px]"
          >
            {isProcessing ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </form>
        <div className="flex items-center justify-between mt-2">
          <p className="text-[10px] text-[rgb(var(--color-text-secondary))]">
            Enter to send · Shift+Enter for new line
          </p>
          {/* Backend status indicator */}
          {backendStatus && (
            <div className="flex items-center gap-2 text-[10px] text-[rgb(var(--color-text-secondary))]">
              {backendStatus.status === 'healthy' ? (
                <span className="flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
                  {backendStatus.indexed_urls.toLocaleString()} pages indexed
                </span>
              ) : (
                <span className="flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-red-500" />
                  Backend offline
                </span>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
