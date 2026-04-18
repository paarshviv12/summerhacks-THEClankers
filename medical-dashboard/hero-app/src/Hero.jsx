import React, { useRef } from 'react';
// import Button from '../common/Button'; // Not available in this project structure
import HemoglobinBubble from './bubbles/HemoglobinBubble';
import RingsBubble from './bubbles/RingsBubble';
import InsightBubble from './bubbles/InsightBubble';
import VitalsPulseBubble from './bubbles/VitalsPulseBubble';
import NutritionBubble from './bubbles/NutritionBubble';
import RecoveryBubble from './bubbles/RecoveryBubble';
import doctorImg from './assets/clay-doctor.png';
import './Hero.css';

const Hero = () => {
  const heroRef = useRef(null);
  const doctorRef = useRef(null);

  const handleHeroMouseMove = (e) => {
    if (!heroRef.current || !doctorRef.current) return;
    if (e.target.closest('.data-bubble')) return;
    const { clientX, clientY } = e;
    const { innerWidth, innerHeight } = window;
    const xPos = (clientX / innerWidth - 0.5) * 20;
    const yPos = (clientY / innerHeight - 0.5) * 20;
    doctorRef.current.style.transform = `translate3d(${xPos}px, ${yPos}px, 0) rotateY(${xPos * 0.5}deg) rotateX(${-yPos * 0.3}deg)`;
  };

  return (
    <section className="hero" ref={heroRef} onMouseMove={handleHeroMouseMove}>
      <div className="hero-content">
        <div className="hero-eyebrow">AI-Powered Health Intelligence</div>
        <h1 className="cursive-font">
          Understand Your Health,&nbsp;<br />
          <span>Instantly.</span>
        </h1>
        <p>
          Upload your lab reports or X-rays. Get clear explanations,
          dietary advice, and know exactly what your next steps should be.
          No medical jargon — just answers.
        </p>
        <div className="hero-buttons">
          <a href="#download" className="app-btn"><span className="app-btn-text">Download Now</span><span className="app-btn-line"></span></a>
          <a href="#how-it-works" className="app-btn btn-ghost"><span className="app-btn-text">How it Works</span><span className="app-btn-line"></span></a>
        </div>
      </div>

      <div className="hero-image">
        <div className="blob-1" />

        <img
          ref={doctorRef}
          src={doctorImg}
          alt="Friendly 3D Doctor"
          className="hero-img-el"
        />

        {/* Bubble 1 — Hemoglobin (top right) */}
        <div className="data-bubble-wrapper bubble-pos-1">
          <HemoglobinBubble
            title="Hemoglobin"
            initialValue={10.2}
            targetValue={11.4}
            unit="g/dL"
            statusLabel="Low"
            statusClass="status-low"
          />
        </div>

        {/* Bubble 2 — Health Rings (bottom left) */}
        <div className="data-bubble-wrapper bubble-pos-2">
          <RingsBubble
            title="Daily Goals"
            rings={[
              { label: 'Act', color: '#ef4444', radius: 50, dashArray: 314, defaultOffset: 120, hoverOffset: 60, delay: '0s' },
              { label: 'Slp', color: '#10b981', radius: 36, dashArray: 226, defaultOffset: 90, hoverOffset: 40, delay: '0.1s' },
              { label: 'Rec', color: '#3b82f6', radius: 22, dashArray: 138, defaultOffset: 50, hoverOffset: 20, delay: '0.2s' },
            ]}
          />
        </div>

        {/* Bubble 3 — AI Insight (bottom right) */}
        <div className="data-bubble-wrapper bubble-pos-3">
          <InsightBubble
            title="AI Insight"
            statusLabel="Monitor"
            insightText="Mild Iron Deficiency Detected"
            extraInsights={[
              '→ Consider iron-rich foods',
              '→ Schedule follow-up in 4 wks',
            ]}
          />
        </div>

        {/* Bubble 4 — Vitals Pulse (far right, mid) */}
        <div className="data-bubble-wrapper bubble-pos-4">
          <VitalsPulseBubble title="Heart Rate" initialBpm={78} />
        </div>

        {/* Bubble 5 — Nutrition (left, higher) */}
        <div className="data-bubble-wrapper bubble-pos-5">
          <NutritionBubble title="Nutrition Impact" />
        </div>

        {/* Bubble 6 — Recovery (bottom center) */}
        <div className="data-bubble-wrapper bubble-pos-6">
          <RecoveryBubble title="Recovery Score" score={82} />
        </div>
      </div>
    </section>
  );
};

export default Hero;
