import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { analyzePrescription, downloadReport, getUsername } from '../api';
import apiClient from '../api';
import BoundingBoxImage from '../components/BoundingBoxImage';
import ProcessingAnimation from '../components/ProcessingAnimation';
import AnalysisReport from '../components/AnalysisReport';

import TopNav from '../components/TopNav';

// ── Main Dashboard ─────────────────────────────────────────────────────────────
export default function Dashboard() {
  const [state, setState] = useState('idle');
  // idle | file_selected | analyzing | results | error

  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [detailedReport, setDetailedReport] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const [isZoomed, setIsZoomed] = useState(false);

  const fileInputRef = useRef(null);

  // ── File selection ────────────────────────────────────────────────────────
  const handleFileSelect = (file) => {
    if (!file) return;
    const allowed = ['image/png', 'image/jpeg', 'image/jpg', 'image/webp', 'image/bmp'];
    if (!allowed.includes(file.type)) {
      setErrorMsg('Unsupported file type. Please upload PNG, JPG, WEBP, or BMP.');
      setState('error');
      return;
    }
    setSelectedFile(file);
    setPreview(URL.createObjectURL(file));
    setState('file_selected');
    setErrorMsg('');
  };

  const onFileInputChange = (e) => handleFileSelect(e.target.files?.[0]);

  const onDragOver = useCallback((e) => { e.preventDefault(); setDragOver(true); }, []);
  const onDragLeave = useCallback((e) => { e.preventDefault(); setDragOver(false); }, []);
  const onDrop = useCallback((e) => {
    e.preventDefault(); setDragOver(false);
    handleFileSelect(e.dataTransfer.files?.[0]);
  }, []);

  // ── Analyze ───────────────────────────────────────────────────────────────
  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setState('analyzing');
    setErrorMsg('');
    setDetailedReport(null);
    try {
      // Use the new detailed endpoint that returns both basic + detailed report
      const formData = new FormData();
      formData.append('file', selectedFile);
      const res = await apiClient.post('/analyze-detailed-inline', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 180_000,
      });
      const data = res.data;
      setResult(data);
      if (data.detailed_report) {
        setDetailedReport(data.detailed_report);
      }
      setState('results');
    } catch (err) {
      const primaryDetail = err.response?.data?.detail;
      if (typeof primaryDetail === 'string' && primaryDetail.includes('GEMINI_QUOTA_EXCEEDED')) {
        window.dispatchEvent(new CustomEvent('open-gemini-key-modal'));
        setErrorMsg("Gemini API limit reached. Please provide a new key to continue.");
        setState('error');
        return;
      }

      // Fallback to basic analyze if new endpoint fails
      try {
        const data = await analyzePrescription(selectedFile);
        setResult(data);
        setState('results');
        // Generate detailed report from medications
        if (data.report_id) {
          try {
            const detRes = await apiClient.get(`/analyze-detailed/${data.report_id}`);
            setDetailedReport(detRes.data);
          } catch (_) {}
        }
      } catch (err2) {
        const detail = err2.response?.data?.detail || 'Analysis failed. Please try again.';
        if (typeof detail === 'string' && detail.includes('GEMINI_QUOTA_EXCEEDED')) {
          window.dispatchEvent(new CustomEvent('open-gemini-key-modal'));
          setErrorMsg("Gemini API limit reached. Please provide a new key to continue.");
        } else {
          setErrorMsg(detail);
        }
        setState('error');
      }
    }
  };

  // ── Reset ─────────────────────────────────────────────────────────────────
  const handleReset = () => {
    setSelectedFile(null);
    setPreview(null);
    setResult(null);
    setDetailedReport(null);
    setErrorMsg('');
    setState('idle');
    setIsZoomed(false);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  // ── Download ──────────────────────────────────────────────────────────────
  const handleDownloadPdf = async () => {
    const reportId = result?.report_id;
    if (!reportId) return;
    try { await downloadReport(reportId, 'pdf'); }
    catch { alert('Failed to download PDF report.'); }
  };

  const medications = result?.result?.medications || [];
  const pipelineStatus = result?.result?.pipeline_status || '';
  const isAnalyzing = state === 'analyzing';
  const showImage = preview && (state === 'file_selected' || state === 'analyzing' || state === 'results');

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/30 to-slate-50 font-body">
      <TopNav />

      <div className="max-w-7xl mx-auto px-4 md:px-6 py-6">
        {/* Page header */}
        <header className="mb-6">
          <h1 className="text-2xl font-bold text-slate-800">Prescription Analysis</h1>
          <p className="text-slate-500 text-sm mt-1">Upload a prescription image to get AI-powered detailed analysis.</p>
        </header>

        {/* ── IDLE STATE — Upload Zone ── */}
        {state === 'idle' && (
          <div className="max-w-2xl mx-auto">
            <div className="bg-white rounded-2xl border-2 border-dashed border-slate-200 shadow-sm overflow-hidden">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg,image/jpg,image/webp,image/bmp"
                className="hidden"
                onChange={onFileInputChange}
              />
              <div
                className={`p-16 flex flex-col items-center justify-center text-center cursor-pointer transition-all ${
                  dragOver ? 'bg-primary/5 border-primary' : 'hover:bg-slate-50'
                }`}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={onDragOver}
                onDragLeave={onDragLeave}
                onDrop={onDrop}
              >
                <div className={`w-20 h-20 rounded-2xl flex items-center justify-center mb-6 transition-all ${
                  dragOver ? 'bg-primary/15 scale-110' : 'bg-primary/10'
                }`}>
                  <span className="material-symbols-outlined text-4xl text-primary">cloud_upload</span>
                </div>
                <h3 className="text-xl font-bold text-slate-800 mb-2">
                  {dragOver ? 'Drop it here!' : 'Upload Prescription'}
                </h3>
                <p className="text-slate-500 text-sm mb-6">Drag & drop or click to browse — JPG, PNG, WEBP, BMP</p>
                <button
                  type="button"
                  className="px-8 py-3 bg-primary text-white rounded-xl font-semibold hover:opacity-90 transition-opacity shadow-sm"
                  onClick={(e) => { e.stopPropagation(); fileInputRef.current?.click(); }}
                >
                  Browse Files
                </button>
              </div>

              {/* Features strip */}
              <div className="border-t border-slate-100 bg-slate-50 px-8 py-5 grid grid-cols-3 gap-4">
                {[
                  { icon: '💊', text: 'Drug Identification' },
                  { icon: '📅', text: 'Treatment Schedule' },
                  { icon: '⚠️', text: 'Precautions & Warnings' },
                ].map(f => (
                  <div key={f.text} className="flex flex-col items-center gap-1.5 text-center">
                    <span className="text-2xl">{f.icon}</span>
                    <span className="text-xs font-medium text-slate-600">{f.text}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ── FILE SELECTED ── */}
        {state === 'file_selected' && (
          <div className="max-w-2xl mx-auto bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg,image/jpg,image/webp,image/bmp"
              className="hidden"
              onChange={onFileInputChange}
            />
            {/* Image preview */}
            <div className="relative bg-slate-100 max-h-80 flex items-center justify-center overflow-hidden cursor-pointer"
              onClick={() => fileInputRef.current?.click()}>
              <img src={preview} alt="Selected prescription" className="max-h-80 object-contain" />
              <div className="absolute inset-0 bg-black/0 hover:bg-black/10 transition-colors flex items-end justify-center pb-4">
                <span className="bg-white/90 text-slate-600 text-xs px-3 py-1 rounded-full opacity-0 hover:opacity-100 transition-opacity">
                  Click to change
                </span>
              </div>
            </div>
            <div className="p-5 flex items-center justify-between">
              <div>
                <p className="font-medium text-slate-700 text-sm">{selectedFile?.name}</p>
                <p className="text-xs text-slate-400">{(selectedFile?.size / 1024).toFixed(1)} KB</p>
              </div>
              <div className="flex gap-3">
                <button onClick={handleReset}
                  className="px-4 py-2 text-slate-500 border border-slate-200 rounded-lg text-sm hover:bg-slate-50 transition-colors">
                  Change
                </button>
                <button onClick={handleAnalyze}
                  className="px-6 py-2 bg-primary text-white rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity flex items-center gap-2 shadow-sm">
                  <span className="material-symbols-outlined text-base">document_scanner</span>
                  Analyze Prescription
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ── ANALYZING + RESULTS: Split Layout ── */}
        {(state === 'analyzing' || state === 'results') && (
          <div className="grid grid-cols-1 lg:grid-cols-[420px_1fr] gap-6">
            {/* Left: Image panel — stays visible */}
            <div className="space-y-4">
              <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
                {/* Image header */}
                <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
                  <p className="text-sm font-semibold text-slate-700 flex items-center gap-2">
                    <span className="material-symbols-outlined text-base text-primary">image</span>
                    Uploaded Prescription
                  </p>
                  <button
                    onClick={() => setIsZoomed(!isZoomed)}
                    className="p-1.5 text-slate-400 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors"
                    title="Toggle zoom"
                  >
                    <span className="material-symbols-outlined text-base">
                      {isZoomed ? 'zoom_out' : 'zoom_in'}
                    </span>
                  </button>
                </div>

                {/* Image */}
                <div className={`bg-slate-50 flex items-center justify-center overflow-hidden transition-all duration-300 ${
                  isZoomed ? 'max-h-screen' : 'max-h-72'
                }`}>
                  {state === 'results' && result?.result?.detections?.length > 0 ? (
                    <BoundingBoxImage
                      imageUrl={preview}
                      detections={result.result.detections}
                    />
                  ) : (
                    <img src={preview} alt="Prescription" className="w-full object-contain" />
                  )}
                </div>

                {/* File info */}
                <div className="px-4 py-3 border-t border-slate-100 bg-slate-50">
                  <p className="text-xs text-slate-500 truncate">
                    {state === 'results' && result?.result?.patient_name ? (
                      <span className="font-semibold text-primary">{result.result.patient_name}'s Prescription</span>
                    ) : (
                      selectedFile?.name
                    )}
                  </p>
                  {state === 'results' && result?.result?.patient_name && (
                    <p className="text-[10px] text-slate-400 truncate mt-0.5">Original: {selectedFile?.name}</p>
                  )}
                  <p className="text-xs text-slate-400">{(selectedFile?.size / 1024).toFixed(1)} KB</p>
                </div>
              </div>

              {/* Upload new button */}
              {state === 'results' && (
                <button
                  onClick={handleReset}
                  className="w-full px-4 py-2.5 border border-slate-200 text-slate-600 rounded-xl text-sm font-medium hover:bg-white hover:shadow-sm transition-all flex items-center justify-center gap-2"
                >
                  <span className="material-symbols-outlined text-base">upload</span>
                  Upload New Prescription
                </button>
              )}
            </div>

            {/* Right: Processing / Results panel */}
            <div>
              {/* ── Analyzing ── */}
              {state === 'analyzing' && (
                <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-10 h-10 bg-primary/10 rounded-xl flex items-center justify-center">
                      <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
                    </div>
                    <div>
                      <h2 className="font-bold text-slate-800">AI Analysis in Progress</h2>
                      <p className="text-xs text-slate-500">Running YOLO → TrOCR → NER → Report Generation</p>
                    </div>
                  </div>
                  <ProcessingAnimation isComplete={false} />
                </div>
              )}

              {/* ── Results ── */}
              {state === 'results' && result && (
                <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
                  {/* Header */}
                  <div className="px-6 py-4 border-b border-slate-100 bg-gradient-to-r from-green-50 to-emerald-50 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-green-100 rounded-xl flex items-center justify-center">
                        <svg className="w-5 h-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                        </svg>
                      </div>
                      <div>
                        <h2 className="font-bold text-slate-800">Analysis Complete!</h2>
                        <p className="text-xs text-slate-500">
                          Report: <span className="font-mono">{result.report_id}</span>
                          {pipelineStatus && ` · ${pipelineStatus.replace(/_/g, ' ')}`}
                        </p>
                      </div>
                    </div>
                    <div className="flex gap-2 flex-wrap">
                      <button
                        onClick={handleDownloadPdf}
                        className="px-3 py-1.5 bg-white border border-slate-200 text-slate-700 rounded-lg text-xs font-medium hover:bg-slate-50 transition-colors flex items-center gap-1 shadow-sm"
                      >
                        <span className="material-symbols-outlined text-[16px] text-red-500">picture_as_pdf</span>
                        PDF
                      </button>
                    </div>
                  </div>

                  {/* Tabbed Report */}
                  {detailedReport ? (
                    <AnalysisReport
                      detailedReport={detailedReport}
                      onDownloadPdf={handleDownloadPdf}
                    />
                  ) : (
                    /* Fallback: show basic medication table */
                    <div className="p-6">
                      <h3 className="font-semibold text-slate-700 mb-4 flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">medication</span>
                        Extracted Medications ({medications.length})
                      </h3>
                      {medications.length > 0 ? (
                        <div className="overflow-x-auto">
                          <table className="w-full text-sm">
                            <thead>
                              <tr className="bg-slate-50 text-slate-600 text-xs uppercase tracking-wider">
                                <th className="px-4 py-2 text-left rounded-l-lg">Drug</th>
                                <th className="px-4 py-2 text-left">Dosage</th>
                                <th className="px-4 py-2 text-left">Frequency</th>
                                <th className="px-4 py-2 text-left rounded-r-lg">Duration</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                              {medications.map((med, i) => (
                                <tr key={i} className="hover:bg-slate-50 transition-colors">
                                  <td className="px-4 py-3 font-semibold text-primary">{med.drug?.name || '—'}</td>
                                  <td className="px-4 py-3 text-slate-600">{med.dosage?.amount} {med.dosage?.unit}</td>
                                  <td className="px-4 py-3 text-slate-600">{med.frequency?.value || '—'}</td>
                                  <td className="px-4 py-3 text-slate-600">{med.duration?.value} {med.duration?.unit}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <p className="text-slate-400 text-center py-8">No medications detected. Ensure the image is clear and well-lit.</p>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ── ERROR STATE ── */}
        {state === 'error' && (
          <div className="max-w-xl mx-auto bg-white rounded-2xl border border-red-200 shadow-sm p-10 text-center">
            <div className="w-16 h-16 bg-red-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <span className="material-symbols-outlined text-3xl text-red-500">error</span>
            </div>
            <h3 className="text-lg font-bold text-slate-800 mb-2">Analysis Failed</h3>
            <p className="text-slate-500 text-sm mb-6">{errorMsg}</p>
            <button
              onClick={handleReset}
              className="px-8 py-3 bg-primary text-white rounded-xl font-semibold hover:opacity-90 transition-opacity"
            >
              Try Again
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
