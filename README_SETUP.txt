LIFEDROP - LOCAL SETUP
======================

1. BACK UP YOUR EXISTING DATABASE BEFORE FIRST START
   Open Command Prompt and run (adjust username if needed):
   Run backup_database.bat, or use: mysqldump -u root -p blood_bank > blood_bank_backup.sql

2. INSTALL PYTHON DEPENDENCY
   Open Command Prompt in this project folder and run:
   python -m pip install -r requirements.txt

3. START MYSQL, THEN RUN start_lifedrop.bat
   Enter your existing MySQL password when prompted. The database name defaults to blood_bank.
   server.py runs additive CREATE TABLE IF NOT EXISTS / ALTER TABLE migrations. It does not DROP tables or delete existing rows.

4. CREATE THE FIRST ADMINISTRATOR
   On server startup, a one-time admin setup key is printed in the command window. Copy it.
   Open http://127.0.0.1:8000/admin_setup.html and enter the key, administrator name, email and password.
   Once an admin exists, the setup endpoint refuses further admin creation. Keep the setup key private.

5. OPEN THE WEBSITE
   User site:       http://127.0.0.1:8000/
   User login:      http://127.0.0.1:8000/login.html
   User signup:     http://127.0.0.1:8000/signup.html
   User profile:    http://127.0.0.1:8000/profile.html
   Admin login:     http://127.0.0.1:8000/admin_login.html
   Admin dashboard: http://127.0.0.1:8000/admin.html

DATABASE SAFETY
---------------
- Do not drop or recreate your existing blood_bank database.
- Do not import database.sql over a populated database unless you understand your MySQL process; startup migrations are the intended existing-database path.
- Back up before updating.
- The first admin setup key is generated for the current server process when LIFEDROP_ADMIN_SETUP_KEY is not configured.
- User sessions are stored in MySQL and expire after seven days. Existing in-memory sessions from the old server cannot be retained; users must log in again after upgrading.

FEATURES ADDED/FIXED
--------------------
- Correct login/signup response handling and redirects.
- Persistent hashed session tokens and logout via POST.
- Profile summary, donation/received history and statistics API.
- Editable user profile.
- Donation and received-blood record endpoints.
- First-admin setup and separate admin login.
- Admin statistics, user activation/role management, donor management, request status management, and history deletion.
- Additive schema migration for users role/active, donor/request ownership, sessions, donations and received_blood.
- Fixed batch file to use its own folder and prompt for DB password.

NOTE
----
The project is configured for local Windows development on 127.0.0.1. It is not configured as a hardened public production deployment.
