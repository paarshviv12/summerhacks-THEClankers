# 🏥 SAMPLE — Medical Dashboard

> A modern, animated medical health dashboard built for SummerHacks. Designed to visualize personal health data through a clean, interactive UI with real-time-style metrics, telehealth features, and AI-driven wellness insights.

---

## 📸 Overview

SAMPLE is a front-end medical dashboard concept featuring:

- A **hero section** with a curved SVG branding arc and animated marquee ribbons
- **Live health data bubbles** — Hemoglobin waveform, Daily Goals rings, Recovery Score arc, and an AI Insight card
- A **sticky scroll section** showcasing four core platform features
- A **3D clay doctor illustration** as a visual anchor
- A **bottom QR drawer** for quick app access
- A fully responsive **footer** with branding and links

---

## 🗂️ Project Structure

```
SummerHacks/
└── medical-dashboard/
    ├── index.html          # Main dashboard page (entry point)
    ├── styles.css          # Global styles, animations, layout
    ├── script.js           # Dashboard interactivity & scroll animations
    ├── clay-doctor.png     # 3D doctor illustration asset
    │
    ├── hero/               # Standalone hero section prototype
    │   ├── hero.html
    │   ├── hero.css
    │   └── hero.js
    │
    ├── scroller/           # Standalone sticky scroll section prototype
    │   ├── scrolling.html
    │   ├── scrolling.css
    │   └── scrolling.js
    │
    ├── hero-app/           # React version of the hero (experimental)
    ├── HeroReact/          # Additional React hero experiments
    ├── ECGBackground.jsx   # ECG animated background React component
    │
    ├── begstafont/         # Custom font assets
    ├── cursivefont/
    └── micklefont/
```

---

## ✨ Features

### 🫀 Health Data Bubbles
| Bubble | Description |
|--------|-------------|
| **Hemoglobin** | Animated SVG waveform with Low/Normal status badge |
| **Daily Goals** | Three concentric activity rings (Active, Sleep, Recovery) |
| **Recovery Score** | Arc gauge with HRV, stress, and sleep sub-metrics |
| **AI Insight** | Flags issues like iron deficiency with actionable recommendations |

### 📜 Sticky Scroll Cards
Four feature cards that animate in as you scroll:
1. **Vital Stats Tracking** — Heart rate, BP, SpO2 monitoring
2. **Medication Reminders** — Smart dose scheduling & drug interaction checks
3. **Telehealth Connect** — Encrypted virtual consultations with live vitals sharing
4. **Wellness Insights** — AI-driven proactive health coaching

### 🎨 Design Details
- Teal/dark color palette with glassmorphic card surfaces
- CSS marquee ribbons (forward + reverse) for ambient branding
- Curved SVG text arc ("you FIRST") in the hero
- Google Fonts: **Inter** + **Dancing Script**
- Scroll-triggered entrance animations via `IntersectionObserver`
- Bottom slide-up QR drawer for app onboarding

---

## 🚀 Getting Started

This is a static HTML/CSS/JS project — no build step required.

**Option 1 — Open directly:**
```bash
open medical-dashboard/index.html
```

**Option 2 — Serve locally (recommended for fonts/assets):**
```bash
# Using Python
python3 -m http.server 8080 --directory medical-dashboard

# Or using Node's http-server
npx http-server medical-dashboard -p 8080
```
Then visit `http://localhost:8080` in your browser.

---

## 🧪 Standalone Prototypes

Individual sections were prototyped separately before integration:

| Prototype | Path | Purpose |
|-----------|------|---------|
| Hero Section | `hero/hero.html` | Animated word-reveal hero |
| Sticky Scroller | `scroller/scrolling.html` | Dynamic scroll-stacking cards |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Structure | HTML5 |
| Styling | Vanilla CSS (animations, custom properties) |
| Logic | Vanilla JavaScript (IntersectionObserver, SVG animation) |
| Fonts | Google Fonts (Inter, Dancing Script) |
| Icons/SVG | Inline SVG |
| React (exp.) | JSX components (`ECGBackground.jsx`, `hero-app/`) |

---

## 👥 Team

**THEClankers** — SummerHacks 2026

---

## 📄 License

This project was created for a hackathon and is intended for demonstration purposes.
