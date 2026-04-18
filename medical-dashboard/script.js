document.addEventListener('DOMContentLoaded', () => {
    // =============================================
    // ECG ANIMATED BACKGROUND
    // =============================================
    const heroSection = document.querySelector('.hero');
    if (heroSection) {
        const makeCycle = (o) => `C${o+20},60 ${o+35},60 ${o+48},60 C${o+58},60 ${o+65},47 ${o+73},47 C${o+81},47 ${o+88},60 ${o+96},60 C${o+104},60 ${o+112},60 ${o+118},60 C${o+125},60 ${o+135},5 ${o+142},5 C${o+155},5 ${o+165},92 ${o+182},92 C${o+190},92 ${o+195},60 ${o+202},60 C${o+214},60 ${o+224},68 ${o+238},68 C${o+252},68 ${o+270},52 ${o+290},52 C${o+310},52 ${o+328},60 ${o+355},60 C${o+375},60 ${o+390},60 ${o+400},60 `;
        const pathData = `M0,60 L100,60 ${makeCycle(100)} ${makeCycle(480)} L1000,60`;
        const ecgContainer = document.createElement('div');
        ecgContainer.className = 'ecg-bg';
        ecgContainer.innerHTML = `<svg viewBox="100 0 780 100" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg"><path d="${pathData}" pathLength="100" fill="none" stroke="rgba(255, 255, 255, 0.55)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
        heroSection.appendChild(ecgContainer);
    }

    // QR Drawer Toggle
    const qrToggle = document.getElementById('qrToggle');
    const qrDrawer = document.getElementById('qrDrawer');
    if (qrToggle && qrDrawer) {
        qrToggle.addEventListener('click', () => qrDrawer.classList.toggle('open'));
    }

    // =============================================
    // BUBBLE HOVER ANIMATIONS (Ported from Hero 2)
    // =============================================

    // --- 3D Tilt utility for all bubbles ---
    function initTilt(bubble) {
        const card = bubble.querySelector('.data-bubble');
        if (!card) return;
        card.style.transformStyle = 'preserve-3d';
        card.style.willChange = 'transform';

        card.addEventListener('mousemove', (e) => {
            const rect = card.getBoundingClientRect();
            const x = (e.clientX - rect.left) / rect.width - 0.5;
            const y = (e.clientY - rect.top) / rect.height - 0.5;
            card.style.transform = `scale(1.07) translateY(-10px) rotateX(${y * -8}deg) rotateY(${x * 8}deg)`;
        });

        card.addEventListener('mouseleave', () => {
            card.style.transform = 'scale(1) translateY(0) rotateX(0deg) rotateY(0deg)';
        });
    }

    // --- Hemoglobin Bubble: value oscillation on hover ---
    function initHemoglobin() {
        const wrapper = document.getElementById('bubble1');
        if (!wrapper) return;
        const card = wrapper.querySelector('.data-bubble');
        const valueEl = document.getElementById('hemoValue');
        if (!card || !valueEl) return;

        let interval = null;
        const initialVal = 10.2;
        const targetVal = 11.4;

        card.addEventListener('mouseenter', () => {
            let current = initialVal;
            let currentTarget = targetVal;
            card.classList.add('hovered');
            valueEl.style.color = '#ef4444';
            valueEl.style.transition = 'color 0.3s ease';

            clearInterval(interval);
            interval = setInterval(() => {
                current = current + (currentTarget - current) * 0.08;
                valueEl.textContent = current.toFixed(1);
                if (Math.abs(currentTarget - current) < 0.05) {
                    currentTarget = currentTarget === targetVal ? initialVal - 0.4 : targetVal;
                }
            }, 60);
        });

        card.addEventListener('mouseleave', () => {
            clearInterval(interval);
            card.classList.remove('hovered');
            valueEl.textContent = initialVal.toFixed(1);
            valueEl.style.color = '';
        });

        initTilt(wrapper);
    }

    // --- Rings Bubble: hover fills & scale/rotate ---
    function initRings() {
        const wrapper = document.getElementById('bubble2');
        if (!wrapper) return;
        const card = wrapper.querySelector('.data-bubble');
        const svg = wrapper.querySelector('.health-rings svg');
        const ring1 = wrapper.querySelector('.ring-1');
        const ring2 = wrapper.querySelector('.ring-2');
        const ring3 = wrapper.querySelector('.ring-3');
        if (!card || !svg) return;

        card.addEventListener('mouseenter', () => {
            card.classList.add('hovered');
            svg.style.transform = 'scale(1.08) rotate(8deg)';
            svg.style.transition = 'transform 0.7s cubic-bezier(0.2, 0, 0, 1)';
            if (ring1) { ring1.setAttribute('stroke-dashoffset', '40'); ring1.style.opacity = '1'; }
            if (ring2) { ring2.setAttribute('stroke-dashoffset', '25'); ring2.style.opacity = '1'; }
            if (ring3) { ring3.setAttribute('stroke-dashoffset', '10'); ring3.style.opacity = '1'; }
        });

        card.addEventListener('mouseleave', () => {
            card.classList.remove('hovered');
            svg.style.transform = 'scale(1) rotate(0deg)';
            if (ring1) { ring1.setAttribute('stroke-dashoffset', '200'); ring1.style.opacity = '0.6'; }
            if (ring2) { ring2.setAttribute('stroke-dashoffset', '150'); ring2.style.opacity = '0.6'; }
            if (ring3) { ring3.setAttribute('stroke-dashoffset', '95'); ring3.style.opacity = '0.6'; }
        });

        initTilt(wrapper);
    }

    // --- Recovery Bubble: score count-up + hover arc boost ---
    function initRecovery() {
        const wrapper = document.getElementById('bubble3');
        if (!wrapper) return;
        const card = wrapper.querySelector('.data-bubble');
        const scoreEl = document.getElementById('recoveryScore');
        const arcFill = wrapper.querySelector('.recovery-arc-fill');
        if (!card || !scoreEl || !arcFill) return;

        const R = 38;
        const CIRC = 2 * Math.PI * R;
        const score = 82;

        // Count-up animation
        function countUp() {
            const duration = 1200;
            const startTime = performance.now();
            function tick(now) {
                const elapsed = now - startTime;
                const progress = Math.min(elapsed / duration, 1);
                const eased = 1 - Math.pow(1 - progress, 3);
                scoreEl.textContent = Math.round(eased * score);
                arcFill.setAttribute('stroke-dashoffset', CIRC * (1 - (eased * score / 100)));
                if (progress < 1) requestAnimationFrame(tick);
            }
            requestAnimationFrame(tick);
        }

        // Hover: boost arc by 5%
        card.addEventListener('mouseenter', () => {
            card.classList.add('hovered');
            const hoverPct = Math.min((score + 5) / 100, 1);
            arcFill.setAttribute('stroke-dashoffset', CIRC * (1 - hoverPct));
        });

        card.addEventListener('mouseleave', () => {
            card.classList.remove('hovered');
            arcFill.setAttribute('stroke-dashoffset', CIRC * (1 - score / 100));
        });

        initTilt(wrapper);
        return countUp;
    }

    // --- AI Insight Bubble: hover reveal ---
    function initInsight() {
        const wrapper = document.getElementById('bubble4');
        if (!wrapper) return;
        const card = wrapper.querySelector('.data-bubble');
        if (!card) return;

        card.addEventListener('mouseenter', () => {
            card.classList.add('hovered');
        });
        card.addEventListener('mouseleave', () => {
            card.classList.remove('hovered');
        });

        initTilt(wrapper);
    }

    // =============================================
    // SCROLL-TRIGGERED VISIBILITY
    // =============================================
    const bubbles = document.querySelectorAll('.data-bubble-wrapper');
    let bubblesActivated = false;

    // Init all hover animations
    initHemoglobin();
    initRings();
    const triggerRecoveryCountUp = initRecovery();
    initInsight();

    // Activate ring fills on first scroll-in
    function animateRingsOnScroll() {
        const ring1 = document.querySelector('.ring-1');
        const ring2 = document.querySelector('.ring-2');
        const ring3 = document.querySelector('.ring-3');
        if (ring1) { ring1.setAttribute('stroke-dashoffset', '72'); ring1.style.opacity = '1'; }
        if (ring2) { ring2.setAttribute('stroke-dashoffset', '45'); ring2.style.opacity = '1'; }
        if (ring3) { ring3.setAttribute('stroke-dashoffset', '22'); ring3.style.opacity = '1'; }
    }

    // IntersectionObserver
    const bubblesZone = document.getElementById('bubblesZone');
    if (bubblesZone && bubbles.length > 0) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting && entry.intersectionRatio > 0.1) {
                    if (!bubblesActivated) {
                        bubblesActivated = true;
                        bubbles.forEach(b => b.classList.add('visible'));
                        setTimeout(() => {
                            if (triggerRecoveryCountUp) triggerRecoveryCountUp();
                            animateRingsOnScroll();
                        }, 400);
                    }
                } else {
                    if (bubblesActivated) {
                        bubblesActivated = false;
                        bubbles.forEach(b => b.classList.remove('visible'));
                    }
                }
            });
        }, {
            threshold: [0, 0.1, 0.3],
            rootMargin: '0px 0px -5% 0px'
        });

        observer.observe(bubblesZone);
    }
});
