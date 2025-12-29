# LocalFix Deployment Guide

**External Deployment on Supabase + Render/Railway**

This guide walks you through deploying LocalFix to production using Supabase (database + auth + storage) and Render or Railway (backend API).

---

## Prerequisites

- Supabase account: https://supabase.com
- Render account: https://render.com OR Railway account: https://railway.app
- Stripe account: https://stripe.com
- Apple Developer account (for iOS TestFlight)
- Expo account: https://expo.dev
- Git repository (GitHub, GitLab, etc.)

---

## Part 1: Supabase Setup (Database + Auth + Storage)

### Step 1: Create Supabase Project

1. Go to https://app.supabase.com
2. Click **"New Project"**
3. Name: `localfix-production`
4. Database Password: Generate a strong password and **save it securely**
5. Region: Choose closest to Memphis, TN (US East or Central)
6. Click **"Create new project"** (takes ~2 minutes)

### Step 2: Run Database Migration

1. In your Supabase project, go to **SQL Editor**
2. Click **"New query"**
3. Copy the entire contents of `/app/backend/migrations/001_initial_schema.sql`
4. Paste into the SQL editor
5. Click **"Run"** (or press Cmd/Ctrl + Enter)
6. You should see: "LocalFix database schema created successfully!"

**Verify:**
- Go to **Table Editor** in left sidebar
- You should see 14 tables: `users`, `contractors`, `jobs`, `bid_rooms`, etc.

### Step 3: Configure Authentication

1. Go to **Authentication** > **Providers** in left sidebar
2. **Email/Password:** Enable
   - Turn on "Enable Email provider"
   - Turn on "Confirm email" (recommended)
3. **Phone (Optional but Recommended):**
   - Turn on "Enable Phone provider"
   - Configure Twilio:
     - Get Twilio Account SID and Auth Token from https://console.twilio.com
     - Add to Supabase Phone settings
     - Test with your phone number
4. **JWT Settings:**
   - Go to **Authentication** > **Settings**
   - Note the "JWT Expiry" (default 3600 = 1 hour, increase to 86400 = 24 hours if needed)

### Step 4: Set Up Storage

1. Go to **Storage** in left sidebar
2. Click **"Create a new bucket"**
3. Name: `job-media`
4. Public bucket: **ON** (policy controls actual access)
5. Click **"Create bucket"**
6. Click on `job-media` bucket > **Policies**
7. Add policies (run in SQL Editor):
   ```sql
   -- Allow authenticated users to upload
   CREATE POLICY "Authenticated users can upload"
   ON storage.objects
   FOR INSERT
   TO authenticated
   WITH CHECK (bucket_id = 'job-media');

   -- Allow public read access
   CREATE POLICY "Public read access"
   ON storage.objects
   FOR SELECT
   TO anon
   USING (bucket_id = 'job-media');
   ```

### Step 5: Get Supabase Credentials

1. Go to **Project Settings** (gear icon) > **API**
2. Note these values:
   - **Project URL:** `https://[project-ref].supabase.co`
   - **anon/public key:** `eyJhbGc...` (long token)
   - **service_role key:** `eyJhbGc...` (different long token - **keep secret!**)
3. Go to **Project Settings** > **Database**
4. Scroll to **Connection string** > **URI**
5. **IMPORTANT:** Use the **Direct connection** URI, NOT the pooler (PgBouncer)
   - Copy: `postgresql://postgres:[YOUR-PASSWORD]@db.[project-ref].supabase.co:5432/postgres`
   - Do NOT use: `postgresql://postgres.[project-ref]:[YOUR-PASSWORD]@...pooler.supabase.com:6543/postgres`
6. Replace `[YOUR-PASSWORD]` with the database password you set in Step 1

**Save all these credentials - you'll need them next!**

---

## Part 2: Backend Deployment (Render or Railway)

### Option A: Deploy to Render

#### Step 1: Prepare Repository

