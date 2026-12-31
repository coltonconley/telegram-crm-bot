import React, { createContext, useState, useContext, useEffect, useCallback } from 'react';
import { getAuthToken, setAuthToken, removeAuthToken } from '../services/authService';
import { getCurrentUser } from '../services/apiService';

const AuthContext = createContext();

export function useAuth() {
  return useContext(AuthContext);
}

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const response = await getCurrentUser();
    setCurrentUser(response.data);
    return response.data;
  }, []);

  useEffect(() => {
    if (!getAuthToken()) {
      setLoading(false);
      return;
    }
    // A token that has expired is dropped by apiService. When only the server is away it is kept.
    refreshUser()
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [refreshUser]);

  const signIn = async (token) => {
    setAuthToken(token);
    return refreshUser();
  };

  const signOut = () => {
    removeAuthToken();
    setCurrentUser(null);
  };

  const value = {
    currentUser,
    isAuthenticated: !!currentUser,
    hasTelegramAuth: !!currentUser?.telegram_connected,
    loading,
    refreshUser,
    signIn,
    signOut,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
