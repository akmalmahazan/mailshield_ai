import os
from datetime import datetime, timezone

from cryptography.fernet import Fernet
from dotenv import load_dotenv
from sqlalchemy import (
    Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine,
    inspect, text,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

load_dotenv()

engine = create_engine(os.environ["DATABASE_URL"])
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# ---------- Fernet encryption for sensitive fields ----------
fernet = Fernet(os.environ["FERNET_KEY"].encode())


def encrypt(text):
    """Plain text -> encrypted text (safe to store)."""
    if text is None:
        return None
    return fernet.encrypt(str(text).encode()).decode()


def decrypt(token):
    """Encrypted text -> plain text."""
    if token is None:
        return None
    return fernet.decrypt(token.encode()).decode()


def now():
    return datetime.now(timezone.utc)


# ---------- The 4 tables from the ERD ----------
class User(Base):
    __tablename__ = "user"

    user_id = Column(String(255), primary_key=True)   # Google account ID
    email = Column(Text, nullable=False)              # encrypted
    name = Column(String(255))
    access_token = Column(Text)                       # encrypted
    token_expiry = Column(DateTime(timezone=True))
    session_created_at = Column(DateTime(timezone=True), default=now)

    scan_sessions = relationship("ScanSession", back_populates="user")


class ScanSession(Base):
    __tablename__ = "scan_session"

    session_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(255), ForeignKey("user.user_id"), nullable=False)
    scan_timestamp = Column(DateTime(timezone=True), default=now)
    total_email_scanned = Column(Integer, default=0)
    total_phishing_detected = Column(Integer, default=0)
    total_suspicious_detected = Column(Integer, default=0)
    total_legitimate_detected = Column(Integer, default=0)

    user = relationship("User", back_populates="scan_sessions")
    results = relationship("EmailResult", back_populates="session")


class EmailResult(Base):
    __tablename__ = "email_result"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("scan_session.session_id"), nullable=False)
    message_id = Column(String(255), index=True)      # Gmail message ID
    email_subject = Column(Text)                      # encrypted
    email_sender = Column(Text)                       # encrypted
    classification_label = Column(String(255))
    confidence_score = Column(Float)
    caution_advice = Column(Text)
    analysed_at = Column(DateTime(timezone=True), default=now)
    email_received_at = Column(DateTime(timezone=True))  # when Gmail received it (not secret, so not encrypted)
    sender_check = Column(Text)                       # encrypted JSON: SPF/DKIM/DMARC results, domain, raised

    session = relationship("ScanSession", back_populates="results")
    indicators = relationship("PhishingIndicator", back_populates="result")


class PhishingIndicator(Base):
    __tablename__ = "phishing_indicator"

    indicator_id = Column(Integer, primary_key=True, autoincrement=True)
    result_id = Column(Integer, ForeignKey("email_result.result_id"), nullable=False)
    indicator_text = Column(Text)                     # encrypted
    indicator_type = Column(String(255))
    contribution_score = Column(Float)
    explanation_method = Column(String(10), default="LIME")  # "LIME" or "SHAP"

    result = relationship("EmailResult", back_populates="indicators")


def init_db():
    """Create all tables (only creates the ones that don't exist yet)."""
    Base.metadata.create_all(engine)

    # Older databases were made before SHAP was added: add the new column once.
    # Rows saved before this change were all made by LIME.
    columns = [c["name"] for c in inspect(engine).get_columns("phishing_indicator")]
    if "explanation_method" not in columns:
        with engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE phishing_indicator "
                "ADD COLUMN explanation_method VARCHAR(10) DEFAULT 'LIME'"
            ))
            conn.execute(text(
                "UPDATE phishing_indicator SET explanation_method = 'LIME' "
                "WHERE explanation_method IS NULL"
            ))

    # Older databases were made before the received time was shown: add that column once.
    # Old rows stay empty until the email is scanned again.
    columns = [c["name"] for c in inspect(engine).get_columns("email_result")]
    if "email_received_at" not in columns:
        with engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE email_result ADD COLUMN email_received_at TIMESTAMP WITH TIME ZONE"
            ))

    # Older databases were made before the sender check (SPF/DKIM/DMARC): add that column once.
    # Old rows stay empty until the email is scanned again.
    if "sender_check" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE email_result ADD COLUMN sender_check TEXT"))


if __name__ == "__main__":
    init_db()
    print("Tables created:", ", ".join(Base.metadata.tables.keys()))

    # Quick encryption test
    secret = "user@example.com"
    locked = encrypt(secret)
    print("Encrypted:", locked[:40] + "...")
    print("Decrypted:", decrypt(locked))