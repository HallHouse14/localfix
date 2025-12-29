// Type definitions for LocalFix

export type UserRole = 'homeowner' | 'contractor' | 'admin';

export type JobStatus = 'draft' | 'posted' | 'in_bidding' | 'hired' | 'in_progress' | 'completed' | 'cancelled';

export type BidRoomStatus = 'pending' | 'active' | 'closed';

export type VerificationStatus = 'pending' | 'approved' | 'rejected';

export type AvailabilityStatus = 'available_now' | 'available_2hrs' | 'scheduled' | 'offline';

export type Trade = 'plumbing' | 'electrical' | 'lawn_landscaping' | 'painting' | 'general_handyman';

export interface User {
  id: string;
  name: string;
  role: UserRole;
  email?: string;
  phone?: string;
  contractor_profile?: ContractorProfile;
}

export interface ContractorProfile {
  id: string;
  business_name: string;
  trades: Trade[];
  availability_status: AvailabilityStatus;
  verification_status: VerificationStatus;
  badge_tier: string;
  rating: number;
}

export interface Job {
  id: string;
  title: string;
  description: string;
  trade: Trade;
  address: {
    street: string;
    city: string;
    state: string;
    zip: string;
  };
  media_urls: string[];
  status: JobStatus;
  created_at: string;
}

export interface BidRoom {
  id: string;
  job_id: string;
  duration_minutes: number;
  status: BidRoomStatus;
  started_at?: string;
  ends_at?: string;
  invited_count: number;
  joined_count: number;
  bids: Bid[];
}

export interface Bid {
  contractor_id: string;
  amount: number;
  submitted_at: string;
}

export interface Message {
  id: string;
  job_id: string;
  sender_id: string;
  content: string;
  created_at: string;
}

export interface LoginCredentials {
  identifier: string;
  password: string;
}

export interface RegisterData {
  name: string;
  role: UserRole;
  phone?: string;
  email?: string;
  password: string;
}
