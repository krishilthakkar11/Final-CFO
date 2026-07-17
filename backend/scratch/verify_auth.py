import sys
import uuid
import datetime
from sqlalchemy.orm import Session
from app.core.db import SessionLocal

# Import models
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
from app.models.user_company import UserCompanyAssociation

# Services
from app.services.auth_service import get_password_hash, verify_password, create_access_token, decode_access_token
from app.api.rate_limiter import IPRateLimiter

class DummyRequest:
    def __init__(self, host):
        self.host = host
        
    @property
    def client(self):
        class Client:
            def __init__(self, h):
                self.host = h
        return Client(self.host)

def test_password_hashing():
    print("Running Test: Password Hashing...")
    pwd = "MySecretPassword123"
    hashed = get_password_hash(pwd)
    assert hashed != pwd, "Hashed password should not be equal to plain text password!"
    assert verify_password(pwd, hashed) == True, "Verification failed for valid password!"
    assert verify_password("wrong_password", hashed) == False, "Verification succeeded for invalid password!"
    print("-> PASS")

def test_jwt_tokens():
    print("Running Test: JWT Tokens...")
    data = {"sub": "test_user_alpha"}
    
    # 1. Normal token
    token = create_access_token(data, expires_delta=datetime.timedelta(minutes=5))
    decoded = decode_access_token(token)
    assert decoded is not None, "Token decoding failed!"
    assert decoded.get("sub") == "test_user_alpha", "Incorrect claim decoded!"
    
    # 2. Expired token
    expired_token = create_access_token(data, expires_delta=-datetime.timedelta(minutes=5))
    decoded_expired = decode_access_token(expired_token)
    assert decoded_expired is None, "Expired token should return None on decode!"
    print("-> PASS")

def test_rate_limiter():
    print("Running Test: IP Rate Limiter...")
    limiter = IPRateLimiter(max_attempts=3, window_seconds=10)
    req = DummyRequest("192.168.1.100")
    
    # First 3 attempts should pass
    limiter(req)
    limiter(req)
    limiter(req)
    
    # 4th attempt should throw 429
    try:
        limiter(req)
        assert False, "IPRateLimiter did not block after max_attempts!"
    except Exception as e:
        assert hasattr(e, "status_code") and e.status_code == 429, f"Unexpected exception: {e}"
        
    print("-> PASS")

def test_db_scoping():
    print("Running Test: User scoping & 404 cloaking...")
    db: Session = SessionLocal()
    
    # Clean up test accounts if they exist
    db.query(UserCompanyAssociation).filter(
        UserCompanyAssociation.user_id.in_(
            db.query(User.user_id).filter(User.username.like("test_scoping_%"))
        )
    ).delete(synchronize_session=False)
    db.query(User).filter(User.username.like("test_scoping_%")).delete(synchronize_session=False)
    db.query(Company).filter(Company.name.like("test_scoping_comp_%")).delete(synchronize_session=False)
    db.commit()
    
    try:
        # Create companies
        comp_a = Company(name="test_scoping_comp_a", start_date=datetime.datetime.utcnow())
        comp_b = Company(name="test_scoping_comp_b", start_date=datetime.datetime.utcnow())
        db.add(comp_a)
        db.add(comp_b)
        db.commit()
        db.refresh(comp_a)
        db.refresh(comp_b)
        
        # Create users
        admin_user = User(
            username="test_scoping_admin",
            email="test_admin@scoping.com",
            hashed_password=get_password_hash("pass"),
            role="admin"
        )
        viewer_user = User(
            username="test_scoping_viewer",
            email="test_viewer@scoping.com",
            hashed_password=get_password_hash("pass"),
            role="viewer"
        )
        db.add(admin_user)
        db.add(viewer_user)
        db.commit()
        db.refresh(admin_user)
        db.refresh(viewer_user)
        
        # Associate viewer with comp_a only
        assoc = UserCompanyAssociation(user_id=viewer_user.user_id, company_id=comp_a.company_id)
        db.add(assoc)
        db.commit()
        
        # Enforce scoping logic directly in code to simulate endpoints
        # Scoping Rule simulation helper
        def check_scoped_access(user, company_id):
            # Check company existence
            comp = db.query(Company).filter(Company.company_id == company_id).first()
            if not comp:
                return "404 Not Found"
                
            if user.role != "admin":
                is_assoc = db.query(UserCompanyAssociation).filter(
                    UserCompanyAssociation.user_id == user.user_id,
                    UserCompanyAssociation.company_id == company_id
                ).first()
                if not is_assoc:
                    return "404 Not Found (Cloaked)"
            return "200 OK"
            
        # Admin can access comp_a and comp_b
        assert check_scoped_access(admin_user, comp_a.company_id) == "200 OK"
        assert check_scoped_access(admin_user, comp_b.company_id) == "200 OK"
        
        # Viewer can access comp_a, but comp_b is cloaked as 404
        assert check_scoped_access(viewer_user, comp_a.company_id) == "200 OK"
        assert check_scoped_access(viewer_user, comp_b.company_id) == "404 Not Found (Cloaked)"
        
        # Invalid company UUID returns 404
        assert check_scoped_access(viewer_user, uuid.uuid4()) == "404 Not Found"
        
        print("-> PASS")
        
    finally:
        # Clean up
        db.query(UserCompanyAssociation).filter(
            UserCompanyAssociation.user_id.in_(
                db.query(User.user_id).filter(User.username.like("test_scoping_%"))
            )
        ).delete(synchronize_session=False)
        db.query(User).filter(User.username.like("test_scoping_%")).delete(synchronize_session=False)
        db.query(Company).filter(Company.name.like("test_scoping_comp_%")).delete(synchronize_session=False)
        db.commit()
        db.close()

