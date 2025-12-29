"""
Database configuration and models for LocalFix
Uses Supabase (Postgres) instead of MongoDB
"""
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Boolean, JSON, Text, ForeignKey, Enum as SQLEnum, CheckConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import enum
import os
from dotenv import load_dotenv

load_dotenv()

# Database URL - REQUIRED from environment (Supabase Postgres)
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL environment variable is required.\n"
        "Please set it to your Supabase Postgres connection string:\n"
        "postgresql://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres"
    )

# Validate DATABASE_URL format
if not DATABASE_URL.startswith("postgresql://"):
    raise ValueError(
        f"Invalid DATABASE_URL format. Expected postgresql:// connection string, got: {DATABASE_URL[:20]}..."
    )

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Enums
class UserRole(str, enum.Enum):
    HOMEOWNER = "homeowner"
    CONTRACTOR = "contractor"
    ADMIN = "admin"

class AvailabilityStatus(str, enum.Enum):
    AVAILABLE_NOW = "available_now"
    AVAILABLE_2HRS = "available_2hrs"
    SCHEDULED = "scheduled"
    OFFLINE = "offline"

class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class BadgeTier(str, enum.Enum):
    NONE = "none"
    VERIFIED = "verified"
    VERIFIED_PLUS = "verified_plus"

class JobStatus(str, enum.Enum):
    DRAFT = "draft"
    POSTED = "posted"
    IN_BIDDING = "in_bidding"
    HIRED = "hired"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class BidRoomStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    CLOSED = "closed"

class ParticipantStatus(str, enum.Enum):
    INVITED = "invited"
    JOINED = "joined"
    LEFT = "left"

class DocumentType(str, enum.Enum):
    ID = "id"
    LICENSE = "license"
    INSURANCE = "insurance"

class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    PAID_OUT = "paid_out"
    FAILED = "failed"

class Trade(str, enum.Enum):
    PLUMBING = "plumbing"
    ELECTRICAL = "electrical"
    LAWN_LANDSCAPING = "lawn_landscaping"
    PAINTING = "painting"
    GENERAL_HANDYMAN = "general_handyman"

# Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True)
    role = Column(SQLEnum(UserRole), nullable=False)
    phone = Column(String, unique=True, nullable=True)
    email = Column(String, unique=True, nullable=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Legal acceptance tracking
    terms_accepted = Column(Boolean, default=False)
    terms_accepted_at = Column(DateTime, nullable=True)
    terms_version = Column(String, nullable=True)
    privacy_accepted = Column(Boolean, default=False)
    privacy_accepted_at = Column(DateTime, nullable=True)
    privacy_version = Column(String, nullable=True)
    contractor_acknowledgment_accepted = Column(Boolean, default=False)
    contractor_acknowledgment_at = Column(DateTime, nullable=True)
    
    # Relationships
    contractor_profile = relationship("Contractor", back_populates="user", uselist=False)
    jobs = relationship("Job", back_populates="homeowner")
    messages_sent = relationship("Message", foreign_keys="Message.sender_id", back_populates="sender")
    legal_agreements = relationship("LegalAgreement", back_populates="user", lazy="dynamic")

class Contractor(Base):
    __tablename__ = "contractors"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), unique=True, nullable=False)
    business_name = Column(String, nullable=False)
    trades = Column(JSON, nullable=False)  # Array of trades
    service_area_memphis = Column(Boolean, default=True)
    availability_status = Column(SQLEnum(AvailabilityStatus), default=AvailabilityStatus.OFFLINE)
    verification_status = Column(SQLEnum(VerificationStatus), default=VerificationStatus.PENDING)
    badge_tier = Column(SQLEnum(BadgeTier), default=BadgeTier.NONE)
    stripe_connect_id = Column(String, nullable=True)
    rating = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="contractor_profile")
    documents = relationship("ContractorDocument", back_populates="contractor")
    participations = relationship("BidRoomParticipant", back_populates="contractor")
    bids = relationship("Bid", back_populates="contractor")
    contracts = relationship("Contract", back_populates="contractor")

class ContractorDocument(Base):
    __tablename__ = "contractor_documents"
    
    id = Column(String, primary_key=True)
    contractor_id = Column(String, ForeignKey("contractors.id"), nullable=False)
    doc_type = Column(SQLEnum(DocumentType), nullable=False)
    storage_url = Column(String, nullable=False)
    status = Column(SQLEnum(VerificationStatus), default=VerificationStatus.PENDING)
    admin_notes = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)
    
    # Relationships
    contractor = relationship("Contractor", back_populates="documents")

class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(String, primary_key=True)
    homeowner_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    trade = Column(SQLEnum(Trade), nullable=False)
    memphis_address = Column(JSON, nullable=False)  # {street, city, state, zip}
    media_urls = Column(JSON, default=list)  # Array of Supabase Storage URLs
    status = Column(SQLEnum(JobStatus), default=JobStatus.DRAFT)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    homeowner = relationship("User", back_populates="jobs")
    bid_room = relationship("BidRoom", back_populates="job", uselist=False)
    contract = relationship("Contract", back_populates="job", uselist=False)
    messages = relationship("Message", back_populates="job")

