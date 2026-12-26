import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  UtensilsCrossed,
  ShoppingBag,
  Clock,
  Users,
  ShieldCheck,
  User,
  LogOut,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, cart, logout } = useAuth();
  const loc = useLocation();
  const navigate = useNavigate();

  const links = [
    { to: '/discover', label: 'Discover', icon: UtensilsCrossed },
    { to: '/genie', label: 'Genie AI', icon: Sparkles },
    { to: '/orders', label: 'Orders', icon: Clock },
    { to: '/groups', label: 'Group', icon: Users },
    { to: '/eval', label: 'MCP & Eval', icon: ShieldCheck },
  ];

  const isActive = (path: string) => loc.pathname === path || loc.pathname.startsWith(path + '/');

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#FF5722] to-[#FF8A50] text-white shadow-sm shadow-orange-200 transition group-hover:scale-105">
            <Sparkles className="h-5 w-5" />
          </div>
          <div className="leading-tight">
            <span className="font-display text-lg font-extrabold tracking-tight text-slate-900">
              Twiggy <span className="text-[#FF5722]">Genie</span>
            </span>
            <span className="hidden sm:block text-[10px] font-medium uppercase tracking-wider text-slate-400">
              MCP Food Commerce
            </span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {links.map((l) => {
            const Icon = l.icon;
            const active = isActive(l.to);
            return (
              <Link
                key={l.to}
                to={l.to}
                className={`flex items-center gap-1.5 rounded-full px-3.5 py-2 text-sm font-medium transition ${
                  active
                    ? 'bg-orange-50 text-[#E84312]'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <Icon className="h-4 w-4" />
                {l.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <Link
            to="/cart"
            className="relative flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-2 text-sm font-semibold text-slate-700 shadow-xs transition hover:border-orange-300 hover:text-[#E84312]"
          >
            <ShoppingBag className="h-4 w-4" />
            <span className="hidden sm:inline">Cart</span>
            {cart && cart.item_count > 0 && (
              <span className="ml-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-[#FF5722] px-1.5 text-[11px] font-bold text-white">
                {cart.item_count}
              </span>
            )}
          </Link>

          {user ? (
            <div className="flex items-center gap-1.5">
              <Link
                to="/profile"
                className="flex items-center gap-2 rounded-full bg-slate-100 px-3 py-1.5 text-sm font-medium text-slate-800 hover:bg-slate-200 transition"
                title="Profile & dietary guardrails"
              >
                <User className="h-4 w-4 text-[#FF5722]" />
                <span className="hidden sm:inline max-w-[110px] truncate">{user.name.split(' ')[0]}</span>
                <span className="rounded-full bg-white px-1.5 py-0.5 text-[10px] font-bold uppercase text-emerald-700">
                  {user.diet}
                </span>
              </Link>
              <button
                onClick={() => {
                  logout();
                  navigate('/');
                }}
                className="rounded-full p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700 transition"
                title="Log out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="rounded-full bg-[#FF5722] px-4 py-2 text-sm font-semibold text-white shadow-sm shadow-orange-200 transition hover:bg-[#E84312]"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>

      {/* Mobile Nav */}
      <div className="flex md:hidden items-center justify-around border-t border-slate-100 bg-white py-1.5 px-2">
        {links.map((l) => {
          const Icon = l.icon;
          const active = isActive(l.to);
          return (
            <Link
              key={l.to}
              to={l.to}
              className={`flex flex-col items-center gap-0.5 rounded-lg px-2.5 py-1 text-[10px] font-medium ${
                active ? 'text-[#FF5722]' : 'text-slate-500'
              }`}
            >
              <Icon className="h-4 w-4" />
              {l.label}
            </Link>
          );
        })}
      </div>
    </header>
  );
}
