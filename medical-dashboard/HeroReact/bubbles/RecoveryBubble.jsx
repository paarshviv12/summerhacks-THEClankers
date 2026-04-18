import React, { useState, useEffect, useRef } from 'react';

const RecoveryBubble = ({
  title = "Recovery Score",
  score = 82,
}) => {
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const [displayScore, setDisplayScore] = useState(0);
  const animRef = useRef(null);

  // Count up on mount
  useEffect(() => {
    let start = 0;
    const end = score;
    const duration = 1200;
    const startTime = performance.now();
    const tick = (now) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplayScore(Math.round(eased * end));
      if (progress < 1) animRef.current = requestAnimationFrame(tick);
    };
    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current);
  }, [score]);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    setTilt({
      x: ((e.clientY - rect.top) / rect.height - 0.5) * 8,
      y: ((e.clientX - rect.left) / rect.width - 0.5) * 8,
    });
  };

  // Arc math
  const R = 38;
  const CIRC = 2 * Math.PI * R;
  const pct = score / 100;
  const hoverPct = Math.min((score + 5) / 100, 1);
  const dashOffset = CIRC * (1 - (isHovered ? hoverPct : pct));

  // Color transitions: low=amber, mid=teal, high=green
  const arcColor = score >= 75 ? '#10b981' : score >= 50 ? '#006D66' : '#f59e0b';

  const bubbleStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px) rotateX(0deg) rotateY(0deg)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(16,185,129,0.18), 0 12px 28px rgba(0,0,0,0.10)'
      : '0 8px 20px rgba(0,0,0,0.05)',
    borderColor: isHovered ? 'rgba(16,185,129,0.28)' : undefined,
    transition: 'transform 0.28s cubic-bezier(0.2,0,0,1), box-shadow 0.28s cubic-bezier(0.2,0,0,1), border-color 0.28s ease',
    transformStyle: 'preserve-3d',
    willChange: 'transform',
  };

  return (
    <div
      className={`data-bubble recovery-bubble${isHovered ? ' hovered' : ''}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => { setIsHovered(false); setTilt({ x: 0, y: 0 }); }}
      onMouseMove={handleMove}
      style={bubbleStyle}
    >
      <div className="bubble-title">
        {title}
        <span className="status-badge" style={{ background: 'rgba(16,185,129,0.12)', color: '#10b981' }}>
          Good
        </span>
      </div>

      <div className="recovery-body">
        {/* Arc gauge */}
        <div className="recovery-arc-wrap">
          <svg width="96" height="96" viewBox="0 0 96 96">
            <defs>
              <filter id="recovery-glow">
                <feGaussianBlur stdDeviation="2.5" result="blur" />
                <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
              </filter>
            </defs>
            {/* Track */}
            <circle cx="48" cy="48" r={R} fill="none"
              stroke="rgba(0,109,102,0.08)" strokeWidth="10" />
            {/* Fill */}
            <circle cx="48" cy="48" r={R} fill="none"
              stroke={arcColor}
              strokeWidth="10"
              strokeLinecap="round"
              strokeDasharray={CIRC}
              strokeDashoffset={dashOffset}
              transform="rotate(-90 48 48)"
              filter={isHovered ? 'url(#recovery-glow)' : undefined}
              style={{ transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4,0,0.2,1), filter 0.3s ease' }}
            />
            {/* Center text */}
            <text x="48" y="44" textAnchor="middle"
              style={{ fontSize: '18px', fontWeight: 700, fill: isHovered ? arcColor : 'var(--teal-dark)', fontFamily: 'Inter, sans-serif', transition: 'fill 0.3s ease' }}>
              {displayScore}
            </text>
            <text x="48" y="60" textAnchor="middle"
              style={{ fontSize: '9px', fill: 'var(--text-muted)', fontFamily: 'Inter, sans-serif', fontWeight: 500, letterSpacing: '0.06em' }}>
              / 100
            </text>
          </svg>
        </div>

        {/* Right side info */}
        <div className="recovery-info">
          <div className="recovery-metrics">
            {[
              { label: 'Sleep', val: '7.4h', ok: true },
              { label: 'Stress', val: 'Low', ok: true },
              { label: 'HRV', val: '48ms', ok: true },
            ].map((m, i) => (
              <div key={i} className="recovery-metric-row">
                <span className="recovery-dot" style={{ background: arcColor }} />
                <span className="recovery-label">{m.label}</span>
                <span className="recovery-val">{m.val}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Reveal on hover */}
      <div className={`recovery-reveal ${isHovered ? 'visible' : ''}`}>
        <hr className="insight-divider" />
        <p className="reveal-text" style={{ color: '#10b981', fontWeight: 500 }}>
          ✦ Sleep + Stress Balanced
        </p>
        <p className="reveal-text">→ Optimal recovery window: Tonight</p>
      </div>
    </div>
  );
};

export default RecoveryBubble;
