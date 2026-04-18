import React, { useState, useEffect, useRef, useId } from 'react';

const HemoglobinBubble = ({
  title = "Hemoglobin",
  initialValue = 10.2,
  targetValue = 11.4,
  unit = "g/dL",
  statusLabel = "Low",
  statusClass = "hb-badge--low",
}) => {
  const uid = useId();
  const [value, setValue] = useState(initialValue);
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const intervalRef = useRef(null);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    setTilt({
      x: ((e.clientY - rect.top)  / rect.height - 0.5) * 8,
      y: ((e.clientX - rect.left) / rect.width  - 0.5) * 8,
    });
  };

  const startAnim = () => {
    setIsHovered(true);
    let current = initialValue;
    let currentTarget = targetValue;
    clearInterval(intervalRef.current);
    intervalRef.current = setInterval(() => {
      current += (currentTarget - current) * 0.08;
      setValue(parseFloat(current.toFixed(1)));
      if (Math.abs(currentTarget - current) < 0.05) {
        currentTarget = currentTarget === targetValue ? initialValue - 0.4 : targetValue;
      }
    }, 60);
  };

  const stopAnim = () => {
    setIsHovered(false);
    clearInterval(intervalRef.current);
    setValue(initialValue);
    setTilt({ x: 0, y: 0 });
  };

  useEffect(() => () => clearInterval(intervalRef.current), []);

  // Hover transform lives here — completely separate from the float wrapper
  const hoverStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(239,68,68,0.20), 0 12px 28px rgba(0,0,0,0.10)'
      : undefined,
    borderColor: isHovered ? 'rgba(239,68,68,0.25)' : undefined,
  };

  const WAVE_PATH = "M0 22 Q 25 22 37 14 T 62 30 T 87 14 T 112 30 T 137 14 T 162 30 T 200 22";
  const glowId    = `hb-hemo-glow-${uid}`;
  const lineGlowId = `hb-hemo-line-glow-${uid}`;

  return (
    <div
      className={`hb-bubble hb-hemoglobin`}
      onMouseEnter={startAnim}
      onMouseLeave={stopAnim}
      onMouseMove={handleMove}
      style={hoverStyle}
    >
      <div className="hb-title">
        {title}
        <span className={`hb-badge ${statusClass}`}>{statusLabel}</span>
      </div>

      <div className="hb-hemo-value-row">
        <span className="hb-hemo-value" style={{ color: isHovered ? '#ef4444' : undefined }}>
          {value}
        </span>
        <span className="hb-hemo-unit">{unit}</span>
      </div>

      <div className="hb-hemo-waveform">
        <svg viewBox="0 0 200 44" preserveAspectRatio="none" style={{ overflow: 'visible', width: '100%', height: '44px', display: 'block' }}>
          <defs>
            <filter id={glowId} x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
              <feMerge><feMergeNode in="coloredBlur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
            <filter id={lineGlowId} x="-10%" y="-100%" width="120%" height="300%">
              <feGaussianBlur stdDeviation="1.5" result="blur" />
              <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
          </defs>

          {/* Ghost track */}
          <path d={WAVE_PATH} stroke="rgba(239,68,68,0.10)" strokeWidth="2" fill="none" strokeLinecap="round" />

          {/* Animated waveform */}
          <path
            className={`hb-waveform-line${isHovered ? ' hb-waveform-line--active' : ''}`}
            d={WAVE_PATH}
            strokeWidth="2.5"
            fill="none"
            strokeLinecap="round"
            pathLength={1}
            filter={isHovered ? `url(#${lineGlowId})` : undefined}
          />

          {isHovered && (
            <circle r="4.5" fill="#ef4444" filter={`url(#${glowId})`}>
              <animateMotion dur="1.4s" repeatCount="indefinite" path={WAVE_PATH} />
            </circle>
          )}
        </svg>
      </div>
    </div>
  );
};

export default HemoglobinBubble;
