import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { isAuthenticated } from '../api';
import TopNav from '../components/TopNav';

export default function Home() {
  const navigate = useNavigate();
  const loggedIn = isAuthenticated();

  const handleLearnMore = () => {
    const el = document.getElementById('features-section');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/30 to-slate-50 font-body flex flex-col antialiased">
      <TopNav />
      
      <main className="pt-16 flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden py-32 md:py-48">
          <div className="max-w-screen-2xl mx-auto px-6 md:px-12 grid grid-cols-1 lg:grid-cols-2 gap-20 items-center">
            <div className="relative z-10">
              <span className="inline-block px-4 py-1.5 mb-8 text-xs font-bold tracking-wider text-on-tertiary-fixed-variant bg-tertiary-container rounded-full">AI-POWERED PHARMACEUTICAL CARE</span>
              <h1 className="font-headline text-6xl md:text-7xl font-black text-on-background leading-tight mb-8">
                Decode Medical <span className="text-primary">Prescriptions</span> Instantly with AI
              </h1>
              <p className="font-body text-xl text-on-surface-variant leading-relaxed mb-12 max-w-2xl">
                Leveraging cutting-edge HTR and TrOCR models to translate handwritten doctor prescriptions into clear, digital text, reducing medication errors and saving lives.
              </p>
              <div className="flex flex-col sm:flex-row gap-6">
                <Link to={loggedIn ? '/dashboard' : '/login'} className="px-10 py-5 bg-gradient-to-r from-primary to-secondary text-on-primary font-bold rounded-xl shadow-lg hover:shadow-xl transition-all active:scale-95 text-lg text-center">
                  Start Analysis
                </Link>
                <button
                  onClick={handleLearnMore}
                  className="px-10 py-5 border-2 border-outline-variant text-on-surface-variant font-bold rounded-xl hover:bg-surface-container transition-all active:scale-95 text-lg"
                >
                  Learn How It Works
                </button>
              </div>
            </div>
            
            <div className="relative flex justify-center items-center">
              {/* Glassmorphic Visual */}
              <div className="relative w-full aspect-square max-w-xl">
                <div className="absolute inset-0 bg-gradient-to-tr from-primary-container to-tertiary-container opacity-20 blur-3xl rounded-full"></div>
                <div className="relative glass-card rounded-3xl p-8 shadow-2xl overflow-hidden border-2 border-white/50">
                  <div className="flex items-center gap-4 mb-8 border-b border-outline-variant pb-6">
                    <span className="material-symbols-outlined text-primary text-4xl">scan_delete</span>
                    <div className="flex flex-col">
                      <span className="text-[10px] font-bold text-on-surface-variant tracking-widest uppercase">SCANNING STATUS</span>
                      <span className="text-lg font-bold text-primary">In Progress... 84%</span>
                    </div>
                  </div>
                  <div className="space-y-8">
                    <div className="relative group">
                      <div className="h-48 w-full bg-surface-container rounded-xl flex items-center justify-center border-dashed border-2 border-outline-variant overflow-hidden">
                        <img alt="Handwritten prescription" className="w-full h-full object-cover opacity-60" src="https://lh3.googleusercontent.com/aida-public/AB6AXuBUO2EIVHdhGM7FD8tPmrmSyDK6-cNE2O6jOVgdPUi0OGhRqY85cRu0-tJQCacjTtET0z5k_ozCQz_2tFlVNHV40wuGFCd3-1lyGkAdNPfArwdJW-g8nA5FRFFuhaAtx4x8UKu0Kj8GQs9gjZFRNuHAmOpDXsx71FEJSexemVyfZN0RPtuFNqa-HeWlo4GuzjDBmS4cN55vjp3m49-QpEgXnF57asilwmAbmcKmJx5Cz6UT7SRz53iUUBxaUzzq_lfwdq_9L58sz1Ay"/>
                        <div className="absolute inset-0 flex flex-col items-center justify-center bg-primary/10">
                          <div className="w-full h-1 bg-primary/60 absolute top-1/2 shadow-[0_0_15px_rgba(88,95,104,0.5)] animate-pulse"></div>
                        </div>
                      </div>
                    </div>
                    <div className="space-y-4">
                      <div className="p-4 bg-white/80 rounded-xl border border-primary-container flex items-center gap-4 shadow-sm">
                        <span className="material-symbols-outlined text-green-600 font-bold text-2xl">check_circle</span>
                        <div className="flex flex-col">
                          <span className="text-[10px] font-bold text-outline uppercase tracking-wider">Extracted Drug</span>
                          <span className="text-base font-bold text-on-surface">Amoxicillin 500mg</span>
                        </div>
                      </div>
                      <div className="p-4 bg-white/80 rounded-xl border border-primary-container flex items-center gap-4 shadow-sm">
                        <span className="material-symbols-outlined text-green-600 font-bold text-2xl">check_circle</span>
                        <div className="flex flex-col">
                          <span className="text-[10px] font-bold text-outline uppercase tracking-wider">Frequency</span>
                          <span className="text-base font-bold text-on-surface">Twice daily for 7 days</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
                {/* Floating Accent Tags */}
                <div className="absolute -top-6 -right-6 glass-card px-6 py-4 rounded-2xl shadow-2xl flex items-center gap-3">
                  <span className="material-symbols-outlined text-tertiary text-2xl" style={{fontVariationSettings: "'FILL' 1"}}>bolt</span>
                  <span className="text-sm font-bold text-on-surface">99.2% Accuracy</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Features Grid */}
        <section id="features-section" className="py-32 bg-surface-container-low">
          <div className="max-w-screen-2xl mx-auto px-6 md:px-12">
            <div className="text-center mb-24">
              <h2 className="text-4xl md:text-5xl font-black text-on-surface mb-6">Pioneering Precision in Healthcare</h2>
              <p className="text-xl text-on-surface-variant max-w-3xl mx-auto">Our platform combines state-of-the-art vision models with medical-grade data validation to ensure safety and clarity.</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-12">
              <div className="group p-10 bg-surface rounded-2xl shadow-sm hover:shadow-2xl hover:-translate-y-2 transition-all duration-300 border border-outline-variant/30">
                <div className="w-16 h-16 bg-primary-container rounded-xl flex items-center justify-center mb-8 text-primary">
                  <span className="material-symbols-outlined text-4xl">psychology</span>
                </div>
                <h3 className="text-2xl font-bold text-on-surface mb-4">Advanced HTR Models</h3>
                <p className="text-lg text-on-surface-variant leading-relaxed mb-8">
                  Powered by Vision TrOCR (Transformer-based Optical Character Recognition) to decipher even the most complex and stylized medical handwriting with unprecedented accuracy.
                </p>
                <Link to="/about" className="flex items-center text-primary font-bold text-base">
                  Learn more <span className="material-symbols-outlined ml-2 text-base">arrow_forward</span>
                </Link>
              </div>
              <div className="group p-10 bg-surface rounded-2xl shadow-sm hover:shadow-2xl hover:-translate-y-2 transition-all duration-300 border border-outline-variant/30">
                <div className="w-16 h-16 bg-secondary-container rounded-xl flex items-center justify-center mb-8 text-secondary">
                  <span className="material-symbols-outlined text-4xl">speed</span>
                </div>
                <h3 className="text-2xl font-bold text-on-surface mb-4">Instant Analysis</h3>
                <p className="text-lg text-on-surface-variant leading-relaxed mb-8">
                  Convert physical prescriptions into structured digital medical records in seconds, allowing pharmacists to verify orders instantly and reduce patient wait times.
                </p>
                <Link to={loggedIn ? '/dashboard' : '/login'} className="flex items-center text-secondary font-bold text-base">
                  Try it now <span className="material-symbols-outlined ml-2 text-base">arrow_forward</span>
                </Link>
              </div>
              <div className="group p-10 bg-surface rounded-2xl shadow-sm hover:shadow-2xl hover:-translate-y-2 transition-all duration-300 border border-outline-variant/30">
                <div className="w-16 h-16 bg-tertiary-container rounded-xl flex items-center justify-center mb-8 text-tertiary">
                  <span className="material-symbols-outlined text-4xl">history_edu</span>
                </div>
                <h3 className="text-2xl font-bold text-on-surface mb-4">Patient History Tracking</h3>
                <p className="text-lg text-on-surface-variant leading-relaxed mb-8">
                  Maintain organized, searchable archives of digital prescriptions. Empower providers with a complete longitudinal view of medication history and compliance.
                </p>
                <Link to={loggedIn ? '/history' : '/login'} className="flex items-center text-tertiary font-bold text-base">
                  View history <span className="material-symbols-outlined ml-2 text-base">arrow_forward</span>
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* Info Section / Asymmetric Bento */}
        <section className="py-32">
          <div className="max-w-screen-2xl mx-auto px-6 md:px-12 grid grid-cols-1 md:grid-cols-12 gap-8">
            <div className="md:col-span-8 bg-primary-container rounded-3xl p-16 relative overflow-hidden flex flex-col justify-end min-h-[500px]">
              <img alt="Healthcare professional using a tablet" className="absolute inset-0 w-full h-full object-cover opacity-40 mix-blend-multiply" src="https://lh3.googleusercontent.com/aida-public/AB6AXuBNN2cyk42SOgvFpsbWAV_ksWNEJGJi9r0cbDHQ_LwzZzNgf66IkAhqV4MnEYYtNNnoMw7rNmFjgL0KuPU9U8lD_u_WBYao9oGZ8Mt1a8pS1vw0QoRyefWHjJvcshdpXUcR6jPjK8DU90j4aeypTS7SRbBoyr3wDunT52rkPP3L4YW1uDEev2Qbn2ITbCcOIYwynM8L_07I265XQlnsrLhllgSprpyxCvzpcTZVvk7XnNSd7Jt9WbiffPweDP40VOxWL_jx78bg79Rv"/>
              <div className="relative z-10 max-w-2xl">
                <h2 className="text-4xl font-black text-on-primary-fixed mb-6">Empowering Modern Pharmacies</h2>
                <p className="text-xl text-on-primary-fixed-variant font-medium leading-relaxed">ScriptCare isn't just about reading text; it's about building a safer future for pharmacy operations by eliminating the ambiguity of handwriting.</p>
              </div>
            </div>
            <div className="md:col-span-4 bg-tertiary-container rounded-3xl p-16 flex flex-col justify-center items-center text-center">
              <span className="material-symbols-outlined text-8xl text-on-tertiary-fixed mb-8" style={{fontVariationSettings: "'FILL' 1"}}>verified_user</span>
              <h3 className="text-3xl font-black text-on-tertiary-fixed mb-4">HIPAA Compliant</h3>
              <p className="text-lg text-on-tertiary-fixed-variant leading-relaxed">Enterprise-grade encryption for all patient data and processed images, meeting global healthcare standards.</p>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="w-full border-t bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-12 py-20 px-6 md:px-12 max-w-screen-2xl mx-auto">
          <div className="space-y-8">
            <div className="text-2xl font-black text-slate-700 dark:text-slate-300">ScriptCare AI</div>
            <p className="font-inter text-sm leading-relaxed text-slate-500 dark:text-slate-400 max-w-md">
              © 2026 ScriptCare AI. Medical Disclaimer: This AI tool is for informational purposes only and does not constitute professional medical advice, diagnosis, or treatment.
            </p>
            <div className="flex gap-6">
              <Link className="text-slate-400 hover:text-primary dark:text-slate-500 dark:hover:text-primary transition-colors" to="/about">
                <span className="material-symbols-outlined text-2xl">public</span>
              </Link>
              <Link className="text-slate-400 hover:text-primary dark:text-slate-500 dark:hover:text-primary transition-colors" to="/about">
                <span className="material-symbols-outlined text-2xl">alternate_email</span>
              </Link>
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-12">
            <div className="space-y-6">
              <span className="text-xs font-bold text-slate-400 uppercase tracking-[0.2em]">Platform</span>
              <ul className="space-y-4">
                <li><Link className="font-inter text-sm text-slate-500 hover:text-primary transition-colors" to="/about">About</Link></li>
                <li><Link className="font-inter text-sm text-slate-500 hover:text-primary transition-colors" to="/dashboard">Dashboard</Link></li>
              </ul>
            </div>
            <div className="space-y-6">
              <span className="text-xs font-bold text-slate-400 uppercase tracking-[0.2em]">Resources</span>
              <ul className="space-y-4">
                <li><Link className="font-inter text-sm text-slate-500 hover:text-primary transition-colors" to="/history">History</Link></li>
                <li><Link className="font-inter text-sm text-slate-500 hover:text-primary transition-colors" to="/about">Contact</Link></li>
              </ul>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
