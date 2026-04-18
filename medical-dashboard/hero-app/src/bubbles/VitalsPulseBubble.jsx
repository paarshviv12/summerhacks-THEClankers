import React, { useState, useEffect, useRef } from 'react';

const VitalsPulseBubble = ({
  title = "Heart Rate",
  initialBpm = 78,
}) => {
  const [bpm, setBpm] = useState(initialBpm);
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const [phase, setPhase] = useState(0);
  const intervalRef = useRef(null);
  const animRef = useRef(null);

  // Continuous waveform phase animation
  useEffect(() => {
    const tick = () => {
      setPhase(p => (p + 1) % 200);
      animRef.current = requestAnimationFrame(tick);
    };
    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current);
  }, []);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ x: y * 8, y: x * 8 });
  };

  const startAnim = () => {
    setIsHovered(true);
    let current = initialBpm;
    const targets = [84, 76, 82, 74, 84];
    let idx = 0;
    clearInterval(intervalRef.current);
    intervalRef.current = setInterval(() => {
      current += (targets[idx % targets.length] - current) * 0.1;
      setBpm(Math.round(current));
      if (Math.abs(targets[idx % targets.length] - current) < 0.8) idx++;
    }, 60);
  };

  const stopAnim = () => {
    setIsHovered(false);
    clearInterval(intervalRef.current);
    setBpm(initialBpm);
    setTilt({ x: 0, y: 0 });
  };

  // ECG-style path — amplitude increases on hover
  const amp = isHovered ? 14 : 8;
  const ECG_PATH = `M0 22 L18 22 L22 ${22 - amp * 0.3} L26 ${22 + amp * 0.5} L30 ${22 - amp * 1.5} L34 ${22 + amp * 0.8} L38 22 L60 22 L64 ${22 - amp * 0.3} L68 ${22 + amp * 0.5} L72 ${22 - amp * 1.5} L76 ${22 + amp * 0.8} L80 22 L102 22 L106 ${22 - amp * 0.3} L110 ${22 + amp * 0.5} L114 ${22 - amp * 1.5} L118 ${22 + amp * 0.8} L122 22 L144 22 L148 ${22 - amp * 0.3} L152 ${22 + amp * 0.5} L156 ${22 - amp * 1.5} L160 ${22 + amp * 0.8} L164 22 L200 22`;

  // Scrolling offset for animation
  const offset = isHovered ? -(phase * 2) : -(phase * 0.8);

  const bubbleStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px) rotateX(0deg) rotateY(0deg)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(239, 68, 68, 0.18), 0 12px 28px rgba(0,0,0,0.10)'
      : '0 8px 20px rgba(0,0,0,0.05)',
    borderColor: isHovered ? 'rgba(239,68,68,0.2)' : undefined,
    transition: 'transform 0.28s cubic-bezier(0.2,0,0,1), box-shadow 0.28s cubic-bezier(0.2,0,0,1), border-color 0.28s ease',
    transformStyle: 'preserve-3d',
    willChange: 'transform',
  };

  return (
    <div
      className={`data-bubble vitals-bubble${isHovered ? ' hovered' : ''}`}
      onMouseEnter={startAnim}
      onMouseLeave={stopAnim}
      onMouseMove={handleMove}
      style={bubbleStyle}
    >
      <div className="bubble-title">
        {title}
        <span className="status-badge vitals-badge">
          <span className="heart-dot" style={{ background: isHovered ? '#ef4444' : '#10b981' }} />
          {isHovered ? 'Active' : 'Normal'}
        </span>
      </div>

      <div className="vitals-value-row">
        <span className="vitals-bpm" style={{ color: isHovered ? '#ef4444' : 'var(--teal-dark)', transition: 'color 0.3s ease' }}>
          {bpm}
        </span>
        <span className="vitals-unit">bpm</span>
      </div>

      <div className="vitals-waveform">
        <svg viewBox="0 0 200 44" preserveAspectRatio="none" style={{ overflow: 'visible' }}>
          <defs>
            <filter id="vitals-glow">
              <feGaussianBlur stdDeviation="2" result="blur" />
              <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
            <linearGradient id="ecg-fade" x1="0%" x2="100%">
              <stop offset="0%" stopColor="rgba(16,185,129,0)" />
              <stop offset="20%" stopColor={isHovered ? '#ef4444' : '#10b981'} />
              <stop offset="80%" stopColor={isHovered ? '#ef4444' : '#10b981'} />
              <stop offset="100%" stopColor="rgba(16,185,129,0)" />
            </linearGradient>
          </defs>

          {/* Ghost track */}
          <path d={ECG_PATH} stroke="rgba(16,185,129,0.08)" strokeWidth="1.5" fill="none" />

          {/* Scrolling ECG line */}
          <g style={{ transform: `translateX(${offset % 42}px)`, transition: 'none' }}>
            <path
              d={ECG_PATH}
              stroke="url(#ecg-fade)"
              strokeWidth={isHovered ? 2.5 : 1.8}
              fill="none"
              strokeLinecap="round"
              strokeLinejoin="round"
              filter={isHovered ? 'url(#vitals-glow)' : undefined}
              style={{ transition: 'stroke-width 0.3s ease' }}
            />
          </g>

          {/* Pulse dot at peak */}
          {isHovered && (
            <circle r="3.5" fill="#ef4444" filter="url(#vitals-glow)">
              <animateMotion dur="0.85s" repeatCount="indefinite"
                path="M30 22 L34 8 L38 22 L72 22 L76 8 L80 22" />
            </circle>
          )}
        </svg>
      </div>
    </div>
  );
};

export default VitalsPulseBubble;
