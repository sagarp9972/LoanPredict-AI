from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json as _json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    phone         = db.Column(db.String(15), nullable=False)
    dob           = db.Column(db.String(20), nullable=False)
    address       = db.Column(db.Text, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin      = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    bookings      = db.relationship('LoanBooking', backref='user', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True,
                                    foreign_keys='Notification.user_id')

    def set_password(self, pw): self.password_hash = generate_password_hash(pw)
    def check_password(self, pw): return check_password_hash(self.password_hash, pw)
    def unread_count(self):
        return Notification.query.filter_by(user_id=self.id, is_read=False).count()


class LoanBooking(db.Model):
    __tablename__ = 'loan_bookings'
    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    loan_type       = db.Column(db.String(30), nullable=False)
    loan_name       = db.Column(db.String(60), nullable=False)
    applicant_name  = db.Column(db.String(100), nullable=False)
    applicant_phone = db.Column(db.String(15), nullable=False)
    loan_amount     = db.Column(db.Float, nullable=False)
    tenure_months   = db.Column(db.Integer, nullable=False)
    interest_rate   = db.Column(db.Float, nullable=False)
    emi             = db.Column(db.Float, nullable=False)
    total_interest  = db.Column(db.Float, nullable=False)
    total_payment   = db.Column(db.Float, nullable=False)
    # Pending → Active → Closed / Rejected (once set, cannot change back)
    status          = db.Column(db.String(20), default='Pending')
    amount_paid     = db.Column(db.Float, default=0.0)
    emis_paid       = db.Column(db.Integer, default=0)   # track exact count
    booking_date    = db.Column(db.DateTime, default=datetime.utcnow)
    approved_date   = db.Column(db.DateTime, nullable=True)
    closed_date     = db.Column(db.DateTime, nullable=True)
    admin_note      = db.Column(db.Text, default='')
    documents_data  = db.Column(db.Text, default='{}')

    @property
    def balance(self):
        return round(max(self.total_payment - self.amount_paid, 0), 2)

    @property
    def next_emi_num(self):
        return self.emis_paid + 1

    @property
    def progress_pct(self):
        if self.total_payment == 0: return 0
        return min(int(self.amount_paid / self.total_payment * 100), 100)

    def get_docs(self):
        try: return _json.loads(self.documents_data or '{}')
        except: return {}


class Notification(db.Model):
    __tablename__ = 'notifications'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title      = db.Column(db.String(120), nullable=False)
    message    = db.Column(db.Text, nullable=False)
    notif_type = db.Column(db.String(20), default='info')  # info/success/warning/danger
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    booking_id = db.Column(db.Integer, db.ForeignKey('loan_bookings.id'), nullable=True)
