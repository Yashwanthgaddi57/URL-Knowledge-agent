import { useState, useCallback, useEffect } from 'react';
import { api, HistoryItem } from '../services/api';

interface UseHistoryReturn {
  items: HistoryItem[];
  isLoading: boolean;
  error: string | null;
  fetchHistory: () => Promise<void>;
  clearHistory: () => Promise<void>;
}

export function useHistory(): UseHistoryReturn {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await api.history();
      setItems(response.items);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch history');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const clearHistory = useCallback(async () => {
    try {
      await api.clearCache();
      setItems([]);
    } catch (err: any) {
      setError(err.message || 'Failed to clear history');
    }
  }, []);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  return {
    items,
    isLoading,
    error,
    fetchHistory,
    clearHistory,
  };
}
