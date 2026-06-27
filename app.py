"""
ParkFinder - Smart Parking Lot Finder
Full-stack Flask application with SQLite, Leaflet.js, and session auth
"""

import os
import uuid
import base64
from datetime import datetime, timedelta
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, abort)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3

# ─────────────────────────────────────────────
# App Configuration
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "parkfinder-super-secret-key-2024")

BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
DATABASE       = os.path.join(BASE_DIR, "parkfinder.db")
UPLOAD_FOLDER  = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXT    = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_FILE_SIZE  = 5 * 1024 * 1024   # 5 MB

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ─────────────────────────────────────────────
# Database Helpers
# ─────────────────────────────────────────────
def get_db():
    """Return a database connection with Row factory."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create all tables and seed an admin user."""
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT    NOT NULL,
                email    TEXT    NOT NULL UNIQUE,
                password TEXT    NOT NULL,
                role     TEXT    NOT NULL DEFAULT 'user',
                created  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS parking (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                name             TEXT    NOT NULL,
                address          TEXT,
                total_slots      INTEGER NOT NULL DEFAULT 0,
                available_slots  INTEGER NOT NULL DEFAULT 0,
                latitude         REAL    NOT NULL,
                longitude        REAL    NOT NULL,
                price_per_hour   REAL    NOT NULL DEFAULT 0,
                description      TEXT,
                amenities        TEXT,
                created          TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS parking_images (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                parking_id INTEGER NOT NULL REFERENCES parking(id) ON DELETE CASCADE,
                filename   TEXT    NOT NULL,
                is_primary  INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id),
                parking_id  INTEGER NOT NULL REFERENCES parking(id),
                start_time  TEXT    NOT NULL,
                end_time    TEXT    NOT NULL,
                total_price REAL    NOT NULL DEFAULT 0,
                status      TEXT    NOT NULL DEFAULT 'active',
                created     TEXT    DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_bookings_user    ON bookings(user_id);
            CREATE INDEX IF NOT EXISTS idx_bookings_parking ON bookings(parking_id);
            CREATE INDEX IF NOT EXISTS idx_images_parking   ON parking_images(parking_id);
        """)

        # Seed admin if not present
        existing = db.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
        if not existing:
            db.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
                ("Admin", "admin@parkfinder.com",
                 generate_password_hash("admin123"), "admin")
            )
            db.commit()

        # Seed sample parking data
        count = db.execute("SELECT COUNT(*) FROM parking").fetchone()[0]
        if count == 0:
            sample = [
                ("Central Park Garage",    "123 Main St",      50, 50, 13.0827, 80.2707, 40.0,  "Multi-level covered parking in the heart of the city.", "CCTV,24/7,EV Charging"),
                ("Marina Bay Parking",     "456 Harbor Rd",    30, 20, 13.0569, 80.2425, 30.0,  "Seaside parking with stunning views.",                  "CCTV,Valet,Handicap"),
                ("Tech Hub Parking",       "789 Silicon Ave",  80, 65, 13.0100, 80.2600, 25.0,  "Modern parking near the tech park.",                    "24/7,EV Charging,Bikes"),
                ("Old Town Parking",       "321 Heritage St",  20, 5,  13.0500, 80.2800, 20.0,  "Convenient parking in the historic district.",          "CCTV"),
                ("Airport Express Park",   "Airport Rd",      120,100, 13.0035, 80.1807, 60.0,  "Long-term and short-term airport parking.",             "24/7,Shuttle,CCTV"),
                ("Green Valley Lot",       "Green Valley",     40, 40, 13.0700, 80.2200, 15.0,  "Open-air parking in a calm locality.",                  "CCTV,Bikes"),
            ]
            db.executemany(
                "INSERT INTO parking (name,address,total_slots,available_slots,"
                "latitude,longitude,price_per_hour,description,amenities) VALUES (?,?,?,?,?,?,?,?,?)",
                sample
            )
            db.commit()


# ─────────────────────────────────────────────
# Auth Decorators
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            abort(403)
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def save_image(file):
    """Save uploaded image and return filename."""
    if file and allowed_file(file.filename):
        ext      = file.filename.rsplit(".", 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(UPLOAD_FOLDER, filename))
        return filename
    return None


# ─────────────────────────────────────────────
# Context Processor
# ─────────────────────────────────────────────
@app.context_processor
def inject_globals():
    return {
        "current_user": {
            "id":   session.get("user_id"),
            "name": session.get("name"),
            "role": session.get("role"),
        } if "user_id" in session else None
    }


# ─────────────────────────────────────────────
# Auth Routes
# ─────────────────────────────────────────────
@app.route("/")
def index():
    return redirect(url_for("home"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))
    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not email or not password:
            flash("All fields are required.", "danger")
            return render_template("login.html")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"]    = user["name"]
            session["role"]    = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("admin_dashboard") if user["role"] == "admin" else url_for("home"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("home"))
    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")
        if not all([name, email, password, confirm]):
            flash("All fields are required.", "danger")
            return render_template("signup.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("signup.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("signup.html")
        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO users (name,email,password) VALUES (?,?,?)",
                    (name, email, generate_password_hash(password))
                )
                db.commit()
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.", "danger")
    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


# ─────────────────────────────────────────────
# User Routes
# ─────────────────────────────────────────────
@app.route("/home")
def home():
    q      = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    with get_db() as db:
        query  = "SELECT * FROM parking WHERE 1=1"
        params = []
        if q:
            query  += " AND (name LIKE ? OR address LIKE ?)"
            params += [f"%{q}%", f"%{q}%"]
        if status == "available":
            query += " AND available_slots > 0"
        elif status == "full":
            query += " AND available_slots = 0"
        parkings = db.execute(query + " ORDER BY name", params).fetchall()
        # Attach primary image
        result = []
        for p in parkings:
            img = db.execute(
                "SELECT filename FROM parking_images WHERE parking_id=? ORDER BY is_primary DESC LIMIT 1",
                (p["id"],)
            ).fetchone()
            result.append({"parking": p, "image": img["filename"] if img else None})
    return render_template("home.html", parkings=result, q=q, status=status)


@app.route("/parking/<int:pid>")
def parking_detail(pid):
    with get_db() as db:
        p = db.execute("SELECT * FROM parking WHERE id=?", (pid,)).fetchone()
        if not p:
            abort(404)
        images   = db.execute("SELECT * FROM parking_images WHERE parking_id=? ORDER BY is_primary DESC", (pid,)).fetchall()
        reviews  = db.execute(
            "SELECT b.*, u.name FROM bookings b JOIN users u ON b.user_id=u.id "
            "WHERE b.parking_id=? AND b.status='active' ORDER BY b.created DESC LIMIT 5", (pid,)
        ).fetchall()
    amenities = p["amenities"].split(",") if p["amenities"] else []
    return render_template("parking_detail.html", parking=p, images=images, amenities=amenities, reviews=reviews)


@app.route("/book/<int:pid>", methods=["GET", "POST"])
@login_required
def book(pid):
    with get_db() as db:
        p = db.execute("SELECT * FROM parking WHERE id=?", (pid,)).fetchone()
        if not p:
            abort(404)
        if request.method == "POST":
            start_str = request.form.get("start_time", "")
            end_str   = request.form.get("end_time", "")
            if not start_str or not end_str:
                flash("Please select start and end times.", "danger")
                return render_template("book.html", parking=p)
            try:
                start = datetime.fromisoformat(start_str)
                end   = datetime.fromisoformat(end_str)
            except ValueError:
                flash("Invalid date/time format.", "danger")
                return render_template("book.html", parking=p)
            if end <= start:
                flash("End time must be after start time.", "danger")
                return render_template("book.html", parking=p)
            if start < datetime.now():
                flash("Start time cannot be in the past.", "danger")
                return render_template("book.html", parking=p)

            # Re-fetch under lock
            p2 = db.execute("SELECT * FROM parking WHERE id=?", (pid,)).fetchone()
            if p2["available_slots"] < 1:
                flash("Sorry, this parking lot is now full.", "danger")
                return redirect(url_for("parking_detail", pid=pid))

            hours       = max(1, (end - start).seconds // 3600 + (end - start).days * 24)
            total_price = round(hours * p2["price_per_hour"], 2)

            db.execute(
                "INSERT INTO bookings (user_id,parking_id,start_time,end_time,total_price) VALUES (?,?,?,?,?)",
                (session["user_id"], pid, start_str, end_str, total_price)
            )
            db.execute("UPDATE parking SET available_slots = available_slots - 1 WHERE id=?", (pid,))
            db.commit()
            flash(f"Booking confirmed! Total: ₹{total_price:.2f}", "success")
            return redirect(url_for("my_bookings"))
    return render_template("book.html", parking=p)


@app.route("/my-bookings")
@login_required
def my_bookings():
    with get_db() as db:
        bkgs = db.execute(
            "SELECT b.*, p.name AS parking_name, p.address, p.price_per_hour "
            "FROM bookings b JOIN parking p ON b.parking_id=p.id "
            "WHERE b.user_id=? ORDER BY b.created DESC",
            (session["user_id"],)
        ).fetchall()
    return render_template("my_bookings.html", bookings=bkgs)


@app.route("/cancel-booking/<int:bid>", methods=["POST"])
@login_required
def cancel_booking(bid):
    with get_db() as db:
        b = db.execute("SELECT * FROM bookings WHERE id=? AND user_id=?",
                       (bid, session["user_id"])).fetchone()
        if b and b["status"] == "active":
            db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (bid,))
            db.execute("UPDATE parking SET available_slots = available_slots + 1 WHERE id=?",
                       (b["parking_id"],))
            db.commit()
            flash("Booking cancelled.", "info")
        else:
            flash("Booking not found or already cancelled.", "danger")
    return redirect(url_for("my_bookings"))


@app.route("/map")
def map_view():
    with get_db() as db:
        rows = db.execute("SELECT * FROM parking").fetchall()
    # Convert to plain dicts for JSON serialization in template
    parkings = [dict(r) for r in rows]
    return render_template("map.html", parkings=parkings)


# ─────────────────────────────────────────────
# Admin Routes
# ─────────────────────────────────────────────
@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as db:
        total_users    = db.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0]
        total_parkings = db.execute("SELECT COUNT(*) FROM parking").fetchone()[0]
        total_bookings = db.execute("SELECT COUNT(*) FROM bookings WHERE status='active'").fetchone()[0]
        revenue        = db.execute("SELECT COALESCE(SUM(total_price),0) FROM bookings WHERE status='active'").fetchone()[0]
        recent_books   = db.execute(
            "SELECT b.*, u.name AS user_name, p.name AS parking_name "
            "FROM bookings b JOIN users u ON b.user_id=u.id JOIN parking p ON b.parking_id=p.id "
            "ORDER BY b.created DESC LIMIT 10"
        ).fetchall()
        parkings       = db.execute("SELECT * FROM parking ORDER BY name").fetchall()
    return render_template("admin.html",
                           total_users=total_users, total_parkings=total_parkings,
                           total_bookings=total_bookings, revenue=revenue,
                           recent_books=recent_books, parkings=parkings)


@app.route("/admin/parking/add", methods=["GET", "POST"])
@admin_required
def admin_add_parking():
    if request.method == "POST":
        name        = request.form.get("name", "").strip()
        address     = request.form.get("address", "").strip()
        total_slots = int(request.form.get("total_slots", 0))
        lat         = float(request.form.get("latitude", 0))
        lng         = float(request.form.get("longitude", 0))
        price       = float(request.form.get("price_per_hour", 0))
        description = request.form.get("description", "").strip()
        amenities   = ",".join(request.form.getlist("amenities"))

        if not name or total_slots < 1:
            flash("Name and total slots are required.", "danger")
            return render_template("admin_parking_form.html", parking=None)

        with get_db() as db:
            cur = db.execute(
                "INSERT INTO parking (name,address,total_slots,available_slots,latitude,longitude,"
                "price_per_hour,description,amenities) VALUES (?,?,?,?,?,?,?,?,?)",
                (name, address, total_slots, total_slots, lat, lng, price, description, amenities)
            )
            pid = cur.lastrowid
            files = request.files.getlist("images")
            for i, f in enumerate(files):
                fname = save_image(f)
                if fname:
                    db.execute(
                        "INSERT INTO parking_images (parking_id,filename,is_primary) VALUES (?,?,?)",
                        (pid, fname, 1 if i == 0 else 0)
                    )
            db.commit()
        flash("Parking location added successfully.", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_parking_form.html", parking=None)


@app.route("/admin/parking/edit/<int:pid>", methods=["GET", "POST"])
@admin_required
def admin_edit_parking(pid):
    with get_db() as db:
        p = db.execute("SELECT * FROM parking WHERE id=?", (pid,)).fetchone()
        if not p:
            abort(404)
        if request.method == "POST":
            name        = request.form.get("name", "").strip()
            address     = request.form.get("address", "").strip()
            total_slots = int(request.form.get("total_slots", 0))
            avail       = int(request.form.get("available_slots", 0))
            lat         = float(request.form.get("latitude", 0))
            lng         = float(request.form.get("longitude", 0))
            price       = float(request.form.get("price_per_hour", 0))
            description = request.form.get("description", "").strip()
            amenities   = ",".join(request.form.getlist("amenities"))

            db.execute(
                "UPDATE parking SET name=?,address=?,total_slots=?,available_slots=?,latitude=?,"
                "longitude=?,price_per_hour=?,description=?,amenities=? WHERE id=?",
                (name, address, total_slots, avail, lat, lng, price, description, amenities, pid)
            )
            files = request.files.getlist("images")
            for i, f in enumerate(files):
                fname = save_image(f)
                if fname:
                    db.execute(
                        "INSERT INTO parking_images (parking_id,filename,is_primary) VALUES (?,?,?)",
                        (pid, fname, 0)
                    )
            db.commit()
            flash("Parking updated successfully.", "success")
            return redirect(url_for("admin_dashboard"))
        images = db.execute("SELECT * FROM parking_images WHERE parking_id=?", (pid,)).fetchall()
    amenities_list = p["amenities"].split(",") if p["amenities"] else []
    return render_template("admin_parking_form.html", parking=p, images=images, amenities_list=amenities_list)


@app.route("/admin/parking/delete/<int:pid>", methods=["POST"])
@admin_required
def admin_delete_parking(pid):
    with get_db() as db:
        # Delete images from disk
        imgs = db.execute("SELECT filename FROM parking_images WHERE parking_id=?", (pid,)).fetchall()
        for img in imgs:
            try:
                os.remove(os.path.join(UPLOAD_FOLDER, img["filename"]))
            except OSError:
                pass
        db.execute("DELETE FROM parking WHERE id=?", (pid,))
        db.commit()
    flash("Parking deleted.", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/image/delete/<int:iid>", methods=["POST"])
@admin_required
def admin_delete_image(iid):
    with get_db() as db:
        img = db.execute("SELECT * FROM parking_images WHERE id=?", (iid,)).fetchone()
        if img:
            try:
                os.remove(os.path.join(UPLOAD_FOLDER, img["filename"]))
            except OSError:
                pass
            db.execute("DELETE FROM parking_images WHERE id=?", (iid,))
            db.commit()
    return jsonify({"ok": True})


# ─────────────────────────────────────────────
# API Endpoints (JSON)
# ─────────────────────────────────────────────
@app.route("/api/parkings")
def api_parkings():
    with get_db() as db:
        rows = db.execute("SELECT * FROM parking").fetchall()
        result = []
        for p in rows:
            img = db.execute(
                "SELECT filename FROM parking_images WHERE parking_id=? ORDER BY is_primary DESC LIMIT 1",
                (p["id"],)
            ).fetchone()
            result.append({
                "id": p["id"], "name": p["name"], "address": p["address"],
                "lat": p["latitude"], "lng": p["longitude"],
                "total_slots": p["total_slots"], "available_slots": p["available_slots"],
                "price": p["price_per_hour"],
                "image": url_for("static", filename=f"uploads/{img['filename']}") if img else None
            })
    return jsonify(result)


# ─────────────────────────────────────────────
# Error Handlers
# ─────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403, msg="You don't have permission to access this page."), 403

@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, msg="The page you're looking for doesn't exist."), 404

@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, msg="Something went wrong on our end."), 500


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5001)