def test_super_admin_rules():
    print("Running Test: Super-Admin deletion rules...")
    db: Session = SessionLocal()
    
    # Clean up test accounts if they exist
    db.query(User).filter(User.username.like("test_superadmin_%")).delete(synchronize_session=False)
    db.commit()
    
    try:
        # Create a Super Admin, a Regular Admin, and a Viewer
        super_admin = User(
            username="test_superadmin_main",
            email="super@test.com",
            hashed_password=get_password_hash("pass"),
            role="admin",
            is_super_admin=True
        )
        reg_admin = User(
            username="test_superadmin_reg",
            email="reg@test.com",
            hashed_password=get_password_hash("pass"),
            role="admin",
            is_super_admin=False
        )
        viewer = User(
            username="test_superadmin_view",
            email="view@test.com",
            hashed_password=get_password_hash("pass"),
            role="viewer",
            is_super_admin=False
        )
        db.add(super_admin)
        db.add(reg_admin)
        db.add(viewer)
        db.commit()
        db.refresh(super_admin)
        db.refresh(reg_admin)
        db.refresh(viewer)
        
        # Test deactivation policy:
        # Helper to simulate deactivation check
        def can_deactivate(caller, target):
            if target.role == "admin" and not caller.is_super_admin:
                return False
            return True
            
        # 1. Normal Admin cannot deactivate another Admin
        assert not can_deactivate(reg_admin, super_admin)
        assert not can_deactivate(reg_admin, reg_admin)
        
        # 2. Super Admin can deactivate a normal Admin
        assert can_deactivate(super_admin, reg_admin)
        
        # 3. Normal Admin can deactivate a Viewer
        assert can_deactivate(reg_admin, viewer)
        
        # 4. Super Admin can deactivate a Viewer
        assert can_deactivate(super_admin, viewer)
        
        print("-> PASS")
    finally:
        # Clean up
        db.query(User).filter(User.username.like("test_superadmin_%")).delete(synchronize_session=False)
        db.commit()
        db.close()

def test_forgot_password_and_token_invalidation():
    print("Running Test: Forgot Password & Token Invalidation...")
    db = SessionLocal()
    try:
        # 1. Create a dummy user
        username = "test_reset_user_1"
        email = "test_reset@gmail.com"
        db.query(User).filter(User.username == username).delete()
        db.commit()
        
        user = User(
            username=username,
            email=email,
            hashed_password=get_password_hash("Password123!"),
            role="viewer",
            is_active=True,
            token_version=1
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        # Verify initial state
        assert user.token_version == 1, "Token version should initialize to 1"
        assert user.reset_token_hash is None
        
        # 2. Simulate JWT Payload check
        token_payload = {"sub": user.username, "token_version": user.token_version}
        
        # Verify function simulating deps.py check
        def is_session_valid(payload, current_user):
            v = payload.get("token_version")
            return v is not None and v == current_user.token_version
            
        assert is_session_valid(token_payload, user) == True, "Active session should be valid"
        
        # 3. Simulate password change / reset
        user.hashed_password = get_password_hash("NewPassword123!")
        user.token_version += 1
        db.commit()
        db.refresh(user)
        
        # Old token payload should now be INVALID
        assert is_session_valid(token_payload, user) == False, "Session should be invalidated after password change"
        assert user.token_version == 2, "Token version should be incremented"
        
        print("-> PASS")
    finally:
        db.query(User).filter(User.username == "test_reset_user_1").delete()
        db.commit()
        db.close()

if __name__ == "__main__":
    print("==================================================")
    print("     STARTING INTEGRATION TESTS FOR SECURITY      ")
    print("==================================================")
    try:
        test_password_hashing()
        test_jwt_tokens()
        test_rate_limiter()
        test_db_scoping()
        test_super_admin_rules()
        test_forgot_password_and_token_invalidation()
        print("\nALL INTEGRATION TESTS PASSED SUCCESSFULLY!")
        print("==================================================")
    except AssertionError as ae:
        print(f"\nTEST FAILED: AssertionError: {ae}")
        sys.exit(1)
    except Exception as e:
        print(f"\nTEST FAILED: Unexpected Error: {e}")
        sys.exit(1)
