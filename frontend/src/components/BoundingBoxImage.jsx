import React, { useState, useRef, useEffect } from 'react';

export default function BoundingBoxImage({ imageUrl, detections = [] }) {
  const [naturalSize, setNaturalSize] = useState({ width: 0, height: 0 });
  const [displaySize, setDisplaySize] = useState({ width: 0, height: 0 });
  const imgRef = useRef(null);

  // Update display dimensions when window resizes
  useEffect(() => {
    const handleResize = () => {
      if (imgRef.current) {
        setDisplaySize({
          width: imgRef.current.clientWidth,
          height: imgRef.current.clientHeight
        });
      }
    };
    
    window.addEventListener('resize', handleResize);
    // Use ResizeObserver for more robust tracking of the container
    const observer = new ResizeObserver(handleResize);
    if (imgRef.current) {
      observer.observe(imgRef.current);
    }
    
    return () => {
      window.removeEventListener('resize', handleResize);
      observer.disconnect();
    };
  }, []);

  const handleImageLoad = (e) => {
    const { naturalWidth, naturalHeight, clientWidth, clientHeight } = e.target;
    setNaturalSize({ width: naturalWidth, height: naturalHeight });
    setDisplaySize({ width: clientWidth, height: clientHeight });
  };

  // Calculate scaled box coordinates
  const getScaledBox = (box) => {
    if (!box || box.length !== 4 || naturalSize.width === 0) return null;
    const [x1, y1, x2, y2] = box;
    
    const scaleX = displaySize.width / naturalSize.width;
    const scaleY = displaySize.height / naturalSize.height;
    
    return {
      left: x1 * scaleX,
      top: y1 * scaleY,
      width: (x2 - x1) * scaleX,
      height: (y2 - y1) * scaleY
    };
  };

  // Get color based on confidence
  const getConfidenceColor = (conf) => {
    if (conf >= 0.8) return 'border-green-500 bg-green-500/20 text-green-700';
    if (conf >= 0.5) return 'border-yellow-500 bg-yellow-500/20 text-yellow-800';
    return 'border-red-500 bg-red-500/20 text-red-800';
  };

  return (
    <div className="relative inline-block max-w-full">
      <img
        ref={imgRef}
        src={imageUrl}
        alt="Prescription analysis"
        className="max-h-[500px] w-auto rounded-lg shadow-sm object-contain"
        onLoad={handleImageLoad}
      />
      
      {naturalSize.width > 0 && detections.map((det, idx) => {
        const scaled = getScaledBox(det.box);
        if (!scaled) return null;
        
        const confColor = getConfidenceColor(det.confidence || 1.0);
        const confPct = Math.round((det.confidence || 1.0) * 100);
        
        return (
          <div
            key={idx}
            className={`absolute border-2 rounded-[2px] transition-all hover:bg-opacity-40 group cursor-crosshair ${confColor}`}
            style={{
              left: `${scaled.left}px`,
              top: `${scaled.top}px`,
              width: `${scaled.width}px`,
              height: `${scaled.height}px`
            }}
          >
            {/* Tooltip on hover */}
            <div className="absolute -top-8 left-1/2 -translate-x-1/2 bg-surface-container-high text-on-surface text-xs px-2 py-1 rounded shadow-md opacity-0 group-hover:opacity-100 whitespace-nowrap z-10 font-medium pointer-events-none transition-opacity">
              {det.class || 'Text'} ({confPct}%)
            </div>
          </div>
        );
      })}
    </div>
  );
}
