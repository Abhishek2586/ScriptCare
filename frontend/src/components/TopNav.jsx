import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { getUsername } from '../api';

export default function TopNav() {
  const location = useLocation();
  const currentPath = location.pathname;

  return (
    <nav className="bg-white/80 dark:bg-slate-950/90 backdrop-blur-md border-b border-slate-200 dark:border-slate-800 sticky top-0 z-50 shadow-sm transition-all duration-300">
      <div className="flex justify-between items-center px-6 py-3 max-w-7xl mx-auto">
        <div className="flex items-center gap-8">
          <Link to="/" className="text-xl font-black text-slate-800 dark:text-slate-100 tracking-tight flex items-center gap-2 hover:opacity-80 transition-opacity">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center shadow-md shadow-primary/20">
              <span className="material-symbols-outlined text-white text-lg">medical_services</span>
            </div>
            <span><span className="text-primary">Script</span>Care</span>
          </Link>
          <div className="hidden md:flex items-center gap-1">
            {[
              { to: '/dashboard', label: 'Dashboard' },
              { to: '/history',   label: 'History' },
              { to: '/about',     label: 'About' },
            ].map(link => {
              const isActive = currentPath === link.to;
              return (
                <Link
                  key={link.to}
                  to={link.to}
                  className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-primary/10 text-primary font-semibold'
                      : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100'
                  }`}
                >
                  {link.label}
                </Link>
              );
            })}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm font-medium text-slate-600 hidden sm:inline">Hi, {getUsername() || 'User'}</span>
          <Link to="/profile" title="Profile"
            className="p-1.5 text-slate-500 hover:text-primary hover:bg-primary/10 rounded-full transition-colors flex items-center">
            <span className="material-symbols-outlined">account_circle</span>
          </Link>
        </div>
      </div>
    </nav>
  );
}
