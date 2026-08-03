import React, { useState } from 'react';
import { Source } from '../services/api';
import { ExternalLink, ChevronDown, ChevronUp, Quote } from 'lucide-react';

interface SourceCardProps {
  source: Source;
  index: number;
}

export default function SourceCard({ source, index }: SourceCardProps) {
  const [expanded, setExpanded] = useState(false);
  const similarity = source.similarity_score;

  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-500';
    if (score >= 70) return 'text-yellow-500';
    return 'text-orange-500';
  };

  const getScoreBg = (score: number) => {
    if (score >= 90) return 'bg-green-500/10 border-green-500/20';
    if (score >= 70) return 'bg-yellow-500/10 border-yellow-500/20';
    return 'bg-orange-500/10 border-orange-500/20';
  };

  return (
    <div className={`rounded-xl border ${getScoreBg(similarity)} p-3 transition-all duration-200 hover:shadow-md`}>
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2 min-w-0">
          <div className="flex-shrink-0 w-6 h-6 rounded-lg bg-blue-500/10 flex items-center justify-center">
            <Quote className="w-3 h-3 text-blue-500" />
          </div>
          <div className="min-w-0">
            {source.heading && (
              <h4 className="text-sm font-medium text-[rgb(var(--color-text))] truncate">
                {source.heading}
              </h4>
            )}
            <p className={`text-xs text-[rgb(var(--color-text-secondary))] mt-0.5 transition-all ${expanded ? '' : 'line-clamp-2'}`}>
              {source.text}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <span className={`text-xs font-semibold ${getScoreColor(similarity)}`}>
            {similarity}%
          </span>
        </div>
      </div>

      <div className="flex items-center justify-between mt-2 pt-2 border-t border-[rgb(var(--color-border))]">
        <a
          href={source.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-xs text-blue-500 hover:text-blue-400 transition-colors"
        >
          <ExternalLink className="w-3 h-3" />
          <span className="truncate max-w-[200px]">{source.url}</span>
        </a>
        <button
          onClick={() => setExpanded(!expanded)}
          className="inline-flex items-center gap-1 text-xs text-[rgb(var(--color-text-secondary))] hover:text-[rgb(var(--color-text))] transition-colors"
        >
          {expanded ? (
            <>
              Less <ChevronUp className="w-3 h-3" />
            </>
          ) : (
            <>
              More <ChevronDown className="w-3 h-3" />
            </>
          )}
        </button>
      </div>
    </div>
  );
}
