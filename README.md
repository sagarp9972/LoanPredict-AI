# 🏦 LoanPredict AI — Full Stack Loan Management System

A complete Flask web application for loan management with user authentication, 7 loan types, document upload, admin approval workflow, EMI tracking, notifications, and a fully separate admin panel.

---

## 📁 Project Structure

```
loan-full7/
├── app.py                      ← Main Flask application (all routes)
├── models.py                   ← SQLAlchemy DB models (User, LoanBooking, Notification)
├── loan_config.py              ← 7 loan type configs, interest rates, document lists, EMI calculator
├── create_admin.py             ← Script to create/promote admin user
├── requirements.txt            ← Python dependencies
├── README.md                   ← This file
│
├── templates/
│   ├── base.html               ← User layout (navbar: Home, All Loans, My Bookings, My Profile, 🔔 Bell)
│   ├── register.html           ← User registration
│   ├── login.html              ← User login
│   ├── home.html               ← Home page (How it works, Rate table, Why us)
│   ├── all_loans.html          ← All 7 loan types comparison
│   ├── loan.html               ← Per-loan application form with document upload
│   ├── my_loans.html           ← All user bookings with status
│   ├── booking_detail.html     ← Booking detail + EMI payment (live update)
│   ├── profile.html            ← User profile with loan history
│   ├── edit_profile.html       ← Edit personal details + password
│   ├── notifications.html      ← User notifications (approvals, messages, payments)
│   │
│   ├── admin_base.html         ← Admin layout (dark sidebar + topbar)
│   ├── admin_login.html        ← Admin-only login page
│   ├── admin_dashboard.html    ← Admin dashboard (stats, charts, recent apps)
│   ├── admin_users.html        ← All users with View/Edit/Delete
│   ├── admin_user_detail.html  ← Single user detail + send message
│   ├── admin_edit_user.html    ← Edit user details
│   ├── admin_bookings.html     ← All bookings with status filter tabs
│   └── admin_booking_detail.html ← Booking review + Approve/Reject + send message + doc preview
│
├── static/
│   └── css/
│       ├── style.css           ← User-side styles
│       └── admin.css           ← Admin panel styles (sidebar, stats, tables)
│
└── instance/
    └── loanpredict.db          ← SQLite database (auto-created on first run)
```

---

## ⚙️ Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the server
```bash
python app.py
```

### 3. Create admin account (in a second terminal)
```bash
python create_admin.py
```
Enter an existing user's email to promote them, or create a new admin account from scratch.

### 4. Open in browser
| Portal | URL |
|--------|-----|
| User portal | http://localhost:5000 |
| User login | http://localhost:5000/login |
| User register | http://localhost:5000/register |
| **Admin panel** | **http://localhost:5000/admin/login** |

---

## 🔐 Complete User Flow

```
Register → Login → Home
  ↓
Choose Loan Type (7 types available)
  ↓
Fill Application Form
  • Full Name, Phone, Loan Amount, Tenure
  • Upload ALL required documents (mandatory)
  ↓
Submit Application → Status: ⏳ Pending
  ↓ (user receives notification)
  ↓
Admin reviews → Approves ✅ or Rejects ❌
  ↓ (user receives notification)
  ↓
If Approved → Status: ✅ Active
  • EMI buttons appear
  • Pay EMI #1 → Pay EMI #2 → ... (live update, no reload)
  • Or: Pay Full & Close Loan
  ↓
Status: 🏁 Closed (fully paid)
```

---

## 🛡️ Admin Panel Flow

```
http://localhost:5000/admin/login
  ↓
Admin Dashboard
  • Stats: Total Users, Pending, Active, Closed, Rejected
  • 🔔 Bell notification with count of pending applications
  • Recent applications table
  ↓
Pending Applications → Review → Approve or Reject
  • Once Approved → cannot reject (locked)
  • Once Rejected → cannot re-approve (locked)
  • User is notified automatically
  ↓
All Users → View / Edit / Delete
  • View: all user details + loan history
  • Edit: name, phone, DOB, address, password reset
  • Delete: removes user + all their data
  ↓
Send Messages → user receives in 🔔 Notifications
```

---

## 🏦 7 Loan Types

