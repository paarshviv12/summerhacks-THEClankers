import React, { useState, useEffect, useRef } from 'react';

const FOODS = [
  { emoji: '🥦', label: 'Iron',         x: 20, y: 38 },
  { emoji: '🫐', label: 'Vit C',        x: 55, y: 28 },
  { emoji: '🥩', label: 'Protein',      x: 90, y: 38 },
  { emoji: '🥑', label: 'Healthy Fats', x: 38, y: 55 },
  { emoji: '🫘', label: 'Fiber',        x: 73, y: 55 },
];

const NutritionBubble = ({ title = "Nutrition Impact" }) => {
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt]           = useState({ x: 0, y: 0 });

  // DOM refs for each food icon — updated directly in rAF, zero re-renders
  const iconRefs     = useRef([]);
  const rafRef       = useRef(null);
  const phaseRef     = useRef(0);
  const isHoveredRef = useRef(false);

  useEffect(() => {
    const tick = () => {
      phaseRef.current += 0.025;
      const t        = phaseRef.current;
      const hovered  = isHoveredRef.current;
      FOODS.forEach((food, i) => {
        const el = iconRefs.current[i];
        if (!el) return;
        const floatY = Math.sin(t + i * 1.2) * (hovered ? 5 : 3);
        const floatX = Math.cos(t * 0.7 + i * 0.9) * (hovered ? 3 : 1.5);
        const scale  = hovered ? 1.15 : 1;
        // top position uses CSS transition (already set in style attr) —
        // only the floating offset is driven by rAF
        el.style.transform = `translate(${floatX}px, ${floatY}px) scale(${scale})`;
      });
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafRef.current);
  }, []);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    setTilt({
      x: ((e.clientY - rect.top)  / rect.height - 0.5) * 8,
      y: ((e.clientX - rect.left) / rect.width  - 0.5) * 8,
    });
  };

  const handleEnter = () => { isHoveredRef.current = true;  setIsHovered(true); };
  const handleLeave = () => { isHoveredRef.current = false; setIsHovered(false); setTilt({ x: 0, y: 0 }); };

  const hoverStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(16,185,129,0.18), 0 12px 28px rgba(0,0,0,0.10)'
      : undefined,
    borderColor: isHovered ? 'rgba(16,185,129,0.3)' : undefined,
  };

  return (
    <div
      className="hb-bubble hb-nutrition"
      onMouseEnter={handleEnter}
      onMouseLeave={handleLeave}
      onMouseMove={handleMove}
      style={hoverStyle}
    >
      <div className="hb-title">
        {title}
        <span className="hb-badge hb-badge--improving">Improving</span>
      </div>

      <div className="hb-nutrition-icons">
        {FOODS.map((food, i) => (
          <span
            key={i}
            ref={el => iconRefs.current[i] = el}
            className="hb-food-icon"
            style={{
              left: `${food.x}%`,
              /* top shifts on hover via React state — that's fine, it's one render */
              top: isHovered ? `${food.y - 8}%` : `${food.y}%`,
              filter: isHovered ? 'drop-shadow(0 4px 8px rgba(16,185,129,0.35))' : 'none',
              transition: 'top 0.5s cubic-bezier(0.2,0,0,1), filter 0.3s ease',
              transitionDelay: `${i * 0.04}s`,
              willChange: 'transform',
            }}
          >
            {food.emoji}
          </span>
        ))}
      </div>

      <div style={{ marginTop: '0.25rem' }}>
        <div className="hb-nutrition-text" style={{ color: isHovered ? '#10b981' : 'var(--teal-dark, #006D66)' }}>
          {isHovered ? 'Supports Hemoglobin' : 'Iron Intake Improving'}
        </div>
        <div className="hb-bar-wrap">
          <div className="hb-bar-track">
            <div className="hb-bar-fill" style={{ width: isHovered ? '82%' : '65%' }} />
          </div>
          <span className="hb-bar-pct">{isHovered ? '82%' : '65%'}</span>
        </div>
      </div>
    </div>
  );
};

export default NutritionBubble;
