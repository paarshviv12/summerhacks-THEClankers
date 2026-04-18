import React, { useState } from 'react';

const RingsBubble = ({
  title = "Daily Goals",
  rings = [
    { label: 'Active', color: '#ef4444', radius: 46, dashArray: 289, defaultOffset: 200, hoverOffset: 72, delay: '0s' },
    { label: 'Sleep',  color: '#10b981', radius: 33, dashArray: 207, defaultOffset: 150, hoverOffset: 45, delay: '0.12s' },
    { label: 'Recov',  color: '#3b82f6', radius: 20, dashArray: 126, defaultOffset: 95,  hoverOffset: 22, delay: '0.24s' }
  ]
}) => {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div
      className={`data-bubble rings-bubble ${isHovered ? 'hovered' : ''}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className="bubble-title" style={{ justifyContent: 'center' }}>{title}</div>

      <div className="health-rings">
        <svg
          width="110" height="110"
          viewBox="0 0 110 110"
          style={{
            transform: isHovered ? 'scale(1.08) rotate(8deg)' : 'scale(1) rotate(0deg)',
            transition: 'transform 0.7s cubic-bezier(0.2, 0, 0, 1)',
            transformOrigin: 'center center',
          }}
        >
          {/* Background tracks */}
          {rings.map((ring, i) => (
            <circle
              key={`bg-${i}`}
              cx="55" cy="55"
              r={ring.radius}
              fill="none"
              stroke="rgba(0,109,102,0.08)"
              strokeWidth="9"
            />
          ))}

          {/* Animated fill rings */}
          {rings.map((ring, i) => (
            <circle
              key={`fill-${i}`}
              cx="55" cy="55"
              r={ring.radius}
              fill="none"
              stroke={ring.color}
              strokeWidth="9"
              strokeLinecap="round"
              strokeDasharray={ring.dashArray}
              strokeDashoffset={isHovered ? ring.hoverOffset : ring.defaultOffset}
              style={{
                transition: `stroke-dashoffset 0.9s cubic-bezier(0.4, 0, 0.2, 1) ${ring.delay}`,
                transformOrigin: 'center center',
                transform: 'rotate(-90deg)',
                opacity: isHovered ? 1 : 0.6,
              }}
            />
          ))}
        </svg>
      </div>

      <div className="rings-legend">
        {rings.map((ring, i) => (
          <span key={i} style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: ring.color, flexShrink: 0 }} />
            {ring.label}
          </span>
        ))}
      </div>
    </div>
  );
};

export default RingsBubble;
