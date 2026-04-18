import React, { useState, useEffect, useRef, useId } from 'react';

const RecoveryBubble = ({
  title = "Recovery Score",
  score = 82,
}) => {
  const uid = useId();
  const [isHovered, setIsHovered]     = useState(false);
  const [tilt, setTilt]               = useState({ x: 0, y: 0 });
  const [displayScore, setDisplayScore] = useState(0);
  const animRef = useRef(null);

  useEffect(() => {
    const end       = score;
    const duration  = 1200;
    const startTime = performance.now();
    const tick = (now) => {
      const elapsed  = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased    = 1 - Math.pow(1 - progress, 3);
      setDisplayScore(Math.round(eased * end));
      if (progress < 1) {
        animRef.current = requestAnimationFrame(tick);
      } else {
        animRef.current = null; // clean ref when done
      }
    };
    animRef.current = requestAnimationFrame(tick);
    return () => { if (animRef.current) cancelAnimationFrame(animRef.current); };
  }, [score]);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    setTilt({
      x: ((e.clientY - rect.top)  / rect.height - 0.5) * 8,
      y: ((e.clientX - rect.left) / rect.width  - 0.5) * 8,
    });
  };

  const R         = 38;
  const CIRC      = 2 * Math.PI * R;
  const pct       = score / 100;
  const hoverPct  = Math.min((score + 5) / 100, 1);
  const dashOffset = CIRC * (1 - (isHovered ? hoverPct : pct));
  const arcColor   = score >= 75 ? '#10b981' : score >= 50 ? '#006D66' : '#f59e0b';
  const glowId     = `hb-recovery-glow-${uid}`;

  const hoverStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(16,185,129,0.18), 0 12px 28px rgba(0,0,0,0.10)'
      : undefined,
    borderColor: isHovered ? 'rgba(16,185,129,0.28)' : undefined,
  };

  return (
    <div
      className="hb-bubble hb-recovery"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => { setIsHovered(false); setTilt({ x: 0, y: 0 }); }}
      onMouseMove={handleMove}
      style={hoverStyle}
    >
      <div className="hb-title">
        {title}
        <span className="hb-badge hb-badge--good">Good</span>
      </div>

      <div className="hb-recovery-body">
        <svg width="96" height="96" viewBox="0 0 96 96" style={{ flexShrink: 0 }}>
          <defs>
            <filter id={glowId}>
              <feGaussianBlur stdDeviation="2.5" result="blur" />
              <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
            </filter>
          </defs>
          <circle cx="48" cy="48" r={R} fill="none" stroke="rgba(0,109,102,0.08)" strokeWidth="10" />
          <circle cx="48" cy="48" r={R} fill="none"
            stroke={arcColor}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={CIRC}
            strokeDashoffset={dashOffset}
            transform="rotate(-90 48 48)"
            filter={isHovered ? `url(#${glowId})` : undefined}
            style={{ transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4,0,0.2,1), filter 0.3s ease' }}
          />
          <text x="48" y="44" textAnchor="middle"
            style={{ fontSize: '18px', fontWeight: 700, fill: isHovered ? arcColor : 'var(--teal-dark, #006D66)', fontFamily: 'inherit', transition: 'fill 0.3s ease' }}>
            {displayScore}
          </text>
          <text x="48" y="60" textAnchor="middle"
            style={{ fontSize: '9px', fill: 'var(--text-muted, #888)', fontFamily: 'inherit', fontWeight: 500, letterSpacing: '0.06em' }}>
            / 100
          </text>
        </svg>

        <div className="hb-recovery-info">
          <div className="hb-recovery-metrics">
            {[
              { label: 'Sleep', val: '7.4h' },
              { label: 'Stress', val: 'Low' },
              { label: 'HRV',   val: '48ms' },
            ].map((m, i) => (
              <div key={i} className="hb-recovery-row">
                <span className="hb-recovery-dot" style={{ background: arcColor }} />
                <span className="hb-recovery-label">{m.label}</span>
                <span className="hb-recovery-val">{m.val}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className={`hb-recovery-reveal${isHovered ? ' hb-visible' : ''}`}>
        <hr className="hb-divider" />
        <p className="hb-reveal-text" style={{ color: '#10b981', fontWeight: 500 }}>✦ Sleep + Stress Balanced</p>
        <p className="hb-reveal-text">→ Optimal recovery window: Tonight</p>
      </div>
    </div>
  );
};

export default RecoveryBubble;
