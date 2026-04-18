import React, { useState, useEffect, useRef } from 'react';

const HemoglobinBubble = ({
  title = "Hemoglobin",
  initialValue = 10.2,
  targetValue = 11.4,
  unit = "g/dL",
  statusLabel = "Low",
  statusClass = "status-low"
}) => {
  const [value, setValue] = useState(initialValue);
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const intervalRef = useRef(null);
  const animFrameRef = useRef(null);

  const handleMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ x: y * 8, y: x * 8 });
  };

  const startAnim = () => {
    setIsHovered(true);

    let current = initialValue;
    let currentTarget = targetValue;

    clearInterval(intervalRef.current);
    intervalRef.current = setInterval(() => {
      current = current + (currentTarget - current) * 0.08;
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

  const bubbleStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px) rotateX(0deg) rotateY(0deg)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(239, 68, 68, 0.20), 0 12px 28px rgba(0,0,0,0.10)'
      : '0 8px 20px rgba(0,0,0,0.05)',
    borderColor: isHovered ? 'rgba(239,68,68,0.25)' : undefined,
    transition: 'transform 0.28s cubic-bezier(0.2,0,0,1), box-shadow 0.28s cubic-bezier(0.2,0,0,1), border-color 0.28s ease',
    transformStyle: 'preserve-3d',
    willChange: 'transform',
  };

  const WAVE_PATH = "M0 22 Q 25 22 37 14 T 62 30 T 87 14 T 112 30 T 137 14 T 162 30 T 200 22";

  return (
    <div
      className={`data-bubble hemoglobin-bubble${isHovered ? ' hovered' : ''}`}
      onMouseEnter={startAnim}
      onMouseLeave={stopAnim}
      onMouseMove={(e) => { e.stopPropagation(); handleMove(e); }}
      style={bubbleStyle}
    >
      <div className="bubble-title">
        {title}
        <span className={`status-badge ${statusClass}`}>{statusLabel}</span>
      </div>

      <div className="hemo-value-row">
        <span
          className="hemo-value"
          style={{ color: isHovered ? '#ef4444' : undefined, transition: 'color 0.3s ease' }}
        >
          {value}
        </span>
        <span className="hemo-unit">{unit}</span>
      </div>

      <div className="hemo-waveform">
        <svg viewBox="0 0 200 44" preserveAspectRatio="none" style={{ overflow: 'visible' }}>
          {/* Always-present defs so filter is available immediately */}
          <defs>
            <filter id="hemo-glow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
              <feMerge>
                <feMergeNode in="coloredBlur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <filter id="hemo-line-glow" x="-10%" y="-100%" width="120%" height="300%">
              <feGaussianBlur stdDeviation="1.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Ghost track — always visible, faint */}
          <path
            d={WAVE_PATH}
            stroke="rgba(239,68,68,0.10)"
            strokeWidth="2"
            fill="none"
            strokeLinecap="round"
          />

          {/* Animated waveform line — driven by CSS class on parent */}
          <path
            className={`waveform-line${isHovered ? ' waveform-line--active' : ''}`}
            d={WAVE_PATH}
            strokeWidth="2.5"
            fill="none"
            strokeLinecap="round"
            pathLength={1}
            filter={isHovered ? 'url(#hemo-line-glow)' : undefined}
          />

          {/* Pulse dot — only rendered when hovered so animateMotion restarts fresh */}
          {isHovered && (
            <circle r="4.5" fill="#ef4444" filter="url(#hemo-glow)">
              <animateMotion
                dur="1.4s"
                repeatCount="indefinite"
                path={WAVE_PATH}
              />
            </circle>
          )}
        </svg>
      </div>
    </div>
  );
};

export default HemoglobinBubble;
