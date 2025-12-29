# LocalFix - Memphis Local Services Marketplace

**iOS-first mobile app for live bidding on home services in Memphis, TN**

## Overview

LocalFix is a local services marketplace where homeowners post jobs and contractors compete in live timed bidding rooms. Think "eBay for home services" - contractors submit real-time bids while a countdown timer runs, and the homeowner watches bids come in and hires the best fit.

### Key Features

- **Live Timed Bid Rooms**: Real-time WebSocket bidding with server-authoritative countdown (5/10/15 min)
- **Memphis-Only**: Geographic restriction to Memphis, TN metro area
- **Launch Trades**: Plumbing, Electrical, Lawn/Landscaping
- **Contractor Verification**: Manual admin approval with badge tiers
- **Pay-Per-Win**: 10% platform fee (capped at $200), charged only when hired
- **Stripe Integration**: PaymentIntents with manual capture + Stripe Connect payouts
- **In-App Chat**: Job-specific messaging
- **Contractor Availability**: Real-time status (available now, 2 hours, scheduled, offline)

## Tech Stack

### Frontend
- **Expo/React Native** (iOS-first, Android compatible)
- **Expo Router** for file-based navigation
- **Socket.IO Client** for real-time bidding
- **Zustand** for state management
- **AsyncStorage** for local persistence
- **Expo Image Picker** for media upload
- **React Native Maps** for contractor location

### Backend
- **FastAPI** (Python)
- **Socket.IO** for real-time bidding
- **PostgreSQL** (via SQLAlchemy)
- **Stripe** for payments (PaymentIntents + Connect)
- **Supabase** (optional) for auth & storage

### Database
- **PostgreSQL** with relational schema
- Tables: users, contractors, jobs, bid_rooms, bids, bid_events, contracts, payments, messages

## Setup Instructions

### Prerequisites
- Node.js 18+
- Python 3.11+
- PostgreSQL 15+
- Stripe Account (for payments)
- Supabase Account (optional, for auth/storage)

### 1. Database Setup

```bash
# Start PostgreSQL
sudo service postgresql start

# Create database
sudo -u postgres psql -c "CREATE DATABASE localfix;"
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'postgres';"

# Initialize tables
cd /app/backend
python -c "from database import init_db, seed_platform_config, SessionLocal; init_db(); db = SessionLocal(); seed_platform_config(db); db.close()"
```

### 2. Backend Setup

```bash
cd /app/backend

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
# Edit .env file with your credentials:
#   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/localfix
#   SUPABASE_URL=your_supabase_url
#   SUPABASE_ANON_KEY=your_supabase_anon_key
#   STRIPE_SECRET_KEY=sk_test_... (add when ready)
#   STRIPE_PUBLISHABLE_KEY=pk_test_... (add when ready)

# Run backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### 3. Frontend Setup

```bash
cd /app/frontend

# Install dependencies
yarn install

# Configure environment
# EXPO_PUBLIC_BACKEND_URL is auto-configured

# Start Expo
yarn start
```

### 4. Stripe Integration (When Ready)

**Step 1: Get Stripe Keys**
1. Sign up at https://stripe.com
2. Get your test keys from Dashboard > Developers > API Keys
3. Add to `/app/backend/.env`:
   ```
   STRIPE_SECRET_KEY=sk_test_...
   STRIPE_PUBLISHABLE_KEY=pk_test_...
   ```

**Step 2: Set Up Stripe Connect**
1. Enable Stripe Connect in Dashboard
2. Choose "Express" account type for contractors
3. Configure webhook endpoint: `https://your-domain/api/webhooks/stripe`
4. Add webhook secret to `.env`:
   ```
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```

**Payment Flow:**
1. Homeowner hires contractor → Create PaymentIntent (capture_method='manual')
2. Authorize payment (hold funds)
3. Job in progress
4. Homeowner marks complete → Capture payment
5. Calculate platform fee: min(amount * 0.10, $200)
6. Transfer to contractor via Connect: amount - fee

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login
- `GET /api/users/me` - Get current user info

### Contractors
- `POST /api/contractors/profile` - Create contractor profile
- `POST /api/contractors/availability` - Update availability status
- `GET /api/contractors/available` - Get available contractors

### Jobs
- `POST /api/jobs` - Create job
- `GET /api/jobs` - List jobs (role-filtered)
- `GET /api/jobs/{id}` - Get job details
- `POST /api/jobs/{id}/media` - Upload job media

### Bid Rooms
- `POST /api/bid-rooms` - Create bid room
- `GET /api/bid-rooms/{id}` - Get bid room details
- `POST /api/bid-rooms/{id}/start` - Start bidding
- `POST /api/bid-rooms/{id}/join` - Contractor joins

### Contracts & Payments
- `POST /api/contracts` - Create contract (hire contractor)
- `POST /api/contracts/{id}/complete` - Mark complete & capture payment

### Admin
- `GET /api/admin/contractors/pending` - Get contractors pending verification
- `POST /api/admin/contractors/{id}/verify` - Approve/reject contractor

## Testing the App

### 1. Test Backend API

```bash
# Health check
curl http://localhost:8001/api/health

# Register homeowner
curl -X POST http://localhost:8001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "role": "homeowner",
    "email": "john@example.com",
    "password": "password123"
  }'

# Register contractor
curl -X POST http://localhost:8001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Mike's Plumbing",
    "role": "contractor",
    "email": "mike@example.com",
    "password": "password123"
  }'

# Login
curl -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "identifier": "john@example.com",
    "password": "password123"
  }'
```

## License

Copyright © 2025 LocalFix. All rights reserved.
