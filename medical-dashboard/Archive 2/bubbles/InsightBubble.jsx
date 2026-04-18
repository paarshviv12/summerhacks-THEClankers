import React, { useState } from 'react';

const InsightBubble = ({
  title = "AI Insight",
  statusLabel = "Monitor",
  insightText = "Mild Iron Deficiency Detected",
  extraInsights = [
    "→ Consider iron-rich foods",
    "→ Schedule follow-up in 4 wks",
  ],
}) => {
  const [hovered, setHovered] = useState(false);

  const hoverStyle = {
    transform: hovered ? 'scale(1.05) translateY(-6px)' : 'scale(1) translateY(0px)',
    boxShadow: hovered
      ? '0 20px 50px rgba(0,109,102,0.14), 0 8px 20px rgba(0,0,0,0.06)'
      : undefined,
    borderColor: hovered ? 'rgba(0,109,102,0.25)' : undefined,
  };

  return (
    <div
      className={`hb-bubble hb-insight${hovered ? ' hb-hovered' : ''}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={hoverStyle}
    >
      <div className="hb-sweep" aria-hidden="true" />

      <div className="hb-title">
        {title}
        <span className="hb-badge hb-badge--monitor">{statusLabel}</span>
      </div>

      <div className="hb-insight-text">{insightText}</div>

      <div className={`hb-insight-extra${hovered ? ' hb-visible' : ''}`}>
        <hr className="hb-divider" />
        {extraInsights.map((text, i) => (
          <p key={i} className="hb-reveal-text">{text}</p>
        ))}
      </div>
    </div>
  );
};

export default InsightBubble;
