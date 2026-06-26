# Community Hero – Hyperlocal Problem Solver

> **AI-Powered Civic Issue Reporting Platform** built for the Hackathon

A production-ready web application that empowers citizens to report hyperlocal civic problems, automatically categorized and analyzed by **Google Gemini Vision AI**, stored in **Firebase Firestore**, displayed on an interactive **Leaflet.js** map, and tracked through to resolution.

---

## 🛠 Tech Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| Frontend    | HTML5, CSS3, JavaScript, Bootstrap 5 |
| Backend     | Python Flask + Flask-CORS         |
| Database    | Firebase Firestore (Admin SDK)    |
| AI          | Google Gemini 1.5 Flash (Vision + Text) |
| Maps        | Leaflet.js + OpenStreetMap        |
| Charts      | Chart.js                          |

---

## 📁 Project Structure

```
Community/
├── backend/
│   ├── app.py                   # Flask app entry point
│   ├── routes.py                # All API routes
│   ├── gemini_service.py        # Gemini Vision AI service
│   ├── firebase_service.py      # Firestore CRUD operations
│   ├── gamification_service.py  # User points, badges, and leaderboard
│   ├── email_agent.py           # Automated email escalation system
│   └── requirements.txt         # Python dependencies
│
├── frontend/
│   ├── index.html               # Impact Dashboard
│   ├── report.html              # Report an Issue (Image/Video)
│   ├── map.html                 # Interactive Issue Map
│   ├── dashboard.html           # All Issues (browse/filter)
│   ├── insights.html            # AI Predictive Insights
│   ├── issue_detail.html        # Issue Detail + Status Tracker
│   ├── leaderboard.html         # Gamification Leaderboard
│   ├── profile.html             # User Profile (Badges & XP)
│   ├── admin.html               # Admin Dashboard
│   ├── css/
│   │   └── style.css            # Complete design system
│   └── js/
│       └── main.js              # Shared utilities & API helpers
│
├── firebase_key.json        # Firebase service account key
├── .env                     # Environment variables
└── README.md
```

---

## ⚡ Quick Start

### 1. Prerequisites

- Python 3.9+
- Firebase project with Firestore enabled
- Google AI Studio API key (Gemini)

### 2. Set up Environment

```bash
# .env file (already created)
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Run the Flask Backend

```bash
cd backend
python app.py
```

Backend runs at: **http://localhost:5000**

### 5. Serve the Frontend

Open `frontend/index.html` directly in a browser, **OR** use a local server:

```bash
# Python built-in server (from frontend/ directory)
cd frontend
python -m http.server 8080
```

Then visit: **http://localhost:8080**

> ⚠️ The frontend makes API calls to `http://localhost:5000/api`. Both must be running.

---

## 🌐 API Endpoints

| Method | Endpoint                       | Description                    |
|--------|--------------------------------|--------------------------------|
| GET    | `/api/health`                  | Health check                   |
| POST   | `/api/issues`                  | Submit new issue (multipart)   |
| GET    | `/api/issues`                  | Get all issues                 |
| GET    | `/api/issues/<id>`             | Get single issue               |
| PATCH  | `/api/issues/<id>/status`      | Update issue status (Admin)    |
| POST   | `/api/issues/<id>/verify`      | Upvote/verify an issue         |
| GET    | `/api/dashboard`               | Dashboard statistics           |
| GET    | `/api/insights`                | AI predictive insights         |
| POST   | `/api/users/setup`             | Create/Get user profile        |
| GET    | `/api/users/<username>`        | Get specific user profile      |
| GET    | `/api/leaderboard`             | Get top users                  |

---

## 🎯 Features

### 1. Image & Video Issue Reporting
- Drag-and-drop or click-to-upload images and videos
- Interactive map location picker
- GPS "Locate Me" with reverse geocoding
- **AI-Powered Duplicate Detection**: Prevents duplicate reports within a 100-meter radius using geospatial haversine distance.

### 2. AI-Powered Categorization (Gemini Vision)
- Auto-detects issue category (12 types)
- Generates descriptive title & summary
- Estimates severity (Low / Medium / High / Critical)
- Suggests responsible government department
- Extracts relevant tags

### 3. Geo-Location & Mapping
- All issues shown as custom color-coded markers
- Click marker to see popup with details
- Filter by status or severity on the map
- Markers colored by issue status

### 4. Gamification & Leaderboard
- Users earn points for reporting (10 XP) and verifying issues (5 XP)
- Leveling system with unlocking badges (e.g., Civic Starter, Community Hero)
- Global leaderboard showcasing top community contributors
- Dedicated user profile pages to track impact

### 5. Community Verification & Automated Escalation
- One-click verify/upvote per user
- **Automated Email Agent**: Once an issue receives 5 verifications, the system automatically escalates its severity and dispatches an alert email to the reporter via a background thread.

### 6. Real-Time Status Tracking
- Status: Reported → In Progress → Resolved
- Visual stepper on issue detail page
- Admin dashboard to manage issue statuses

### 7. Impact Dashboard & AI Insights
- Total / Pending / In Progress / Resolved counts with Chart.js
- Gemini analyzes all historical data to identify recurring patterns
- Generates prioritized action recommendations and tracks hotspot areas

---

## 🔑 Environment & Firebase Setup

1. Create a Firebase project at https://console.firebase.google.com
2. Enable **Firestore Database** (Native mode)
3. Generate a **Service Account Key** → Download `firebase_key.json`
4. Place `firebase_key.json` in the project root
5. Get a **Gemini API key** from https://aistudio.google.com/
6. Add it to `.env` as `GEMINI_API_KEY=...`

---

## 🎨 Design System

- **Font**: Inter (Google Fonts)  
- **Theme**: Dark sidebar + clean white cards  
- **Colors**: Blue `#1a73e8` (primary), Green `#34a853` (accent)  
- **Responsive**: Full mobile support with collapsible sidebar  
- **Animations**: Fade-in cards, counter animations, shimmer skeletons  

---

## 📝 License

MIT License – Built for hackathon demonstration purposes.
