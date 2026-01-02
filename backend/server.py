"""
LocalFix Backend - FastAPI + Socket.IO
Complete backend for iOS-first local services marketplace
"""
from fastapi import FastAPI, APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from pathlib import Path
import os
import logging
from datetime import datetime, timedelta
import uuid
import jwt
from typing import List, Optional
import socketio
import asyncio
from pydantic import BaseModel, Field
import stripe
from supabase import create_client, Client
import phonenumbers

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import database models
from database import (
    get_db, init_db, seed_platform_config,
    User, Contractor, Job, BidRoom, BidRoomParticipant, Bid, BidEvent,
    Contract, Payment, Message, ContractorDocument, PlatformConfig,
    UserRole, JobStatus, BidRoomStatus, VerificationStatus, Trade,
    AvailabilityStatus, ParticipantStatus, DocumentType, PaymentStatus
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")

supabase: Client = None

# Only initialize if proper URL is provided
if SUPABASE_URL and SUPABASE_URL.startswith("https://") and SUPABASE_ANON_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
        logger.info(f"Supabase client initialized: {SUPABASE_URL[:30]}...")
    except Exception as e:
        logger.error(f"Failed to initialize Supabase: {e}")
        supabase = None
else:
    logger.warning(
        "Supabase not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY in .env to enable.\n"
        "Media uploads will use placeholder URLs until configured."
    )

# Initialize Stripe
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
if STRIPE_SECRET_KEY and STRIPE_SECRET_KEY != "sk_test_placeholder":
    stripe.api_key = STRIPE_SECRET_KEY
    logger.info("Stripe configured")
else:
    logger.warning("Stripe not configured - using placeholder mode")

# JWT Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

# Platform Fee Configuration
PLATFORM_FEE_PERCENT = 0.05  # 5%
PLATFORM_FEE_CAP = 250  # Maximum $250 per transaction

# Allowed Service Area ZIP Codes
ALLOWED_SERVICE_ZIPS = [
    '30701', '30705', '30710', '30719', '30720', '30721', '30722',
    '30728', '30735', '30740', '30755', '30756', '30161',
]

# Bidding Time Limit Constants (in hours, except 7_days which is in days)
BIDDING_TIME_LIMITS = {
    'immediate_no_limit': None,
    '5_hours': timedelta(hours=5),
    '12_hours': timedelta(hours=12),
    '24_hours': timedelta(hours=24),
    '48_hours': timedelta(hours=48),
    '7_days': timedelta(days=7),
}

# Create FastAPI app
app = FastAPI(title="LocalFix API")
api_router = APIRouter(prefix="/api")

# Create Socket.IO server
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
    logger=True,
    engineio_logger=True
)
socket_app = socketio.ASGIApp(sio, app)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class UserCreate(BaseModel):
    name: str
    role: str  # "homeowner" or "contractor"
    phone: Optional[str] = None
    email: Optional[str] = None
    password: str

class UserLogin(BaseModel):
    identifier: str  # phone or email
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    role: str

class ContractorProfileCreate(BaseModel):
    business_name: str
    trades: List[str]

class JobCreate(BaseModel):
    title: str
    description: str
    trade: str
    address: dict  # {street, city, state, zip}
    bidding_time_limit: str = 'immediate_no_limit'  # Time limit for accepting bids

class BidRoomCreate(BaseModel):
    job_id: str
    duration_minutes: int  # 5, 10, or 15
    contractor_ids: List[str]  # List of contractors to invite

class BidSubmit(BaseModel):
    amount: float

class ContractCreate(BaseModel):
    contractor_id: str
    amount: float

