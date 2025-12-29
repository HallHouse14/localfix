-- LocalFix Migration: Add Painting and General Handyman trades
-- Run this AFTER 001_initial_schema.sql
-- Safe to run multiple times (uses IF NOT EXISTS)

-- Add new enum values to existing trade type
ALTER TYPE trade ADD VALUE IF NOT EXISTS 'painting';
ALTER TYPE trade ADD VALUE IF NOT EXISTS 'general_handyman';

-- Update platform_config with new trades
UPDATE platform_config
SET available_trades = '["plumbing", "electrical", "lawn_landscaping", "painting", "general_handyman"]'
WHERE id = 'default';

-- Verification
DO $$
BEGIN
    RAISE NOTICE 'Trade enum extended successfully!';
    RAISE NOTICE 'New trades available: painting, general_handyman';
END $$;
