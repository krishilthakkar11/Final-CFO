import sys
from sqlalchemy.orm import Session
from app.core.db import SessionLocal

# Import all models to satisfy SQLAlchemy registry mapper
from app.models.user import User
from app.models.company import Company
from app.models.tally_log import TallyXmlLog
from app.models.group import Group
from app.models.ledger import Ledger
from app.models.stock_group import StockGroup
from app.models.stock_item import StockItem
from app.models.unit import Unit
from app.models.currency import Currency
from app.models.voucher_type import VoucherType
from app.models.voucher import Voucher
from app.models.ledger_entry import LedgerEntry
from app.models.stock_entry import StockEntry
from app.models.audit_log import AuditLog

from app.services.auth_service import get_password_hash

def main():
    print("==================================================")
    print("   CFO LENS V2 - INITIAL ADMIN ACCOUNT SEEDER   ")
    print("==================================================")
    
    username = input("Enter admin username [default: admin]: ").strip()
    if not username:
        username = "admin"
        
    email = input("Enter admin email [default: admin@cfolens.com]: ").strip()
    if not email:
        email = "admin@cfolens.com"
        
    # Use environment variables if set, otherwise fall back to standard input
    import os
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        password = input("Enter admin password: ").strip()
    if not password:
        print("Error: Password cannot be blank.")
        sys.exit(1)
        
    confirm_password = os.environ.get("ADMIN_PASSWORD")
    if not confirm_password:
        confirm_password = input("Confirm admin password: ").strip()
    if password != confirm_password:
        print("Error: Passwords do not match.")
        sys.exit(1)
        
    db: Session = SessionLocal()
    try:
        # Check if username or email already exists
        existing_user = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        hashed_password = get_password_hash(password)
        
        if existing_user:
            print(f"\nUser '{existing_user.username}' ({existing_user.email}) already exists.")
            choice = input("Do you want to update their password and promote them to Admin? [y/N]: ").strip().lower()
            if choice == 'y':
                existing_user.hashed_password = hashed_password
                existing_user.role = "admin"
                existing_user.is_active = True
                db.commit()
                print(f"Successfully updated user '{existing_user.username}' to admin and updated password!")
            else:
                print("Operation cancelled.")
        else:
            # Create a brand new admin user
            admin_user = User(
                username=username,
                email=email,
                hashed_password=hashed_password,
                role="admin",
                is_active=True
            )
            db.add(admin_user)
            db.commit()
            print(f"\nSuccessfully created Admin account!")
            print(f"Username: {username}")
            print(f"Email:    {email}")
            print("==================================================")
            
    except Exception as e:
        db.rollback()
        print(f"\nError creating admin account: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
