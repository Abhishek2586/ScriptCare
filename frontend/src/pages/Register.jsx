import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { register, login } from '../api';

export default function Register() {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [agreedToTerms, setAgreedToTerms] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // Password strength
  const getPasswordStrength = () => {
    if (!password) return { level: 0, label: '', color: 'bg-transparent' };
    let score = 0;
    if (password.length >= 6) score++;
    if (password.length >= 10) score++;
    if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score++;
    if (/[0-9]/.test(password)) score++;
    if (/[^A-Za-z0-9]/.test(password)) score++;

    if (score <= 2) return { level: 1, label: 'Weak', color: 'bg-error' };
    if (score <= 3) return { level: 2, label: 'Medium', color: 'bg-tertiary' };
    return { level: 3, label: 'Strong', color: 'bg-green-600' };
  };

  const strength = getPasswordStrength();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (password.length < 4) {
      setError('Password must be at least 4 characters.');
      return;
    }

    setLoading(true);
    try {
      await register(username, password);
      // Auto-login after successful registration
      await login(username, password);
      navigate('/dashboard');
    } catch (err) {
      const detail = err.response?.data?.detail || 'Registration failed. Please try again.';
      setError(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex-grow flex flex-col md:flex-row w-full min-h-screen">
      {/* Left Side: Visual / Brand Area */}
      <div className="hidden md:flex md:w-1/2 bg-surface-container-high relative overflow-hidden flex-col justify-between p-12">
        <div className="absolute inset-0 z-0">
          <img alt="Professional medical doctor using a high-tech digital tablet" className="w-full h-full object-cover" src="https://lh3.googleusercontent.com/aida-public/AB6AXuChjCq5GEoiE2CRoIT55JTmVKRzEi6I3yLZcqq9JbPK95etnHtXuKGFBx_mOILdNrKoL4PT7zPOv6qdUCeAnyktA4wCJNy4Phoh3vMcvZx38gKLbvKm3imBhmgipGlXg3ruh3oiWLnqgEpqv3XH1dK0dEVtAP2MnW82eStIan1XuW0JQ4FNpch6EJPS_u-i4zuZvzHnRWVtAe9N3txhVeAIfHEftGtaAbuZtYfYzCxtpA1Xnr8t71YWfUfk1aGOG2MJOiPfLXQAM67z"/>
          <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent z-1"></div>
        </div>
        <div className="relative z-10 flex items-center gap-3 bg-white/10 backdrop-blur-sm p-4 rounded-xl self-start">
          <span className="material-symbols-outlined text-4xl text-primary-fixed bg-transparent" style={{fontVariationSettings: "'FILL' 1"}}>medical_services</span>
          <h1 className="font-headline text-3xl font-extrabold tracking-tight text-white">ScriptCare</h1>
        </div>
        <div className="relative z-10 max-w-md mt-auto">
          <h2 className="font-headline text-4xl font-bold leading-tight mb-4 text-white">
            Join us to simplify prescription analysis.
          </h2>
          <p className="font-body text-lg text-white/90">
            Experience the future of healthcare technology. Advanced AI driven insights for medical professionals.
          </p>
        </div>
      </div>
      {/* Right Side: Registration Form Area */}
      <div className="w-full md:w-1/2 flex flex-col relative bg-surface-container-lowest">
        {/* Back to Home Link (Top Right) */}
        <div className="absolute top-6 right-6 lg:top-8 lg:right-12 z-20">
          <Link className="flex items-center gap-2 text-sm font-label font-medium text-on-surface-variant hover:text-primary transition-colors group" to="/">
            <span className="material-symbols-outlined text-[20px] group-hover:-translate-x-1 transition-transform">arrow_back</span>
            Back to Home
          </Link>
        </div>
        {/* Form Container */}
        <div className="flex-grow flex items-center justify-center p-8 sm:p-12 lg:p-24 w-full max-w-2xl mx-auto mt-12 md:mt-0">
          <div className="w-full space-y-8">
            {/* Mobile Header */}
            <div className="md:hidden flex items-center gap-2 mb-8">
              <span className="material-symbols-outlined text-3xl text-primary" style={{fontVariationSettings: "'FILL' 1"}}>medical_services</span>
              <span className="font-headline text-2xl font-bold tracking-tight text-on-surface">ScriptCare</span>
            </div>
            <div>
              <h2 className="font-headline text-3xl font-bold text-on-surface tracking-tight mb-2">Create an Account</h2>
              <p className="font-body text-on-surface-variant">Get started with ScriptCare today.</p>
            </div>

            {/* Error Alert */}
            {error && (
              <div className="bg-error-container text-on-error-container px-4 py-3 rounded-lg text-sm flex items-center gap-2">
                <span className="material-symbols-outlined text-error text-lg">error</span>
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Full Name Field */}
              <div className="space-y-2">
                <label className="block font-label text-sm font-medium text-on-surface" htmlFor="fullName">Full Name</label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <span className="material-symbols-outlined text-outline">person</span>
                  </div>
                  <input
                    className="block w-full pl-10 pr-3 py-2.5 border border-outline-variant rounded-lg bg-surface focus:ring-2 focus:ring-primary focus:border-primary text-on-surface placeholder-outline-variant transition-shadow sm:text-sm"
                    id="fullName"
                    name="fullName"
                    placeholder="John Doe"
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    disabled={loading}
                  />
                </div>
              </div>
              {/* Username Field */}
              <div className="space-y-2">
                <label className="block font-label text-sm font-medium text-on-surface" htmlFor="username">Username</label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <span className="material-symbols-outlined text-outline">badge</span>
                  </div>
                  <input
                    className="block w-full pl-10 pr-3 py-2.5 border border-outline-variant rounded-lg bg-surface focus:ring-2 focus:ring-primary focus:border-primary text-on-surface placeholder-outline-variant transition-shadow sm:text-sm"
                    id="username"
                    name="username"
                    placeholder="johndoe"
                    required
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    disabled={loading}
                  />
                </div>
              </div>
              {/* Password Field */}
              <div className="space-y-2">
                <label className="block font-label text-sm font-medium text-on-surface" htmlFor="password">Password</label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <span className="material-symbols-outlined text-outline">lock</span>
                  </div>
                  <input
                    className="block w-full pl-10 pr-10 py-2.5 border border-outline-variant rounded-lg bg-surface focus:ring-2 focus:ring-primary focus:border-primary text-on-surface placeholder-outline-variant transition-shadow sm:text-sm"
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
                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-outline hover:text-on-surface-variant transition-colors focus:outline-none"
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    <span className="material-symbols-outlined text-[20px]">{showPassword ? 'visibility' : 'visibility_off'}</span>
                  </button>
                </div>
                {/* Password Strength Indicator */}
                {password && (
                  <div className="pt-1">
                    <div className="flex gap-1 h-1.5 w-full rounded-full overflow-hidden bg-surface-variant">
                      <div className={`w-1/3 ${strength.level >= 1 ? strength.color : 'bg-transparent'} transition-all duration-300`}></div>
                      <div className={`w-1/3 ${strength.level >= 2 ? strength.color : 'bg-transparent'} transition-all duration-300`}></div>
                      <div className={`w-1/3 ${strength.level >= 3 ? strength.color : 'bg-transparent'} transition-all duration-300`}></div>
                    </div>
                    <p className="text-xs font-label text-on-surface-variant mt-1.5 text-right">{strength.label}</p>
                  </div>
                )}
              </div>
              {/* Confirm Password Field */}
              <div className="space-y-2">
                <label className="block font-label text-sm font-medium text-on-surface" htmlFor="confirmPassword">Confirm Password</label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <span className="material-symbols-outlined text-outline">lock</span>
                  </div>
                  <input
                    className="block w-full pl-10 pr-3 py-2.5 border border-outline-variant rounded-lg bg-surface focus:ring-2 focus:ring-primary focus:border-primary text-on-surface placeholder-outline-variant transition-shadow sm:text-sm"
                    id="confirmPassword"
                    name="confirmPassword"
                    placeholder="••••••••"
                    required
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    disabled={loading}
                  />
                </div>
                {confirmPassword && password !== confirmPassword && (
                  <p className="text-xs text-error flex items-center gap-1 mt-1">
                    <span className="material-symbols-outlined text-[14px]">error</span>
                    Passwords do not match
                  </p>
                )}
              </div>
              {/* Terms & Conditions */}
              <div className="flex items-start pt-2">
                <div className="flex items-center h-5">
                  <input
                    className="w-4 h-4 text-primary bg-surface border-outline-variant rounded focus:ring-primary focus:ring-2"
                    id="terms"
                    name="terms"
                    required
                    type="checkbox"
                    checked={agreedToTerms}
                    onChange={(e) => setAgreedToTerms(e.target.checked)}
                    disabled={loading}
                  />
                </div>
                <div className="ml-3 text-sm">
                  <label className="font-body text-on-surface-variant" htmlFor="terms">I agree to the <span className="font-medium text-primary">Terms of Service</span> and <span className="font-medium text-primary">Privacy Policy</span>.</label>
                </div>
              </div>
              {/* Submit Button */}
              <div className="pt-4">
                <button
                  className="w-full flex justify-center items-center gap-2 py-3 px-4 border border-transparent rounded-lg shadow-sm text-sm font-label font-semibold text-on-primary bg-primary hover:bg-primary/90 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
                  type="submit"
                  disabled={loading || !agreedToTerms}
                >
                  {loading && (
                    <div className="w-4 h-4 border-2 border-on-primary/30 border-t-on-primary rounded-full animate-spin"></div>
                  )}
                  {loading ? 'Creating Account...' : 'Create Account'}
                </button>
              </div>
            </form>
            {/* Bottom Link */}
            <p className="text-center font-body text-sm text-on-surface-variant pt-4 border-t border-outline-variant/30">
              Already have an account? 
              <Link className="font-medium font-label text-primary hover:text-primary/80 transition-colors ml-1" to="/login">Sign in here</Link>
            </p>
            <div className="mt-8 text-center">
              <p className="text-xs text-on-surface-variant mb-2">© 2026 ScriptCare. All rights reserved.</p>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
