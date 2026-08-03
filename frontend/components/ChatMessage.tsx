import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/cjs/styles/prism';
import { Copy, Check, User, Bot, Trash2, ChevronDown, ChevronRight, Clock, Zap, Terminal } from 'lucide-react';
import SourceCard from './SourceCard';
import type { Source } from '../services/api';

interface ChatMessageProps {
  message: {
    id: string;
    type: 'user' | 'ai';
    content: string;
    sources?: Source[];
    confidence?: number;
    processingTime?: string;
    timestamp: Date;
  };
  onRemove?: (id: string) => void;
}

function formatRelativeTime(date: Date): string {
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffSec = Math.floor(diffMs / 1000);
  
  if (diffSec < 10) return 'just now';
  if (diffSec < 60) return `${diffSec}s ago`;
  
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  
  const diffHour = Math.floor(diffMin / 60);
  if (diffHour < 24) return `${diffHour}h ago`;
  
  const diffDay = Math.floor(diffHour / 24);
  if (diffDay < 7) return `${diffDay}d ago`;
  
  return date.toLocaleDateString();
}

function getConfidenceColor(score: number): string {
  if (score >= 0.8) return 'bg-green-500/20 text-green-600 dark:text-green-400 border-green-500/30';
  if (score >= 0.5) return 'bg-yellow-500/20 text-yellow-600 dark:text-yellow-400 border-yellow-500/30';
  return 'bg-orange-500/20 text-orange-600 dark:text-orange-400 border-orange-500/30';
}

function getConfidenceIcon(score: number): string {
  if (score >= 0.8) return '●';
  if (score >= 0.5) return '◐';
  return '○';
}

function CopyButton({ text, className }: { text: string; className?: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      const textarea = document.createElement('textarea');
      textarea.value = text;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand('copy');
      document.body.removeChild(textarea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <button
      onClick={handleCopy}
      className={`p-1 rounded-md hover:bg-white/10 transition-colors ${className || ''}`}
      title="Copy"
    >
      {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
    </button>
  );
}

export default function ChatMessage({ message, onRemove }: ChatMessageProps) {
  const [showSources, setShowSources] = useState(false);
  const isUser = message.type === 'user';

  const [copied, setCopied] = useState(false);

  const handleCopyMessage = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      const textarea = document.createElement('textarea');
      textarea.value = message.content;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand('copy');
      document.body.removeChild(textarea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'} animate-slide-up`}>
      {/* Avatar */}
      <div className={`flex-shrink-0 w-8 h-8 rounded-xl flex items-center justify-center shadow-lg ${
        isUser
          ? 'bg-gradient-to-br from-blue-500 to-blue-600 shadow-blue-500/20'
          : 'bg-gradient-to-br from-violet-500 to-purple-600 shadow-violet-500/20'
      }`}>
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : (
          <Bot className="w-4 h-4 text-white" />
        )}
      </div>

      {/* Message Content */}
      <div className={`max-w-[85%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        {/* Meta row (timestamp + optional badges) */}
        <div className={`flex items-center gap-2 px-1 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
          <span className="text-[10px] text-[rgb(var(--color-text-secondary))] flex items-center gap-1">
            <Clock className="w-2.5 h-2.5" />
            {formatRelativeTime(message.timestamp)}
          </span>
          {!isUser && message.confidence !== undefined && message.confidence > 0 && (
            <span className={`text-[10px] px-1.5 py-0.5 rounded-md border font-medium ${getConfidenceColor(message.confidence)}`}>
              <span className="mr-0.5">{getConfidenceIcon(message.confidence)}</span>
              {Math.round(message.confidence * 100)}% confident
            </span>
          )}
          {!isUser && message.processingTime && (
            <span className="text-[10px] text-[rgb(var(--color-text-secondary))] flex items-center gap-0.5">
              <Zap className="w-2.5 h-2.5" />
              {message.processingTime}
            </span>
          )}
        </div>

        <div className={`relative group ${isUser ? 'message-user' : 'message-ai'}`}>
          {/* Message text */}
          {isUser ? (
            <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="prose-custom text-sm">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  code({ className, children, ...props }: any) {
                    const match = /language-(\w+)/.exec(className || '');
                    const codeString = String(children).replace(/\n$/, '');
                    const isInline = props.inline;
                    
                    if (!isInline && match) {
                      return (
                        <div className="relative group/code my-2">
                          {/* Language label bar */}
                          <div className="flex items-center justify-between px-3 py-1.5 bg-[#282c34] rounded-t-xl border-b border-white/10">
                            <span className="flex items-center gap-1.5 text-xs text-gray-400">
                              <Terminal className="w-3 h-3" />
                              {match[1]}
                            </span>
                            <CopyButton text={codeString} className="text-gray-400 hover:text-white" />
                          </div>
                          <SyntaxHighlighter
                            style={oneDark}
                            language={match[1]}
                            PreTag="div"
                            customStyle={{ margin: 0, borderRadius: '0 0 0.75rem 0.75rem', borderTopLeftRadius: 0, borderTopRightRadius: 0 }}
                          >
                            {codeString}
                          </SyntaxHighlighter>
                        </div>
                      );
                    }
                    
                    return (
                      <code className={className}>
                        {children}
                      </code>
                    );
                  },
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
          )}

          {/* Action buttons overlay */}
          <div className={`absolute top-2 ${isUser ? 'left-2' : 'right-2'} opacity-0 group-hover:opacity-100 transition-opacity duration-200 flex gap-1`}>
            <button
              onClick={handleCopyMessage}
              className="p-1 rounded-lg bg-black/10 hover:bg-black/20 text-white/80 hover:text-white transition-all"
              title="Copy message"
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
            {onRemove && (
              <button
                onClick={() => onRemove(message.id)}
                className="p-1 rounded-lg bg-black/10 hover:bg-red-500/30 text-white/80 hover:text-red-400 transition-all"
                title="Remove message"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Compact sources toggle */}
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="w-full">
            <button
              onClick={() => setShowSources(!showSources)}
              className="inline-flex items-center gap-1 text-[10px] text-[rgb(var(--color-text-secondary))] hover:text-blue-500 transition-colors px-1"
            >
              {showSources ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
              {message.sources.length} source{message.sources.length > 1 ? 's' : ''}
            </button>
            {showSources && (
              <div className="mt-1.5 space-y-1.5 animate-slide-down">
                {message.sources.map((source, index) => (
                  <SourceCard key={index} source={source} index={index} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