1. Push your code to GitHub/GitLab
2. Make sure `.env.example` files are in the repo
3. Make sure `/app/Procfile` exists at project root

#### Step 2: Create Web Service

1. Go to https://dashboard.render.com
2. Click **"New +"** > **"Web Service"**
3. Connect your Git repository
4. Select the LocalFix repository
5. Configure:
   - **Name:** `localfix-api`
   - **Region:** Oregon (closest to West) or Ohio (East)
   - **Branch:** `main`
   - **Root Directory:** Leave blank
   - **Runtime:** Python 3
   - **Build Command:** `cd backend && pip install -r requirements.txt`
   - **Start Command:** `cd backend && uvicorn server:app --host 0.0.0.0 --port $PORT --workers 2`
6. Click **"Advanced"** > **"Add Environment Variable"**

#### Step 3: Add Environment Variables

Add each variable from `/app/backend/.env.example`:

```
DATABASE_URL=postgresql://postgres:[YOUR-PASSWORD]@db.[project-ref].supabase.co:5432/postgres
SUPABASE_URL=https://[project-ref].supabase.co
SUPABASE_ANON_KEY=your_anon_key_from_supabase
SUPABASE_SERVICE_KEY=your_service_role_key_from_supabase
JWT_SECRET=generate-random-32-char-string
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
STRIPE_SECRET_KEY=sk_test_your_stripe_test_key
STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_test_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8001
ENVIRONMENT=production
CORS_ORIGINS=https://your-app-domain.com,http://localhost:3000
WEBSOCKET_ALLOWED_ORIGINS=https://your-app-domain.com
```

**Important:**
- Use Render's built-in `PORT` environment variable (automatically set)
- Change `JWT_SECRET` to a random 32+ character string
- Get Stripe keys from https://dashboard.stripe.com/test/apikeys

#### Step 4: Deploy

1. Click **"Create Web Service"**
2. Render will build and deploy (takes ~3-5 minutes)
3. Once deployed, you'll get a URL: `https://localfix-api.onrender.com`
4. Test health check: `https://localfix-api.onrender.com/api/health`
5. Should return: `{"status": "healthy"}`

---

### Option B: Deploy to Railway

#### Step 1: Create Project

1. Go to https://railway.app
2. Click **"New Project"** > **"Deploy from GitHub repo"**
3. Select your LocalFix repository

#### Step 2: Configure Service

1. Railway will auto-detect Python
2. Go to **Settings** tab
3. **Start Command:** `cd backend && uvicorn server:app --host 0.0.0.0 --port $PORT --workers 2`
4. **Root Directory:** Leave blank

#### Step 3: Add Environment Variables

1. Go to **Variables** tab
2. Click **"New Variable"**
3. Add all variables from `.env.example` (same as Render above)

#### Step 4: Deploy

1. Click **"Deploy"**
2. Railway will build and deploy
3. Go to **Settings** > **Networking** > **Generate Domain**
4. You'll get a URL: `https://localfix-api.up.railway.app`
5. Test: `https://localfix-api.up.railway.app/api/health`

---

## Part 3: Stripe Configuration

### Step 1: Get API Keys

1. Go to https://dashboard.stripe.com
2. Toggle **"Test mode"** ON (top right)
3. Go to **Developers** > **API keys**
4. Copy:
   - **Publishable key:** `pk_test_...`
   - **Secret key:** `sk_test_...` (**keep secret!**)
5. Add to backend environment variables (done in Part 2)

### Step 2: Enable Stripe Connect

1. Go to **Connect** > **Settings**
2. Click **"Get started"**
3. Choose **"Express"** account type
4. Complete onboarding form
5. Once enabled, contractors can connect their bank accounts

### Step 3: Set Up Webhooks

