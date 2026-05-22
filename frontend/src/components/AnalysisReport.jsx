import React, { useState } from 'react';

const TABS = [
  { id: 'overview', label: '📋 Overview', icon: 'assignment' },
  { id: 'medications', label: '💊 Medications', icon: 'medication' },
  { id: 'warnings', label: '⚠️ Warnings', icon: 'warning' },
  { id: 'report', label: '📄 Full Report', icon: 'article' },
];

// ── Helpers ────────────────────────────────────────────────────────────────────
function Section({ icon, title, children, color = 'primary' }) {
  const colors = {
    primary: 'border-primary/30 bg-primary/5',
    green:   'border-green-300  bg-green-50',
    amber:   'border-amber-300  bg-amber-50',
    red:     'border-red-300    bg-red-50',
    blue:    'border-blue-300   bg-blue-50',
  };
  return (
    <div className={`border rounded-xl p-5 ${colors[color]}`}>
      <h3 className="font-semibold text-on-surface text-base mb-4 flex items-center gap-2">
        <span>{icon}</span> {title}
      </h3>
      {children}
    </div>
  );
}

function Badge({ text, variant = 'default' }) {
  const v = {
    green:   'bg-green-100 text-green-800',
    amber:   'bg-amber-100 text-amber-800',
    red:     'bg-red-100   text-red-800',
    blue:    'bg-blue-100  text-blue-800',
    default: 'bg-surface-container text-on-surface-variant',
  };
  return (
    <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${v[variant]}`}>
      {text}
    </span>
  );
}

// ── Tabs ───────────────────────────────────────────────────────────────────────
function OverviewTab({ report }) {
  const ov = report?.overview || {};
  return (
    <div className="space-y-5">
      {/* Summary cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Medications', value: ov.total_medications ?? '—', icon: '💊', color: 'text-primary' },
          { label: 'Duration', value: ov.treatment_duration_days ? `${ov.treatment_duration_days} days` : '—', icon: '📅', color: 'text-blue-600' },
          { label: 'Type', value: ov.prescription_type || '—', icon: '🏷️', color: 'text-purple-600' },
          { label: 'Complexity', value: ov.complexity || '—', icon: '📊', color: ov.complexity === 'High' ? 'text-red-600' : ov.complexity === 'Medium' ? 'text-amber-600' : 'text-green-600' },
        ].map(card => (
          <div key={card.label} className="bg-surface border border-outline-variant/40 rounded-xl p-4 text-center shadow-sm">
            <div className="text-2xl mb-1">{card.icon}</div>
            <div className={`text-xl font-bold ${card.color}`}>{card.value}</div>
            <div className="text-xs text-on-surface-variant mt-1">{card.label}</div>
          </div>
        ))}
      </div>

      {/* Summary text */}
      {ov.summary && (
        <Section icon="📝" title="Summary" color="blue">
          <p className="text-sm text-on-surface leading-relaxed">{ov.summary}</p>
        </Section>
      )}

      {/* Report meta */}
      <Section icon="🆔" title="Report Information" color="primary">
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <p className="text-xs text-on-surface-variant uppercase tracking-wider mb-1">Report ID</p>
            <p className="font-mono font-semibold text-on-surface">{report?.report_id || '—'}</p>
          </div>
          <div>
            <p className="text-xs text-on-surface-variant uppercase tracking-wider mb-1">Generated</p>
            <p className="text-on-surface">{report?.generated_date || '—'}</p>
          </div>
          {report?.processing_time_sec > 0 && (
            <div>
              <p className="text-xs text-on-surface-variant uppercase tracking-wider mb-1">Processing Time</p>
              <p className="text-on-surface">{report.processing_time_sec}s</p>
            </div>
          )}
        </div>
      </Section>

      {/* Pharmacy checklist */}
      {report?.prescription_info?.pharmacy_checklist?.length > 0 && (
        <Section icon="🏪" title="Pharmacy Checklist" color="green">
          <ul className="space-y-2">
            {report.prescription_info.pharmacy_checklist.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-on-surface">
                <span className="text-green-600 mt-0.5">☐</span> {item}
              </li>
            ))}
          </ul>
          {report.prescription_info.valid_until && (
            <p className="text-sm text-on-surface-variant mt-3 pt-3 border-t border-green-200">
              📅 Prescription typically valid until: <strong>{report.prescription_info.valid_until}</strong>
            </p>
          )}
        </Section>
      )}
    </div>
  );
}

function MedicationsTab({ report }) {
  const [expanded, setExpanded] = useState(null);
  const meds = report?.medication_details || [];

  if (!meds.length) {
    return <p className="text-center text-on-surface-variant py-12">No medications found in this prescription.</p>;
  }

  return (
    <div className="space-y-4">
      {meds.map((med) => {
        const isOpen = expanded === med.index;
        const conf = med.confidence || 0;
        const confPct = Math.round(conf * 100);
        const confColor = conf >= 0.8 ? 'text-green-600 bg-green-100' : conf >= 0.5 ? 'text-amber-600 bg-amber-100' : 'text-red-600 bg-red-100';

        return (
          <div key={med.index} className="bg-surface border border-outline-variant/40 rounded-xl overflow-hidden shadow-sm">
            {/* Header */}
            <button
              onClick={() => setExpanded(isOpen ? null : med.index)}
              className="w-full flex items-center justify-between p-4 hover:bg-surface-container/50 transition-colors text-left"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary/10 rounded-full flex items-center justify-center text-primary font-bold text-sm">
                  {med.index}
                </div>
                <div>
                  <p className="font-semibold text-on-surface">{med.drug_name}</p>
                  <p className="text-xs text-on-surface-variant">{med.drug_class}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                {conf > 0 && (
                  <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${confColor}`}>
                    {confPct}% confidence
                  </span>
                )}
                <svg
                  className={`w-4 h-4 text-on-surface-variant transition-transform ${isOpen ? 'rotate-180' : ''}`}
                  fill="none" viewBox="0 0 24 24" stroke="currentColor"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </div>
            </button>

            {/* Quick info strip */}
            <div className="px-4 pb-3 flex flex-wrap gap-2 border-t border-outline-variant/30">
              {med.dosage && <Badge text={`💊 ${med.dosage}`} variant="blue" />}
              {med.frequency_expanded && <Badge text={`⏰ ${med.frequency_expanded}`} variant="blue" />}
              {med.duration && <Badge text={`📅 ${med.duration}`} variant="blue" />}
              {med.timing_instruction && <Badge text={`🍽️ ${med.timing_instruction}`} variant="default" />}
            </div>

            {/* Expanded details */}
            {isOpen && (
              <div className="px-4 pb-5 pt-2 space-y-4 border-t border-outline-variant/30 bg-surface-container/30">
                {/* Purpose */}
                {med.purpose && (
                  <div>
                    <h4 className="text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-2">🎯 What This Medicine Does</h4>
                    <p className="text-sm text-on-surface leading-relaxed bg-blue-50 border border-blue-200 rounded-lg p-3">{med.purpose}</p>
                  </div>
                )}

                {/* Generic & Brands & Contents */}
                {(med.generic_name || med.brand_alternatives?.length > 0 || med.contents) && (
                  <div>
                    <h4 className="text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-2">🏷️ Generic, Brands & Contents</h4>
                    <div className="text-sm space-y-1">
                      {med.generic_name && <p><span className="font-medium">Generic:</span> {med.generic_name}</p>}
                      {med.brand_alternatives?.length > 0 && (
                        <p><span className="font-medium">Available brands:</span> {med.brand_alternatives.join(', ')}</p>
                      )}
                      {med.contents && (
                        <p className="mt-1 text-primary-600"><span className="font-medium text-on-surface">Chemical Contents:</span> {med.contents}</p>
                      )}
                    </div>
                  </div>
                )}

                {/* Precautions & Red Flags */}
                {(med.precautions?.length > 0 || med.red_flags?.length > 0) && (
                  <div>
                    <h4 className="text-xs font-bold text-amber-700 uppercase tracking-wider mb-2">⚠️ Important Precautions</h4>
                    <ul className="space-y-1.5">
                      {med.red_flags?.map((rf, i) => (
                        <li key={`rf-${i}`} className="flex items-start gap-2 text-sm text-on-surface bg-red-50 p-2 rounded-md border border-red-100">
                          <span className="text-red-500 mt-0.5 flex-shrink-0 font-bold">🛑</span> <span className="text-red-900 font-medium">Stop if: {rf}</span>
                        </li>
                      ))}
                      {med.precautions?.map((p, i) => (
                        <li key={i} className="flex items-start gap-2 text-sm text-on-surface">
                          <span className="text-amber-500 mt-0.5 flex-shrink-0">•</span> {p}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Side effects */}
                {med.side_effects?.length > 0 && (
                  <div>
                    <h4 className="text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-2">💡 Side Effects to Watch</h4>
                    <ul className="space-y-1.5">
                      {med.side_effects.map((se, i) => (
                        <li key={i} className="flex items-start gap-2 text-sm">
                          <span className="text-blue-400 mt-0.5 flex-shrink-0">•</span>
                          <span className="text-on-surface">{se}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function WarningsTab({ report }) {
  const warnings = report?.warnings || [];
  const emergency = report?.emergency || {};

  return (
    <div className="space-y-5">
      {/* Drug warnings */}
      {warnings.length > 0 ? (
        <div className="space-y-4">
          {warnings.map((w, i) => (
            <Section key={i} icon="⚠️" title={`${w.drug} — Precautions`} color="amber">
              {w.precautions?.length > 0 && (
                <div className="mb-3">
                  <p className="text-xs font-semibold text-amber-800 uppercase mb-2">Precautions</p>
                  <ul className="space-y-1">
                    {w.precautions.map((p, j) => (
                      <li key={j} className="text-sm text-on-surface flex items-start gap-2">
                        <span className="text-amber-500">•</span> {p}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {w.side_effects?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-blue-700 uppercase mb-2">Side Effects</p>
                  <ul className="space-y-1">
                    {w.side_effects.map((se, j) => (
                      <li key={j} className="text-sm text-on-surface flex items-start gap-2">
                        <span className="text-blue-400">•</span> {se}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </Section>
          ))}
        </div>
      ) : (
        <Section icon="✅" title="No Major Warnings" color="green">
          <p className="text-sm text-on-surface">All prescribed medications appear safe to take together based on available information.</p>
        </Section>
      )}

      {/* When to contact doctor */}
      {emergency.contact_doctor_if?.length > 0 && (
        <Section icon="🚨" title="When to Contact Your Doctor" color="red">
          <ul className="space-y-2">
            {emergency.contact_doctor_if.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-on-surface">
                <span className="text-red-500 font-bold mt-0.5">⚠</span> {item}
              </li>
            ))}
          </ul>
        </Section>
      )}

      {/* Emergency numbers */}
      {emergency.emergency_numbers && (
        <Section icon="🆘" title="Emergency Contacts (India)" color="red">
          <div className="grid grid-cols-3 gap-3">
            {Object.entries(emergency.emergency_numbers).map(([key, val]) => (
              <div key={key} className="text-center bg-white rounded-lg p-3 border border-red-200">
                <p className="text-xl font-black text-red-600">{val}</p>
                <p className="text-xs text-on-surface-variant capitalize">{key.replace(/_/g, ' ')}</p>
              </div>
            ))}
          </div>
        </Section>
      )}
    </div>
  );
}

function FullReportTab({ report, onDownloadPdf }) {
  const ov = report?.overview || {};
  const schedule = report?.treatment_schedule || {};
  const lifestyle = report?.lifestyle || {};
  const alternatives = report?.alternatives || [];

  const scheduleSlots = [
    { key: 'morning_before_breakfast', label: '🌅 Morning — Before Breakfast' },
    { key: 'morning_after_breakfast', label: '☀️ Morning — After Breakfast' },
    { key: 'afternoon_after_lunch', label: '🌤️ Afternoon — After Lunch' },
    { key: 'evening_after_dinner', label: '🌙 Evening — After Dinner' },
    { key: 'bedtime', label: '🌛 Bedtime' },
    { key: 'as_needed', label: '💊 As Needed (SOS)' },
  ];

  return (
    <div className="space-y-5">
      {/* Download button */}
      <div className="flex justify-end">
        <button
          onClick={onDownloadPdf}
          className="px-5 py-2.5 bg-primary text-on-primary rounded-lg text-sm font-medium hover:opacity-90 transition-opacity flex items-center gap-2 shadow-sm"
        >
          <span className="material-symbols-outlined text-base">picture_as_pdf</span>
          Download PDF Report
        </button>
      </div>

      {/* Treatment Schedule */}
      <Section icon="📅" title="Your Treatment Schedule">
        <div className="space-y-3">
          {scheduleSlots.map(slot => {
            const meds = schedule[slot.key] || [];
            if (!meds.length) return null;
            return (
              <div key={slot.key}>
                <p className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">{slot.label}</p>
                <div className="space-y-1 pl-3">
                  {meds.map((m, i) => (
                    <p key={i} className="text-sm text-on-surface flex items-center gap-2">
                      <span className="text-green-500">☐</span>
                      <span className="font-medium">{m.name}</span>
                      {m.dose && <span className="text-on-surface-variant">— {m.dose}</span>}
                    </p>
                  ))}
                </div>
              </div>
            );
          })}
          <p className="text-xs text-on-surface-variant italic mt-2 pt-2 border-t border-outline-variant/30">
            📱 Set reminders on your phone to never miss a dose!
          </p>
        </div>
      </Section>

      {/* Alternatives */}
      {alternatives.length > 0 && (
        <Section icon="💰" title="Generic & Cost-Saving Alternatives" color="green">
          <div className="space-y-3">
            {alternatives.map((alt, i) => (
              <div key={i} className="bg-white rounded-lg p-3 border border-green-200">
                <p className="font-medium text-sm text-on-surface">Prescribed: {alt.prescribed}</p>
                <p className="text-xs text-on-surface-variant">Generic: {alt.generic}</p>
                {alt.alternatives?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {alt.alternatives.map((a, j) => (
                      <span key={j} className="bg-green-100 text-green-800 text-xs px-2 py-0.5 rounded-full">{a}</span>
                    ))}
                  </div>
                )}
                <p className="text-xs text-amber-700 mt-2 italic">{alt.note}</p>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* Lifestyle */}
      <Section icon="🥗" title="Lifestyle & Dietary Recommendations" color="green">
        {lifestyle.avoid?.length > 0 && (
          <div className="mb-4">
            <p className="text-xs font-semibold text-red-700 uppercase tracking-wider mb-2">🚫 Foods/Things to Avoid</p>
            <ul className="space-y-1">
              {lifestyle.avoid.map((item, i) => (
                <li key={i} className="text-sm text-on-surface flex items-start gap-2">
                  <span className="text-red-400">•</span> {item}
                </li>
              ))}
            </ul>
          </div>
        )}
        {lifestyle.take?.length > 0 && (
          <div className="mb-4">
            <p className="text-xs font-semibold text-green-700 uppercase tracking-wider mb-2">✅ Beneficial Foods</p>
            <ul className="space-y-1">
              {lifestyle.take.map((item, i) => (
                <li key={i} className="text-sm text-on-surface flex items-start gap-2">
                  <span className="text-green-500">•</span> {item}
                </li>
              ))}
            </ul>
          </div>
        )}
        {lifestyle.general?.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-2">📌 General Advice</p>
            <ul className="space-y-1">
              {lifestyle.general.map((item, i) => (
                <li key={i} className="text-sm text-on-surface flex items-start gap-2">
                  <span className="text-blue-400">•</span> {item}
                </li>
              ))}
            </ul>
          </div>
        )}
      </Section>

      {/* Disclaimer */}
      <div className="bg-surface-container border border-outline-variant/40 rounded-xl p-5">
        <p className="text-xs font-bold text-on-surface-variant uppercase tracking-wider mb-2">⚖️ Medical Disclaimer</p>
        <p className="text-xs text-on-surface-variant leading-relaxed">{report?.disclaimer}</p>
        <p className="text-xs text-on-surface-variant mt-2">
          Generated by <strong>ScriptCare AI</strong> · Report ID: {report?.report_id}
        </p>
      </div>
    </div>
  );
}

// ── Main Component ─────────────────────────────────────────────────────────────
export default function AnalysisReport({ detailedReport, onDownloadPdf }) {
  const [activeTab, setActiveTab] = useState('overview');

  if (!detailedReport) return null;

  return (
    <div className="space-y-0">
      {/* Tab bar */}
      <div className="flex border-b border-outline-variant/50 overflow-x-auto">
        {TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-1.5 px-4 py-3 text-sm font-medium whitespace-nowrap border-b-2 transition-all ${
              activeTab === tab.id
                ? 'border-primary text-primary bg-primary/5'
                : 'border-transparent text-on-surface-variant hover:text-on-surface hover:bg-surface-container/50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div className="p-5">
        {activeTab === 'overview'     && <OverviewTab report={detailedReport} />}
        {activeTab === 'medications'  && <MedicationsTab report={detailedReport} />}
        {activeTab === 'warnings'     && <WarningsTab report={detailedReport} />}
        {activeTab === 'report'       && <FullReportTab report={detailedReport} onDownloadPdf={onDownloadPdf} />}
      </div>
    </div>
  );
}
