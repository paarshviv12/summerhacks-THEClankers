import React, { useState } from 'react';

const InsightBubble = ({
  title = "AI Insight",
  statusLabel = "Monitor",
  insightText = "Mild Iron Deficiency Detected",
  extraInsights = [
    "→ Consider iron-rich foods",
    "→ Schedule follow-up in 4 wks"
  ]
}) => {
  const [hovered, setHovered] = useState(false);

  return (
    <div
      className={`data-bubble ai-bubble ${hovered ? 'hovered' : ''}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {/* Shimmer sweep — CSS drives left position on hover */}
      <div className="bubble-sweep" aria-hidden="true" />

      <div className="bubble-title">
        {title}
        <span className="status-badge status-monitor">{statusLabel}</span>
      </div>

      <div className="insight-text">{insightText}</div>

      {/* Reveal section — CSS drives max-height + opacity */}
      <div className={`insight-extra ${hovered ? 'visible' : ''}`}>
        <hr className="insight-divider" />
        {extraInsights.map((text, i) => (
          <p key={i} className="reveal-text">{text}</p>
        ))}
      </div>
    </div>
  );
};

export default InsightBubble;