1. Go to **Developers** > **Webhooks**
2. Click **"Add endpoint"**
3. Endpoint URL: `https://your-backend-url.onrender.com/api/webhooks/stripe`
4. Events to send: Select `payment_intent.*` and `transfer.*`
5. Click **"Add endpoint"**
6. Copy **"Signing secret"** (starts with `whsec_`)
7. Add to backend env: `STRIPE_WEBHOOK_SECRET=whsec_...`

---

## Part 4: Seed Memphis Beta Data

1. SSH into your deployed backend OR run locally with production DB connection
2. Navigate to `/app/backend`
3. Run seed script:
   ```bash
   python seed_memphis_beta.py
   ```
4. You'll see:
   ```
   🌱 Seeding LocalFix Memphis Beta Data...
   ✅ Platform config loaded
   👥 Creating homeowner accounts...
   🔨 Creating contractor accounts...
   📋 Creating sample jobs...
   👑 Creating admin account...
   ✨ Beta seed complete!
   ```
5. Test credentials created:
   - Admin: `admin@localfix.com`
   - Homeowner: `sarah@memphislocal.com`
   - Contractor: `mike@mikesplumbing.com`
   - Password: `password123` (set in your auth system)

---

## Part 5: Expo iOS Build (TestFlight)

### Step 1: Install EAS CLI

```bash
cd /app/frontend
npm install -g eas-cli
eas login
```

### Step 2: Configure app.json

1. Open `/app/frontend/app.json`
2. Update:
   ```json
   {
     "expo": {
       "name": "LocalFix",
       "slug": "localfix",
       "version": "1.0.0",
       "ios": {
         "bundleIdentifier": "com.localfix.app",
         "buildNumber": "1",
         "supportsTablet": false,
         "infoPlist": {
           "NSCameraUsageDescription": "LocalFix needs camera access to upload job photos.",
           "NSPhotoLibraryUsageDescription": "LocalFix needs photo library access to select job images.",
           "NSLocationWhenInUseUsageDescription": "LocalFix needs your location to verify Memphis service area."
         }
       },
       "extra": {
         "eas": {
           "projectId": "your-project-id-here"
         }
       }
     }
   }
   ```

### Step 3: Create .env for Production

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` with production values:
   ```
   EXPO_PUBLIC_BACKEND_URL=https://localfix-api.onrender.com
   EXPO_PUBLIC_SUPABASE_URL=https://[project-ref].supabase.co
   EXPO_PUBLIC_SUPABASE_ANON_KEY=your_anon_key
   EXPO_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_...
   EXPO_PUBLIC_APP_NAME=LocalFix
   EXPO_PUBLIC_APP_VERSION=1.0.0
   ```

### Step 4: Configure EAS Build

1. Initialize EAS:
   ```bash
   eas build:configure
   ```
2. This creates `eas.json` (already created for you)
3. Update `/app/frontend/eas.json` with your Apple ID:
   ```json
   {
     "submit": {
       "production": {
         "ios": {
           "appleId": "your-apple-id@example.com",
           "ascAppId": "your-app-store-connect-id",
           "appleTeamId": "YOUR_TEAM_ID"
         }
       }
     }
   }
   ```

### Step 5: Build for TestFlight

1. Run preview build:
   ```bash
   eas build --platform ios --profile preview
   ```
2. EAS will:
   - Bundle your app
   - Upload to EAS servers
   - Build iOS binary
   - Provide download link
3. Build takes ~10-15 minutes
4. Once complete, download the `.ipa` file

### Step 6: Submit to TestFlight

1. Option A - Manual Upload:
   - Download the `.ipa` from EAS
   - Open **Transporter** app (Mac App Store)
   - Drag `.ipa` into Transporter
   - Wait for upload to complete
   - Go to App Store Connect > TestFlight
   - Add internal testers

2. Option B - EAS Submit (easier):
   ```bash
   eas submit --platform ios --profile production
   ```
   - EAS will automatically upload to TestFlight
   - Check App Store Connect for processing status

### Step 7: Invite Beta Testers

1. Go to https://appstoreconnect.apple.com
2. Select your app
3. Go to **TestFlight** tab
4. Add internal testers:
   - Click **Internal Testing** group
   - Add email addresses
   - Testers receive TestFlight invite via email
5. They can install from TestFlight app on iPhone

---

## Part 6: Testing Production

### Backend Health Check

```bash
curl https://your-backend-url.onrender.com/api/health
# Should return: {"status":"healthy"}
```

### Register Test User

```bash
curl -X POST https://your-backend-url.onrender.com/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "phone": "+19015550123",
    "role": "homeowner",
    "password": "testpass123"
  }'
