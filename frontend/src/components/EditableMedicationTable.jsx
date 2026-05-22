import React, { useState, useEffect } from 'react';

export default function EditableMedicationTable({ initialMedications = [], onSave }) {
  const [medications, setMedications] = useState([]);
  const [hasChanges, setHasChanges] = useState(false);

  useEffect(() => {
    // Deep clone to avoid mutating props
    setMedications(JSON.parse(JSON.stringify(initialMedications)));
    setHasChanges(false);
  }, [initialMedications]);

  const handleEdit = (index, fieldPath, value) => {
    const updated = [...medications];
    
    // Simple path resolver for nested objects (e.g., 'drug.name')
    const keys = fieldPath.split('.');
    let target = updated[index];
    
    for (let i = 0; i < keys.length - 1; i++) {
      if (!target[keys[i]]) target[keys[i]] = {};
      target = target[keys[i]];
    }
    
    target[keys[keys.length - 1]] = value;
    
    setMedications(updated);
    setHasChanges(true);
  };

  const handleSave = () => {
    if (onSave) {
      onSave(medications);
    }
    setHasChanges(false);
  };

  if (!medications || medications.length === 0) {
    return (
      <div className="p-12 text-center">
        <span className="material-symbols-outlined text-4xl text-outline mb-3">info</span>
        <h3 className="text-lg font-medium text-on-surface mb-2">No Medications Extracted</h3>
        <p className="text-sm text-on-surface-variant max-w-md mx-auto">
          The AI pipeline did not detect any medications in the uploaded image. 
          This may happen if the image quality is low or the handwriting is unclear.
        </p>
      </div>
    );
  }

  // Get color for confidence badge
  const getConfBadge = (conf) => {
    if (conf === undefined || conf === null) return null;
    const pct = Math.round(conf * 100);
    let color = 'bg-red-100 text-red-800 border-red-200';
    if (conf >= 0.8) color = 'bg-green-100 text-green-800 border-green-200';
    else if (conf >= 0.5) color = 'bg-yellow-100 text-yellow-800 border-yellow-200';
    
    return (
      <span className={`ml-2 text-[10px] px-1.5 py-0.5 rounded-full border font-mono ${color}`} title={`Confidence: ${pct}%`}>
        {pct}%
      </span>
    );
  };

  return (
    <div className="flex flex-col">
      <div className="flex justify-between items-center p-4 bg-surface-container-lowest border-b border-outline-variant">
        <h3 className="text-sm font-semibold text-on-surface flex items-center gap-2">
          <span className="material-symbols-outlined text-[18px]">edit_note</span>
          Review & Edit Extracted Data
        </h3>
        {hasChanges && (
          <button 
            onClick={handleSave}
            className="px-4 py-1.5 bg-primary text-on-primary rounded-lg text-sm font-medium hover:bg-opacity-90 transition-opacity animate-pulse-once"
          >
            Save Changes
          </button>
        )}
      </div>
      
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse min-w-[800px]">
          <thead>
            <tr className="bg-surface-container border-b border-outline-variant text-xs font-medium text-on-surface-variant uppercase tracking-wider">
              <th className="px-4 py-3 whitespace-nowrap w-1/5">Drug Name</th>
              <th className="px-4 py-3 whitespace-nowrap w-1/6">Dosage</th>
              <th className="px-4 py-3 whitespace-nowrap w-1/6">Frequency</th>
              <th className="px-4 py-3 whitespace-nowrap w-1/6">Duration</th>
              <th className="px-4 py-3 whitespace-nowrap">Instructions</th>
            </tr>
          </thead>
          <tbody className="text-sm text-on-surface divide-y divide-outline-variant/50">
            {medications.map((med, idx) => (
              <tr key={idx} className="hover:bg-surface-container-lowest transition-colors group">
                <td className="px-4 py-3">
                  <div className="flex items-center">
                    <input
                      type="text"
                      className="w-full bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 font-medium text-on-surface transition-colors"
                      value={med.drug?.name || ''}
                      onChange={(e) => handleEdit(idx, 'drug.name', e.target.value)}
                      placeholder="Unknown"
                    />
                    {getConfBadge(med.drug?.confidence)}
                    {med.drug_validation?.valid && (
                      <span className="ml-1 material-symbols-outlined text-green-600 text-[16px]" title="Verified in Database">
                        verified
                      </span>
                    )}
                  </div>
                  {med.alternatives?.length > 0 && (
                    <div className="mt-1 flex flex-wrap gap-1">
                      {med.alternatives.map((alt, i) => (
                        <button 
                          key={i} 
                          onClick={() => handleEdit(idx, 'drug.name', alt.name)}
                          className="inline-block px-1.5 py-0.5 bg-secondary-container/50 hover:bg-secondary-container text-on-secondary-container rounded text-[10px] font-medium border border-secondary/10 cursor-pointer transition-colors"
                          title="Click to apply alternative"
                        >
                          {alt.name}
                        </button>
                      ))}
                    </div>
                  )}
                </td>
                <td className="px-4 py-3">
                  <div className="flex gap-2 items-center">
                    <input
                      type="text"
                      className="w-16 bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 transition-colors"
                      value={med.dosage?.amount || ''}
                      onChange={(e) => handleEdit(idx, 'dosage.amount', e.target.value)}
                      placeholder="Amt"
                    />
                    <input
                      type="text"
                      className="w-12 bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 text-on-surface-variant transition-colors"
                      value={med.dosage?.unit || ''}
                      onChange={(e) => handleEdit(idx, 'dosage.unit', e.target.value)}
                      placeholder="Unit"
                    />
                  </div>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center">
                    <input
                      type="text"
                      className="w-full bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 transition-colors"
                      value={med.frequency?.expanded || med.frequency?.value || ''}
                      onChange={(e) => {
                        handleEdit(idx, 'frequency.expanded', e.target.value);
                        handleEdit(idx, 'frequency.value', e.target.value);
                      }}
                      placeholder="Freq"
                    />
                    {getConfBadge(med.frequency?.confidence)}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <div className="flex gap-2 items-center">
                    <input
                      type="text"
                      className="w-12 bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 transition-colors"
                      value={med.duration?.value || ''}
                      onChange={(e) => handleEdit(idx, 'duration.value', e.target.value)}
                      placeholder="Val"
                    />
                    <input
                      type="text"
                      className="w-16 bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 text-on-surface-variant transition-colors"
                      value={med.duration?.unit || ''}
                      onChange={(e) => handleEdit(idx, 'duration.unit', e.target.value)}
                      placeholder="Days/Wks"
                    />
                  </div>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center">
                    <input
                      type="text"
                      className="w-full bg-transparent border-b border-transparent focus:border-primary focus:outline-none py-1 transition-colors"
                      value={med.intake_instruction || ''}
                      onChange={(e) => handleEdit(idx, 'intake_instruction', e.target.value)}
                      placeholder="Instructions..."
                    />
                    {getConfBadge(med.confidence_scores?.intake_instruction)}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
