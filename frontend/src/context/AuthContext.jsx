import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('carepilot_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(true);
  const [systemMode, setSystemMode] = useState('demo');

  const fetchHealth = useCallback(async () => {
    try {
      const res = await api.get('/api/health');
      setSystemMode(res.data?.mode || 'demo');
    } catch {
      // ignore initial offline probe
    }
  }, []);

  useEffect(() => {
    const verify = async () => {
      const token = localStorage.getItem('carepilot_token');
      fetchHealth();
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.get('/api/auth/me');
        setUser(res.data);
        localStorage.setItem('carepilot_user', JSON.stringify(res.data));
      } catch {
        localStorage.removeItem('carepilot_token');
        localStorage.removeItem('carepilot_user');
        setUser(null);
      } finally {
        setLoading(false);
      }
    };
    verify();
  }, [fetchHealth]);

  const login = async (email, password) => {
    const res = await api.post('/api/auth/login', { email, password });
    localStorage.setItem('carepilot_token', res.data.access_token);
    localStorage.setItem('carepilot_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload) => {
    const res = await api.post('/api/auth/register', payload);
    localStorage.setItem('carepilot_token', res.data.access_token);
    localStorage.setItem('carepilot_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem('carepilot_token');
    localStorage.removeItem('carepilot_user');
    setUser(null);
  };

  const refreshUser = async () => {
    try {
      const res = await api.get('/api/auth/me');
      setUser(res.data);
      localStorage.setItem('carepilot_user', JSON.stringify(res.data));
    } catch {
      // ignore
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, systemMode, login, register, logout, refreshUser, isAdmin: user?.role === 'admin' }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
