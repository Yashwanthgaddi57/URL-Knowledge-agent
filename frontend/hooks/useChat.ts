import { useState, useCallback, useRef } from 'react';
import { api, AskResponse, Source } from '../services/api';

interface Message {
  id: string;
  type: 'user' | 'ai';
  content: string;
  sources?: Source[];
  confidence?: number;
  processingTime?: string;
  timestamp: Date;
}

interface ChatState {
  messages: Message[];
  isProcessing: boolean;
  error: string | null;
  currentUrl: string;
  conversationId: string | null;
}

export function useChat() {
  const [state, setState] = useState<ChatState>({
    messages: [],
    isProcessing: false,
    error: null,
    currentUrl: '',
    conversationId: null,
  });

  const abortControllerRef = useRef<AbortController | null>(null);

  const addMessage = useCallback((message: Message) => {
    setState(prev => ({
      ...prev,
      messages: [...prev.messages, message],
    }));
  }, []);

  const setProcessing = useCallback((processing: boolean) => {
    setState(prev => ({
      ...prev,
      isProcessing: processing,
    }));
  }, []);

  const setError = useCallback((error: string | null) => {
    setState(prev => ({
      ...prev,
      error,
    }));
  }, []);

  const setUrl = useCallback((url: string) => {
    setState(prev => ({
      ...prev,
      currentUrl: url,
    }));
  }, []);

  const askQuestion = useCallback(async (url: string, question: string) => {
    if (!url.trim() || !question.trim()) return;

    // Cancel previous request
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    abortControllerRef.current = new AbortController();

    const userMessage: Message = {
      id: `user-${Date.now()}`,
      type: 'user',
      content: question,
      timestamp: new Date(),
    };

    setState(prev => ({
      ...prev,
      messages: [...prev.messages, userMessage],
      isProcessing: true,
      error: null,
      currentUrl: url,
    }));

    try {
      const response = await api.ask({
        url: url.trim(),
        question: question.trim(),
        conversation_id: state.conversationId || undefined,
      });

      const aiMessage: Message = {
        id: `ai-${Date.now()}`,
        type: 'ai',
        content: response.answer,
        sources: response.sources,
        confidence: response.confidence,
        processingTime: response.processing_time,
        timestamp: new Date(),
      };

      setState(prev => ({
        ...prev,
        messages: [...prev.messages, aiMessage],
        isProcessing: false,
        conversationId: response.conversation_id || prev.conversationId,
      }));
    } catch (err: any) {
      const errorMessage = err.message || 'An error occurred while processing your request.';
      setState(prev => ({
        ...prev,
        isProcessing: false,
        error: errorMessage,
      }));
    }
  }, [state.conversationId]);

  const clearChat = useCallback(() => {
    setState({
      messages: [],
      isProcessing: false,
      error: null,
      currentUrl: '',
      conversationId: null,
    });
  }, []);

  const removeMessage = useCallback((messageId: string) => {
    setState(prev => ({
      ...prev,
      messages: prev.messages.filter(m => m.id !== messageId),
    }));
  }, []);

  return {
    messages: state.messages,
    isProcessing: state.isProcessing,
    error: state.error,
    currentUrl: state.currentUrl,
    conversationId: state.conversationId,
    askQuestion,
    clearChat,
    removeMessage,
    setUrl,
    addMessage,
    setError,
  };
}
