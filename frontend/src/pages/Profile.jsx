import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { clearToken, getUsername } from '../api';
import TopNav from '../components/TopNav';

export default function Profile() {
  const navigate = useNavigate();
  const username = getUsername() || 'User';

  const handleLogout = () => {
    clearToken();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/30 to-slate-50 font-body flex flex-col">
      <TopNav />
      <div className="flex flex-1 overflow-hidden">
        {/* Main Content */}
        <main className="flex-1 overflow-y-auto p-4 md:p-8 w-full max-w-7xl mx-auto">
          <div className="max-w-3xl mx-auto space-y-8">
            <header>
              <h1 className="font-headline text-3xl font-bold text-on-surface tracking-tight">Profile</h1>
              <p className="text-on-surface-variant mt-1 text-sm">Manage your profile, security preferences, and application settings.</p>
            </header>
            <div className="space-y-8">
              {/* Profile Info Card */}
              <section className="bg-surface-container-lowest rounded-xl border border-outline-variant shadow-sm overflow-hidden" id="profile">
                <div className="p-6 border-b border-outline-variant bg-surface-bright">
                  <h2 className="font-headline text-xl font-semibold text-on-surface flex items-center gap-2">
                    <span className="material-symbols-outlined text-primary">person</span>
                    Profile Information
                  </h2>
                  <p className="text-sm text-on-surface-variant mt-1">Your account details.</p>
                </div>
                <div className="p-6 space-y-6">
                  <div className="flex items-center gap-6">
                    <div className="relative h-20 w-20 rounded-full overflow-hidden bg-primary-container border border-outline-variant shrink-0 flex items-center justify-center">
                      <span className="material-symbols-outlined text-4xl text-on-primary-container">person</span>
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-on-surface">{username}</h3>
                      <p className="text-sm text-on-surface-variant">Logged in as <span className="font-mono font-medium">{username}</span></p>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-on-surface mb-1" htmlFor="displayName">Username</label>
                      <input
                        className="w-full rounded-lg border-outline-variant bg-surface-bright text-on-surface focus:ring-primary focus:border-primary text-sm shadow-sm"
                        id="displayName"
                        type="text"
                        value={username}
                        readOnly
                      />
                    </div>
                  </div>
                </div>
              </section>

              {/* Security Card */}
              <section className="bg-surface-container-lowest rounded-xl border border-outline-variant shadow-sm overflow-hidden" id="security">
                <div className="p-6 border-b border-outline-variant bg-surface-bright">
                  <h2 className="font-headline text-xl font-semibold text-on-surface flex items-center gap-2">
                    <span className="material-symbols-outlined text-primary">lock</span>
                    Security &amp; Password
                  </h2>
                  <p className="text-sm text-on-surface-variant mt-1">Ensure your account is using a long, random password to stay secure.</p>
                </div>
                <div className="p-6 space-y-6">
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-on-surface mb-1" htmlFor="currentPassword">Current Password</label>
                      <input className="w-full rounded-lg border-outline-variant bg-surface-bright text-on-surface focus:ring-primary focus:border-primary text-sm shadow-sm" id="currentPassword" type="password" />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-on-surface mb-1" htmlFor="newPassword">New Password</label>
                      <input className="w-full rounded-lg border-outline-variant bg-surface-bright text-on-surface focus:ring-primary focus:border-primary text-sm shadow-sm" id="newPassword" type="password" />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-on-surface mb-1" htmlFor="confirmPassword">Confirm Password</label>
                      <input className="w-full rounded-lg border-outline-variant bg-surface-bright text-on-surface focus:ring-primary focus:border-primary text-sm shadow-sm" id="confirmPassword" type="password" />
                    </div>
                  </div>
                </div>
                <div className="p-4 bg-surface-container-low border-t border-outline-variant flex justify-end">
                  <button className="px-5 py-2 text-sm font-medium bg-surface-container-highest text-on-surface rounded-lg hover:bg-surface-variant transition-colors shadow-sm flex items-center gap-2">
                    Change Password
                  </button>
                </div>
              </section>

              {/* Logout Button */}
              <div className="pb-10 flex justify-end">
                <button
                  onClick={handleLogout}
                  className="px-5 py-2 text-sm font-medium bg-error-container text-error rounded-lg hover:bg-error hover:text-white transition-colors shadow-sm flex items-center gap-2"
                >
                  <span className="material-symbols-outlined text-[18px]">logout</span>
                  Logout
                </button>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
