import React, { useEffect, useState } from 'react';

const STEPS = [
  { icon: '✨', label: 'Prescription received!', sub: 'Processing usually takes 1–2 minutes. Sit back…', duration: 2000 },
  { icon: '🔍', label: 'Analyzing document structure…', sub: 'Detecting text regions with YOLO', duration: 4000 },
  { icon: '📑', label: 'Extracting key information…', sub: 'Running TrOCR handwriting recognition', duration: 5000 },
  { icon: '💊', label: 'Identifying medications…', sub: 'Matching against medical drug database', duration: 4000 },
  { icon: '🎯', label: 'Validating drug names…', sub: 'Cross-referencing pharmacological database', duration: 3000 },
  { icon: '🔬', label: 'Analyzing interactions…', sub: 'Checking drug safety and precautions', duration: 3000 },
  { icon: '📝', label: 'Generating detailed report…', sub: 'Building your comprehensive analysis', duration: 3000 },
  { icon: '✅', label: 'Analysis Complete!', sub: 'Your prescription report is ready', duration: 0 },
];

export default function ProcessingAnimation({ onComplete, isComplete }) {
  const [currentStep, setCurrentStep] = useState(0);
  const [completedSteps, setCompletedSteps] = useState([]);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (isComplete) {
      // Jump to complete
      setCurrentStep(STEPS.length - 1);
      setCompletedSteps(STEPS.slice(0, -1).map((_, i) => i));
      setProgress(100);
      return;
    }

    let stepIndex = 0;
    let totalElapsed = 0;
    const totalDuration = STEPS.slice(0, -1).reduce((s, st) => s + st.duration, 0);

    const runStep = () => {
      if (stepIndex >= STEPS.length - 1) return;
      setCurrentStep(stepIndex);

      const stepDuration = STEPS[stepIndex].duration;
      const startTime = Date.now();

      const progressInterval = setInterval(() => {
        const elapsed = Date.now() - startTime + totalElapsed;
        setProgress(Math.min(Math.round((elapsed / totalDuration) * 100), 97));
      }, 100);

      const timeout = setTimeout(() => {
        clearInterval(progressInterval);
        setCompletedSteps(prev => [...prev, stepIndex]);
        totalElapsed += stepDuration;
        stepIndex++;
        runStep();
      }, stepDuration);

      return () => { clearTimeout(timeout); clearInterval(progressInterval); };
    };

    const cleanup = runStep();
    return cleanup;
  }, [isComplete]);

  return (
    <div className="space-y-6">
      {/* Progress bar */}
      <div className="space-y-2">
        <div className="flex justify-between text-xs text-on-surface-variant">
          <span>Analyzing prescription…</span>
          <span className="font-mono font-semibold">{progress}%</span>
        </div>
        <div className="w-full h-2 bg-surface-container rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-primary to-secondary rounded-full transition-all duration-300 ease-out"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Steps list */}
      <div className="space-y-3">
        {STEPS.map((step, idx) => {
          const isDone = completedSteps.includes(idx) || isComplete && idx < STEPS.length - 1;
          const isCurrent = currentStep === idx && !isDone;
          const isPending = idx > currentStep && !isDone;
          const isFinal = idx === STEPS.length - 1;

          if (isPending && !isComplete) return null; // don't show future steps yet

          return (
            <div
              key={idx}
              className={`flex items-start gap-3 p-3 rounded-xl transition-all duration-500 ${
                isCurrent ? 'bg-primary/8 border border-primary/20 scale-[1.01]' :
                isDone ? 'bg-surface-container opacity-80' :
                isComplete && isFinal ? 'bg-green-50 border border-green-200' : ''
              }`}
            >
              {/* Icon / spinner / check */}
              <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-sm font-bold transition-all duration-300 ${
                isDone ? 'bg-green-100 text-green-600' :
                isComplete && isFinal ? 'bg-green-500 text-white' :
                isCurrent ? 'bg-primary/15' : 'bg-surface-container'
              }`}>
                {isDone ? (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                ) : isComplete && isFinal ? (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                ) : isCurrent ? (
                  <div className="w-4 h-4 border-2 border-primary/40 border-t-primary rounded-full animate-spin" />
                ) : (
                  <span className="text-base">{step.icon}</span>
                )}
              </div>

              {/* Text */}
              <div className="flex-1 min-w-0">
                <p className={`text-sm font-medium leading-tight ${
                  isDone ? 'text-on-surface-variant line-through' :
                  isComplete && isFinal ? 'text-green-700 font-semibold' :
                  isCurrent ? 'text-on-surface' : 'text-on-surface-variant'
                }`}>
                  {step.label}
                </p>
                {(isCurrent || (isComplete && isFinal)) && (
                  <p className="text-xs text-on-surface-variant mt-0.5 animate-pulse">
                    {step.sub}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
