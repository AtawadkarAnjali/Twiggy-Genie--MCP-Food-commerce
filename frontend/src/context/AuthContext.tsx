import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiFetch, getToken, setToken } from '../api';
import type { Cart, UserProfile } from '../types';

interface AuthContextValue {
  user: UserProfile | null;
  cart: Cart | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    name: string;
    diet: string;
    allergens: string[];
    city: string;
    budget: number;
  }) => Promise<void>;
  quickDemoLogin: (profile?: { diet: string; allergens: string[]; city: string; budget: number }) => Promise<void>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
  refreshCart: () => Promise<void>;
  addToCart: (dishId: string, quantity?: number) => Promise<Cart>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [cart, setCart] = useState<Cart | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      return;
    }
    try {
      const prof = await apiFetch<UserProfile>('/api/profile');
      setUser(prof);
    } catch {
      setToken(null);
      setUser(null);
    }
  }, []);

  const refreshCart = useCallback(async () => {
    if (!getToken()) {
      setCart(null);
      return;
    }
    try {
      const c = await apiFetch<Cart>('/api/cart');
      setCart(c);
    } catch {
      setCart(null);
    }
  }, []);

  useEffect(() => {
    (async () => {
      await refreshProfile();
      await refreshCart();
      setLoading(false);
    })();
  }, [refreshProfile, refreshCart]);

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ token: string; user: UserProfile }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    setToken(res.token);
    setUser(res.user);
    await refreshCart();
  };

  const register = async (payload: {
    email: string;
    password: string;
    name: string;
    diet: string;
    allergens: string[];
    city: string;
    budget: number;
  }) => {
    const res = await apiFetch<{ token: string; user: UserProfile }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setToken(res.token);
    setUser(res.user);
    await refreshCart();
  };

  const quickDemoLogin = async (profile = { diet: 'veg', allergens: ['peanut'], city: 'Bengaluru', budget: 500 }) => {
    const res = await apiFetch<{ token: string }>('/api/eval/token', {
      method: 'POST',
      body: JSON.stringify({ profile }),
    });
    setToken(res.token);
    await refreshProfile();
    await refreshCart();
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setCart(null);
  };

  const addToCart = async (dishId: string, quantity = 1) => {
    const c = await apiFetch<Cart>('/api/cart/items', {
      method: 'POST',
      body: JSON.stringify({ dish_id: dishId, quantity }),
    });
    setCart(c);
    return c;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        cart,
        loading,
        login,
        register,
        quickDemoLogin,
        logout,
        refreshProfile,
        refreshCart,
        addToCart,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