```

### Login Test

```bash
curl -X POST https://your-backend-url.onrender.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "identifier": "test@example.com",
    "password": "testpass123"
  }'
```

### Test Socket.IO Connection

In your iOS app:
1. Open the app
2. Login with test credentials
3. Check console logs for "Socket connected"

---

## Part 7: Production Checklist

### Before Going Live:

- [ ] Replace legal documents with attorney-reviewed versions
- [ ] Switch Stripe to live mode (not test mode)
- [ ] Update `CORS_ORIGINS` with actual app domain
- [ ] Enable Stripe Connect for contractor payouts
- [ ] Set up error monitoring (Sentry recommended)
- [ ] Configure Supabase RLS policies for data security
- [ ] Test contractor verification flow
- [ ] Test full bid room flow end-to-end
- [ ] Test Stripe payment authorization and capture
- [ ] Verify Memphis ZIP code validation
- [ ] Test phone OTP authentication (if enabled)
- [ ] Add privacy policy URL to App Store listing
- [ ] Set up customer support email
- [ ] Configure push notifications (optional)

### Monitoring:

1. **Supabase Dashboard:**
   - Monitor database performance
   - Check auth logs
   - Review storage usage

2. **Render/Railway Logs:**
   - Monitor API response times
   - Check for errors
   - Monitor resource usage

3. **Stripe Dashboard:**
   - Monitor payments
   - Track platform fees
   - Review dispute/chargeback status

---

## Troubleshooting

### "Database connection failed"

- Check `DATABASE_URL` format is correct
- Verify Supabase project is not paused (free tier pauses after inactivity)
- Check IP whitelist in Supabase (should allow all for Render/Railway)

### "Supabase Auth not working"

- Verify `SUPABASE_ANON_KEY` is correct (not service key)
- Check Supabase Auth providers are enabled
- Review Supabase Auth logs for errors

### "WebSocket connection failed"

- Ensure backend supports WebSocket upgrades
- Check firewall/proxy settings
- Verify `wss://` protocol in production

### "Expo build failed"

- Check `app.json` syntax is valid JSON
- Verify `bundleIdentifier` is unique
- Ensure Apple Developer account is active
- Review EAS build logs for specific errors

---

## Support Resources

- **Supabase Docs:** https://supabase.com/docs
- **Render Docs:** https://render.com/docs
- **Railway Docs:** https://docs.railway.app
- **Stripe Docs:** https://stripe.com/docs
- **Expo Docs:** https://docs.expo.dev
- **EAS Build:** https://docs.expo.dev/build/introduction/

---

## Cost Estimates (Monthly)

### MVP (Testing):
- Supabase Free: $0
- Render Free or Starter: $0-7
- Railway Free: $0 (with $5 credit)
- Stripe: Pay-as-you-go (no monthly fee)
- **Total: $0-7/month**

### Production (Low Volume):
- Supabase Pro: $25
- Render Starter: $7
- Stripe: 2.9% + $0.30 per transaction
- Apple Developer: $99/year
- **Total: ~$40/month + $99/year**

### Production (Growing):
- Supabase Pro: $25
- Render Standard: $25
- Stripe: Volume discounts available
- **Total: ~$60/month**

---

**🚀 You're ready to launch LocalFix in Memphis!**

For questions or issues, refer to the troubleshooting section or check the official documentation links above.
