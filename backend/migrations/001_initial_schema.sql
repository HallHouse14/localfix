-- LocalFix Initial Database Schema
-- Run this in your Supabase SQL Editor
-- Postgres 15+ compatible

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create ENUM types
-- IMPORTANT: SQLAlchemy creates enum types using lowercase Python class names (no underscores)
-- These must match exactly: UserRole -> userrole, BidRoomStatus -> bidroomstatus, etc.
CREATE TYPE userrole AS ENUM ('homeowner', 'contractor', 'admin');
CREATE TYPE availabilitystatus AS ENUM ('available_now', 'available_2hrs', 'scheduled', 'offline');
CREATE TYPE verificationstatus AS ENUM ('pending', 'approved', 'rejected');
CREATE TYPE badgetier AS ENUM ('none', 'verified', 'verified_plus');
CREATE TYPE jobstatus AS ENUM ('draft', 'posted', 'in_bidding', 'hired', 'in_progress', 'completed', 'cancelled');
CREATE TYPE bidroomstatus AS ENUM ('pending', 'active', 'closed');
CREATE TYPE participantstatus AS ENUM ('invited', 'joined', 'left');
CREATE TYPE documenttype AS ENUM ('id', 'license', 'insurance');
CREATE TYPE paymentstatus AS ENUM ('pending', 'authorized', 'captured', 'paid_out', 'failed');
CREATE TYPE trade AS ENUM ('plumbing', 'electrical', 'lawn_landscaping');

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    role user_role NOT NULL,
    phone VARCHAR(20) UNIQUE,
    email VARCHAR(255) UNIQUE,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Legal acceptance tracking
    terms_accepted BOOLEAN DEFAULT FALSE,
    terms_accepted_at TIMESTAMPTZ,
    terms_version VARCHAR(10),
    privacy_accepted BOOLEAN DEFAULT FALSE,
    privacy_accepted_at TIMESTAMPTZ,
    privacy_version VARCHAR(10),
    contractor_acknowledgment_accepted BOOLEAN DEFAULT FALSE,
    contractor_acknowledgment_at TIMESTAMPTZ,
    
    -- Auth metadata (for Supabase Auth integration)
    auth_user_id UUID UNIQUE,
    
    -- Indexes
    CONSTRAINT users_email_or_phone CHECK (email IS NOT NULL OR phone IS NOT NULL)
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_auth_user_id ON users(auth_user_id);

-- Contractors table
CREATE TABLE contractors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    business_name VARCHAR(255) NOT NULL,
    trades JSONB NOT NULL DEFAULT '[]',
    service_area_memphis BOOLEAN DEFAULT TRUE,
    availability_status availability_status DEFAULT 'offline',
    verification_status verification_status DEFAULT 'pending',
    badge_tier badge_tier DEFAULT 'none',
    stripe_connect_id VARCHAR(255),
    rating DECIMAL(3,2) DEFAULT 0.0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_contractors_user_id ON contractors(user_id);
CREATE INDEX idx_contractors_verification ON contractors(verification_status);
CREATE INDEX idx_contractors_availability ON contractors(availability_status);

-- Contractor documents table
CREATE TABLE contractor_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contractor_id UUID NOT NULL REFERENCES contractors(id) ON DELETE CASCADE,
    doc_type document_type NOT NULL,
    storage_url TEXT NOT NULL,
    status verification_status DEFAULT 'pending',
    admin_notes TEXT,
    uploaded_at TIMESTAMPTZ DEFAULT NOW(),
    reviewed_at TIMESTAMPTZ
);

CREATE INDEX idx_contractor_docs_contractor ON contractor_documents(contractor_id);
CREATE INDEX idx_contractor_docs_status ON contractor_documents(status);

-- Jobs table
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    homeowner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    trade trade NOT NULL,
    memphis_address JSONB NOT NULL,
    media_urls JSONB DEFAULT '[]',
    status job_status DEFAULT 'draft',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_jobs_homeowner ON jobs(homeowner_id);
CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_trade ON jobs(trade);
CREATE INDEX idx_jobs_created_at ON jobs(created_at DESC);

-- Bid rooms table
CREATE TABLE bid_rooms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes IN (5, 10, 15)),
    status bid_room_status DEFAULT 'pending',
    started_at TIMESTAMPTZ,
    ends_at TIMESTAMPTZ,
    invited_count INTEGER DEFAULT 0 CHECK (invited_count <= 8),
    joined_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_bid_rooms_job ON bid_rooms(job_id);
CREATE INDEX idx_bid_rooms_status ON bid_rooms(status);

-- Bid room participants table
CREATE TABLE bid_room_participants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    room_id UUID NOT NULL REFERENCES bid_rooms(id) ON DELETE CASCADE,
    contractor_id UUID NOT NULL REFERENCES contractors(id) ON DELETE CASCADE,
    invited_at TIMESTAMPTZ DEFAULT NOW(),
    joined_at TIMESTAMPTZ,
    last_bid_at TIMESTAMPTZ,
    status participant_status DEFAULT 'invited',
    
    UNIQUE(room_id, contractor_id)
);

CREATE INDEX idx_participants_room ON bid_room_participants(room_id);
CREATE INDEX idx_participants_contractor ON bid_room_participants(contractor_id);

-- Bids table (current bids)
CREATE TABLE bids (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    room_id UUID NOT NULL REFERENCES bid_rooms(id) ON DELETE CASCADE,
    contractor_id UUID NOT NULL REFERENCES contractors(id) ON DELETE CASCADE,
    amount DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    is_current BOOLEAN DEFAULT TRUE
);

-- Create partial unique index for current bids
-- Only one current bid per contractor per room
CREATE UNIQUE INDEX uniq_current_bid_per_contractor_per_room
    ON bids(room_id, contractor_id)
    WHERE is_current = TRUE;

CREATE INDEX idx_bids_room ON bids(room_id);
CREATE INDEX idx_bids_contractor ON bids(contractor_id);
CREATE INDEX idx_bids_current ON bids(room_id, is_current) WHERE is_current = TRUE;

-- Bid events table (bid history)
CREATE TABLE bid_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    room_id UUID NOT NULL REFERENCES bid_rooms(id) ON DELETE CASCADE,
    contractor_id UUID NOT NULL REFERENCES contractors(id) ON DELETE CASCADE,
    amount DECIMAL(10,2) NOT NULL,
    event_type VARCHAR(20) NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_bid_events_room ON bid_events(room_id, timestamp);
CREATE INDEX idx_bid_events_contractor ON bid_events(contractor_id);

-- Contracts table
CREATE TABLE contracts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
    contractor_id UUID NOT NULL REFERENCES contractors(id) ON DELETE CASCADE,
    hired_amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    stripe_payment_intent_id VARCHAR(255),
    authorized_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_contracts_job ON contracts(job_id);
CREATE INDEX idx_contracts_contractor ON contracts(contractor_id);
CREATE INDEX idx_contracts_status ON contracts(status);

-- Payments table
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contract_id UUID NOT NULL UNIQUE REFERENCES contracts(id) ON DELETE CASCADE,
    amount DECIMAL(10,2) NOT NULL,
    platform_fee_amount DECIMAL(10,2) NOT NULL,
    contractor_payout DECIMAL(10,2) NOT NULL,
    stripe_payment_intent_id VARCHAR(255) NOT NULL,
    stripe_transfer_id VARCHAR(255),
    status payment_status DEFAULT 'pending',
    authorized_at TIMESTAMPTZ,
    captured_at TIMESTAMPTZ,
    paid_out_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_payments_contract ON payments(contract_id);
CREATE INDEX idx_payments_status ON payments(status);

-- Messages table
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_messages_job ON messages(job_id, created_at);
CREATE INDEX idx_messages_sender ON messages(sender_id);

