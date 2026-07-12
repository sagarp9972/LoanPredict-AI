"""
Run: python create_admin.py
Creates or promotes an admin user.
Admin logs in at: http://localhost:5000/admin/login
"""
from app import app, db
from models import User

with app.app_context():
    db.create_all()
    print("=" * 52)
    print("  LoanPredict AI — Admin Setup")
    print("  Admin panel: http://localhost:5000/admin/login")
    print("=" * 52)
    email = input("\nEnter email to make admin: ").strip().lower()
    user  = User.query.filter_by(email=email).first()

    if user:
        user.is_admin = True
        db.session.commit()
        print(f"\n✅ {user.full_name} ({user.email}) is now an admin.")
        print("   Login at: http://localhost:5000/admin/login\n")
    else:
        print(f"\n⚠️  No user found with: {email}")
        create = input("Create a new admin account? (y/n): ").strip().lower()
        if create == 'y':
            full_name = input("Full name     : ").strip()
            phone     = input("Phone (10 digits): ").strip()
            dob       = input("Date of birth (YYYY-MM-DD): ").strip()
            address   = input("Address       : ").strip()
            password  = input("Password (min 6 chars): ").strip()
            u = User(full_name=full_name, email=email, phone=phone,
                     dob=dob, address=address, is_admin=True)
            u.set_password(password)
            db.session.add(u); db.session.commit()
            print(f"\n✅ Admin created: {full_name} ({email})")
            print("   Login at: http://localhost:5000/admin/login\n")
        else:
            print("Cancelled.\n")
