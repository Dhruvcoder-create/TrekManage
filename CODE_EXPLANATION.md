# TrekManage: Codebase Explanation Document

This document provides a comprehensive, detailed breakdown of every component and file in the TrekManage project, explaining the purpose, logic, and significance of each line of code (except CSS stylesheets).

---

## Table of Contents
1. [Project Overview & Architecture](#1-project-overview--architecture)
2. [Dependencies (`requirements.txt`)](#2-dependencies-requirementstxt)
3. [Database Models (`models.py`)](#3-database-models-modelspy)
4. [Application Controller (`app.py`)](#4-application-controller-apppy)
5. [Frontend Templates (`templates/`)](#5-frontend-templates-templates)

---

## 1. Project Overview & Architecture

**TrekManage** is a web-based trekking event management application built with **Flask** (a Python micro web framework) and **SQLite** (a lightweight relational database). The application follows the **Model-View-Controller (MVC)** software pattern:
- **Models**: Handled in [models.py](file:///d:/Coding/MAD_1/TrekManage/models.py) using **Flask-SQLAlchemy** (an ORM mapping Python classes to SQL tables).
- **Views/Templates**: Handled in the `templates/` directory using the **Jinja2** templating engine and **Bootstrap 5** for UI layouts.
- **Controller/Routes**: Handled in [app.py](file:///d:/Coding/MAD_1/TrekManage/app.py), directing user actions, form validation, database updates, and rendering templates.

The system implements **Role-Based Access Control (RBAC)** supporting three roles:
1. **Admin**: Oversees treks, registers/approves/blacklists staff, monitors bookings, and searches records.
2. **Staff (Guides)**: Manages details, slots, and status of treks assigned to them.
3. **User (Trekkers)**: Registers, browses open treks, and books or cancels trekking events.

---

## 2. Dependencies (`requirements.txt`)

Let's look at the packages required for the project in [requirements.txt](file:///d:/Coding/MAD_1/TrekManage/requirements.txt):

```text
1: Flask==3.0.3
2: Flask-SQLAlchemy==3.1.1
3: Flask-Login==0.6.3
4: Werkzeug==3.0.3
```

* **Line 1: `Flask==3.0.3`**: The core Python micro web framework used to handle routing, HTTP requests/responses, request context, sessions, and template rendering.
* **Line 2: `Flask-SQLAlchemy==3.1.1`**: An extension that simplifies SQL database interaction. It wraps **SQLAlchemy**, letting us query and define databases using Python models rather than writing raw SQL.
* **Line 3: `Flask-Login==0.6.3`**: Manages user login sessions (sign-in, logout, storing user state, and securing pages via decorators like `@login_required`).
* **Line 4: `Werkzeug==3.0.3`**: A underlying WSGI utility library that Flask depends on. It contains core utilities for handling HTTP headers, query strings, and debugging features.

---

## 3. Database Models (`models.py`)

[models.py](file:///d:/Coding/MAD_1/TrekManage/models.py) defines the relational database structure. Here is the line-by-line explanation:

### Imports and DB Initialization
```python
1: from datetime import datetime
2: from flask_sqlalchemy import SQLAlchemy
3: from flask_login import UserMixin
4: 
5: db = SQLAlchemy()
```
* **Line 1**: Imports the standard library `datetime` module to capture creation dates and timestamps.
* **Line 2**: Imports `SQLAlchemy` from `flask_sqlalchemy` to create our database handle.
* **Line 3**: Imports `UserMixin` from `flask_login`. This provides helper properties (`is_active`, `is_authenticated`, `is_anonymous`, `get_id()`) required by Flask-Login to verify user login states.
* **Line 5**: Instantiates the database client object `db` which will be bound to the Flask application later.

---

### The `User` Model
Represents administrators, guides (staff), and trekkers (users) stored in the `users` table.

```python
7: class User(UserMixin, db.Model):
8:     __tablename__ = "users"
9: 
10:     id = db.Column(db.Integer, primary_key=True)
11:     name = db.Column(db.String(120), nullable=False)
12:     username = db.Column(db.String(80), unique=True, nullable=False)
13:     email = db.Column(db.String(120), unique=True, nullable=False)
14:     phone = db.Column(db.String(20), nullable=True)
15:     password = db.Column(db.String(255), nullable=False)
16:     role = db.Column(db.String(20), nullable=False, default="user")
17:     is_approved = db.Column(db.Boolean, default=False)
18:     is_blacklisted = db.Column(db.Boolean, default=False)
19:     created_at = db.Column(db.DateTime, default=datetime.utcnow)
```
* **Line 7**: Defines the `User` class, inheriting from `UserMixin` (for session handlers) and `db.Model` (denoting it is a database model).
* **Line 8**: Sets the database table name explicitly to `"users"`.
* **Line 10**: Declares `id`, an autoincrementing integer, as the unique database Primary Key.
* **Line 11**: Declares `name`, the user's full name. Cannot be empty (`nullable=False`).
* **Line 12**: Declares `username`, unique username. Duplicate usernames are rejected.
* **Line 13**: Declares `email`, unique email address. Used for user login checks.
* **Line 14**: Declares `phone`, optional text column for phone number (`nullable=True`).
* **Line 15**: Declares `password`, the account password. *(Note: This project stores raw passwords. In production, this should be hashed using bcrypt or Werkzeug)*.
* **Line 16**: Declares `role` (can be `'admin'`, `'staff'`, or `'user'`). Defaults to `'user'`.
* **Line 17**: Declares `is_approved`, a boolean flag. For staff members, this must be set to `True` by an admin before they can log in. Users (trekkers) are auto-approved.
* **Line 18**: Declares `is_blacklisted`, a boolean flag. If `True`, the user is barred from logging in or booking treks.
* **Line 19**: Declares `created_at`, the registration date. Defaults to the current UTC date and time.

#### Relationships
```python
21:     assigned_treks = db.relationship(
22:         "Trek", backref="staff", foreign_keys="Trek.assigned_staff_id"
23:     )
24:     bookings = db.relationship(
25:         "Booking", backref="trekker", foreign_keys="Booking.user_id"
26:     )
```
* **Lines 21-23**: Establishes a one-to-many relationship linking a staff member to the treks they guide. It references `Trek.assigned_staff_id`. The `backref="staff"` enables accessing the guide from a trek instance via `trek.staff`.
* **Lines 24-26**: Establishes a relationship to bookings made by this user, referencing `Booking.user_id`. `backref="trekker"` lets a booking instance access the user object via `booking.trekker`.

#### Authentication Helpers
```python
28:     def set_password(self, raw_password):
29:         self.password = raw_password
30: 
31:     def check_password(self, raw_password):
32:         return self.password == raw_password
33: 
34:     @property
35:     def is_active(self):
36:         if self.is_blacklisted:
37:             return False
38:         if self.role == "staff" and not self.is_approved:
39:             return False
40:         return True
```
* **Lines 28-29**: Assigns the raw password to the `password` field.
* **Lines 31-32**: Compares a provided password string to the saved database password. Returns `True` if identical.
* **Lines 34-40**: Overrides Flask-Login's `is_active` property. A user's account is inactive if they are blacklisted, or if they are staff and their account is not approved yet. Inactive users are rejected during authentication.

```python
42:     def __repr__(self):
43:         return f"<User {self.username}>"
```
* **Lines 42-43**: Defines a developer-friendly string representation of the class object (useful for debugging in Python CLI).

---

### The `Trek` Model
Represents trekking events organized by administrators.

```python
45: class Trek(db.Model):
46:     __tablename__ = "treks"
47: 
48:     id = db.Column(db.Integer, primary_key=True)
49:     name = db.Column(db.String(150), nullable=False)
50:     location = db.Column(db.String(150), nullable=False)
51:     difficulty = db.Column(db.String(20), nullable=False)
52:     duration = db.Column(db.Integer, nullable=False)
53:     description = db.Column(db.Text, nullable=True)
54:     total_slots = db.Column(db.Integer, nullable=False, default=10)
55:     available_slots = db.Column(db.Integer, nullable=False, default=10)
56:     assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
57:     status = db.Column(db.String(20), nullable=False, default="Pending")
58:     start_date = db.Column(db.Date, nullable=True)
59:     end_date = db.Column(db.Date, nullable=True)
60:     price = db.Column(db.Float, nullable=False, default=0.0)
61:     created_at = db.Column(db.DateTime, default=datetime.utcnow)
```
* **Line 45**: Declares the `Trek` model class.
* **Line 46**: Sets database table name to `"treks"`.
* **Line 48**: Unique identifier integer primary key.
* **Line 49**: Name of the trek (e.g., "Roopkund Trek").
* **Line 50**: Mountain range, state, or starting point (e.g., "Uttarakhand").
* **Line 51**: Level of difficulty (e.g., "Easy", "Moderate", "Hard").
* **Line 52**: Number of trekking days.
* **Line 53**: Text field describing the trek details.
* **Line 54**: Limit of total participant slots.
* **Line 55**: Slots currently left. Decreased on booking, increased on cancellation.
* **Line 56**: Foreign key pointing to the user ID of the staff guide assigned to run this trek.
* **Line 57**: Status of the trek (e.g., `"Pending"`, `"Approved"`, `"Open"`, `"Closed"`, `"Completed"`).
* **Lines 58-59**: Date values for when the trek starts and ends.
* **Line 60**: Cost of the trek (float precision).
* **Line 61**: System creation timestamp.

```python
63:     bookings = db.relationship("Booking", backref="trek", cascade="all, delete-orphan")
```
* **Line 63**: Link to booking objects. Setting `cascade="all, delete-orphan"` guarantees that if a `Trek` is deleted from the system, all associated bookings are automatically removed.

```python
65:     @property
66:     def booked_count(self):
67:         return sum(1 for b in self.bookings if b.status == "Booked")
68: 
69:     def __repr__(self):
70:         return f"<Trek {self.name}>"
```
* **Lines 65-67**: Defines a computed property returning the total number of bookings that have status `"Booked"`.
* **Lines 69-70**: Renders debugging text for a trek class instances.

---

### The `Booking` Model
Represents a booking ledger linking users (trekkers) and treks.

```python
72: class Booking(db.Model):
73:     __tablename__ = "bookings"
74: 
75:     id = db.Column(db.Integer, primary_key=True)
76:     user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
77:     trek_id = db.Column(db.Integer, db.ForeignKey("treks.id"), nullable=False)
78:     booking_date = db.Column(db.DateTime, default=datetime.utcnow)
79:     status = db.Column(db.String(20), nullable=False, default="Booked")
80: 
81:     def __repr__(self):
82:         return f"<Booking user={self.user_id} trek={self.trek_id}>"
```
* **Line 72**: Defines the `Booking` class mapping user ticket registrations.
* **Line 73**: Sets the table name to `"bookings"`.
* **Line 75**: Unique booking transaction primary key.
* **Line 76**: Links user booking to a user row in `"users"`. Cannot be null.
* **Line 77**: Links user booking to a trek row in `"treks"`. Cannot be null.
* **Line 78**: Stores transaction timestamp. Defaults to UTC now.
* **Line 79**: Tracks status (can be `"Booked"` or `"Cancelled"`). Defaults to `"Booked"`.
* **Lines 81-82**: Custom developer string format.

---

## 4. Application Controller (`app.py`)

[app.py](file:///d:/Coding/MAD_1/TrekManage/app.py) handles system logic, routes, and business rules. Below is a structured, detailed walkthrough of its execution.

### Imports & Application Setup
```python
1: import os
2: from datetime import datetime, date
3: 
4: from flask import Flask, render_template, redirect, url_for, flash, request, abort
5: from flask_login import (
6:     LoginManager, login_user, logout_user, login_required, current_user
7: )
8: 
9: from models import db, User, Trek, Booking
```
* **Lines 1-2**: Imports `os` (for filesystem directory paths) and date helpers.
* **Line 4**: Imports core Flask modules:
  * `Flask`: Class used to initialize the main app context.
  * `render_template`: Parses HTML files under `/templates` and executes Jinja2 logic.
  * `redirect` & `url_for`: Redirects user traffic to another endpoint or route.
  * `flash`: Temporarily stores message strings in cookie sessions (Flash Messages).
  * `request`: Captures HTTP post/get form data and query parameters.
  * `abort`: Raises an HTTP error (e.g., `403 Forbidden` or `404 Not Found`).
* **Lines 5-7**: Imports Flask-Login utilities to manage user sessions and auth checks.
* **Line 9**: Imports database handle `db` and classes `User`, `Trek`, and `Booking` from [models.py](file:///d:/Coding/MAD_1/TrekManage/models.py).

```python
11: BASE_DIR = os.path.abspath(os.path.dirname(__file__))
12: 
13: app = Flask(__name__)
14: app.config["SECRET_KEY"] = "trekking-management-secret-key-change-in-prod"
15: app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "trekking.db")
16: app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
```
* **Line 11**: Computes the absolute path of the directory containing `app.py`.
* **Line 13**: Initializes the Flask object under variable `app`.
* **Line 14**: Configures Flask security secret keys. This signs session cookies and flash messages to prevent tampering.
* **Line 15**: Points Flask-SQLAlchemy to use SQLite and save the database to `trekking.db` in `BASE_DIR`.
* **Line 16**: Disables SQLAlchemy modification tracking, saving memory and processing overhead.

```python
18: db.init_app(app)
19: 
20: login_manager = LoginManager()
21: login_manager.init_app(app)
22: login_manager.login_view = "login"
23: login_manager.login_message = "Please log in to access this page."
24: login_manager.login_message_category = "warning"
```
* **Line 18**: Binds database instance `db` to the Flask `app` context.
* **Lines 20-21**: Instantiates and binds Flask-Login session tracker `login_manager` to the app.
* **Line 22**: Specifies that unauthorized users attempting to visit a `@login_required` route should be redirected to the `"login"` route.
* **Lines 23-24**: Sets the default warning flash message for unauthorized visits.

```python
26: @login_manager.user_loader
27: def load_user(user_id):
28:     return db.session.get(User, int(user_id))
```
* **Lines 26-28**: A callback function used by Flask-Login to load a user object from the database using their numeric session ID. It uses `db.session.get` to locate the user in the `User` model.

```python
30: def parse_date(value):
31:     if not value:
32:         return None
33:     try:
34:         return datetime.strptime(value, "%Y-%m-%d").date()
35:     except ValueError:
36:         return None
```
* **Lines 30-36**: Helper function to safely convert HTML date picker form fields (strings format `YYYY-MM-DD`) into Python `date` objects. Returns `None` if validation fails.

---

### Home Page & Router Endpoints

#### Home Route
```python
39: @app.route("/")
40: def index():
41:     if current_user.is_authenticated:
42:         return redirect(url_for("dashboard_router"))
43:     open_treks = (
44:         Trek.query.filter_by(status="Open")
45:         .order_by(Trek.start_date.asc())
46:         .limit(6)
47:         .all()
48:     )
49:     return render_template("index.html", open_treks=open_treks)
```
* **Lines 39-40**: Defines route `index()` matching the site root `"/"`.
* **Lines 41-42**: If a user is already logged in, redirect them to the routing dashboard.
* **Lines 43-48**: Queries up to 6 treks with `status="Open"`, sorted chronologically by start date.
* **Line 49**: Renders the homepage [index.html](file:///d:/Coding/MAD_1/TrekManage/templates/index.html) passing the queried list.

#### Dashboard Router
```python
52: @app.route("/dashboard")
53: @login_required
54: def dashboard_router():
55:     if current_user.role == "admin":
56:         return redirect(url_for("admin_dashboard"))
57:     if current_user.role == "staff":
58:         return redirect(url_for("staff_dashboard"))
59:     return redirect(url_for("user_dashboard"))
```
* **Lines 52-54**: Intermediary dashboard route, secured with `@login_required`.
* **Lines 55-59**: Checks current user's role and redirects them to their respective dashboard view.

---

### Authentication Routes

#### Registration Route
```python
62: @app.route("/register", methods=["GET", "POST"])
63: def register():
...
```
* **Lines 62-65**: Renders or processes register requests. Prevents registered users from re-registering.
* **Lines 67-77**: Extracts values from form fields (role, name, username, email, phone, password, confirm).
* **Lines 79-88**: Validates registration data:
  * Verifies required fields are filled.
  * Verifies passwords match.
  * Checks database for username and email uniqueness.
* **Lines 89-92**: If validation fails, flashes errors and re-renders the registration page.
* **Lines 94-104**: Instantiates a new user object. Note that staff registrations default to `is_approved=False` (unapproved) whereas regular trekkers default to `is_approved=True` (approved). Calls `set_password`, adds to session database, and commits transaction.
* **Lines 106-114**: Flashes success status and redirects user to the login screen.

#### Login Route
```python
119: @app.route("/login", methods=["GET", "POST"])
120: def login():
...
```
* **Lines 119-122**: Login route. If authenticated, redirects to dashboard.
* **Lines 124-127**: Query user object matching the input username.
* **Lines 129-131**: Validates username exists and the password matches.
* **Lines 133-135**: Rejects login if the user has been blacklisted.
* **Lines 137-139**: Rejects guide login if staff approval has not been granted by admin.
* **Lines 141-143**: Calls Flask-Login's `login_user()`, setting cookies, flashes a welcome greeting, and redirects to dashboard.

#### Logout Route
```python
148: @app.route("/logout")
149: @login_required
150: def logout():
151:     logout_user()
152:     flash("You have been logged out.", "info")
153:     return redirect(url_for("index"))
```
* **Lines 148-153**: Clears login sessions, flashes a notification, and redirects back to index.

---

### Admin Actions & Dashboards

#### Admin Dashboard
```python
156: @app.route("/admin/dashboard")
157: @login_required
158: def admin_dashboard():
159:     if current_user.role != "admin":
160:         abort(403)
...
```
* **Lines 159-160**: Block requests from non-admins (returns `403 Forbidden`).
* **Lines 162-169**: Builds a stats dictionary by querying counts for treks, users, staff guide status, and booking requests.
* **Line 170**: Queries the 5 most recent bookings.
* **Line 171**: Renders [admin/dashboard.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/dashboard.html).

#### Manage Treks
```python
174: @app.route("/admin/treks")
...
180:     treks = Trek.query.order_by(Trek.created_at.desc()).all()
```
* **Lines 174-181**: Queries and lists all treks sorted newest to oldest.

#### Create New Trek
```python
184: @app.route("/admin/treks/new", methods=["GET", "POST"])
...
```
* **Line 190**: Loads all approved, non-blacklisted staff guides to populate the "Assign Guide" dropdown list.
* **Lines 192-202**: Receives data parameters submitted in the HTML form.
* **Lines 204-206**: Performs simple inputs validation checks.
* **Lines 208-223**: Creates new `Trek` object instance. If a staff guide was assigned during creation, status starts as `"Approved"`; otherwise, it starts as `"Pending"`. Commits to the database.

#### Edit Trek Details
```python
230: @app.route("/admin/treks/<int:trek_id>/edit", methods=["GET", "POST"])
...
```
* **Line 236**: Fetches target `Trek` record or returns a `404 Not Found` if missing.
* **Lines 240-250**: Updates the trek attributes from form parameters.
* **Lines 252-255**: Adjusts slot levels dynamically: calculates slot capacity difference and shifts `available_slots` accordingly.
* **Lines 257-260**: Handles guide re-assignment. If a guide is assigned, change status from `"Pending"` to `"Approved"`.

#### Delete Trek
```python
269: @app.route("/admin/treks/<int:trek_id>/delete", methods=["POST"])
...
275:     trek = db.get_or_404(Trek, trek_id)
276:     db.session.delete(trek)
277:     db.session.commit()
```
* **Lines 269-279**: Deletes a trek instance. (Bookings will cascade delete automatically due to model configuration).

#### Manage Staff Members
```python
282: @app.route("/admin/staff")
...
```
* **Lines 282-289**: Displays all guides registered in the database.

#### Approve Staff Members
```python
292: @app.route("/admin/staff/<int:staff_id>/approve", methods=["POST"])
...
298:     staff = User.query.filter_by(id=staff_id, role="staff").first_or_404()
299:     staff.is_approved = True
300:     staff.is_blacklisted = False
301:     db.session.commit()
```
* **Lines 292-303**: Approves pending guide accounts, enabling them to log in.

#### Assign Guide to Trek
```python
306: @app.route("/admin/staff/<int:staff_id>/assign", methods=["POST"])
...
```
* **Lines 306-320**: Assigns a specific guide to a trek and updates status to `"Approved"`.

#### View and Blacklist Users
```python
323: @app.route("/admin/users")
...
333: @app.route("/admin/blacklist/<int:user_id>", methods=["POST"])
...
339:     person = db.get_or_404(User, user_id)
340:     if person.role == "admin":
341:         abort(403)
342:     person.is_blacklisted = not person.is_blacklisted
```
* **Lines 323-330**: Displays a list of all registered trekkers.
* **Lines 333-347**: Toggles whether a user or guide is blacklisted. Administrators cannot blacklist other administrators.

#### Search Records
```python
360: @app.route("/admin/search")
...
370:         users = User.query.filter(
371:             User.role == "user",
372:             db.or_(User.name.ilike(like), User.username.ilike(like), User.email.ilike(like))
373:         ).all()
```
* **Lines 360-381**: Implements case-insensitive keyword searches matching names, usernames, emails, or locations using query pattern matching `ilike`.

---

### Staff Actions & Dashboards

#### Staff Dashboard
```python
384: @app.route("/staff/dashboard")
...
390:     treks = Trek.query.filter_by(assigned_staff_id=current_user.id).order_by(Trek.start_date.asc()).all()
```
* **Lines 384-391**: Shows a guide their assigned treks.

#### Staff Trek Details & Management
```python
394: @app.route("/staff/trek/<int:trek_id>", methods=["GET", "POST"])
...
```
* **Lines 400-402**: Verifies the trek belongs to the logged-in staff member.
* **Lines 404-416**: Allows guides to update total slots or change status (`"Open"`, `"Closed"`, `"Completed"`, `"Approved"`).
* **Lines 420-421**: Fetches and lists all trekkers registered for this trek.

---

### Trekker Actions & Bookings

#### User Dashboard
```python
424: @app.route("/user/dashboard")
...
```
* **Lines 424-443**: Shows a user their active bookings, open treks, and booking count.

#### Browse and Search Treks
```python
446: @app.route("/user/treks")
...
```
* **Lines 446-478**: Lets users browse open treks. Supports filters for location, difficulty, and text search. It also identifies which treks the user has already booked to prevent duplicate requests.

#### Trek Details & Booking Process
```python
481: @app.route("/user/trek/<int:trek_id>")
...
494: @app.route("/user/book/<int:trek_id>", methods=["POST"])
...
```
* **Lines 481-491**: Displays detailed specifications of a trek.
* **Lines 494-522**: Books a trek. It performs the following safety checks:
  * Verifies the trek is `"Open"`.
  * Verifies that `available_slots > 0`.
  * Checks if the user already booked it.
  * Decrements `available_slots` and creates a `Booking` entry.

#### Cancellation and Profile Customization
```python
525: @app.route("/user/bookings")
...
539: @app.route("/user/bookings/<int:booking_id>/cancel", methods=["POST"])
...
560: @app.route("/user/profile", methods=["GET", "POST"])
```
* **Lines 525-536**: Lists all user bookings.
* **Lines 539-557**: Cancels a booked trek and frees up slot capacity.
* **Lines 560-576**: Allows users and guides to edit their name, phone, and password.

---

### Error Handling & Seeding

#### Custom Error Handling
```python
579: @app.errorhandler(403)
580: def forbidden(e):
581:     return render_template("errors.html", code=403, message="..."), 403
```
* **Lines 579-589**: Catch standard HTTP exceptions (`403 Forbidden`, `404 Not Found`, `500 Server Error`) and render a unified [errors.html](file:///d:/Coding/MAD_1/TrekManage/templates/errors.html) template with appropriate HTTP status codes.

#### Database Seeding
```python
591: def seed_database():
...
685: with app.app_context():
686:     seed_database()
```
* **Lines 591-683**: Auto-creates database tables and inserts seed records if missing:
  * Creates an admin account (`admin` / `admin123`).
  * Creates 5 default users (`user1` to `user5` with password `user123`).
  * Creates 2 default guides (`guide1`, `guide2` with password `guide123`).
  * Inserts initial trekking data (Hampta Pass, Kedarkantha, Roopkund).
* **Lines 685-686**: Automatically triggers the database seed script on startup within the Flask application context.

#### Startup Configuration
```python
688: if __name__ == "__main__":
689:     app.run(debug=True, port=5000)
```
* **Lines 688-689**: Starts the local development web server on port 5000 in debug mode.

---

## 5. Frontend Templates (`templates/`)

All layout elements extend [base.html](file:///d:/Coding/MAD_1/TrekManage/templates/base.html) using Jinja2 inheritance tags `{% extends "base.html" %}` and override dynamic placeholders via `{% block content %}`.

### Base Template: `templates/base.html`
Defines the main shell of the website:
* **HTML Head Section (Lines 1-13)**: Loads remote CDN stylesheet resources (Bootstrap 5, Bootstrap Icons, Poppins Google Font) and local style assets.
* **Navigation Bar (Lines 16-117)**: Implements responsive navigation links. Displays dynamic options based on authentication state and user roles (`current_user.role`).
* **Message Box Alert Drawer (Lines 120-131)**: Displays flash alerts (success, warnings, danger notifications).
* **Main Section (Line 133)**: Placeholder `{% block content %}{% endblock %}` where child templates inject content.
* **Auto-fade Script (Lines 144-150)**: A JavaScript script that automatically fades out flash alerts after 5 seconds using standard Bootstrap JS methods.

### Global Views
* **[errors.html](file:///d:/Coding/MAD_1/TrekManage/templates/errors.html)**: Displays clean, centralized error pages (403, 404, 500) matching the application's overall design.
* **[index.html](file:///d:/Coding/MAD_1/TrekManage/templates/index.html)**: The landing page. If logged in, users are redirected. If logged out, they see system highlights and a preview of open treks.
* **[login.html](file:///d:/Coding/MAD_1/TrekManage/templates/login.html)**: Renders the login form. Includes JavaScript to toggle password visibility.
* **[register.html](file:///d:/Coding/MAD_1/TrekManage/templates/register.html)**: Dual user/staff registration form. Uses radio inputs and dynamic JavaScript to toggle warning messages for staff registrations.

---

### Admin Actions View Layouts (`templates/admin/`)
* **[dashboard.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/dashboard.html)**: Displays key system statistics, lists the 5 most recent booking entries, and shows links for quick admin actions.
* **[bookings.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/bookings.html)**: Displays a master table of all trek bookings.
* **[search.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/search.html)**: Renders query search fields and organizes results under distinct tabs for users, staff, and treks.
* **[staff.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/staff.html)**: Lists staff guides. Offers quick buttons to approve accounts or assign them to pending treks.
* **[trek_form.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/trek_form.html)**: Shared form used to create new treks or edit existing ones.
* **[treks.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/treks.html)**: Displays a grid of all treks, showing their configuration status (Approved, Pending, Open, Completed, Closed).
* **[users.html](file:///d:/Coding/MAD_1/TrekManage/templates/admin/users.html)**: Lists all registered trekkers and provides a toggle button to blacklist or reinstate their accounts.

---

### Staff Action View Layouts (`templates/staff/`)
* **[dashboard.html](file:///d:/Coding/MAD_1/TrekManage/templates/staff/dashboard.html)**: Shows the logged-in guide their assigned treks.
* **[trek_detail.html](file:///d:/Coding/MAD_1/TrekManage/templates/staff/trek_detail.html)**: Lets guides review registered participants or update trek status and slot capacity.

---

### User Action View Layouts (`templates/user/`)
* **[dashboard.html](file:///d:/Coding/MAD_1/TrekManage/templates/user/dashboard.html)**: Displays recent bookings and highlighted treks open for reservations.
* **[treks.html](file:///d:/Coding/MAD_1/TrekManage/templates/user/treks.html)**: Browse page for users to search, filter by location or difficulty, and book treks.
* **[trek_detail.html](file:///d:/Coding/MAD_1/TrekManage/templates/user/trek_detail.html)**: Details page for a trek. Displays description, price, dates, and booking status.
* **[bookings.html](file:///d:/Coding/MAD_1/TrekManage/templates/user/bookings.html)**: Shows a user their booking history and options to cancel upcoming trips.
* **[profile.html](file:///d:/Coding/MAD_1/TrekManage/templates/user/profile.html)**: Form to update user profile information and passwords.
