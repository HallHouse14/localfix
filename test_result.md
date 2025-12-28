#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the `testing_agent` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called `test_result.md`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data. 
# The testing data must be entered in yaml format Below is the data structure:
# 
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between agents"

# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the `test_result.md` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set `needs_retesting` to true for tasks that need testing
#    - Update the `test_plan` section to guide testing priorities
#    - Add a message to `agent_communication` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If a user reports an issue with a task that was marked as working, increment the stuck_count
#    - Whenever user reports issue in the app, if we have testing agent and task_result.md file so find the appropriate task for that and append in status_history of that task to contain the user concern and problem as well 
#
# 3. Track Stuck Tasks:
#    - Monitor which tasks have high stuck_count values or where you are fixing same issue again and again, analyze that when you read task_result.md
#    - For persistent issues, use websearch tool to find solutions
#    - Pay special attention to tasks in the stuck_tasks list
#    - When you fix an issue with a stuck task, don't reset the stuck_count until the testing agent confirms it's working
#
# 4. Provide Context to Testing Agent:
#    - When calling the testing agent, provide clear instructions about:
#      - Which tasks need testing (reference the test_plan)
#      - Any authentication details or configuration needed
#      - Specific test scenarios to focus on
#      - Any known issues or edge cases to verify
#
# 5. Call the testing agent with specific instructions referring to test_result.md
#
# IMPORTANT: Main agent must ALWAYS update test_result.md BEFORE calling the testing agent, as it relies on this file to understand what to test next.

#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================



#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================

user_problem_statement: "Build BidRoom - iOS-first app for Memphis, TN. Local services marketplace where homeowners post jobs and contractors compete in live timed bidding rooms. Two roles: Homeowner and Contractor. Admin web dashboard for verification. Launch trades: Plumbing, Electrical, Lawn/Landscaping. Memphis-only with real-time bid rooms (Socket.IO), contractor verification, Stripe payments (manual capture + Connect), and pay-per-win business model (10% fee capped at $200)."

backend:
  - task: "Database setup and schema"
    implemented: true
    working: true
    file: "/app/backend/database.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        - working: true
          agent: "main"
          comment: "Created PostgreSQL database with SQLAlchemy ORM. Full relational schema with users, contractors, jobs, bid_rooms, bids, bid_events, contracts, payments, messages. Memphis ZIP codes seeded in platform_config. Database initialized successfully."

  - task: "Authentication (register/login)"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        - working: true
          agent: "main"
          comment: "Implemented JWT-based auth with register and login endpoints. Tested via curl - homeowner registration and login working correctly. Token generation and validation working."

  - task: "User management endpoints"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        - working: true
          agent: "main"
          comment: "GET /api/users/me endpoint working. Returns user info including contractor profile if applicable. Tested successfully."

  - task: "Contractor profile management"
    implemented: true
    working: "NA"
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Created endpoints for contractor profile creation and availability updates. Need to test contractor registration flow and profile setup."

  - task: "Job posting endpoints"
    implemented: true
    working: "NA"
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Implemented job CRUD endpoints with Memphis ZIP validation. Media upload endpoint ready (placeholder mode without Supabase). Needs testing."

  - task: "Bid room management"
    implemented: true
    working: "NA"
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Created bid room endpoints: create, join, start, get details. Enforces 2-8 contractors, duration validation (5/10/15 min). Needs integration testing."

  - task: "Real-time bidding (Socket.IO)"
    implemented: true
    working: "NA"
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Implemented Socket.IO server with events: join_room, submit_bid, timer_update, bid_update, room_closed. Server-authoritative timer with 1 bid per 10 sec rate limit. Soft freeze last 20 sec. Needs end-to-end testing with frontend."

  - task: "Payment endpoints (Stripe ready)"
    implemented: true
    working: "NA"
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "medium"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Stripe integration ready but in placeholder mode. PaymentIntent creation with manual capture, platform fee calculation (10% capped at $200), and Stripe Connect transfer implemented. Needs Stripe keys to test fully."

  - task: "Admin verification endpoints"
    implemented: true
    working: "NA"
    file: "/app/backend/server.py"
    stuck_count: 0
    priority: "low"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Admin endpoints created: get pending contractors, approve/reject verification. Document upload ready. Admin web dashboard not built yet."

frontend:
  - task: "Auth flow (login/register)"
    implemented: true
    working: "NA"
    file: "/app/frontend/app/auth/"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Created login and register screens with role selection (homeowner/contractor). Auth context with JWT storage. Needs testing with backend integration."

  - task: "Role-based navigation"
    implemented: true
    working: "NA"
    file: "/app/frontend/app/(tabs)/"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Tab navigation implemented with different views for homeowner (Jobs, Post Job, Account) and contractor (Bid Rooms, Profile, Account). Needs testing."

  - task: "Homeowner job posting"
    implemented: true
    working: "NA"
    file: "/app/frontend/app/(tabs)/post-job.tsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Job posting wizard with trade selection, description, Memphis address validation, and photo upload (Expo ImagePicker). Form validation included. Needs end-to-end testing."

  - task: "Job listing screen"
    implemented: true
    working: "NA"
    file: "/app/frontend/app/(tabs)/home.tsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Home screen shows jobs (homeowner) or bid invitations (contractor). Status badges, pull-to-refresh. Needs backend integration testing."

  - task: "Contractor profile screen"
    implemented: true
    working: "NA"
    file: "/app/frontend/app/(tabs)/profile.tsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Contractor profile with availability toggle (available now, 2 hours, scheduled, offline), trades display, verification badge, rating. Needs testing."

  - task: "API service layer"
    implemented: true
    working: "NA"
    file: "/app/frontend/src/services/api.ts"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Complete API service with token management, all endpoints wrapped. AsyncStorage integration for token persistence. Needs integration testing."

  - task: "Socket.IO real-time hook"
    implemented: true
    working: "NA"
    file: "/app/frontend/src/hooks/useBidRoom.ts"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Custom hook for bid room Socket.IO connection. Events: join_room, submit_bid, timer_update, bid_update, room_closed. Needs testing with live bid room."

  - task: "Live bid room UI"
    implemented: false
    working: "NA"
    file: "not_created"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Not yet implemented. Need to create bid room screen with live timer, bid submission, bid list, and real-time updates."

  - task: "Contractor map view"
    implemented: false
    working: "NA"
    file: "not_created"
    stuck_count: 0
    priority: "low"
    needs_retesting: false
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Not yet implemented. Need to create map view for available contractors using react-native-maps."

  - task: "In-app chat"
    implemented: false
    working: "NA"
    file: "not_created"
    stuck_count: 0
    priority: "low"
    needs_retesting: false
    status_history:
        - working: "NA"
          agent: "main"
          comment: "Not yet implemented. Need to create job-specific chat interface."

metadata:
  created_by: "main_agent"
  version: "1.0"
  test_sequence: 0
  run_ui: false
  last_updated: "2025-12-28"

test_plan:
  current_focus:
    - "Backend auth flow (register/login)"
    - "Frontend auth integration"
    - "Job posting end-to-end"
    - "Contractor profile setup"
  stuck_tasks: []
  test_all: false
  test_priority: "high_first"

agent_communication:
    - agent: "main"
      message: "MVP foundation complete. Core backend with PostgreSQL, FastAPI, Socket.IO ready. Frontend with auth, navigation, job posting, contractor profile screens built. Auth tested successfully via curl. Ready for comprehensive testing. Next steps: test full auth flow, job posting, contractor onboarding, then implement live bid room UI."
