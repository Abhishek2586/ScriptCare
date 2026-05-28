import React, { useState, useEffect } from 'react';
import apiClient from '../api';

export default function GeminiKeyManager() {
  const [isOpen, setIsOpen] = useState(false);
  const [apiKey, setApiKey] = useState('');
  const [status, setStatus] = useState({ type: '', message: '' });
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    // Check if key exists in local storage and validate it silently on mount
    const savedKey = localStorage.getItem('gemini_api_key');
    if (savedKey) {
      validateKey(savedKey, true);
    }

    // Listen for custom event to open the modal programmatically
    const handleOpen = () => setIsOpen(true);
    window.addEventListener('open-gemini-key-modal', handleOpen);
    return () => window.removeEventListener('open-gemini-key-modal', handleOpen);
  }, []);

  const validateKey = async (keyToValidate, silent = false) => {
    if (!silent) {
      setIsLoading(true);
      setStatus({ type: '', message: '' });
    }

    try {
      await apiClient.post('/gemini/validate', { api_key: keyToValidate });

      // Success
      localStorage.setItem('gemini_api_key', keyToValidate);
      if (!silent) {
        setStatus({ type: 'success', message: 'API key validated and saved!' });
        setTimeout(() => {
          setIsOpen(false);
          setStatus({ type: '', message: '' });
        }, 1500);
      }
    } catch (err) {
      if (!silent) {
        const detail = err.response?.data?.detail || err.message || 'Failed to validate API key';
        setStatus({ type: 'error', message: detail });
      } else {
        // If silent validation fails, clear the saved key
        localStorage.removeItem('gemini_api_key');
      }
    } finally {
      if (!silent) {
        setIsLoading(false);
      }
    }
  };

  const handleSave = () => {
    if (!apiKey.trim()) {
      setStatus({ type: 'error', message: 'API key cannot be empty' });
      return;
    }
    validateKey(apiKey.trim());
  };

  return (
    <>
      {/* Floating Action Button */}
      <button
        onClick={() => {
          setApiKey(localStorage.getItem('gemini_api_key') || '');
          setIsOpen(true);
        }}
        className="fixed bottom-6 right-6 z-50 bg-primary text-on-primary p-4 rounded-full shadow-lg hover:shadow-xl hover:-translate-y-1 transition-all duration-300 flex items-center justify-center group"
        title="Configure Gemini API Key"
      >
        <span className="material-symbols-outlined text-2xl">key</span>
        {/* Tooltip */}
        <span className="absolute right-full mr-4 bg-surface-variant text-on-surface-variant px-3 py-1.5 rounded-lg text-sm font-medium opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap shadow-md pointer-events-none">
          Configure API Key
        </span>
      </button>

      {/* Modal Overlay */}
      {isOpen && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/50 backdrop-blur-sm animate-in fade-in duration-200">
          <div className="bg-surface w-full max-w-md rounded-2xl shadow-2xl p-6 transform transition-all animate-in zoom-in-95 duration-200 border border-outline-variant/30">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-xl font-bold text-on-surface flex items-center gap-2">
                <span className="material-symbols-outlined text-primary">vpn_key</span>
                Gemini API Key
              </h2>
              <button 
                onClick={() => setIsOpen(false)}
                className="text-on-surface-variant hover:text-on-surface hover:bg-surface-variant/50 p-1 rounded-full transition-colors"
              >
                <span className="material-symbols-outlined">close</span>
              </button>
            </div>

            <p className="text-sm text-on-surface-variant mb-6 leading-relaxed">
              If the default API key has reached its rate limit, you can provide your own personal Gemini API key. We will validate it and use it for your current session.
            </p>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-on-surface mb-2">
                  Your API Key
                </label>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="AIzaSy..."
                  className="w-full px-4 py-3 bg-surface-container-lowest border border-outline-variant rounded-xl text-on-surface placeholder:text-outline focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
                  autoComplete="off"
                  spellCheck="false"
                />
              </div>

              {status.message && (
                <div className={`p-3 rounded-lg text-sm font-medium flex items-center gap-2 ${
                  status.type === 'error' 
                    ? 'bg-red-50 text-red-700 border border-red-200' 
                    : 'bg-green-50 text-green-700 border border-green-200'
                }`}>
                  <span className="material-symbols-outlined text-lg">
                    {status.type === 'error' ? 'error' : 'check_circle'}
                  </span>
                  {status.message}
                </div>
              )}

              <div className="flex justify-end gap-3 mt-8">
                <button
                  onClick={() => setIsOpen(false)}
                  className="px-5 py-2.5 text-sm font-medium text-on-surface-variant hover:bg-surface-variant/50 rounded-xl transition-colors"
                  disabled={isLoading}
                >
                  Cancel
                </button>
                <button
                  onClick={handleSave}
                  disabled={isLoading}
                  className="px-5 py-2.5 text-sm font-medium bg-primary text-on-primary rounded-xl hover:bg-primary/90 transition-colors shadow-sm flex items-center gap-2 disabled:opacity-70 disabled:cursor-not-allowed"
                >
                  {isLoading ? (
                    <>
                      <span className="material-symbols-outlined animate-spin text-sm">progress_activity</span>
                      Validating...
                    </>
                  ) : (
                    <>
                      <span className="material-symbols-outlined text-sm">save</span>
                      Save & Apply
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