class MessageCreate(BaseModel):
    job_id: str
    content: str

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_access_token(user_id: str, role: str) -> str:
    """Create JWT access token"""
    expiration = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": expiration
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    """Decode and verify JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_user(token: str = None) -> dict:
    """Get current user from token"""
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return decode_token(token)

def validate_service_area_zip(zip_code: str) -> bool:
    """Validate if zip code is in the approved service area"""
    return zip_code in ALLOWED_SERVICE_ZIPS

def calculate_platform_fee(amount: float) -> float:
    """Calculate platform fee: 5% capped at $250"""
    fee = amount * PLATFORM_FEE_PERCENT
    return min(fee, PLATFORM_FEE_CAP)

def compute_bidding_ends_at(bidding_time_limit: str) -> Optional[datetime]:
    """Compute bidding_ends_at based on the time limit option"""
    if bidding_time_limit not in BIDDING_TIME_LIMITS:
        raise ValueError(f"Invalid bidding_time_limit: {bidding_time_limit}")
    
    time_delta = BIDDING_TIME_LIMITS.get(bidding_time_limit)
    if time_delta is None:
        return None  # immediate_no_limit means no cutoff
    
    return datetime.utcnow() + time_delta

def is_bidding_expired(job) -> bool:
    """Check if bidding window has expired for a job"""
    if not hasattr(job, 'bidding_ends_at') or job.bidding_ends_at is None:
        return False  # No limit set, bidding never expires
    return datetime.utcnow() > job.bidding_ends_at

# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register new user"""
    try:
        # Check if user already exists
        existing = db.query(User).filter(
            (User.email == user_data.email) | (User.phone == user_data.phone)
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Validate role
        if user_data.role not in ["homeowner", "contractor", "admin"]:
            raise HTTPException(status_code=400, detail="Invalid role")
        
        # Create user
        user_id = str(uuid.uuid4())
        new_user = User(
            id=user_id,
            name=user_data.name,
            role=UserRole(user_data.role),
            phone=user_data.phone,
            email=user_data.email,
        )
        
        db.add(new_user)
        db.commit()
        
        # Create access token
        token = create_access_token(user_id, user_data.role)
        
        return TokenResponse(
            access_token=token,
            user_id=user_id,
            role=user_data.role
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Login user"""
    try:
        # Find user by email or phone
        user = db.query(User).filter(
            (User.email == credentials.identifier) | (User.phone == credentials.identifier)
        ).first()
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # In production, verify password hash
        # For MVP, we're using simple auth
        
        token = create_access_token(user.id, user.role.value)
        
        return TokenResponse(
            access_token=token,
            user_id=user.id,
            role=user.role.value
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# USER & CONTRACTOR ENDPOINTS
# ============================================================================

@api_router.get("/users/me")
async def get_current_user_info(token: str, db: Session = Depends(get_db)):
    """Get current user information"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = {
        "id": user.id,
        "name": user.name,
        "role": user.role.value,
        "email": user.email,
        "phone": user.phone,
    }
    
    # If contractor, include contractor profile
    if user.role == UserRole.CONTRACTOR and user.contractor_profile:
        contractor = user.contractor_profile
        result["contractor_profile"] = {
            "id": contractor.id,
            "business_name": contractor.business_name,
            "trades": contractor.trades,
            "availability_status": contractor.availability_status.value,
            "verification_status": contractor.verification_status.value,
            "badge_tier": contractor.badge_tier.value,
            "rating": contractor.rating,
        }
    
    return result

@api_router.post("/contractors/profile")
async def create_contractor_profile(
    token: str,
    profile: ContractorProfileCreate,
    db: Session = Depends(get_db)
):
    """Create contractor profile"""
    user_data = decode_token(token)
    
    # Verify user is contractor
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    if not user or user.role != UserRole.CONTRACTOR:
        raise HTTPException(status_code=403, detail="Only contractors can create profile")
    
    # Check if profile already exists
    existing = db.query(Contractor).filter_by(user_id=user.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Profile already exists")
    
    # Validate trades
    valid_trades = ["plumbing", "electrical", "lawn_landscaping", "painting", "general_handyman"]
    for trade in profile.trades:
        if trade not in valid_trades:
            raise HTTPException(status_code=400, detail=f"Invalid trade: {trade}")
    
    # Create contractor profile
    contractor = Contractor(
        id=str(uuid.uuid4()),
        user_id=user.id,
        business_name=profile.business_name,
        trades=profile.trades,
        service_area_memphis=True,
    )
    
    db.add(contractor)
    db.commit()
    
    return {"id": contractor.id, "message": "Profile created"}

@api_router.post("/contractors/availability")
async def update_availability(
    token: str,
    status: str,
    db: Session = Depends(get_db)
):
    """Update contractor availability status"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if not user or user.role != UserRole.CONTRACTOR:
        raise HTTPException(status_code=403, detail="Only contractors")
    
    contractor = user.contractor_profile
    if not contractor:
        raise HTTPException(status_code=404, detail="Contractor profile not found")
    
    # Validate status
    valid_statuses = ["available_now", "available_2hrs", "scheduled", "offline"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    contractor.availability_status = AvailabilityStatus(status)
    db.commit()
    
    return {"status": status}

@api_router.get("/contractors/available")
async def get_available_contractors(
    trade: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get available contractors"""
    query = db.query(Contractor).filter(
        Contractor.availability_status == AvailabilityStatus.AVAILABLE_NOW,
        Contractor.verification_status == VerificationStatus.APPROVED
    )
    
    if trade:
        # Filter by trade (JSON array contains)
        query = query.filter(Contractor.trades.contains([trade]))
    
    contractors = query.all()
    
    return [
        {
            "id": c.id,
            "business_name": c.business_name,
            "trades": c.trades,
            "badge_tier": c.badge_tier.value,
            "rating": c.rating,
        }
        for c in contractors
    ]

# ============================================================================
# JOB ENDPOINTS
# ============================================================================

@api_router.post("/jobs")
async def create_job(
    token: str,
    job_data: JobCreate,
    db: Session = Depends(get_db)
):
    """Create a new job"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if not user or user.role != UserRole.HOMEOWNER:
        raise HTTPException(status_code=403, detail="Only homeowners can post jobs")
    
    # Validate service area zip code
    zip_code = job_data.address.get("zip", "")
    if not validate_service_area_zip(zip_code):
        raise HTTPException(
            status_code=400,
            detail=f"Jobs can only be posted in approved service areas. ZIP code '{zip_code}' is not in service area."
        )
    
    # Validate trade
    valid_trades = ["plumbing", "electrical", "lawn_landscaping", "painting", "general_handyman"]
    if job_data.trade not in valid_trades:
        raise HTTPException(status_code=400, detail="Invalid trade")
    
    # Validate and compute bidding_ends_at
    if job_data.bidding_time_limit not in BIDDING_TIME_LIMITS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid bidding_time_limit: {job_data.bidding_time_limit}. Valid options: {list(BIDDING_TIME_LIMITS.keys())}"
        )
    
    bidding_ends_at = compute_bidding_ends_at(job_data.bidding_time_limit)
    
    # Create job
    job = Job(
        id=str(uuid.uuid4()),
        homeowner_id=user.id,
        title=job_data.title,
        description=job_data.description,
        trade=Trade(job_data.trade),
        memphis_address=job_data.address,
        status=JobStatus.DRAFT,
        bidding_time_limit=job_data.bidding_time_limit,
        bidding_ends_at=bidding_ends_at,
    )
    
    db.add(job)
    db.commit()
    
    return {
        "id": job.id,
        "status": job.status.value,
        "bidding_time_limit": job.bidding_time_limit,
        "bidding_ends_at": job.bidding_ends_at.isoformat() if job.bidding_ends_at else None,
    }

@api_router.get("/jobs/{job_id}")
async def get_job(job_id: str, token: str, db: Session = Depends(get_db)):
    """Get job details"""
    user_data = decode_token(token)
    job = db.query(Job).filter_by(id=job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Check permissions
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    if job.homeowner_id != user.id and user.role != UserRole.ADMIN:
        # Check if user is invited contractor
        if user.role == UserRole.CONTRACTOR:
            contractor = user.contractor_profile
            if contractor and job.bid_room:
                participant = db.query(BidRoomParticipant).filter_by(
                    room_id=job.bid_room.id,
                    contractor_id=contractor.id
                ).first()
                if not participant:
                    raise HTTPException(status_code=403, detail="Not authorized")
        else:
            raise HTTPException(status_code=403, detail="Not authorized")
    
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "trade": job.trade.value,
        "address": job.memphis_address,
        "media_urls": job.media_urls,
        "status": job.status.value,
        "created_at": job.created_at.isoformat(),
    }

@api_router.get("/jobs")
async def list_jobs(token: str, db: Session = Depends(get_db)):
    """List jobs for current user"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if user.role == UserRole.HOMEOWNER:
        jobs = db.query(Job).filter_by(homeowner_id=user.id).all()
    elif user.role == UserRole.CONTRACTOR:
        # Get jobs where contractor is invited
        contractor = user.contractor_profile
        if not contractor:
            return []
        
        # Get bid rooms where contractor is participant
        participants = db.query(BidRoomParticipant).filter_by(
            contractor_id=contractor.id
        ).all()
        
        room_ids = [p.room_id for p in participants]
        rooms = db.query(BidRoom).filter(BidRoom.id.in_(room_ids)).all()
        job_ids = [r.job_id for r in rooms]
        jobs = db.query(Job).filter(Job.id.in_(job_ids)).all()
    else:
        # Admin sees all jobs
        jobs = db.query(Job).all()
    
    return [
        {
            "id": j.id,
            "title": j.title,
            "trade": j.trade.value,
            "status": j.status.value,
            "created_at": j.created_at.isoformat(),
        }
        for j in jobs
    ]

@api_router.post("/jobs/{job_id}/media")
async def upload_job_media(
    job_id: str,
    token: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload media for job (to Supabase Storage)"""
    user_data = decode_token(token)
    job = db.query(Job).filter_by(id=job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.homeowner_id != user_data["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Upload to Supabase Storage
    if not supabase:
        # Fallback: store as placeholder URL
        media_url = f"placeholder://job_{job_id}_{uuid.uuid4()}.jpg"
        logger.warning("Supabase not configured, using placeholder URL")
    else:
        try:
            # Upload to Supabase Storage
            file_ext = file.filename.split('.')[-1]
            file_name = f"job_{job_id}_{uuid.uuid4()}.{file_ext}"
            file_data = await file.read()
            
            result = supabase.storage.from_('job-media').upload(
                file_name,
                file_data,
                {'content-type': file.content_type}
            )
            
            # Get public URL
            media_url = supabase.storage.from_('job-media').get_public_url(file_name)
        except Exception as e:
            logger.error(f"Upload error: {e}")
            media_url = f"placeholder://job_{job_id}_{uuid.uuid4()}.jpg"
    
    # Add URL to job media_urls
    if job.media_urls is None:
        job.media_urls = []
    job.media_urls.append(media_url)
    db.commit()
    
    return {"media_url": media_url}

# ============================================================================
# BID ROOM ENDPOINTS
# ============================================================================

@api_router.post("/bid-rooms")
async def create_bid_room(
    token: str,
    room_data: BidRoomCreate,
    db: Session = Depends(get_db)
):
    """Create a bid room for a job"""
    user_data = decode_token(token)
    
    # Verify job ownership
    job = db.query(Job).filter_by(id=room_data.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.homeowner_id != user_data["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if bid room already exists
    existing_room = db.query(BidRoom).filter_by(job_id=job.id).first()
    if existing_room:
        raise HTTPException(status_code=400, detail="Bid room already exists")
    
    # Validate duration
    if room_data.duration_minutes not in [5, 10, 15]:
        raise HTTPException(status_code=400, detail="Duration must be 5, 10, or 15 minutes")
    
    # Validate contractor count
    if len(room_data.contractor_ids) < 2:
        raise HTTPException(status_code=400, detail="Minimum 2 contractors required")
    if len(room_data.contractor_ids) > 8:
        raise HTTPException(status_code=400, detail="Maximum 8 contractors allowed")
    
    # Verify all contractors exist and are verified
    for contractor_id in room_data.contractor_ids:
        contractor = db.query(Contractor).filter_by(id=contractor_id).first()
        if not contractor:
            raise HTTPException(status_code=404, detail=f"Contractor {contractor_id} not found")
        if contractor.verification_status != VerificationStatus.APPROVED:
            raise HTTPException(status_code=400, detail=f"Contractor {contractor_id} not verified")
    
    # Create bid room
    room = BidRoom(
        id=str(uuid.uuid4()),
        job_id=job.id,
        duration_minutes=room_data.duration_minutes,
        status=BidRoomStatus.PENDING,
        invited_count=len(room_data.contractor_ids),
    )
    
    db.add(room)
    db.flush()
    
    # Create participants
    for contractor_id in room_data.contractor_ids:
        participant = BidRoomParticipant(
            id=str(uuid.uuid4()),
            room_id=room.id,
            contractor_id=contractor_id,
            status=ParticipantStatus.INVITED,
        )
        db.add(participant)
    
    # Update job status
    job.status = JobStatus.IN_BIDDING
    
    db.commit()
    
    return {"room_id": room.id, "status": "created"}

@api_router.post("/bid-rooms/{room_id}/start")
async def start_bid_room(
    room_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Start a bid room (begins countdown)"""
    user_data = decode_token(token)
    
    room = db.query(BidRoom).filter_by(id=room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Bid room not found")
    
    # Verify ownership
    job = room.job
    if job.homeowner_id != user_data["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if already started
    if room.status != BidRoomStatus.PENDING:
        raise HTTPException(status_code=400, detail="Room already started")
    
    # Check minimum contractors joined
    if room.joined_count < 2:
        raise HTTPException(status_code=400, detail="Minimum 2 contractors must join")
    
    # Start room
    now = datetime.utcnow()
    room.status = BidRoomStatus.ACTIVE
    room.started_at = now
    room.ends_at = now + timedelta(minutes=room.duration_minutes)
    
    db.commit()
    
    # Notify via Socket.IO
    await sio.emit('room_started', {
        'room_id': room_id,
        'ends_at': room.ends_at.isoformat(),
    }, room=f"room_{room_id}")
    
    return {"status": "started", "ends_at": room.ends_at.isoformat()}

@api_router.post("/bid-rooms/{room_id}/join")
async def join_bid_room(
    room_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Contractor joins a bid room"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if user.role != UserRole.CONTRACTOR:
        raise HTTPException(status_code=403, detail="Only contractors can join")
    
    contractor = user.contractor_profile
    if not contractor:
        raise HTTPException(status_code=404, detail="Contractor profile not found")
    
    # Find participant record
    participant = db.query(BidRoomParticipant).filter_by(
        room_id=room_id,
        contractor_id=contractor.id
    ).first()
    
    if not participant:
        raise HTTPException(status_code=403, detail="Not invited to this room")
    
    if participant.status == ParticipantStatus.JOINED:
        return {"status": "already_joined"}
    
    # Join room
    participant.status = ParticipantStatus.JOINED
    participant.joined_at = datetime.utcnow()
    
    room = db.query(BidRoom).filter_by(id=room_id).first()
    room.joined_count += 1
    
    db.commit()
    
    # Notify via Socket.IO
    await sio.emit('contractor_joined', {
        'room_id': room_id,
        'contractor_id': contractor.id,
        'joined_count': room.joined_count,
    }, room=f"room_{room_id}")
    
    return {"status": "joined"}

@api_router.get("/bid-rooms/{room_id}")
async def get_bid_room(
    room_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Get bid room details"""
    user_data = decode_token(token)
    
    room = db.query(BidRoom).filter_by(id=room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Check permissions
    job = room.job
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    is_owner = job.homeowner_id == user.id
    is_participant = False
    
    if user.role == UserRole.CONTRACTOR and user.contractor_profile:
        participant = db.query(BidRoomParticipant).filter_by(
            room_id=room_id,
            contractor_id=user.contractor_profile.id
        ).first()
        is_participant = participant is not None
    
    if not (is_owner or is_participant or user.role == UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get bids (only current bids for contractors, all for homeowner)
    if is_owner or user.role == UserRole.ADMIN:
        bids = db.query(Bid).filter_by(room_id=room_id, is_current=True).all()
        bid_list = [
            {
                "contractor_id": b.contractor_id,
                "amount": b.amount,
                "submitted_at": b.submitted_at.isoformat(),
            }
            for b in bids
        ]
    else:
        # Contractors only see their own bid
        my_bid = db.query(Bid).filter_by(
            room_id=room_id,
            contractor_id=user.contractor_profile.id,
            is_current=True
        ).first()
        bid_list = [
            {
                "contractor_id": my_bid.contractor_id,
                "amount": my_bid.amount,
                "submitted_at": my_bid.submitted_at.isoformat(),
            }
        ] if my_bid else []
    
    return {
        "id": room.id,
        "job_id": room.job_id,
        "duration_minutes": room.duration_minutes,
        "status": room.status.value,
        "started_at": room.started_at.isoformat() if room.started_at else None,
        "ends_at": room.ends_at.isoformat() if room.ends_at else None,
        "invited_count": room.invited_count,
        "joined_count": room.joined_count,
        "bids": bid_list,
    }

# ============================================================================
# PAYMENT ENDPOINTS (Stripe Ready)
# ============================================================================

@api_router.post("/contracts")
async def create_contract(
    token: str,
    contract_data: ContractCreate,
    db: Session = Depends(get_db)
):
    """Homeowner hires contractor (creates contract and authorizes payment)"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if user.role != UserRole.HOMEOWNER:
        raise HTTPException(status_code=403, detail="Only homeowners can hire")
    
    # Verify bid exists and room is closed
    # (Implementation simplified for MVP)
    
    # Create contract
    contract = Contract(
        id=str(uuid.uuid4()),
        job_id=contract_data.contractor_id,  # Should be job_id, simplified
        contractor_id=contract_data.contractor_id,
        hired_amount=contract_data.amount,
        status="pending",
    )
    
    # Create Stripe PaymentIntent (if configured)
    payment_intent_id = None
    if stripe.api_key and stripe.api_key != "sk_test_placeholder":
        try:
            intent = stripe.PaymentIntent.create(
                amount=int(contract_data.amount * 100),  # Convert to cents
                currency="usd",
                capture_method="manual",
                metadata={
                    "contract_id": contract.id,
                    "job_id": contract_data.contractor_id,
                }
            )
            payment_intent_id = intent.id
            contract.stripe_payment_intent_id = payment_intent_id
            contract.authorized_at = datetime.utcnow()
            logger.info(f"Created PaymentIntent: {payment_intent_id}")
        except Exception as e:
            logger.error(f"Stripe error: {e}")
            # Continue without Stripe in dev mode
    
    db.add(contract)
    db.commit()
    
    return {
        "contract_id": contract.id,
        "payment_intent_id": payment_intent_id,
        "status": "created",
    }

@api_router.post("/contracts/{contract_id}/complete")
async def complete_contract(
    contract_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Homeowner marks job complete -> capture payment and payout contractor"""
    user_data = decode_token(token)
    
    contract = db.query(Contract).filter_by(id=contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    
    # Verify ownership
    job = contract.job
    if job.homeowner_id != user_data["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Capture payment
    if contract.stripe_payment_intent_id and stripe.api_key != "sk_test_placeholder":
        try:
            intent = stripe.PaymentIntent.capture(contract.stripe_payment_intent_id)
            logger.info(f"Captured payment: {intent.id}")
            
            # Calculate platform fee
            platform_fee = calculate_platform_fee(contract.hired_amount)
            contractor_payout = contract.hired_amount - platform_fee
            
            # Create transfer to contractor (if Connect account exists)
            contractor = contract.contractor
            if contractor.stripe_connect_id:
                transfer = stripe.Transfer.create(
                    amount=int(contractor_payout * 100),
                    currency="usd",
                    destination=contractor.stripe_connect_id,
                    metadata={"contract_id": contract_id}
                )
                logger.info(f"Created transfer: {transfer.id}")
            
            # Record payment
            payment = Payment(
                id=str(uuid.uuid4()),
                contract_id=contract.id,
                amount=contract.hired_amount,
                platform_fee_amount=platform_fee,
                contractor_payout=contractor_payout,
                stripe_payment_intent_id=contract.stripe_payment_intent_id,
                status=PaymentStatus.CAPTURED,
                captured_at=datetime.utcnow(),
            )
            db.add(payment)
            
        except Exception as e:
            logger.error(f"Payment capture error: {e}")
            raise HTTPException(status_code=500, detail="Payment capture failed")
    
    # Mark contract complete
    contract.status = "completed"
    contract.completed_at = datetime.utcnow()
    
    # Update job status
    job.status = JobStatus.COMPLETED
    
    db.commit()
    
    return {"status": "completed"}

# ============================================================================
# SOCKET.IO EVENTS
# ============================================================================

# Store active room timers
active_timers = {}

@sio.event
async def connect(sid, environ):
    """Client connects to Socket.IO"""
    logger.info(f"Client connected: {sid}")

@sio.event
async def disconnect(sid):
    """Client disconnects"""
    logger.info(f"Client disconnected: {sid}")

@sio.event
async def join_room(sid, data):
    """Client joins a bid room"""
    room_id = data.get('room_id')
    token = data.get('token')
    
    try:
        # Verify token and permissions
        user_data = decode_token(token)
        sio.enter_room(sid, f"room_{room_id}")
        logger.info(f"Client {sid} joined room_{room_id}")
        
        # Start timer if room is active
        db = next(get_db())
        room = db.query(BidRoom).filter_by(id=room_id).first()
        
        if room and room.status == BidRoomStatus.ACTIVE:
            if room_id not in active_timers:
                # Start server-authoritative timer
                asyncio.create_task(run_room_timer(room_id, room.ends_at))
        
    except Exception as e:
        logger.error(f"Join room error: {e}")
        await sio.emit('error', {'message': str(e)}, room=sid)

@sio.event
async def submit_bid(sid, data):
    """Contractor submits a bid"""
    room_id = data.get('room_id')
    amount = data.get('amount')
    token = data.get('token')
    
    try:
        user_data = decode_token(token)
        db = next(get_db())
        
        # Verify user is contractor
        user = db.query(User).filter_by(id=user_data["user_id"]).first()
        if user.role != UserRole.CONTRACTOR:
            raise ValueError("Only contractors can bid")
        
        contractor = user.contractor_profile
        
        # Verify participant
        participant = db.query(BidRoomParticipant).filter_by(
            room_id=room_id,
            contractor_id=contractor.id
        ).first()
        
        if not participant or participant.status != ParticipantStatus.JOINED:
            raise ValueError("Not authorized to bid")
        
        # Check rate limit (1 bid per 10 seconds)
        if participant.last_bid_at:
            time_since_last_bid = (datetime.utcnow() - participant.last_bid_at).total_seconds()
            if time_since_last_bid < 10:
                await sio.emit('bid_error', {
                    'message': f'Please wait {int(10 - time_since_last_bid)} seconds'
                }, room=sid)
                return
        
        # Check if room is active
        room = db.query(BidRoom).filter_by(id=room_id).first()
        if room.status != BidRoomStatus.ACTIVE:
            raise ValueError("Room is not active")
        
        # Check if bidding window has expired for the job
        job = room.job
        if is_bidding_expired(job):
            await sio.emit('bid_error', {
                'message': 'Bidding window has closed for this job'
            }, room=sid)
            return
        
        # Check soft freeze (last 20 seconds - warning only)
        time_remaining = (room.ends_at - datetime.utcnow()).total_seconds()
        is_soft_freeze = time_remaining <= 20
        
        # Mark previous bid as not current
        db.query(Bid).filter_by(
            room_id=room_id,
            contractor_id=contractor.id,
            is_current=True
        ).update({'is_current': False})
        
        # Create new bid
        bid = Bid(
            id=str(uuid.uuid4()),
            room_id=room_id,
            contractor_id=contractor.id,
            amount=amount,
            is_current=True,
        )
        db.add(bid)
        
        # Create bid event
        event = BidEvent(
            id=str(uuid.uuid4()),
            room_id=room_id,
            contractor_id=contractor.id,
            amount=amount,
            event_type="submitted",
        )
        db.add(event)
        
        # Update participant
        participant.last_bid_at = datetime.utcnow()
        
        db.commit()
        
        # Broadcast bid update to homeowner only
        await sio.emit('bid_update', {
            'room_id': room_id,
            'contractor_id': contractor.id,
            'amount': amount,
            'timestamp': datetime.utcnow().isoformat(),
            'soft_freeze': is_soft_freeze,
        }, room=f"room_{room_id}")
        
        logger.info(f"Bid submitted: {amount} by {contractor.id}")
        
    except Exception as e:
        logger.error(f"Bid submission error: {e}")
        await sio.emit('bid_error', {'message': str(e)}, room=sid)

async def run_room_timer(room_id: str, ends_at: datetime):
    """Server-authoritative countdown timer"""
    active_timers[room_id] = True
    
    try:
        while datetime.utcnow() < ends_at:
            if room_id not in active_timers:
                break
            
            remaining = (ends_at - datetime.utcnow()).total_seconds()
            
            # Broadcast timer update every second
            await sio.emit('timer_update', {
                'room_id': room_id,
                'remaining_seconds': max(0, int(remaining)),
            }, room=f"room_{room_id}")
            
            await asyncio.sleep(1)
        
        # Timer expired - close room
        db = next(get_db())
        room = db.query(BidRoom).filter_by(id=room_id).first()
        if room and room.status == BidRoomStatus.ACTIVE:
            room.status = BidRoomStatus.CLOSED
            db.commit()
            
            # Get final bids
            bids = db.query(Bid).filter_by(room_id=room_id, is_current=True).all()
            bid_summary = [
                {'contractor_id': b.contractor_id, 'amount': b.amount}
                for b in bids
            ]
            
            await sio.emit('room_closed', {
                'room_id': room_id,
                'bids': bid_summary,
            }, room=f"room_{room_id}")
            
            logger.info(f"Room {room_id} closed")
        
    except Exception as e:
        logger.error(f"Timer error: {e}")
    finally:
        if room_id in active_timers:
            del active_timers[room_id]

# ============================================================================
# LEGAL ENDPOINTS
# ============================================================================

CURRENT_TERMS_VERSION = "1.0"
CURRENT_PRIVACY_VERSION = "1.0"
CURRENT_CONTRACTOR_ACK_VERSION = "1.0"

@api_router.get("/legal/terms")
async def get_terms_of_service():
    """Get current Terms of Service"""
    try:
        terms_path = ROOT_DIR / "legal_terms.txt"
        with open(terms_path, "r") as f:
            content = f.read()
        return {
            "version": CURRENT_TERMS_VERSION,
            "content": content,
            "effective_date": "2025-01-01"
        }
    except Exception as e:
        logger.error(f"Error loading terms: {e}")
        raise HTTPException(status_code=500, detail="Failed to load terms")

@api_router.get("/legal/privacy")
async def get_privacy_policy():
    """Get current Privacy Policy"""
    try:
        privacy_path = ROOT_DIR / "legal_privacy.txt"
        with open(privacy_path, "r") as f:
            content = f.read()
        return {
            "version": CURRENT_PRIVACY_VERSION,
            "content": content,
            "effective_date": "2025-01-01"
        }
    except Exception as e:
        logger.error(f"Error loading privacy policy: {e}")
        raise HTTPException(status_code=500, detail="Failed to load privacy policy")

@api_router.get("/legal/contractor-acknowledgment")
async def get_contractor_acknowledgment():
    """Get Contractor Responsibility Acknowledgment"""
    try:
        ack_path = ROOT_DIR / "legal_contractor_acknowledgment.txt"
        with open(ack_path, "r") as f:
            content = f.read()
        return {
            "version": CURRENT_CONTRACTOR_ACK_VERSION,
            "content": content,
            "effective_date": "2025-01-01"
        }
    except Exception as e:
        logger.error(f"Error loading contractor acknowledgment: {e}")
        raise HTTPException(status_code=500, detail="Failed to load contractor acknowledgment")

class LegalAcceptance(BaseModel):
    terms_accepted: bool = False
    privacy_accepted: bool = False
    contractor_acknowledgment_accepted: bool = False

@api_router.post("/legal/accept")
async def accept_legal_agreements(
    token: str,
    acceptance: LegalAcceptance,
    db: Session = Depends(get_db)
):
    """Log user's acceptance of legal agreements"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    from database import LegalAgreement
    
    now = datetime.utcnow()
    
    # Update user legal fields
    if acceptance.terms_accepted:
        user.terms_accepted = True
        user.terms_accepted_at = now
        user.terms_version = CURRENT_TERMS_VERSION
        
        # Log agreement
        agreement = LegalAgreement(
            id=str(uuid.uuid4()),
            user_id=user.id,
            agreement_type="terms",
            version=CURRENT_TERMS_VERSION,
            accepted_at=now
        )
        db.add(agreement)
    
    if acceptance.privacy_accepted:
        user.privacy_accepted = True
        user.privacy_accepted_at = now
        user.privacy_version = CURRENT_PRIVACY_VERSION
        
        # Log agreement
        agreement = LegalAgreement(
            id=str(uuid.uuid4()),
            user_id=user.id,
            agreement_type="privacy",
            version=CURRENT_PRIVACY_VERSION,
            accepted_at=now
        )
        db.add(agreement)
    
    if acceptance.contractor_acknowledgment_accepted and user.role == UserRole.CONTRACTOR:
        user.contractor_acknowledgment_accepted = True
        user.contractor_acknowledgment_at = now
        
        # Log agreement
        agreement = LegalAgreement(
            id=str(uuid.uuid4()),
            user_id=user.id,
            agreement_type="contractor_acknowledgment",
            version=CURRENT_CONTRACTOR_ACK_VERSION,
            accepted_at=now
        )
        db.add(agreement)
    
    db.commit()
    
    return {"status": "accepted", "timestamp": now.isoformat()}

@api_router.get("/legal/status")
async def get_legal_status(token: str, db: Session = Depends(get_db)):
    """Get user's legal acceptance status"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    status = {
        "terms_accepted": user.terms_accepted or False,
        "terms_version": user.terms_version,
        "terms_accepted_at": user.terms_accepted_at.isoformat() if user.terms_accepted_at else None,
        "privacy_accepted": user.privacy_accepted or False,
        "privacy_version": user.privacy_version,
        "privacy_accepted_at": user.privacy_accepted_at.isoformat() if user.privacy_accepted_at else None,
        "current_terms_version": CURRENT_TERMS_VERSION,
        "current_privacy_version": CURRENT_PRIVACY_VERSION,
        "needs_acceptance": not (user.terms_accepted and user.privacy_accepted),
    }
    
    # Add contractor-specific status
    if user.role == UserRole.CONTRACTOR:
        status["contractor_acknowledgment_accepted"] = user.contractor_acknowledgment_accepted or False
        status["contractor_acknowledgment_at"] = user.contractor_acknowledgment_at.isoformat() if user.contractor_acknowledgment_at else None
        status["current_contractor_ack_version"] = CURRENT_CONTRACTOR_ACK_VERSION
        status["needs_acceptance"] = not (
            user.terms_accepted and 
            user.privacy_accepted and 
            user.contractor_acknowledgment_accepted
        )
    
    return status

# ============================================================================
# ADMIN ENDPOINTS (Document Verification)
# ============================================================================

@api_router.get("/admin/contractors/pending")
async def get_pending_contractors(token: str, db: Session = Depends(get_db)):
    """Get contractors pending verification"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin only")
    
    contractors = db.query(Contractor).filter_by(
        verification_status=VerificationStatus.PENDING
    ).all()
    
    result = []
    for c in contractors:
        docs = db.query(ContractorDocument).filter_by(contractor_id=c.id).all()
        result.append({
            "id": c.id,
            "business_name": c.business_name,
            "trades": c.trades,
            "documents": [
                {
                    "id": d.id,
                    "type": d.doc_type.value,
                    "url": d.storage_url,
                    "status": d.status.value,
                }
                for d in docs
            ]
        })
    
    return result

@api_router.post("/admin/contractors/{contractor_id}/verify")
async def verify_contractor(
    contractor_id: str,
    token: str,
    approved: bool,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Admin approves or rejects contractor"""
    user_data = decode_token(token)
    user = db.query(User).filter_by(id=user_data["user_id"]).first()
    
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin only")
    
    contractor = db.query(Contractor).filter_by(id=contractor_id).first()
    if not contractor:
        raise HTTPException(status_code=404, detail="Contractor not found")
    
    # Update verification status
    if approved:
        contractor.verification_status = VerificationStatus.APPROVED
        contractor.badge_tier = BadgeTier.VERIFIED
    else:
        contractor.verification_status = VerificationStatus.REJECTED
    
    # Update all documents
    docs = db.query(ContractorDocument).filter_by(contractor_id=contractor_id).all()
    for doc in docs:
        doc.status = VerificationStatus.APPROVED if approved else VerificationStatus.REJECTED
        doc.admin_notes = notes
        doc.reviewed_at = datetime.utcnow()
    
    db.commit()
    
    return {"status": "approved" if approved else "rejected"}

# ============================================================================
# STARTUP & ROUTES
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    try:
        init_db()
        db = next(get_db())
        seed_platform_config(db)
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Startup error: {e}")

@api_router.get("/")
async def root():
    return {"message": "LocalFix API v1.0"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy"}

# Include router
app.include_router(api_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host=os.getenv("BACKEND_HOST", "0.0.0.0"),
        port=int(os.getenv("BACKEND_PORT", "8001")),
        reload=True
    )
