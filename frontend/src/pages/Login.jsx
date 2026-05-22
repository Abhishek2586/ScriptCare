import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { login } from '../api';

export default function Login() {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(username, password);
      navigate('/dashboard');
    } catch (err) {
      const detail = err.response?.data?.detail || 'Login failed. Please try again.';
      setError(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col md:flex-row w-full min-h-screen">
      {/* Left Side: Graphic/Branding */}
      <div className="hidden md:flex md:w-1/2 lg:w-5/12 bg-surface-variant relative overflow-hidden flex-col justify-between p-12">
        <div 
          className="absolute inset-0 w-full h-full object-cover opacity-80" 
          style={{ backgroundImage: "url('https://lh3.googleusercontent.com/aida-public/AB6AXuBQ6C_HzR6ObuVs-h2mXfZS4hk_VTO6esbCokmgEnTnQtlkHh01u-K0lPgGgdkwsmW_mGtIOyy_PKBobMgv_sCxmd4q0K29LGDeGWNmc8iWpi8YpIKIyw1KbXqCHJ_Ig0NppI8P3WKCrQ1uF5XIxVB3QA1doXRIYb38CcnFBh3nyFylyaMKzSl-X9GjSkB6pixeAxfu9kQ4Z-WAXVE80dR_MjKwJ-EL1tY1OJ7uHwadJnULcjSYgFMrUGPm4WYrNt07a15-GqH6rwDc')", backgroundSize: 'cover', backgroundPosition: 'center' }}
        >
          <div className="absolute inset-0 bg-gradient-to-t from-primary/90 to-primary/20 mix-blend-multiply"></div>
        </div>
        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <span className="material-symbols-outlined text-4xl text-on-primary" style={{ fontVariationSettings: "'FILL' 1" }}>prescriptions</span>
            <h1 className="font-headline text-3xl font-extrabold text-on-primary tracking-tight">ScriptCare</h1>
          </div>
        </div>
        <div className="relative z-10 max-w-md">
          <h2 className="font-headline text-4xl font-bold text-on-primary mb-4 leading-tight">
            Securely access your prescription analysis dashboard.
          </h2>
          <p className="text-on-primary/80 text-lg font-medium">
            Manage your prescriptions, analyze interactions, and streamline your healthcare journey.
          </p>
        </div>
      </div>
      {/* Right Side: Login Form */}
      <div className="w-full md:w-1/2 lg:w-7/12 flex items-center justify-center p-6 sm:p-12 lg:p-24 relative bg-surface pb-24">
        {/* Back to Home Link */}
        <Link className="absolute top-6 left-6 md:top-8 md:right-8 md:left-auto flex items-center gap-2 text-on-surface-variant hover:text-primary transition-colors text-sm font-medium" to="/">
          <span className="material-symbols-outlined text-lg">arrow_back</span>
          <span className="hidden sm:inline">Back to Home</span>
        </Link>
        {/* Mobile Logo */}
        <div className="md:hidden absolute top-8 text-center w-full left-0 flex items-center justify-center gap-2">
          <span className="material-symbols-outlined text-2xl text-primary" style={{ fontVariationSettings: "'FILL' 1" }}>prescriptions</span>
          <span className="font-headline text-xl font-bold text-on-surface">ScriptCare</span>
        </div>
        <div className="w-full max-w-md space-y-8 mt-16 md:mt-0">
          <div className="space-y-2 text-center md:text-left">
            <h2 className="font-headline text-3xl font-bold text-on-surface tracking-tight">Welcome Back</h2>
            <p className="text-on-surface-variant text-base">Please enter your details to sign in.</p>
          </div>

          {/* Error Alert */}
          {error && (
            <div className="bg-error-container text-on-error-container px-4 py-3 rounded-lg text-sm flex items-center gap-2">
              <span className="material-symbols-outlined text-error text-lg">error</span>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Username Input */}
            <div className="space-y-1.5">
              <label className="block font-label text-sm font-medium text-on-surface" htmlFor="username">Username</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <span className="material-symbols-outlined text-outline text-xl">person</span>
                </div>
                <input
                  className="block w-full pl-10 pr-3 py-2.5 border border-outline-variant rounded-lg bg-surface-container-lowest text-on-surface placeholder-outline focus:ring-2 focus:ring-primary focus:border-primary transition-shadow sm:text-sm"
                  id="username"
                  name="username"
                  placeholder="Enter your username"
                  required
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  disabled={loading}
                />
              </div>
            </div>
            {/* Password Input */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="block font-label text-sm font-medium text-on-surface" htmlFor="password">Password</label>
              </div>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <span className="material-symbols-outlined text-outline text-xl">lock</span>
                </div>
                <input
                  className="block w-full pl-10 pr-10 py-2.5 border border-outline-variant rounded-lg bg-surface-container-lowest text-on-surface placeholder-outline focus:ring-2 focus:ring-primary focus:border-primary transition-shadow sm:text-sm"
                  id="password"
                  name="password"
                  placeholder="••••••••"
                  required
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={loading}
                />
                <button
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-outline hover:text-on-surface transition-colors cursor-pointer focus:outline-none"
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  <span className="material-symbols-outlined text-xl">
                    {showPassword ? 'visibility' : 'visibility_off'}
                  </span>
                </button>
              </div>
            </div>
            <div>
              <button
                className="w-full flex justify-center items-center gap-2 py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm font-medium text-on-primary bg-primary hover:bg-surface-tint focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary transition-all active:scale-[0.98] disabled:opacity-60 disabled:cursor-not-allowed"
                type="submit"
                disabled={loading}
              >
                {loading && (
                  <div className="w-4 h-4 border-2 border-on-primary/30 border-t-on-primary rounded-full animate-spin"></div>
                )}
                {loading ? 'Signing in...' : 'Sign In'}
              </button>
            </div>
          </form>
          <div className="text-center mt-6">
            <p className="text-sm text-on-surface-variant">
              Don't have an account? 
              <Link className="font-medium text-primary hover:text-primary-fixed-dim transition-colors ml-1" to="/register">Sign up here</Link>
            </p>
          </div>
        </div>
        <footer className="absolute bottom-8 left-0 right-0 text-center space-y-2">
          <p className="text-xs text-on-surface-variant opacity-70">
            © 2026 ScriptCare. All rights reserved.
          </p>
        </footer>
      </div>
    </div>
  );
}
