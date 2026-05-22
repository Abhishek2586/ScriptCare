import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { fetchPrescriptions, deletePrescription, downloadReport, getUsername, fetchPrescriptionById } from '../api';
import TopNav from '../components/TopNav';

export default function History() {
  const [prescriptions, setPrescriptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortOrder, setSortOrder] = useState('newest');
  const [deletingId, setDeletingId] = useState(null);
  const [selectedPrescription, setSelectedPrescription] = useState(null);
  const [modalLoading, setModalLoading] = useState(false);

  const handleViewDetails = async (reportId) => {
    setModalLoading(true);
    setSelectedPrescription({ report_id: reportId }); 
    try {
      const data = await fetchPrescriptionById(reportId);
      setSelectedPrescription(data);
    } catch {
      alert("Failed to load prescription details.");
      setSelectedPrescription(null);
    } finally {
      setModalLoading(false);
    }
  };

  useEffect(() => {
    loadPrescriptions();
  }, []);

  const loadPrescriptions = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchPrescriptions(0, 100);
      setPrescriptions(data.prescriptions || []);
    } catch (err) {
      setError('Failed to load prescriptions. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (reportId) => {
    if (!window.confirm('Are you sure you want to delete this prescription?')) return;
    setDeletingId(reportId);
    try {
      await deletePrescription(reportId);
      setPrescriptions((prev) => prev.filter((p) => p.report_id !== reportId));
    } catch {
      alert('Failed to delete prescription.');
    } finally {
      setDeletingId(null);
    }
  };

  const handleDownload = async (reportId) => {
    try {
      await downloadReport(reportId, 'pdf');
    } catch {
      alert('Failed to download report.');
    }
  };

  let filtered = prescriptions;
  if (searchQuery.trim()) {
    const q = searchQuery.toLowerCase();
    filtered = filtered.filter((p) =>
      p.report_id?.toLowerCase().includes(q) ||
      p.filename?.toLowerCase().includes(q) ||
      p.pipeline_status?.toLowerCase().includes(q) ||
      p.condition_guess?.toLowerCase().includes(q)
    );
  }
  if (sortOrder === 'oldest') {
    filtered = [...filtered].reverse();
  }

  const statusBadge = (status) => {
    if (status === 'full_pipeline') {
      return (
        <span className="bg-emerald-50 text-emerald-700 border border-emerald-200/50 text-xs font-semibold px-2.5 py-1 rounded-full flex items-center gap-1 w-fit shadow-sm">
          <span className="material-symbols-outlined text-[14px]">check_circle</span>
          Processed
        </span>
      );
    }
    if (status === 'no_detections' || status === 'ocr_failed') {
      return (
        <span className="bg-amber-50 text-amber-700 border border-amber-200/50 text-xs font-semibold px-2.5 py-1 rounded-full flex items-center gap-1 w-fit shadow-sm">
          <span className="material-symbols-outlined text-[14px]">pending</span>
          {status === 'no_detections' ? 'No Detections' : 'OCR Failed'}
        </span>
      );
    }
    return (
      <span className="bg-slate-100 text-slate-600 border border-slate-200/50 text-xs font-semibold px-2.5 py-1 rounded-full flex items-center gap-1 w-fit shadow-sm">
        <span className="material-symbols-outlined text-[14px]">info</span>
        {status || 'Unknown'}
      </span>
    );
  };

  const formatDate = (isoDate) => {
    if (!isoDate) return 'Unknown date';
    try {
      const d = new Date(isoDate);
      return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) +
        ' at ' + d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoDate;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/30 to-slate-50 font-body">
      <TopNav />

      <div className="max-w-7xl mx-auto px-4 md:px-6 py-6">
            {/* Header Section */}
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
              <div>
                <h1 className="text-3xl font-bold text-slate-800 mb-2 tracking-tight">Past Prescriptions</h1>
                <p className="text-slate-500 text-sm">Manage and review your medical analysis history.</p>
              </div>
            </div>

            {/* Search & Filters */}
            <div className="bg-white p-4 rounded-2xl shadow-sm border border-slate-200 flex flex-col md:flex-row gap-4">
              <div className="flex-1 relative group">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-primary transition-colors">search</span>
                <input
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-all text-sm"
                  placeholder="Search by Patient name, diagnosis, or ID..."
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <div className="flex gap-3">
                <select
                  className="bg-slate-50 border border-slate-200 text-slate-700 text-sm rounded-xl py-2.5 px-4 focus:border-primary focus:ring-1 focus:ring-primary outline-none cursor-pointer hover:bg-slate-100 transition-colors"
                  value={sortOrder}
                  onChange={(e) => setSortOrder(e.target.value)}
                >
                  <option value="newest">Newest First</option>
                  <option value="oldest">Oldest First</option>
                </select>
              </div>
            </div>

            {/* Loading state */}
            {loading && (
              <div className="flex flex-col items-center justify-center py-20">
                <div className="w-12 h-12 rounded-full border-4 border-primary/20 border-t-primary animate-spin mb-4"></div>
                <p className="text-slate-500 font-medium">Loading history...</p>
              </div>
            )}

            {/* Error state */}
            {!loading && error && (
              <div className="bg-red-50 text-red-700 p-6 rounded-2xl border border-red-100 flex items-center gap-3 shadow-sm">
                <span className="material-symbols-outlined text-red-500 text-2xl">error</span>
                <span className="font-medium">{error}</span>
                <button className="ml-auto px-4 py-2 bg-red-100 hover:bg-red-200 text-red-700 rounded-lg text-sm font-semibold transition-colors" onClick={loadPrescriptions}>Retry</button>
              </div>
            )}

            {/* Empty state */}
            {!loading && !error && filtered.length === 0 && (
              <div className="bg-white rounded-2xl border border-slate-200 p-16 flex flex-col items-center justify-center text-center shadow-sm">
                <div className="w-20 h-20 bg-slate-50 rounded-full flex items-center justify-center mb-6 border border-slate-100">
                  <span className="material-symbols-outlined text-4xl text-slate-300">folder_open</span>
                </div>
                <h3 className="text-xl font-semibold text-slate-700 mb-2">
                  {searchQuery ? 'No matching prescriptions' : 'No prescriptions yet'}
                </h3>
                <p className="text-sm text-slate-500 mb-8 max-w-sm">
                  {searchQuery ? 'Try adjusting your search query.' : 'Upload and analyze your first prescription to securely store it here.'}
                </p>
                {!searchQuery && (
                  <Link to="/dashboard" className="px-6 py-2.5 bg-primary text-white rounded-xl font-semibold text-sm shadow-sm hover:opacity-90 transition-opacity flex items-center gap-2">
                    <span className="material-symbols-outlined text-[18px]">add</span>
                    Analyze Prescription
                  </Link>
                )}
              </div>
            )}

            {/* Prescription Cards Grid */}
            {!loading && !error && filtered.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                {filtered.map((rx) => (
                  <div key={rx.report_id} className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden hover:shadow-md hover:border-primary/30 transition-all duration-300 group flex flex-col">
                    <div className="h-28 bg-gradient-to-br from-blue-50 to-indigo-50/50 relative overflow-hidden flex items-center justify-center border-b border-slate-100">
                      <span className="material-symbols-outlined text-5xl text-primary/10 transform group-hover:scale-110 transition-transform duration-500">medical_information</span>
                      <div className="absolute bottom-3 left-3 z-20">
                        {statusBadge(rx.pipeline_status)}
                      </div>
                      <div className="absolute top-3 right-3 z-20">
                        <span className="bg-white/80 backdrop-blur-sm text-slate-500 text-[10px] font-mono font-semibold px-2.5 py-1 rounded-full shadow-sm border border-slate-100">
                          {rx.report_id}
                        </span>
                      </div>
                    </div>
                    <div className="p-5 flex flex-col flex-1">
                      <div className="flex justify-between items-start mb-4">
                        <div className="w-full">
                          <h3 className="font-bold text-slate-800 text-lg mb-1 truncate group-hover:text-primary transition-colors">
                            {rx.filename?.replace(/_[A-Z0-9-]+\.jpg$/i, "'s Prescription") || 'Prescription'}
                          </h3>
                          <p className="text-xs text-slate-500 flex items-center gap-1.5">
                            <span className="material-symbols-outlined text-[14px]">calendar_today</span>
                            {formatDate(rx.upload_time)}
                          </p>
                          {rx.condition_guess && (
                            <div className="mt-3 text-[11px] text-primary font-semibold bg-primary/10 px-2.5 py-1 rounded-full w-fit flex items-center gap-1.5 border border-primary/20 shadow-sm">
                              <span className="material-symbols-outlined text-[14px]">stethoscope</span>
                              Diagnosis: {rx.condition_guess}
                            </div>
                          )}
                        </div>
                      </div>
                      
                      <div className="flex gap-4 text-xs text-slate-500 mb-4 bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                        <span className="flex items-center gap-1.5 font-medium">
                          <span className="material-symbols-outlined text-[16px] text-slate-400">search</span>
                          {rx.num_detections || 0} regions
                        </span>
                        <div className="w-px h-4 bg-slate-200"></div>
                        <span className="flex items-center gap-1.5 font-medium">
                          <span className="material-symbols-outlined text-[16px] text-slate-400">pill</span>
                          {rx.num_medications || 0} meds
                        </span>
                      </div>
                      
                      <div className="mt-auto pt-4 flex items-center justify-between border-t border-slate-100">
                        <button onClick={() => handleViewDetails(rx.report_id)} className="text-sm font-semibold text-primary hover:text-indigo-600 transition-colors cursor-pointer outline-none flex items-center gap-1">
                          View Details
                          <span className="material-symbols-outlined text-[16px] translate-y-[1px]">arrow_forward</span>
                        </button>
                        <div className="flex gap-1.5">
                          <button
                            className="p-1.5 text-slate-400 hover:text-primary hover:bg-primary/10 rounded-lg transition-colors"
                            title="Download PDF"
                            onClick={() => handleDownload(rx.report_id)}
                          >
                            <span className="material-symbols-outlined text-[18px]">download</span>
                          </button>
                          <button
                            className="p-1.5 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
                            title="Delete"
                            onClick={() => handleDelete(rx.report_id)}
                            disabled={deletingId === rx.report_id}
                          >
                            <span className="material-symbols-outlined text-[18px]">
                              {deletingId === rx.report_id ? 'hourglass_empty' : 'delete'}
                            </span>
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
        </div>


      {/* ── Details Modal ──────────────────────────────────────────────────────── */}
      {selectedPrescription && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 sm:p-6 bg-slate-900/40 backdrop-blur-sm transition-opacity" onClick={() => setSelectedPrescription(null)}>
          <div className="bg-white w-full max-w-2xl rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh] transform transition-transform" onClick={e => e.stopPropagation()}>
            <div className="px-6 py-4 border-b border-slate-100 flex justify-between items-center bg-white">
              <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                <span className="material-symbols-outlined text-primary">description</span>
                Prescription Details
              </h2>
              <button 
                onClick={() => setSelectedPrescription(null)}
                className="p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 rounded-xl transition-colors"
              >
                <span className="material-symbols-outlined">close</span>
              </button>
            </div>
            
            <div className="p-6 overflow-y-auto flex-1 bg-slate-50/50">
              {modalLoading ? (
                <div className="flex flex-col items-center justify-center py-12">
                  <div className="w-10 h-10 border-4 border-primary/20 border-t-primary rounded-full animate-spin mb-4"></div>
                  <p className="text-slate-500 text-sm font-medium">Loading details...</p>
                </div>
              ) : (
                <div className="space-y-6">
                  <div className="grid grid-cols-2 gap-4 text-sm bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
                    <div>
                      <p className="text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-1">Report ID</p>
                      <p className="font-mono text-slate-700 font-medium">{selectedPrescription.report_id}</p>
                    </div>
                    <div>
                      <p className="text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-1">Upload Time</p>
                      <p className="text-slate-700 font-medium">{formatDate(selectedPrescription.upload_time)}</p>
                    </div>
                    <div>
                      <p className="text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-1">Status</p>
                      <div className="mt-1">{statusBadge(selectedPrescription.pipeline_status)}</div>
                    </div>
                    <div>
                      <p className="text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-1">Filename</p>
                      <p className="text-slate-700 font-medium truncate">{selectedPrescription.filename}</p>
                    </div>
                  </div>

                  <div>
                    <h3 className="font-bold text-slate-800 mb-4 flex items-center gap-2">
                      <span className="material-symbols-outlined text-primary text-xl">pill</span>
                      Extracted Medications
                    </h3>
                    {selectedPrescription.full_result?.medications?.length > 0 ? (
                      <div className="space-y-3">
                        {selectedPrescription.full_result.medications.map((med, idx) => (
                          <div key={idx} className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
                            <p className="font-bold text-primary text-lg mb-2">{med.drug?.name || 'Unknown Drug'}</p>
                            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm text-slate-600 bg-slate-50 rounded-lg p-3 border border-slate-100">
                              <div><span className="text-slate-400 text-[11px] uppercase tracking-wider block mb-0.5">Dose</span> <span className="font-medium">{med.dosage?.amount} {med.dosage?.unit}</span></div>
                              <div className="col-span-2"><span className="text-slate-400 text-[11px] uppercase tracking-wider block mb-0.5">Frequency</span> <span className="font-medium">{med.frequency?.value}</span></div>
                              <div><span className="text-slate-400 text-[11px] uppercase tracking-wider block mb-0.5">Duration</span> <span className="font-medium">{med.duration?.value}</span></div>
                            </div>
                            {med.intake_instruction && (
                              <p className="text-sm mt-3 pt-3 border-t border-slate-100 text-slate-600">
                                <span className="text-slate-400 text-[11px] uppercase tracking-wider block mb-0.5">Instruction</span>
                                <span className="font-medium">{med.intake_instruction}</span>
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="bg-slate-50 border border-slate-200 rounded-xl p-8 text-center">
                        <span className="material-symbols-outlined text-3xl text-slate-300 mb-2">medication_liquid</span>
                        <p className="text-sm text-slate-500 font-medium">No medications found or extraction failed.</p>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
            
            <div className="px-6 py-4 border-t border-slate-100 bg-white flex justify-end gap-3">
              <button 
                onClick={() => handleDownload(selectedPrescription.report_id)}
                className="px-5 py-2.5 border border-slate-200 text-slate-600 text-sm font-semibold rounded-xl hover:bg-slate-50 transition-colors flex items-center gap-2"
                disabled={modalLoading}
              >
                <span className="material-symbols-outlined text-[18px]">download</span>
                Download PDF
              </button>
              <button 
                onClick={() => setSelectedPrescription(null)}
                className="px-6 py-2.5 bg-primary text-white text-sm font-semibold rounded-xl hover:opacity-90 shadow-sm transition-opacity"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