-- Legal agreements log table
CREATE TABLE legal_agreements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    agreement_type VARCHAR(50) NOT NULL,
    version VARCHAR(10) NOT NULL,
    accepted_at TIMESTAMPTZ DEFAULT NOW(),
    ip_address VARCHAR(45),
    user_agent TEXT
);

CREATE INDEX idx_legal_agreements_user ON legal_agreements(user_id);
CREATE INDEX idx_legal_agreements_type ON legal_agreements(agreement_type);

-- Platform configuration table
CREATE TABLE platform_config (
    id VARCHAR(50) PRIMARY KEY DEFAULT 'default',
    memphis_zip_codes JSONB NOT NULL DEFAULT '[]',
    available_trades JSONB NOT NULL DEFAULT '[]'
);

-- Seed Greater Memphis area ZIP codes (Shelby + Fayette Counties) and trades
INSERT INTO platform_config (id, memphis_zip_codes, available_trades) VALUES (
    'default',
    '["38101", "38103", "38104", "38105", "38106", "38107", "38108", "38109",
      "38110", "38111", "38112", "38113", "38114", "38115", "38116", "38117",
      "38118", "38119", "38120", "38122", "38124", "38125", "38126", "38127",
      "38128", "38131", "38132", "38133", "38134", "38135", "38136", "38137",
      "38138", "38139", "38141", "38145", "38148", "38152",
      "38016", "38017", "38018", "38028", "38053", "38088",
      "38010", "38036", "38045", "38046", "38049", "38057", "38060", "38066", "38068", "38076"]',
    '["plumbing", "electrical", "lawn_landscaping"]'
);

-- Enable Row Level Security (RLS)
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE contractors ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE bid_rooms ENABLE ROW LEVEL SECURITY;
ALTER TABLE bids ENABLE ROW LEVEL SECURITY;
ALTER TABLE contracts ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

-- RLS Policies (basic - expand as needed)

-- Users can read their own data
CREATE POLICY "Users can view own data" ON users
    FOR SELECT USING (auth.uid() = auth_user_id);

-- Homeowners can create jobs
CREATE POLICY "Homeowners can create jobs" ON jobs
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM users 
            WHERE id = homeowner_id 
            AND auth_user_id = auth.uid() 
            AND role = 'homeowner'
        )
    );

-- Users can view jobs they're involved in
CREATE POLICY "Users can view relevant jobs" ON jobs
    FOR SELECT USING (
        homeowner_id IN (SELECT id FROM users WHERE auth_user_id = auth.uid())
        OR id IN (
            SELECT job_id FROM bid_rooms br
            JOIN bid_room_participants brp ON br.id = brp.room_id
            JOIN contractors c ON brp.contractor_id = c.id
            JOIN users u ON c.user_id = u.id
            WHERE u.auth_user_id = auth.uid()
        )
    );

-- Contractors can view bid rooms they're invited to
CREATE POLICY "Contractors can view invited bid rooms" ON bid_rooms
    FOR SELECT USING (
        id IN (
            SELECT room_id FROM bid_room_participants brp
            JOIN contractors c ON brp.contractor_id = c.id
            JOIN users u ON c.user_id = u.id
            WHERE u.auth_user_id = auth.uid()
        )
        OR job_id IN (
            SELECT id FROM jobs WHERE homeowner_id IN (
                SELECT id FROM users WHERE auth_user_id = auth.uid()
            )
        )
    );

-- Grant access to authenticated users
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO authenticated;

-- Success message
DO $$
BEGIN
    RAISE NOTICE 'LocalFix database schema created successfully!';
    RAISE NOTICE 'Next steps:';
    RAISE NOTICE '1. Enable Supabase Auth';
    RAISE NOTICE '2. Create Storage bucket: job-media';
    RAISE NOTICE '3. Update backend .env with Supabase credentials';
END $$;
