# 🅿 ParkFinder — Smart Parking Lot Finder

A full-stack web application for discovering and booking parking spaces using Flask, SQLite, and Leaflet.js.

---

## 📸 Screenshots

### 🏠 Home Page

![Home Page](screenshots/home-page.png)

---

### 🗺️ Map View

![Map View](screenshots/map-view.png)

---

### 🚗 Parking Details

![Parking Details](screenshots/parking-details.png)

---

### ⚙️ Admin Dashboard

![Admin Dashboard](screenshots/admin-dashboard.png)

---

## 📁 Project Structure

```
Parking-Lot-Finder
├── app.py
├── requirements.txt
├── README.md
├── static/
├── templates/
├── screenshots/
└── parkfinder.db
```

---

## 🚀 Setup Instructions

### Step 1: Install Python (3.8+)
Ensure Python is installed: `python --version`

### Step 2: Create virtual environment
```bash
cd parkfinder
python -m venv venv

# Activate:
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### Step 3: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run the application
```bash
python app.py
```

### Step 5: Open in browser
Navigate to: **http://localhost:5000**

---

## 🔐 Default Credentials

| Role  | Email                   | Password  |
|-------|-------------------------|-----------|
| Admin | admin@parkfinder.com    | admin123  |
| User  | (register yourself)     | —         |

---

## ✨ Features

### User Features
- Browse all parking locations with cards
- Live search and filter (available/full)
- View detailed parking page with image carousel
- Interactive map with all parking markers
- Book parking with date/time picker + live price calculator
- View and cancel bookings

### Admin Features
- Dashboard with stats (users, bookings, revenue)
- Add/Edit/Delete parking locations
- Upload multiple images per parking
- Interactive map picker for coordinates
- Amenities checkboxes
- View all recent bookings

### Map Features
- All parkings as custom markers (green=available, red=full)
- Detect user's location
- Click marker → popup with details + navigate button
- Turn-by-turn navigation via OSRM
- Search any location via Nominatim geocoder

### Security
- Passwords hashed with Werkzeug (PBKDF2-SHA256)
- Role-based access control (admin/user)
- Admin routes protected with decorator
- SQL injection prevention via parameterized queries
- File upload validation (type + size)
- Session-based authentication

---

## 🌐 Tech Stack

| Layer      | Technology                    |
|------------|-------------------------------|
| Backend    | Python Flask 3.0              |
| Database   | SQLite (WAL mode)             |
| Auth       | Session + Werkzeug hashing    |
| Frontend   | HTML5, CSS3, Vanilla JS       |
| Maps       | Leaflet.js + OpenStreetMap    |
| Routing    | Leaflet Routing Machine + OSRM|
| Geocoding  | Nominatim API                 |
| Fonts      | Playfair Display + DM Sans    |
| Images     | Werkzeug file upload          |

---

## 📝 Database Schema

```sql
users          — id, name, email, password, role, created
parking        — id, name, address, total_slots, available_slots, lat, lng, price, description, amenities
parking_images — id, parking_id, filename, is_primary
bookings       — id, user_id, parking_id, start_time, end_time, total_price, status, created
```

---

## 🛠 Customisation

- **Sample data**: Edit the `sample` list in `init_db()` inside `app.py`
- **Admin password**: Change in `init_db()` or reset via DB browser
- **City center**: Change default map coordinates in `initMap()` in `main.js`
- **Currency**: Replace `₹` with your currency symbol in templates

---

## 📱 Responsive Design

The UI is fully responsive:
- Desktop: Multi-column card grid, split booking layout
- Tablet: 2-column grid
- Mobile: Single column, hamburger menu, stacked forms
