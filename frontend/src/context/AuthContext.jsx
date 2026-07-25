import React, { createContext, useState, useEffect, useContext } from 'react';
import { fetchMe, login as loginApi, logout as logoutApi } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Check if user is already authenticated on startup/refresh
  useEffect(() => {
    async function checkAuth() {
      try {
        const currentUser = await fetchMe();
        setUser(currentUser);
      } catch (err) {
        setUser(null);
      } finally {
        setLoading(false);
      }
    }
    checkAuth();
  }, []);

  const loginUser = async (username, password) => {
    try {
      const loggedUser = await loginApi(username, password);
      localStorage.removeItem('selectedCompanyId'); // Reset company selection on new login
      setUser(loggedUser);
      return loggedUser;
    } catch (err) {
      throw err;
    }
  };

  const logoutUser = async () => {
    try {
      await logoutApi();
    } catch (err) {
      console.error('Logout API failed:', err);
    } finally {
      localStorage.removeItem('selectedCompanyId'); // Reset company selection on logout
      setUser(null);
    }
  };

  const updateUserAvatar = (newAvatarUrl) => {
    setUser((prev) => (prev ? { ...prev, avatar_url: newAvatarUrl } : null));
  };

  const value = {
    user,
    loading,
    isAuthenticated: !!user,
    isAdmin: user?.role === 'admin',
    login: loginUser,
    logout: logoutUser,
    updateUserAvatar,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
