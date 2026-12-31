import React, { createContext, useState, useContext, useEffect, useCallback } from 'react';
import { getMessages, getContacts, getMLStats, syncTelegram, totalOf } from '../services/apiService';
import { useAuth } from './AuthContext';

const StatsContext = createContext();

const NOTHING = {
  total: 0,
  unresponded: 0,
  contacts: 0,
  waiting: [],
  ml: { training_data_count: 0, model_exists: false, last_trained: null, ai_category_distribution: {} },
};

export function useStats() {
  return useContext(StatsContext);
}

export function StatsProvider({ children }) {
  const [stats, setStats] = useState(NOTHING);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [syncing, setSyncing] = useState(false);
  const { hasTelegramAuth } = useAuth();

  const refreshStats = useCallback(async () => {
    if (!hasTelegramAuth) {
      setStats(NOTHING);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const [messages, waiting, contacts, ml] = await Promise.all([
        getMessages({ limit: 1 }),
        getMessages({ limit: 5, is_responded: false }),
        getContacts({ limit: 1 }),
        getMLStats(),
      ]);
      setStats({
        total: totalOf(messages),
        unresponded: totalOf(waiting),
        contacts: totalOf(contacts),
        waiting: waiting.data,
        ml: ml.data,
      });
    } catch (err) {
      setError('The numbers could not be loaded. Try again.');
    } finally {
      setLoading(false);
    }
  }, [hasTelegramAuth]);

  useEffect(() => {
    refreshStats();
  }, [refreshStats]);

  /** Fetch new messages from Telegram. Resolves to the counts, rejects with the reason. */
  const sync = async () => {
    setSyncing(true);
    try {
      const response = await syncTelegram();
      await refreshStats();
      return response.data;
    } finally {
      setSyncing(false);
    }
  };

  return (
    <StatsContext.Provider value={{ stats, loading, error, syncing, refreshStats, sync }}>
      {children}
    </StatsContext.Provider>
  );
}