| Loan | Icon | Rate | Min | Max | Max Tenure | Docs |
|------|------|------|-----|-----|------------|------|
| Home Loan | 🏠 | 8.5% | ₹3L | ₹1Cr | 360 months | 8 |
| Vehicle Loan | 🚗 | 9.25% | ₹50K | ₹20L | 84 months | 8 |
| Business Loan | 🏢 | 11% | ₹1L | ₹50L | 60 months | 8 |
| Gold Loan | 🥇 | 7.5% | ₹10K | ₹15L | 24 months | 5 |
| Education Loan | 🎓 | 8% | ₹50K | ₹20L | 120 months | 8 |
| Land Loan | 🌾 | 9% | ₹2L | ₹50L | 180 months | 7 |
| Agriculture Loan | 🚜 | 7% | ₹50K | ₹30L | 84 months | 12 |

---

## 🗄️ Database Tables

### `users`
| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| full_name | String | User's full name |
| email | String | Unique email address |
| phone | String | 10-digit phone number |
| dob | String | Date of birth |
| address | Text | Residential address |
| password_hash | String | Bcrypt hashed password |
| is_admin | Boolean | Admin flag (default: False) |
| created_at | DateTime | Registration timestamp |

### `loan_bookings`
| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| user_id | FK → users | Owner of this booking |
| loan_type | String | e.g. `home_loan`, `gold_loan` |
| loan_name | String | Display name |
| applicant_name | String | Name on the application form |
| applicant_phone | String | Phone on the application form |
| loan_amount | Float | Requested amount (₹) |
| tenure_months | Integer | Repayment period |
| interest_rate | Float | Annual rate (%) |
| emi | Float | Monthly EMI (₹) |
| total_interest | Float | Total interest over tenure |
| total_payment | Float | Total repayment = amount + interest |
| status | String | `Pending` / `Active` / `Closed` / `Rejected` |
| amount_paid | Float | Running total paid so far |
| emis_paid | Integer | Exact count of EMIs paid |
| booking_date | DateTime | Application submission time |
| approved_date | DateTime | Admin approval timestamp |
| closed_date | DateTime | Loan closure timestamp |
| admin_note | Text | Admin message on approval/rejection |
| documents_data | Text | JSON: `{doc_id: {name, data(base64)}}` |

### `notifications`
| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| user_id | FK → users | Recipient user |
| title | String | Notification title |
| message | Text | Full message text |
| notif_type | String | `info` / `success` / `warning` / `danger` |
| is_read | Boolean | Read status |
| created_at | DateTime | Created timestamp |
| booking_id | FK → loan_bookings | Related booking (optional) |

---

## 🌐 All Routes

### User Routes
| Method | Route | Description |
|--------|-------|-------------|
| GET/POST | `/register` | Register new user |
| GET/POST | `/login` | User login |
| GET | `/logout` | User logout |
| GET | `/` | Home page |
| GET | `/all-loans` | All 7 loan types comparison |
| GET | `/loan/<type>` | Per-loan application form |
| POST | `/apply/<type>` | Submit loan application (JSON API) |
| GET | `/my-loans` | User's all bookings |
| GET | `/booking/<id>` | Booking detail + EMI buttons |
| POST | `/booking/<id>/pay` | Pay EMI or full (JSON API) |
| GET | `/doc/<booking_id>/<doc_id>` | Preview/download submitted document |
| GET | `/profile` | User profile |
| GET/POST | `/profile/edit` | Edit profile |
| GET | `/notifications` | All notifications (marks all as read) |
| GET | `/notifications/count` | Unread count (JSON, polled every 30s) |

### Admin Routes
| Method | Route | Description |
|--------|-------|-------------|
| GET/POST | `/admin/login` | Admin login (separate from user login) |
| GET | `/admin/logout` | Admin logout |
| GET | `/admin` | Dashboard with stats + recent apps |
| GET | `/admin/users` | All users with View/Edit/Delete |
| GET | `/admin/user/<id>` | Single user detail + send message |
| GET/POST | `/admin/user/<id>/edit` | Edit user details |
| POST | `/admin/user/<id>/delete` | Delete user + all data (JSON API) |
| GET | `/admin/bookings` | All bookings (filter by ?status=Pending etc.) |
| GET | `/admin/booking/<id>` | Booking review + approve/reject + doc preview |
| POST | `/admin/booking/<id>/action` | Approve or reject (JSON API) |
| POST | `/admin/send-message` | Send notification to user (JSON API) |