class BidRoom(Base):
    __tablename__ = "bid_rooms"
    
    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("jobs.id"), unique=True, nullable=False)
    duration_minutes = Column(Integer, nullable=False)  # 5, 10, or 15
    status = Column(SQLEnum(BidRoomStatus), default=BidRoomStatus.PENDING)
    started_at = Column(DateTime, nullable=True)
    ends_at = Column(DateTime, nullable=True)
    invited_count = Column(Integer, default=0)
    joined_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        CheckConstraint('duration_minutes IN (5, 10, 15)', name='valid_duration'),
        CheckConstraint('invited_count <= 8', name='max_invites'),
    )
    
    # Relationships
    job = relationship("Job", back_populates="bid_room")
    participants = relationship("BidRoomParticipant", back_populates="room")
    bids = relationship("Bid", back_populates="room")
    bid_events = relationship("BidEvent", back_populates="room")

class BidRoomParticipant(Base):
    __tablename__ = "bid_room_participants"
    
    id = Column(String, primary_key=True)
    room_id = Column(String, ForeignKey("bid_rooms.id"), nullable=False)
    contractor_id = Column(String, ForeignKey("contractors.id"), nullable=False)
    invited_at = Column(DateTime, default=datetime.utcnow)
    joined_at = Column(DateTime, nullable=True)
    last_bid_at = Column(DateTime, nullable=True)
    status = Column(SQLEnum(ParticipantStatus), default=ParticipantStatus.INVITED)
    
    # Relationships
    room = relationship("BidRoom", back_populates="participants")
    contractor = relationship("Contractor", back_populates="participations")

class Bid(Base):
    __tablename__ = "bids"
    
    id = Column(String, primary_key=True)
    room_id = Column(String, ForeignKey("bid_rooms.id"), nullable=False)
    contractor_id = Column(String, ForeignKey("contractors.id"), nullable=False)
    amount = Column(Float, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)
    is_current = Column(Boolean, default=True)  # Only one current bid per contractor
    
    # Relationships
    room = relationship("BidRoom", back_populates="bids")
    contractor = relationship("Contractor", back_populates="bids")

class BidEvent(Base):
    __tablename__ = "bid_events"
    
    id = Column(String, primary_key=True)
    room_id = Column(String, ForeignKey("bid_rooms.id"), nullable=False)
    contractor_id = Column(String, ForeignKey("contractors.id"), nullable=False)
    amount = Column(Float, nullable=False)
    event_type = Column(String, nullable=False)  # "submitted" or "updated"
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    room = relationship("BidRoom", back_populates="bid_events")

class Contract(Base):
    __tablename__ = "contracts"
    
    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("jobs.id"), unique=True, nullable=False)
    contractor_id = Column(String, ForeignKey("contractors.id"), nullable=False)
    hired_amount = Column(Float, nullable=False)
    status = Column(String, default="pending")
    stripe_payment_intent_id = Column(String, nullable=True)
    authorized_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    job = relationship("Job", back_populates="contract")
    contractor = relationship("Contractor", back_populates="contracts")
    payment = relationship("Payment", back_populates="contract", uselist=False)

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(String, primary_key=True)
    contract_id = Column(String, ForeignKey("contracts.id"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    platform_fee_amount = Column(Float, nullable=False)
    contractor_payout = Column(Float, nullable=False)
    stripe_payment_intent_id = Column(String, nullable=False)
    stripe_transfer_id = Column(String, nullable=True)
    status = Column(SQLEnum(PaymentStatus), default=PaymentStatus.PENDING)
    authorized_at = Column(DateTime, nullable=True)
    captured_at = Column(DateTime, nullable=True)
    paid_out_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    contract = relationship("Contract", back_populates="payment")

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    sender_id = Column(String, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    job = relationship("Job", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_id], back_populates="messages_sent")

class PlatformConfig(Base):
    __tablename__ = "platform_config"
    
    id = Column(String, primary_key=True, default="default")
    memphis_zip_codes = Column(JSON, nullable=False)  # Array of valid Memphis zip codes
    available_trades = Column(JSON, nullable=False)  # Array of available trades

class LegalAgreement(Base):
    __tablename__ = "legal_agreements"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    agreement_type = Column(String, nullable=False)  # "terms", "privacy", "contractor_acknowledgment"
    version = Column(String, nullable=False)
    accepted_at = Column(DateTime, default=datetime.utcnow)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="legal_agreements")

# Database helper functions
def get_db():
    """Dependency for getting DB session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    
def seed_platform_config(db):
    """Seed initial platform configuration"""
    memphis_zips = [
        "38101", "38103", "38104", "38105", "38106", "38107", "38108", "38109",
        "38110", "38111", "38112", "38113", "38114", "38115", "38116", "38117",
        "38118", "38119", "38120", "38122", "38124", "38125", "38126", "38127",
        "38128", "38131", "38132", "38133", "38134", "38135", "38136", "38137",
        "38138", "38139", "38141", "38145", "38148", "38152",
        "38016", "38018", "38028", "38053", "38088"
    ]
    
    config = db.query(PlatformConfig).filter_by(id="default").first()
    if not config:
        config = PlatformConfig(
            id="default",
            memphis_zip_codes=memphis_zips,
            available_trades=["plumbing", "electrical", "lawn_landscaping"]
        )
        db.add(config)
        db.commit()
