# Import datetime, SQLAlchemy for ORM mapping, and UserMixin to integrate with Flask-Login session management
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

# Initialize SQLAlchemy instance to map Python classes to database tables and handle queries
db = SQLAlchemy()

# User model inheriting from UserMixin to support active session tracking in Flask-Login
class User(UserMixin, db.Model):
    __tablename__ = "users"

    # User profile fields representing credentials, contact details, and role permissions
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")   # Role stores access level permissions: admin, staff, or user
    is_approved = db.Column(db.Boolean, default=False)                # Admin approval toggle required for staff accounts
    is_blacklisted = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Establish relationships linking users to assigned treks (for staff) and booking receipts (for trekkers) via foreign keys
    assigned_treks = db.relationship(
        "Trek", backref="staff", foreign_keys="Trek.assigned_staff_id"
    )
    bookings = db.relationship(
        "Booking", backref="trekker", foreign_keys="Booking.user_id"
    )

    # Helper functions to set and verify user passwords during registration and authentication
    def set_password(self, raw_password):
        self.password = raw_password

    def check_password(self, raw_password):
        return self.password == raw_password

    @property
    def is_active(self):
        # Override Flask-Login is_active to block blacklisted users or guides who lack admin approval
        if self.is_blacklisted:
            return False
        if self.role == "staff" and not self.is_approved:
            return False
        return True

    def __repr__(self):
        # Define standard string representation of User objects for easier debugging in the terminal
        return f"<User {self.username}>"

# Trek model storing details like location, difficulty, pricing, start dates, and remaining slots
class Trek(db.Model):
    __tablename__ = "treks"

    # Trek attributes representing destination details, participant capacity, pricing, and workflow status
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    duration = db.Column(db.Integer, nullable=False)                  # Duration of trek in days
    description = db.Column(db.Text, nullable=True)
    total_slots = db.Column(db.Integer, nullable=False, default=10)
    available_slots = db.Column(db.Integer, nullable=False, default=10)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Pending") # Workflow states: Pending, Approved, Open, Closed, Completed
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    price = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Set up cascade deletion to automatically clean up booking receipts if the associated trek is deleted
    bookings = db.relationship("Booking", backref="trek", cascade="all, delete-orphan")

    @property
    def booked_count(self):
        # Calculate the count of active bookings to dynamically track fill rates and slot metrics
        return sum(1 for b in self.bookings if b.status == "Booked")

    def __repr__(self):
        # Define standard string representation of Trek objects for easier debugging in the terminal
        return f"<Trek {self.name}>"

# Booking table mapping trekkers to specific treks, storing booking dates and cancellation status
class Booking(db.Model):
    __tablename__ = "bookings"

    # Booking association attributes with foreign keys referencing users and treks tables
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("treks.id"), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default="Booked") # Booking states: Booked or Cancelled

    def __repr__(self):
        # Define standard string representation of Booking objects for easier debugging in the terminal
        return f"<Booking user={self.user_id} trek={self.trek_id}>"
