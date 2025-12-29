#!/usr/bin/env python3
"""
LocalFix Memphis Beta Seed Script
Creates test users for Memphis beta testing
"""
import os
import sys
from datetime import datetime, timedelta
import uuid
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))

load_dotenv()

from database import SessionLocal, User, Contractor, Job, PlatformConfig, UserRole, Trade

def seed_beta_users():
    """Create beta test users for Memphis launch"""
    db = SessionLocal()
    
    try:
        print("🌱 Seeding LocalFix Memphis Beta Data...\n")
        
        # Check if platform config exists
        config = db.query(PlatformConfig).filter_by(id="default").first()
        if not config:
            print("❌ Platform config not found. Run migrations first.")
            return
        
        print("✅ Platform config loaded")
        print(f"   Memphis ZIP codes: {len(config.memphis_zip_codes)}")
        print(f"   Available trades: {config.available_trades}\n")
        
        # Create homeowners
        print("👥 Creating homeowner accounts...")
        
        homeowners = [
            {
                "name": "Sarah Johnson",
                "email": "sarah@memphislocal.com",
                "phone": "(901) 555-0101",
            },
            {
                "name": "Michael Davis",
                "email": "michael@memphishomes.com",
                "phone": "(901) 555-0102",
            },
            {
                "name": "Jennifer Williams",
                "email": "jennifer@midsouthprop.com",
                "phone": "(901) 555-0103",
            },
        ]
        
        created_homeowners = []
        for ho_data in homeowners:
            # Check if exists
            existing = db.query(User).filter(
                (User.email == ho_data["email"]) | (User.phone == ho_data["phone"])
            ).first()
            
            if existing:
                print(f"   ⏭️  {ho_data['name']} already exists")
                created_homeowners.append(existing)
                continue
            
            homeowner = User(
                id=str(uuid.uuid4()),
                name=ho_data["name"],
                email=ho_data["email"],
                phone=ho_data["phone"],
                role=UserRole.HOMEOWNER,
                terms_accepted=True,
                terms_accepted_at=datetime.utcnow(),
                terms_version="1.0",
                privacy_accepted=True,
                privacy_accepted_at=datetime.utcnow(),
                privacy_version="1.0",
            )
            db.add(homeowner)
            created_homeowners.append(homeowner)
            print(f"   ✅ Created: {ho_data['name']}")
        
        db.flush()
        
        # Create contractors
        print("\n🔨 Creating contractor accounts...")
        
        contractors_data = [
            {
                "name": "Mike's Plumbing",
                "email": "mike@mikesplumbing.com",
                "phone": "(901) 555-0201",
                "business_name": "Mike's Plumbing Services",
                "trades": ["plumbing"],
            },
            {
                "name": "Johnson Electric",
                "email": "contact@johnsonelectric.com",
                "phone": "(901) 555-0202",
                "business_name": "Johnson Electric LLC",
                "trades": ["electrical"],
            },
            {
                "name": "Green Thumb Landscaping",
                "email": "info@greenthumbmemphis.com",
                "phone": "(901) 555-0203",
                "business_name": "Green Thumb Landscaping",
                "trades": ["lawn_landscaping"],
            },
            {
                "name": "Memphis Home Services",
                "email": "memphishomeservices@gmail.com",
                "phone": "(901) 555-0204",
                "business_name": "Memphis Home Services",
                "trades": ["plumbing", "electrical"],
            },
            {
                "name": "Elite Electrical",
                "email": "elite@eliteelectricalmemphis.com",
                "phone": "(901) 555-0205",
                "business_name": "Elite Electrical Solutions",
                "trades": ["electrical"],
            },
        ]
        
        created_contractors = []
        for cont_data in contractors_data:
            # Check if exists
            existing_user = db.query(User).filter(
                (User.email == cont_data["email"]) | (User.phone == cont_data["phone"])
            ).first()
            
            if existing_user:
                print(f"   ⏭️  {cont_data['business_name']} already exists")
                if existing_user.contractor_profile:
                    created_contractors.append(existing_user.contractor_profile)
                continue
            
            # Create user
            user = User(
                id=str(uuid.uuid4()),
                name=cont_data["name"],
                email=cont_data["email"],
                phone=cont_data["phone"],
                role=UserRole.CONTRACTOR,
                terms_accepted=True,
                terms_accepted_at=datetime.utcnow(),
                terms_version="1.0",
                privacy_accepted=True,
                privacy_accepted_at=datetime.utcnow(),
                privacy_version="1.0",
                contractor_acknowledgment_accepted=True,
                contractor_acknowledgment_at=datetime.utcnow(),
            )
            db.add(user)
            db.flush()
            
            # Create contractor profile
            contractor = Contractor(
                id=str(uuid.uuid4()),
                user_id=user.id,
                business_name=cont_data["business_name"],
                trades=cont_data["trades"],
                service_area_memphis=True,
                verification_status="approved",  # Pre-approved for beta
                badge_tier="verified",
                rating=4.5,
            )
            db.add(contractor)
            created_contractors.append(contractor)
            print(f"   ✅ Created: {cont_data['business_name']} ({', '.join(cont_data['trades'])})")
        
        db.flush()
        
        # Create sample jobs
        print("\n📋 Creating sample jobs...")
        
        sample_jobs = [
            {
                "title": "Fix Leaking Kitchen Faucet",
                "description": "Kitchen faucet has been dripping for a week. Need it fixed ASAP.",
                "trade": "plumbing",
                "address": {
                    "street": "123 Beale Street",
                    "city": "Memphis",
                    "state": "TN",
                    "zip": "38103"
                },
            },
            {
                "title": "Install Ceiling Fan in Master Bedroom",
                "description": "Need a new ceiling fan installed. I have the fan already.",
                "trade": "electrical",
                "address": {
                    "street": "456 Poplar Avenue",
                    "city": "Memphis",
                    "state": "TN",
                    "zip": "38111"
                },
            },
            {
                "title": "Weekly Lawn Mowing Service",
                "description": "Looking for regular lawn maintenance. Small front and back yard.",
                "trade": "lawn_landscaping",
                "address": {
                    "street": "789 Union Avenue",
                    "city": "Memphis",
                    "state": "TN",
                    "zip": "38112"
                },
            },
        ]
        
        for i, job_data in enumerate(sample_jobs):
            homeowner = created_homeowners[i % len(created_homeowners)]
            
            job = Job(
                id=str(uuid.uuid4()),
                homeowner_id=homeowner.id,
                title=job_data["title"],
                description=job_data["description"],
                trade=Trade(job_data["trade"]),
                memphis_address=job_data["address"],
                status="posted",
            )
            db.add(job)
            print(f"   ✅ Created: {job_data['title']}")
        
        # Create admin user
        print("\n👑 Creating admin account...")
        
        admin_email = "admin@localfix.com"
        existing_admin = db.query(User).filter_by(email=admin_email).first()
        
        if existing_admin:
            print(f"   ⏭️  Admin already exists")
        else:
            admin = User(
                id=str(uuid.uuid4()),
                name="LocalFix Admin",
                email=admin_email,
                phone="(901) 555-0000",
                role=UserRole.ADMIN,
                terms_accepted=True,
                terms_accepted_at=datetime.utcnow(),
                terms_version="1.0",
                privacy_accepted=True,
                privacy_accepted_at=datetime.utcnow(),
                privacy_version="1.0",
            )
            db.add(admin)
            print(f"   ✅ Created: LocalFix Admin")
        
        db.commit()
        
        print("\n" + "="*50)
        print("✨ Beta seed complete!")
        print("="*50)
        print(f"\n📊 Summary:")
        print(f"   • {len(created_homeowners)} homeowners")
        print(f"   • {len(created_contractors)} contractors")
        print(f"   • {len(sample_jobs)} sample jobs")
        print(f"   • 1 admin account")
        print(f"\n🔑 Test Credentials:")
        print(f"   Admin: admin@localfix.com")
        print(f"   Homeowner: sarah@memphislocal.com")
        print(f"   Contractor: mike@mikesplumbing.com")
        print(f"\n💡 Tip: Use 'password123' for all test accounts in your auth system")
        print("\n🚀 Ready for Memphis beta testing!\n")
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ Error: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_beta_users()
