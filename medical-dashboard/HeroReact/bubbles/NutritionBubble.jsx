import React, { useState, useEffect, useRef } from 'react';

const FOODS = [
  { emoji: '🥦', label: 'Iron', x: 20, y: 38 },
  { emoji: '🫐', label: 'Vit C', x: 55, y: 28 },
  { emoji: '🥩', label: 'Protein', x: 90, y: 38 },
  { emoji: '🥑', label: 'Healthy Fats', x: 38, y: 55 },
  { emoji: '🫘', label: 'Fiber', x: 73, y: 55 },
];

const NutritionBubble = ({
  title = "Nutrition Impact",
}) => {
  const [isHovered, setIsHovered] = useState(false);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const [floatPhase, setFloatPhase] = useState(0);
  const animRef = useRef(null);

  useEffect(() => {
    let t = 0;
    const tick = () => {
      t += 0.025;
      setFloatPhase(t);
      animRef.current = requestAnimationFrame(tick);
    };
    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current);
  }, []);

  const handleMove = (e) => {
    e.stopPropagation();
    const rect = e.currentTarget.getBoundingClientRect();
    setTilt({
      x: ((e.clientY - rect.top) / rect.height - 0.5) * 8,
      y: ((e.clientX - rect.left) / rect.width - 0.5) * 8,
    });
  };

  const bubbleStyle = {
    transform: isHovered
      ? `scale(1.07) translateY(-10px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`
      : 'scale(1) translateY(0px) rotateX(0deg) rotateY(0deg)',
    boxShadow: isHovered
      ? '0 28px 64px rgba(16,185,129,0.18), 0 12px 28px rgba(0,0,0,0.10)'
      : '0 8px 20px rgba(0,0,0,0.05)',
    borderColor: isHovered ? 'rgba(16,185,129,0.3)' : undefined,
    transition: 'transform 0.28s cubic-bezier(0.2,0,0,1), box-shadow 0.28s cubic-bezier(0.2,0,0,1), border-color 0.28s ease',
    transformStyle: 'preserve-3d',
    willChange: 'transform',
  };

  return (
    <div
      className={`data-bubble nutrition-bubble${isHovered ? ' hovered' : ''}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => { setIsHovered(false); setTilt({ x: 0, y: 0 }); }}
      onMouseMove={handleMove}
      style={bubbleStyle}
    >
      <div className="bubble-title">
        {title}
        <span className="status-badge" style={{ background: 'rgba(16,185,129,0.12)', color: '#10b981' }}>
          Improving
        </span>
      </div>

      {/* Food icons floating area */}
      <div className="nutrition-icons-area">
        {FOODS.map((food, i) => {
          const floatY = Math.sin(floatPhase + i * 1.2) * (isHovered ? 5 : 3);
          const floatX = Math.cos(floatPhase * 0.7 + i * 0.9) * (isHovered ? 3 : 1.5);
          return (
            <span
              key={i}
              className="food-icon"
              style={{
                left: `${food.x}%`,
                top: isHovered ? `${food.y - 8}%` : `${food.y}%`,
                transform: `translate(${floatX}px, ${floatY}px) scale(${isHovered ? 1.15 : 1})`,
                filter: isHovered ? 'drop-shadow(0 4px 8px rgba(16,185,129,0.35))' : 'none',
                transition: 'top 0.5s cubic-bezier(0.2,0,0,1), transform 0.3s ease, filter 0.3s ease',
                transitionDelay: `${i * 0.04}s`,
              }}
            >
              {food.emoji}
            </span>
          );
        })}
      </div>

      {/* Status text */}
      <div className="nutrition-status">
        <div className="nutrition-text-main" style={{
          color: isHovered ? '#10b981' : 'var(--teal-dark)',
          transition: 'color 0.3s ease',
        }}>
          {isHovered ? 'Supports Hemoglobin' : 'Iron Intake Improving'}
        </div>
        <div className="nutrition-bar-wrap">
          <div className="nutrition-bar-track">
            <div
              className="nutrition-bar-fill"
              style={{ width: isHovered ? '82%' : '65%', transition: 'width 0.7s cubic-bezier(0.4,0,0.2,1)' }}
            />
          </div>
          <span className="nutrition-bar-pct">{isHovered ? '82%' : '65%'}</span>
        </div>
      </div>
    </div>
  );
};

export default NutritionBubble;
