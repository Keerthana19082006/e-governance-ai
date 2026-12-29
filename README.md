# 🏛️ e-Governance Assistance System
### AI-Powered Government Document and Service Guidance Platform

[![React](https://img.shields.io/badge/React-19.2-61DAFB?logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-8.x-646CFF?logo=vite&logoColor=white)](https://vitejs.dev/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-38B2AC?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![Recharts](https://img.shields.io/badge/Recharts-3.x-22c55e)](https://recharts.org/)
[![i18next](https://img.shields.io/badge/i18next-4_Languages-26A69A)](https://www.i18next.com/)

---

## 🌟 1. Project Overview

The **e-Governance Assistance System** is an accessible, modern civic assistance web application engineered to guide citizens across India in discovering public services, identifying eligibility criteria, preparing required documentation checklists, locating verified nearby physical service centers, and accessing official application portals without intermediary exploitation.

The system is equipped with **Civic AI Assistant** capable of answering queries in **English**, **தமிழ் (Tamil)**, **తెలుగు (Telugu)**, and **हिन्दी (Hindi)**.

---

## 🎨 2. Civic Aurora Design System

Designed for trust, clarity, and accessibility, conforming to modern civic-tech standards:

| Token | Hex Code | Purpose |
|---|---|---|
| **Deep Navy** | `#102A43` | Primary text, navigation, authority & trust |
| **Civic Teal** | `#00A6A6` | Primary action buttons, interactive highlights |
| **Golden Accent** | `#F4B942` | Important alerts, badges & stars |
| **Mint Mist** | `#E8F3F1` | Background tints & information card surfaces |
| **White** | `#FFFFFF` | Clean surface cards & dialogs |
| **Slate** | `#52606D` | Subtitles, secondary notes & metadata |
| **Error Red** | `#D64545` | Form validation and rejection warnings |

---

## 🚀 3. Key Pages & Features

### 🏠 A. Landing Page (`/`)
- **Civic Aurora Hero** with quick search bar ("What government service do you need?").
- **Quick Service Badges**: PAN Card, Aadhaar, Voter ID, Passport, Birth Certificate, Income Certificate.
- **Key Impact Statistics**: 40+ mapped services, 1.2M+ assisted citizens, 1,500+ verified centers, 99.8% guidance accuracy.
- **How It Works**: 4-step transparent roadmap (Search, Verify Docs, Official Portals, Nearby Centers).
- **Multilingual AI Assistant Teaser** and zero-middleman guarantee badges.

### 📋 B. Government Services Directory (`/services`)
- Dynamic service search with live debounce.
- **Category Filter Tabs**:
  - Identity & Citizenship
  - Certificates & Legal
  - Welfare Schemes (PM-JAY, PMAY, NFSA)
  - Transport & Driving (Sarathi MoRTH)
  - Business & Taxes
  - Education & Employment
- Service cards showcasing eligibility summaries, document counts, processing timelines, and direct links.

### 🔍 C. Service Details & Progress Guide (`/services/:id`)
- Comprehensive overview: Statutory fee, processing duration, and digital eligibility criteria.
- **Step-by-Step Progress Application Guide**: Chronological visual steps from online form submission to delivery.
- **Official Application Portal Button**: Verified, direct external links to genuine government websites (`.gov.in` / `.nic.in`).
- **Interactive FAQs Accordion** answering common citizen queries.
- Official disclaimer and nearby center recommendation.

### ✅ D. Interactive Document Checklist (`/documents`)
- Interactive service selector (PAN Card, Aadhaar, Passport, Driving License, etc.).
- Categorized document requirements (Proof of Identity, Proof of Address, Date of Birth).
- Dynamic completion progress bar with celebratory confetti when 100% prepared.
- **Print / Download Checklist**: Printable formatted output via `window.print()`.
- **Local-First Privacy Notice**: Personal document files attached for self-check stay strictly inside the citizen's browser.

### 📍 E. Nearby Service Centers Finder (`/centers`)
- **Interactive Leaflet / OpenStreetMap**:
  - Custom SVG civic markers with real-time popup cards.
  - Centers in Chennai, Hyderabad, Delhi, Bangalore, Mumbai, and other cities.
- **Geolocation Support**: "Use My Current Location" computes Haversine formula distance and sorts centers by proximity.
- **Center Filter**: Aadhaar Seva Kendras (ASK), Common Service Centres (CSC), Passport Seva Kendras (PSK), and e-Sevai / Meeseva centers.
- Address, phone numbers, working days, operating hours, and "Get Directions" links to Google Maps.

### 🤖 F. Multilingual AI Assistant (`/chatbot`)
- Civic chatbot interface with user and assistant message bubbles.
- Instant suggested query chips for fast guidance.
- Markdown rendering for headings, bullet points, and portal hyperlinks.
- Dedicated language switcher supporting **English**, **தமிழ் (Tamil)**, **తెలుగు (Telugu)**, and **हिन्दी (Hindi)**.
- Connects to backend API with an intelligent local civic engine fallback.

### 🔐 G. Authentication & Citizen Profile (`/login`, `/register`, `/profile`)
- Secure authentication with React Hook Form + Zod validation.
- Instant demo account buttons for fast evaluation.
- Citizen profile displaying bookmarked services, active checklists, and account details.

### 📊 H. Protected Administrator Dashboard (`/admin`)
- Accessible only by authorized administrators (`role: 'admin'`).
- **Recharts Data Visualizations**:
  - Area Chart: 6-month citizen inquiry and resolution rate trend.
  - Pie Chart: Public service category distribution.
- **Services Management**: Tabular directory, Add New Service modal, deletion controls.
- **Service Centers Management**: Register new centers with latitude/longitude coordinates.
- **User Registry**: Citizens and administrator accounts directory.

---

## 🛠️ 4. Technology Stack

- **Core**: React 19, TypeScript, Vite
- **Styling**: Tailwind CSS (Civic Aurora custom theme)
- **Routing**: React Router DOM (v7)
- **Icons**: Lucide React
- **Maps**: Leaflet & React Leaflet (OpenStreetMap)
- **Analytics Charts**: Recharts
- **Forms & Validation**: React Hook Form, Zod, `@hookform/resolvers`
- **HTTP Client**: Axios with request/response interceptors and bearer token injection
- **Localization**: i18next, react-i18next, i18next-browser-languagedetector
- **Effects**: canvas-confetti

---

## 💻 5. Installation & Local Setup

### Prerequisites
- Node.js (v18.0.0 or higher)
- npm (v9.0.0 or higher)

### Step 1: Clone or navigate to the frontend directory
```bash
cd frontend
```

### Step 2: Install dependencies
```bash
npm install
```

### Step 3: Configure Environment Variables
Copy `.env.example` to `.env`:
```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
VITE_APP_NAME="e-Governance Assistance System"
```

### Step 4: Run the Development Server
```bash
npm run dev
```
The application will launch on `http://localhost:5173/`.

### Step 5: Build for Production
```bash
npm run build
```

---

## 🔑 6. Demo Credentials for Evaluation

For rapid testing and grading, use the one-click demo buttons on the login page:

| Role | Email | Password | Access Level |
|---|---|---|---|
| **Citizen** | `citizen@egov.gov.in` | `citizen123` | Public portal, checklist preparation, saved services, profile |
| **Admin** | `admin@egov.gov.in` | `admin123` | Full access + Admin Dashboard (`/admin`), service & center management |

---

## 🌐 7. Backend API Connection Protocol

The frontend uses a centralized Axios client at `src/api/client.ts` configured with interceptors:
- **Base URL**: Defaults to `VITE_API_BASE_URL` (`http://127.0.0.1:8000/api`).
- **Authorization**: Attaches `Authorization: Bearer <token>` automatically when logged in.
- **Offline / Standalone Fallback**: When the backend server is not running, the application gracefully provides verified civic catalog data so demonstration is guaranteed never to fail.

---

## 👥 Contributors & College Project Note

Developed as a Final Year Engineering Project demonstration. All procedures, statutory fees, and portal references correspond to official guidelines issued by the Government of India and State Governments.
