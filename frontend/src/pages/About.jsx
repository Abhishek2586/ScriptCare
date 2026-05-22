import React from 'react';
import { Link } from 'react-router-dom';
import TopNav from '../components/TopNav';

export default function About() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/30 to-slate-50 font-body flex flex-col">
      <TopNav />
      <main className="flex-grow">
        {/* Hero Section */}
        <section className="relative min-h-[400px] flex items-center justify-center overflow-hidden h-[450px]">
          <img alt="Clean modern medical background" className="absolute inset-0 w-full h-full object-cover opacity-20" src="https://lh3.googleusercontent.com/aida-public/AB6AXuC7lFAQNbsVDkBMT1PIRcYELkpAuI4-HqFupcqLXRFlBS6xNOYFUBt40W5i7qX0Se1RDtP8hWKmHUa4JKceB0Vmh6i6bwMZ5dkjxWkQX-G2L7alQSufnPPBAbYVj3V9Gaz_44IfAMfn-woDxngL1V1Ok1hSF0Gh8iQMQeJ14QkciSOjw-J8Uw4K4lR_dzRwXnjeinq7Ro4Adq3DvaAh-eEe0Z0Gd0FYjVWo4UIla1mR0DnlT4ZtH5OEQnHTzwOCUwpq4t_fFNeBVlvj" />
          <div className="absolute inset-0 bg-gradient-to-b from-surface/50 to-background"></div>
          <div className="relative z-10 text-center px-6 max-w-4xl mx-auto">
            <h1 className="font-headline text-5xl md:text-6xl font-extrabold text-on-background tracking-tight mb-2">About ScriptCare</h1>
            <p className="font-body text-xl md:text-2xl text-on-surface-variant max-w-2xl mx-auto leading-relaxed">
              AI-powered prescription analysis for safer and smarter medication understanding.
            </p>
          </div>
        </section>
        {/* Medical Disclaimer */}
        <section className="max-w-7xl mx-auto px-6 relative z-20 -mt-24">
          <div className="bg-error-container text-on-error-container p-6 rounded-xl shadow-lg border border-error/20 flex items-start space-x-4">
            <span className="material-symbols-outlined text-error text-3xl mt-1" style={{fontVariationSettings: "'FILL' 1"}}>warning</span>
            <div>
              <h2 className="font-headline font-bold text-lg mb-2">Medical Disclaimer</h2>
              <p className="font-body text-sm leading-relaxed">
                This application is an AI-based tool and is not a substitute for professional medical advice. Users must consult a qualified doctor or pharmacist before making any medical decisions. Do not rely solely on this system for medication usage.
              </p>
            </div>
          </div>
        </section>
        {/* Project Overview & Goals Bento */}
        <section className="max-w-7xl mx-auto px-6 py-20">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Overview */}
            <div className="md:col-span-2 bg-surface-container-lowest p-10 rounded-xl shadow-sm border border-outline-variant/30 flex flex-col justify-center">
              <div className="w-12 h-12 bg-primary-container text-on-primary-container rounded-lg flex items-center justify-center mb-6">
                <span className="material-symbols-outlined">visibility</span>
              </div>
              <h2 className="font-headline text-3xl font-bold text-on-background mb-4">Project Overview</h2>
              <p className="font-body text-on-surface-variant leading-relaxed mb-6 text-lg">
                ScriptCare is designed to bridge the gap between complex medical prescriptions and patient understanding. By leveraging advanced AI, our platform translates handwritten or digitally obscured prescriptions into clear, actionable health information.
              </p>
              <ul className="space-y-3 font-body text-on-surface-variant">
                <li className="flex items-center space-x-3">
                  <span className="material-symbols-outlined text-primary">check_circle</span>
                  <span>Decode complex medical terminology</span>
                </li>
                <li className="flex items-center space-x-3">
                  <span className="material-symbols-outlined text-primary">check_circle</span>
                  <span>Extract precise medicine details and dosages</span>
                </li>
                <li className="flex items-center space-x-3">
                  <span className="material-symbols-outlined text-primary">check_circle</span>
                  <span>Suggest safe, doctor-approved alternatives</span>
                </li>
              </ul>
            </div>
            {/* Goals */}
            <div className="bg-secondary-container p-10 rounded-xl shadow-sm border border-secondary-fixed/50 flex flex-col">
              <h2 className="font-headline text-2xl font-bold text-on-secondary-container mb-6">Our Core Goals</h2>
              <div className="space-y-6 flex-grow flex flex-col justify-center">
                <div className="flex items-start space-x-4">
                  <div className="bg-surface rounded-full p-2 shadow-sm text-secondary mt-1">
                    <span className="material-symbols-outlined text-xl">accessibility_new</span>
                  </div>
                  <div>
                    <h3 className="font-bold text-on-secondary-container">Improve Accessibility</h3>
                    <p className="text-sm text-on-secondary-container/80 mt-1">Make healthcare data readable for everyone.</p>
                  </div>
                </div>
                <div className="flex items-start space-x-4">
                  <div className="bg-surface rounded-full p-2 shadow-sm text-secondary mt-1">
                    <span className="material-symbols-outlined text-xl">psychology</span>
                  </div>
                  <div>
                    <h3 className="font-bold text-on-secondary-container">Reduce Confusion</h3>
                    <p className="text-sm text-on-secondary-container/80 mt-1">Eliminate errors from misread prescriptions.</p>
                  </div>
                </div>
                <div className="flex items-start space-x-4">
                  <div className="bg-surface rounded-full p-2 shadow-sm text-secondary mt-1">
                    <span className="material-symbols-outlined text-xl">medical_services</span>
                  </div>
                  <div>
                    <h3 className="font-bold text-on-secondary-container">Assist Professionals</h3>
                    <p className="text-sm text-on-secondary-container/80 mt-1">Provide secondary verification for pharmacists.</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>
      {/* Footer */}
      <footer className="bg-white dark:bg-slate-950 text-[#798089] dark:text-[#9dabc4] font-inter text-xs tracking-wide border-t border-slate-200 dark:border-slate-800 flex flex-col md:flex-row justify-between items-center px-8 py-10 max-w-7xl mx-auto gap-4 w-full">
        <div className="text-lg font-semibold text-[#798089] flex flex-col items-center md:items-start gap-2">
          <span>ScriptCare</span>
          <span className="text-xs font-normal">© 2026 ScriptCare AI. All rights reserved.</span>
        </div>
        <div className="flex flex-wrap justify-center gap-6">
          <Link className="text-slate-500 hover:text-[#efc3a1] transition-colors hover:opacity-80 transition-opacity" to="#">Privacy Policy</Link>
          <Link className="text-slate-500 hover:text-[#efc3a1] transition-colors hover:opacity-80 transition-opacity" to="#">Terms of Service</Link>
          <Link className="text-slate-500 hover:text-[#efc3a1] transition-colors hover:opacity-80 transition-opacity" to="#">Medical Disclaimer</Link>
          <Link className="text-slate-500 hover:text-[#efc3a1] transition-colors hover:opacity-80 transition-opacity" to="#">Contact</Link>
        </div>
      </footer>
    </div>
  );
}
