import os, json, base64
from datetime import datetime
from flask import (Flask, render_template, request, redirect,
                   url_for, flash, jsonify, send_file)
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from functools import wraps
from models import db, User, LoanBooking, Notification
from loan_config import LOAN_TYPES, get_emi
import io

app = Flask(__name__)
app.config['SECRET_KEY']                = 'loanpredict-secret-2024'
app.config['SQLALCHEMY_DATABASE_URI']   = 'sqlite:///loanpredict.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_COOKIE_SAMESITE']   = 'Lax'
app.config['SESSION_COOKIE_HTTPONLY']   = True
app.config['REMEMBER_COOKIE_SAMESITE'] = 'Lax'
app.config['REMEMBER_COOKIE_DURATION'] = 86400 * 30
# Store uploaded files as base64 in DB (demo — no filesystem needed)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024   # 10 MB

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please login to continue.'
login_manager.login_message_category = 'warning'

@login_manager.unauthorized_handler
def unauthorized():
    if request.is_json:
        return jsonify({'status':'error','message':'Session expired.'}), 401
    return redirect(url_for('login', next=request.url))

@login_manager.user_loader
def load_user(uid): return User.query.get(int(uid))


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return wrapper


def push_notification(user_id, title, message, notif_type='info', booking_id=None):
    n = Notification(user_id=user_id, title=title, message=message,
                     notif_type=notif_type, booking_id=booking_id)
    db.session.add(n)


def get_pending_count():
    return LoanBooking.query.filter_by(status='Pending').count()


