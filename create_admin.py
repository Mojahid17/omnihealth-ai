"""
Create an admin user for OmniHealth AI
Run: python create_admin.py
"""

import sys
sys.path.insert(0, '.')

from app import app, db
from database import User
from werkzeug.security import generate_password_hash

# Admin credentials
ADMIN_EMAIL = 'admin@omnihealth.com'
ADMIN_PASSWORD = 'Admin@12345'
ADMIN_FIRST_NAME = 'Admin'
ADMIN_LAST_NAME = 'User'

with app.app_context():
    # Check if admin already exists
    existing_admin = User.query.filter_by(email=ADMIN_EMAIL).first()
    
    if existing_admin:
        print(f"❌ Admin user with email '{ADMIN_EMAIL}' already exists!")
        print(f"   Email: {existing_admin.email}")
        print(f"   Role: {existing_admin.role}")
    else:
        # Create admin user
        admin = User(
            first_name=ADMIN_FIRST_NAME,
            last_name=ADMIN_LAST_NAME,
            email=ADMIN_EMAIL,
            password_hash=generate_password_hash(ADMIN_PASSWORD),
            role='admin',
            is_active=True
        )
        
        db.session.add(admin)
        db.session.commit()
        
        print("✅ Admin user created successfully!")
        print(f"\n📧 Email: {ADMIN_EMAIL}")
        print(f"🔐 Password: {ADMIN_PASSWORD}")
        print("\n⚠️  Change this password after first login!")
