import React, { useState, useEffect, useRef, useId } from 'react';

const VitalsPulseBubble = ({
  title = "Heart Rate",
  initialBpm = 78,
}) => {
  const uid = useId();
  const [bpm, setBpm]           = useState(initialBpm);
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt]         = useState({ x: 0, y: 0 });

  // rAF animates a DOM ref directly — zero React re-renders per frame
  const waveGroupRef  = useRef(null);
  const phaseRef      = useRef(0);
  const rafRef        = useRef(null);
  const intervalRef   = useRef(null);
  const isHoveredRef  = useRef(false);

  useEffect(() => {
    const tick = () => {
      phaseRef.current = (phaseRef.current + 1) % 200;
      const offset = isHoveredRef.current
        ? -(phaseRef.current * 2)
        : -(phaseRef.current * 0.8);
      if (waveGroupRef.current) {
        waveGroupRef.current.style.transform = `translateX(${offset % 42}px)`;
      }
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(rafRef.current);
      clearInterval(intervalRef.current);
    };
  }, []);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    setTilt({
      x: ((e.clientY - rect.top)  / rect.height - 0.5) * 8,
      y: ((e.clientX - rect.left) / rect.width  - 0.5) * 8,
    });
  };

  const startAnim = () => {
    isHoveredRef.current = true;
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
    isHoveredRef.current = false;
    setIsHovered(false);
    clearInterval(intervalRef.current);
    setBpm(initialBpm);
    setTilt({ x: 0, y: 0 });
  };

  const amp = isHovered ? 14 : 8;
  const ECG_PATH = `M0 22 L18 22 L22 ${22 - amp * 0.3} L26 ${22 + amp * 0.5} L30 ${22 - amp * 1.5} L34 ${22 + amp * 0.8} L38 22 L60 22 L64 ${22 - amp * 0.3} L68 ${22 + amp * 0.5} L72 ${22 - amp * 1.5} L76 ${22 + amp * 0.8} L80 22 L102 22 L106 ${22 - amp * 0.3} L110 ${22 + amp * 0.5} L114 ${22 - amp * 1.5} L118 ${22 + amp * 0.8} L122 22 L144 22 L148 ${22 - amp * 0.3} L152 ${22 + amp * 0.5} L156 ${22 - amp * 1.5} L160 ${22 + amp * 0.8} L164 22 L200 22`;

  const glowId     = `hb-vitals-glow-${uid}`;
  const gradientId = `hb-ecg-fade-${uid}`;

  const hoverStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(239,68,68,0.18), 0 12px 28px rgba(0,0,0,0.10)'
      : undefined,
    borderColor: isHovered ? 'rgba(239,68,68,0.2)' : undefined,
  };

  return (
    <div
      className="hb-bubble hb-vitals"
      onMouseEnter={startAnim}
      onMouseLeave={stopAnim}
      onMouseMove={handleMove}
      style={hoverStyle}
    >
      <div className="hb-title">
        {title}
        <span className="hb-badge hb-vitals-badge">
          <span className="hb-heart-dot" style={{ background: isHovered ? '#ef4444' : '#10b981' }} />
          {isHovered ? 'Active' : 'Normal'}
        </span>
      </div>

      <div className="hb-vitals-value-row">
        <span className="hb-vitals-bpm" style={{ color: isHovered ? '#ef4444' : 'var(--teal-dark, #006D66)' }}>
          {bpm}
        </span>
        <span className="hb-vitals-unit">bpm</span>
      </div>

      <div className="hb-vitals-waveform">
        <svg viewBox="0 0 200 44" preserveAspectRatio="none" style={{ overflow: 'visible' }}>
          <defs>
            <filter id={glowId}>
              <feGaussianBlur stdDeviation="2" result="blur" />
              <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
            <linearGradient id={gradientId} x1="0%" x2="100%">
              <stop offset="0%"   stopColor="rgba(16,185,129,0)" />
              <stop offset="20%"  stopColor={isHovered ? '#ef4444' : '#10b981'} />
              <stop offset="80%"  stopColor={isHovered ? '#ef4444' : '#10b981'} />
              <stop offset="100%" stopColor="rgba(16,185,129,0)" />
            </linearGradient>
          </defs>

          {/* Ghost track */}
          <path d={ECG_PATH} stroke="rgba(16,185,129,0.08)" strokeWidth="1.5" fill="none" />

          {/* Scrolling group — moved via DOM ref, no setState */}
          <g ref={waveGroupRef} style={{ willChange: 'transform' }}>
            <path
              d={ECG_PATH}
              stroke={`url(#${gradientId})`}
              strokeWidth={isHovered ? 2.5 : 1.8}
              fill="none"
              strokeLinecap="round"
              strokeLinejoin="round"
              filter={isHovered ? `url(#${glowId})` : undefined}
              style={{ transition: 'stroke-width 0.3s ease' }}
            />
          </g>

          {isHovered && (
            <circle r="3.5" fill="#ef4444" filter={`url(#${glowId})`}>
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
