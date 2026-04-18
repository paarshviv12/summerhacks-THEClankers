import React from 'react';

const KEYFRAMES = `
@keyframes ecg-flow {
  from { transform: translateX(0); }
  to   { transform: translateX(-50%); }
}
`;

const makeCycle = (offset) => {
  const o = offset;
  return (
    `C${o+20},60 ${o+35},60 ${o+48},60 ` +
    `C${o+58},60 ${o+65},47 ${o+73},47 ` +
    `C${o+81},47 ${o+88},60 ${o+96},60 ` +
    `C${o+104},60 ${o+112},60 ${o+118},60 ` +
    // QRS: stretched from 30 units wide → 80 units wide
    `L${o+122},60 L${o+142},5 L${o+182},92 L${o+202},60 ` +
    `C${o+214},60 ${o+224},68 ${o+238},68 ` +
    `C${o+252},68 ${o+270},52 ${o+290},52 ` +
    `C${o+310},52 ${o+328},60 ${o+355},60 ` +
    `C${o+375},60 ${o+390},60 ${o+400},60 `
  );
};

const PATH =
  `M0,60 ` +
  [0,400,800,1200,1600,2000,2400,2800,3200,3600,4000,4400,4800,5200,5600,6000]
    .map(makeCycle).join('');

const ECGBackground = ({ duration = '10s' }) => (
  <>
    <style>{KEYFRAMES}</style>
    <div
      className="ecg-bg"
      style={{
        position: 'absolute',
        top: '60%',
        left: 0,
        width: '100%',
        height: '140px',
        transform: 'translateY(-50%)',
        pointerEvents: 'none',
        zIndex: 1,
        overflow: 'hidden',
      }}
    >
      <div style={{
        position: 'absolute', top: 0, left: 0,
        width: '160px', height: '100%', zIndex: 2,
        background: 'linear-gradient(to right, var(--bg-color, #faedcd), transparent)',
      }} />
      <div style={{
        position: 'absolute', top: 0, right: 0,
        width: '160px', height: '100%', zIndex: 2,
        background: 'linear-gradient(to left, var(--bg-color, #faedcd), transparent)',
      }} />

      <svg
        style={{
          display: 'block',
          width: '200%',
          height: '100%',
          animation: `ecg-flow ${duration} linear infinite`,
          opacity: 0.55,
        }}
        viewBox="0 0 6400 100"
        preserveAspectRatio="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <path
          d={PATH}
          fill="none"
          stroke="white"
          strokeWidth="4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  </>
);

export default ECGBackground;