# ── Auth ──────────────────────────────────────────────────────────────────────
@app.route('/register', methods=['GET','POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('home'))
    if request.method == 'POST':
        full_name = request.form.get('full_name','').strip()
        email     = request.form.get('email','').strip().lower()
        phone     = request.form.get('phone','').strip()
        dob       = request.form.get('dob','').strip()
        address   = request.form.get('address','').strip()
        password  = request.form.get('password','')
        confirm   = request.form.get('confirm_password','')
        if not all([full_name,email,phone,dob,address,password]):
            flash('All fields are required.','danger'); return render_template('register.html')
        if password != confirm:
            flash('Passwords do not match.','danger'); return render_template('register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.','danger'); return render_template('register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered.','danger'); return render_template('register.html')
        user = User(full_name=full_name,email=email,phone=phone,dob=dob,address=address)
        user.set_password(password)
        db.session.add(user); db.session.commit()
        flash('Registration successful! Please login.','success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('home'))
    if request.method == 'POST':
        email    = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        user     = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            if user.is_admin:
                flash('Please use the Admin Panel to login.','warning')
                return render_template('login.html')
            login_user(user, remember=True)
            flash(f'Welcome back, {user.full_name}!','success')
            return redirect(request.args.get('next') or url_for('home'))
        flash('Invalid email or password.','danger')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user(); flash('You have been logged out.','info')
    return redirect(url_for('login'))


# ── Notifications ─────────────────────────────────────────────────────────────
@app.route('/notifications')
@login_required
def notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id)\
             .order_by(Notification.created_at.desc()).all()
    # Mark all read
    for n in notifs:
        n.is_read = True
    db.session.commit()
    return render_template('notifications.html', notifs=notifs, loan_types=LOAN_TYPES)


@app.route('/notifications/count')
@login_required
def notif_count():
    count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({'count': count})


@app.route('/admin/send-message', methods=['POST'])
@admin_required
def admin_send_message():
    try:
        body   = request.get_json(silent=True) or {}
        uid    = body.get('user_id')
        title  = body.get('title','Message from Admin').strip()
        msg    = body.get('message','').strip()
        bid    = body.get('booking_id')
        if not uid or not msg:
            return jsonify({'status':'error','message':'User and message required.'}), 400
        push_notification(uid, title, msg, 'info', bid)
        db.session.commit()
        return jsonify({'status':'success'})
    except Exception as e:
        return jsonify({'status':'error','message':str(e)}), 500


# ── User Pages ────────────────────────────────────────────────────────────────
@app.route('/')
@login_required
def home():
    return render_template('home.html', loan_types=LOAN_TYPES)


@app.route('/loan/<loan_type>')
@login_required
def loan_page(loan_type):
    if loan_type not in LOAN_TYPES: return redirect(url_for('home'))
    return render_template('loan.html', loan_type=loan_type,
                           cfg=LOAN_TYPES[loan_type], loan_types=LOAN_TYPES)


@app.route('/all-loans')
@login_required
def all_loans():
    return render_template('all_loans.html', loan_types=LOAN_TYPES)


@app.route('/apply/<loan_type>', methods=['POST'])
@login_required
def apply_loan(loan_type):
    try:
        if loan_type not in LOAN_TYPES:
            return jsonify({'status':'error','message':'Invalid loan type'}), 400
        cfg  = LOAN_TYPES[loan_type]
        body = request.get_json(silent=True) or {}

        name       = body.get('applicant_name','').strip()
        phone      = body.get('applicant_phone','').strip()
        amount_str = str(body.get('loan_amount','')).strip()
        tenure_str = str(body.get('tenure_months','')).strip()

        if not name:   return jsonify({'status':'error','message':'Full name is required.'}), 400
        if not phone:  return jsonify({'status':'error','message':'Phone number is required.'}), 400
        if not phone.isdigit() or len(phone)!=10:
            return jsonify({'status':'error','message':'Phone must be exactly 10 digits.'}), 400
        if not amount_str: return jsonify({'status':'error','message':'Loan amount is required.'}), 400
        try: amount = float(amount_str)
        except: return jsonify({'status':'error','message':'Enter a valid loan amount.'}), 400
        if amount < cfg['min_amount']:
            return jsonify({'status':'error','message':f"Minimum amount is ₹{cfg['min_amount']:,.0f}"}), 400
        if amount > cfg['max_amount']:
            return jsonify({'status':'error','message':f"Maximum amount is ₹{cfg['max_amount']:,.0f}"}), 400
        if not tenure_str: return jsonify({'status':'error','message':'Tenure is required.'}), 400
        try: tenure = int(float(tenure_str))
        except: return jsonify({'status':'error','message':'Enter a valid tenure.'}), 400
        if tenure < 6:  return jsonify({'status':'error','message':'Minimum tenure is 6 months.'}), 400
        if tenure > cfg['max_tenure']:
            return jsonify({'status':'error','message':f"Maximum tenure is {cfg['max_tenure']} months."}), 400

        # All docs required
        missing = [doc['label'] for doc in cfg['documents']
                   if not body.get(f"doc_{doc['id']}_name",'').strip()]
        if missing:
            return jsonify({'status':'error',
                'message':'Upload all required documents: '+', '.join(missing[:3])
                           +('...' if len(missing)>3 else '')}), 400

        rate    = cfg['good_rate']
        emi     = get_emi(amount, rate, tenure)
        total_p = round(emi * tenure, 2)
        total_i = round(total_p - amount, 2)

        # Store doc names + base64 data
        doc_data = {}
        for doc in cfg['documents']:
            name_key = f"doc_{doc['id']}_name"
            data_key = f"doc_{doc['id']}_data"
            doc_data[doc['id']] = {
                'name': body.get(name_key,''),
                'data': body.get(data_key,''),   # base64
            }

        booking = LoanBooking(
            user_id=current_user.id, loan_type=loan_type, loan_name=cfg['name'],
            applicant_name=name, applicant_phone=phone, loan_amount=amount,
            tenure_months=tenure, interest_rate=rate, emi=emi,
            total_interest=total_i, total_payment=total_p, status='Pending',
            documents_data=json.dumps(doc_data),
        )
        db.session.add(booking)
        db.session.flush()   # get booking.id before commit

        push_notification(current_user.id,
            f'{cfg["name"]} Application Submitted',
            f'Your {cfg["name"]} application for ₹{amount:,.0f} has been submitted and is pending admin review.',
            'info', booking.id)
        db.session.commit()
        return jsonify({'status':'success','booking_id':booking.id})
    except Exception as e:
        return jsonify({'status':'error','message':str(e)}), 500


@app.route('/doc/<int:booking_id>/<doc_id>')
@login_required
def view_doc(booking_id, doc_id):
    """Stream a document for preview (user can only see their own)."""
    booking = LoanBooking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id and not current_user.is_admin:
        return 'Forbidden', 403
    docs = booking.get_docs()
    doc  = docs.get(doc_id, {})
    b64  = doc.get('data','')
    fname = doc.get('name','file.pdf')
    if not b64:
        return 'No file uploaded', 404
    try:
        data = base64.b64decode(b64)
        mime = 'application/pdf' if fname.lower().endswith('.pdf') else 'image/jpeg'
        return send_file(io.BytesIO(data), mimetype=mime,
                         download_name=fname, as_attachment=False)
    except Exception as e:
        return f'Error: {e}', 500


@app.route('/my-loans')
@login_required
def my_loans():
    bookings = LoanBooking.query.filter_by(user_id=current_user.id)\
               .order_by(LoanBooking.booking_date.desc()).all()
    total_borrowed = sum(b.loan_amount for b in bookings if b.status in ('Active','Closed'))
    total_paid     = sum(b.amount_paid for b in bookings)
    return render_template('my_loans.html', bookings=bookings, loan_types=LOAN_TYPES,
        total_borrowed=total_borrowed, total_paid=total_paid,
        active_count=sum(1 for b in bookings if b.status=='Active'),
        closed_count=sum(1 for b in bookings if b.status=='Closed'),
        pending_count=sum(1 for b in bookings if b.status=='Pending'),
        rejected_count=sum(1 for b in bookings if b.status=='Rejected'))


@app.route('/booking/<int:bid>')
@login_required
def booking_detail(bid):
    booking = LoanBooking.query.filter_by(id=bid, user_id=current_user.id).first_or_404()
    docs = booking.get_docs()
    cfg  = LOAN_TYPES.get(booking.loan_type, {})
    return render_template('booking_detail.html', booking=booking,
                           docs=docs, cfg=cfg, loan_types=LOAN_TYPES)


@app.route('/booking/<int:bid>/pay', methods=['POST'])
@login_required
def make_payment(bid):
    try:
        booking = LoanBooking.query.filter_by(id=bid, user_id=current_user.id).first_or_404()
        if booking.status != 'Active':
            return jsonify({'status':'error','message':'Only active loans can be paid.'}), 400
        body     = request.get_json(silent=True) or {}
        pay_type = body.get('pay_type','emi')
        emi_num_before = booking.emis_paid   # which EMI was just paid

        if pay_type == 'full':
            booking.amount_paid  = booking.total_payment
            booking.emis_paid    = booking.tenure_months
        else:
            booking.emis_paid   += 1
            booking.amount_paid  = round(
                min(booking.emi * booking.emis_paid, booking.total_payment), 2)

        if booking.amount_paid >= booking.total_payment:
            booking.status      = 'Closed'
            booking.closed_date = datetime.utcnow()
            push_notification(booking.user_id,
                f'{booking.loan_name} Fully Paid!',
                f'Congratulations! Your {booking.loan_name} loan of ₹{booking.loan_amount:,.0f} is fully repaid and closed.',
                'success', booking.id)

        db.session.commit()
        return jsonify({
            'status':         'success',
            'amount_paid':    booking.amount_paid,
            'balance':        booking.balance,
            'loan_status':    booking.status,
            'emis_paid':      booking.emis_paid,
            'next_emi_num':   booking.next_emi_num,
            'progress_pct':   booking.progress_pct,
            'paid_emi_num':   emi_num_before + 1,   # the one just paid
        })
    except Exception as e:
        return jsonify({'status':'error','message':str(e)}), 500


@app.route('/profile')
@login_required
def profile():
    bookings = LoanBooking.query.filter_by(user_id=current_user.id)\
               .order_by(LoanBooking.booking_date.desc()).all()
    stats = {
        'total_loans':    len(bookings),
        'active_loans':   sum(1 for b in bookings if b.status=='Active'),
        'closed_loans':   sum(1 for b in bookings if b.status=='Closed'),
        'pending_loans':  sum(1 for b in bookings if b.status=='Pending'),
        'total_borrowed': sum(b.loan_amount for b in bookings if b.status in ('Active','Closed')),
        'total_paid':     sum(b.amount_paid for b in bookings),
        'total_balance':  sum(b.balance for b in bookings if b.status=='Active'),
    }
    loan_type_counts = {}
    for b in bookings:
        loan_type_counts[b.loan_name] = loan_type_counts.get(b.loan_name,0)+1
    return render_template('profile.html', bookings=bookings, stats=stats,
                           loan_type_counts=loan_type_counts, loan_types=LOAN_TYPES)


@app.route('/profile/edit', methods=['GET','POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name','').strip() or current_user.full_name
        current_user.phone     = request.form.get('phone','').strip() or current_user.phone
        current_user.dob       = request.form.get('dob','').strip() or current_user.dob
        current_user.address   = request.form.get('address','').strip() or current_user.address
        new_pw = request.form.get('new_password','').strip()
        if new_pw:
            if len(new_pw) < 6:
                flash('Password must be at least 6 characters.','danger')
                return render_template('edit_profile.html', loan_types=LOAN_TYPES)
            current_user.set_password(new_pw)
        db.session.commit()
        flash('Profile updated successfully!','success')
        return redirect(url_for('profile'))
    return render_template('edit_profile.html', loan_types=LOAN_TYPES)


# ── Admin Auth ────────────────────────────────────────────────────────────────
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        email    = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        user     = User.query.filter_by(email=email, is_admin=True).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials.','danger')
    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    logout_user()
    return redirect(url_for('admin_login'))


# ── Admin Pages ───────────────────────────────────────────────────────────────
@app.route('/admin')
@admin_required
def admin_dashboard():
    users    = User.query.filter_by(is_admin=False).order_by(User.created_at.desc()).all()
    bookings = LoanBooking.query.order_by(LoanBooking.booking_date.desc()).all()
    pending_count = get_pending_count()
    stats = {
        'total_users':     len(users),
        'total_bookings':  len(bookings),
        'pending':         pending_count,
        'active':          sum(1 for b in bookings if b.status=='Active'),
        'closed':          sum(1 for b in bookings if b.status=='Closed'),
        'rejected':        sum(1 for b in bookings if b.status=='Rejected'),
        'total_borrowed':  sum(b.loan_amount for b in bookings if b.status in ('Active','Closed')),
        'total_collected': sum(b.amount_paid for b in bookings),
    }
    loan_type_counts = {}
    for b in bookings:
        loan_type_counts[b.loan_name] = loan_type_counts.get(b.loan_name,0)+1
    return render_template('admin_dashboard.html', users=users, bookings=bookings,
                           stats=stats, loan_type_counts=loan_type_counts,
                           loan_types=LOAN_TYPES, pending_count=pending_count)


@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.filter_by(is_admin=False).order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users,
                           loan_types=LOAN_TYPES, pending_count=get_pending_count())


@app.route('/admin/user/<int:uid>')
@admin_required
def admin_user_detail(uid):
    user     = User.query.get_or_404(uid)
    bookings = LoanBooking.query.filter_by(user_id=uid)\
               .order_by(LoanBooking.booking_date.desc()).all()
    return render_template('admin_user_detail.html', u=user, bookings=bookings,
                           loan_types=LOAN_TYPES, pending_count=get_pending_count())


@app.route('/admin/user/<int:uid>/edit', methods=['GET','POST'])
@admin_required
def admin_edit_user(uid):
    user = User.query.get_or_404(uid)
    if request.method == 'POST':
        user.full_name = request.form.get('full_name','').strip() or user.full_name
        user.phone     = request.form.get('phone','').strip() or user.phone
        user.dob       = request.form.get('dob','').strip() or user.dob
        user.address   = request.form.get('address','').strip() or user.address
        new_pw = request.form.get('new_password','').strip()
        if new_pw and len(new_pw) >= 6:
            user.set_password(new_pw)
        db.session.commit()
        flash(f'{user.full_name} updated.','success')
        return redirect(url_for('admin_user_detail', uid=uid))
    return render_template('admin_edit_user.html', u=user,
                           loan_types=LOAN_TYPES, pending_count=get_pending_count())


@app.route('/admin/user/<int:uid>/delete', methods=['POST'])
@admin_required
def admin_delete_user(uid):
    if uid == current_user.id:
        return jsonify({'status':'error','message':"Can't delete yourself."}), 400
    user = User.query.get_or_404(uid)
    # Delete notifications and bookings first
    Notification.query.filter_by(user_id=uid).delete()
    LoanBooking.query.filter_by(user_id=uid).delete()
    db.session.delete(user); db.session.commit()
    return jsonify({'status':'success'})


@app.route('/admin/bookings')
@admin_required
def admin_bookings():
    status_filter = request.args.get('status','')
    q = LoanBooking.query
    if status_filter: q = q.filter_by(status=status_filter)
    bookings = q.order_by(LoanBooking.booking_date.desc()).all()
    return render_template('admin_bookings.html', bookings=bookings,
                           loan_types=LOAN_TYPES, status_filter=status_filter,
                           pending_count=get_pending_count())


@app.route('/admin/booking/<int:bid>')
@admin_required
def admin_booking_detail(bid):
    booking = LoanBooking.query.get_or_404(bid)
    docs    = booking.get_docs()
    cfg     = LOAN_TYPES.get(booking.loan_type, {})
    return render_template('admin_booking_detail.html', booking=booking,
                           docs=docs, cfg=cfg, loan_types=LOAN_TYPES,
                           pending_count=get_pending_count())


@app.route('/admin/booking/<int:bid>/action', methods=['POST'])
@admin_required
def admin_booking_action(bid):
    try:
        booking = LoanBooking.query.get_or_404(bid)
        body    = request.get_json(silent=True) or {}
        action  = body.get('action','')
        note    = body.get('note','').strip()

        if action == 'approve':
            if booking.status != 'Pending':
                return jsonify({'status':'error',
                    'message':'Only Pending applications can be approved.'}), 400
            booking.status        = 'Active'
            booking.approved_date = datetime.utcnow()
            booking.admin_note    = note or 'Approved by admin.'
            push_notification(booking.user_id,
                f'✅ {booking.loan_name} Approved!',
                f'Your {booking.loan_name} application for ₹{booking.loan_amount:,.0f} has been approved. '
                f'Your monthly EMI is ₹{booking.emi:,.0f}. {booking.admin_note}',
                'success', booking.id)

        elif action == 'reject':
            if booking.status != 'Pending':
                return jsonify({'status':'error',
                    'message':'Only Pending applications can be rejected.'}), 400
            booking.status     = 'Rejected'
            booking.admin_note = note or 'Rejected by admin.'
            push_notification(booking.user_id,
                f'❌ {booking.loan_name} Rejected',
                f'Your {booking.loan_name} application for ₹{booking.loan_amount:,.0f} was rejected. '
                f'Reason: {booking.admin_note}',
                'danger', booking.id)
        else:
            return jsonify({'status':'error','message':'Invalid action.'}), 400

        db.session.commit()
        return jsonify({'status':'success','loan_status':booking.status,
                        'admin_note':booking.admin_note})
    except Exception as e:
        return jsonify({'status':'error','message':str(e)}), 500


if __name__ == '__main__':
    with app.app_context():
        db.create_all(); print("✅ DB ready")
    app.run(debug=True, host='0.0.0.0', port=5000)