---

## 📋 Document Requirements per Loan

### 🏠 Home Loan (8 documents)
Aadhaar Card, PAN Card, Passport-size Photos, Address Proof, Income Proof (salary slips/Form 16/ITR), Bank Statements (6 months), Property Documents (sale agreement, title deed, approved plan), Employment Proof

### 🚗 Vehicle Loan (8 documents)
Aadhaar Card, PAN Card, Address Proof, Passport-size Photos, Income Proof, Bank Statements, Driving Licence, Vehicle Quotation/Invoice

### 🏢 Business Loan (8 documents)
Aadhaar Card, PAN Card, Address Proof, Business Registration (GST/Udyam/Shop License), Income Tax Returns (2–3 years), Bank Statements (6–12 months), Business Financial Statements, Passport-size Photos

### 🥇 Gold Loan (5 documents)
Aadhaar Card, PAN Card, Address Proof, Passport-size Photos, Original Gold Jewellery

### 🎓 Education Loan (8 documents)
Aadhaar Card, PAN Card, Address Proof, Passport-size Photos, Admission Letter, Fee Structure, Academic Marksheets, Income Proof of Parent/Guardian

### 🌾 Land Loan (7 documents)
Aadhaar Card, PAN Card, Address Proof, Passport-size Photos, Income Proof, Bank Statements, Land Documents (Title Deed, Sale Agreement, Encumbrance Certificate, Tax Receipts)

### 🚜 Agriculture Loan (12 documents)
Aadhaar Card, PAN Card, Passport-size Photographs, Address Proof, Duly Filled Loan Application Form, RTC/Pahani (Record of Rights), Mutation Extract, Land Tax Paid Receipt, Sale Deed/Title Deed, Bank Account Statement (6–12 months), Income Proof/ITR, Kisan Credit Card (if available)

---

## 🔔 Notification Triggers

| Event | Who is notified |
|-------|----------------|
| User submits application | User (confirmation) |
| Admin approves loan | User (approval + EMI details) |
| Admin rejects loan | User (rejection + reason) |
| Loan fully paid & closed | User (congratulations) |
| Admin sends message | User (custom message) |

Notification bell 🔔 in navbar shows unread count and refreshes every 30 seconds automatically.

---

## ✅ Key Business Rules

1. **All documents mandatory** — application cannot be submitted unless every required document is uploaded
2. **Approve/Reject is one-way** — once Approved (Active) cannot be rejected; once Rejected cannot be re-approved
3. **Pay buttons only on Active loans** — Pending and Rejected loans show no payment options
4. **EMI counter is exact** — `amount_paid = emi × emis_paid` (no floating-point drift)
5. **Live EMI update** — paying an EMI updates amount paid, balance, progress bar and next EMI button label instantly without page reload
6. **Admins cannot log in via user portal** — admin login redirected to `/admin/login`
7. **Users cannot access `/admin/*`** — redirected to admin login
8. **Documents stored as base64** — no filesystem dependencies; documents are viewable/downloadable by both user and admin
9. **Admin cannot delete themselves** — safety lock on self-deletion
10. **Admin notifications** — bell shows pending application count in real time

---

## 🚀 Deployment

### Render / Railway
1. Push to GitHub
2. New Web Service → connect repo
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. After deploy, run `python create_admin.py` locally pointing to prod DB, or add admin via a one-off command

### Dockerfile
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
EXPOSE 5000
CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:5000"]
```

---

## 🎤 Interview Explanation

> *"I built a full-stack loan management system using Flask and SQLite. It supports 7 loan types — Home, Vehicle, Business, Gold, Education, Land, and Agriculture — each with specific document requirements. Users apply by filling a form and uploading all required documents, which are stored as base64 in the database. The admin panel is completely separate at `/admin/login` and uses a sidebar layout. Admins can approve or reject pending applications (one-way decision, locked after), view and preview all submitted documents, manage users (edit/delete), and send messages to users. Users receive real-time notifications for approvals, rejections, and admin messages. EMI tracking is precise using an `emis_paid` counter with live balance updates on the booking page — no page reload needed. The entire system uses Flask-Login for session management with Lax SameSite cookies for security."*

---

**Tech Stack:** Python 3.11 · Flask 3.0 · Flask-SQLAlchemy · Flask-Login · SQLite · HTML/CSS/JS
