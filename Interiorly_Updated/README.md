# Interiorly Home Decor — updated Django project

This is an update of the supplied project, not a new theme. Original CSS, JavaScript, static images and videos remain in place. The existing custom sidebar dashboard is now the primary admin destination. Public signup uses Client and Designer roles. The new login history records successful sign-ins from the updated application, not historical sign-ins before installation.

## 1. Install tools (Windows / VS Code)

Install Python 3.12 or 3.13, VS Code (Python extension), and PostgreSQL with pgAdmin. During PostgreSQL setup remember the `postgres` administrator password and port (usually 5432).

Extract the ZIP, then in VS Code choose File > Open Folder and select `Interiorly_Updated` (the folder containing `manage.py`). Open Terminal > New Terminal (PowerShell).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If activation is blocked:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
```
Or use `\.venv\Scripts\python.exe` via the relative path `.\.venv\Scripts\python.exe` instead of activation. If you installed Python 3.13, use `py -3.13` instead.

In VS Code, Ctrl+Shift+P > Python: Select Interpreter > choose `.venv`.

## 2. Create PostgreSQL database

Open pgAdmin, connect to your local PostgreSQL server using the `postgres` password. Open Query Tool on the `postgres` database. Run each statement separately (CREATE DATABASE cannot run inside a transaction):

```sql
CREATE ROLE interiorly_user WITH LOGIN PASSWORD 'ChooseYourOwnStrongPassword';
CREATE DATABASE design_your_place OWNER interiorly_user;
```

If the original database already exists, do not overwrite it. Use a new database name, for example `interiorly_updated`, for a fresh installation. Use the same name in `.env`. For running Django's automated tests, grant the local test role permission to create test databases, or use SQLite for tests (below):

```sql
ALTER ROLE interiorly_user CREATEDB;
```

## 3. Configure the connection

In the VS Code terminal:
```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
```
Open `.env`, paste the generated secret into `DJANGO_SECRET_KEY`, set the real password you used in pgAdmin, and confirm the fields:
```dotenv
DB_NAME=design_your_place
DB_USER=interiorly_user
DB_PASSWORD=ChooseYourOwnStrongPassword
DB_HOST=127.0.0.1
DB_PORT=5432
```
Do not set `DB_ENGINE=sqlite` for normal PostgreSQL operation. `.env` should never be committed or shared.

## 4. Build tables and run

```powershell
python manage.py check
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py seed_categories
python manage.py createsuperuser
python manage.py runserver
```

The original migrations and new `myapp/migrations/0020_loginrecord_cartitem.py` are included. `migrate` creates the tables. `makemigrations --check --dry-run` is a consistency check, not a replacement for `migrate`. If it reports differences, inspect them before creating migrations. When asked for the superuser password, typing is invisible, which is normal.

## 5. Open project

- Customer/designer website: http://127.0.0.1:8000/
- Sign up: http://127.0.0.1:8000/Register
- Login: http://127.0.0.1:8000/login
- Customer cart: http://127.0.0.1:8000/cart/
- Staff login: http://127.0.0.1:8000/admin/login/?next=/custom/custom1
- Admin sidebar: http://127.0.0.1:8000/custom/custom1
- Django admin: http://127.0.0.1:8000/admin/

Use the `createsuperuser` credentials for the admin. The original public login is for customer/designer accounts, not administrators. Public registration cannot create staff privileges.

## 6. Feature workflow

1. Register a Designer and a Client using different email addresses.
2. Login as Designer; add a package and portfolio using the existing website, or add them from the admin panel.
3. Login as Client; open Packages, click Add to Cart, change quantity or remove. Select Go to Booking for a specific package. The cart quantity is transferred to booking; each package uses its own existing booking form (not a multi-package checkout).
4. Submit a contact form and review. Both are stored in PostgreSQL; signed-in records link to the account.
5. Login as admin and check each left sidebar item. Login history, signup, portfolio and package support add/read/edit/delete. Contact, review, cart and AI room design records are displayed read-only in the custom panel. Admin-entered login history is manual, not evidence of a real sign-in.
6. Deleting an account or package may cascade to associated data, as defined in the original models. The delete page asks for confirmation.

## 7. AI, payments and email

The original AI service uses Cloudflare and the chatbot may use Cerebras. Set `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, and `CEREBRAS_API_KEY` as needed in `.env`. Without valid provider credentials the existing AI generation cannot succeed; failed attempts are recorded. The admin AI list shows saved customer requests and statuses. Use test credentials before any real payment.

For Razorpay, add `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` to `.env`. Checkout is unavailable without credentials. Payment signatures are verified server-side and totals calculated from database prices; successful payment removes the corresponding cart quantity. Use the Razorpay test dashboard to verify the flow.

Email defaults to the console backend for development, so OTP appears in the VS Code terminal. For actual Gmail sending, use:
```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```
Do not use a normal Gmail account password. The original archive had embedded credentials; they have been removed from this copy. Rotate any exposed database, payment, email and AI secrets.

## 8. Existing records (optional)

For privacy and portability the ZIP excludes the supplied database dumps, database files, `.env`, virtual environment, Git history and uploaded user media. Original static theme assets are retained. If you want your existing data, keep the original ZIP safely and back up your database first. Restore the original PostgreSQL backup into a separate database using pgAdmin Restore (or `pg_restore` if it is a PostgreSQL custom-format backup). Make sure the new database owner has access. Point `.env` to that database and then run `python manage.py migrate`. Do not restore over your only copy. Copy the original `media` folder into the updated project if you want previous uploads to display. Do not copy the old `.env` or `venv`. Existing older login events and cart entries cannot be reconstructed from data that did not record them.

## 9. Run tests

```powershell
python manage.py test myapp
```
For a quick isolated SQLite test without PostgreSQL:
```powershell
$env:DB_ENGINE="sqlite"
python manage.py test myapp
Remove-Item Env:DB_ENGINE
```
The test suite covers registration, login logging, cart changes and ownership, admin lists and account CRUD, contact and review. PostgreSQL integration, external providers, and visual browser checks need local verification.

## 10. Troubleshooting

- `ModuleNotFoundError`: select `.venv` and reinstall requirements.
- `password authentication failed`: verify role name and password in `.env` in pgAdmin.
- `connection refused`: start PostgreSQL service and verify port.
- `relation does not exist`: run `python manage.py migrate` against the right database.
- Permission denied for schema public: ensure the selected database is owned by `interiorly_user` or grant it schema privileges from pgAdmin.
- Empty package/portfolio lists: seed categories, register a designer, and add actual package/portfolio records.
- AI failure: verify Cloudflare account/token, provider model availability and quota.
- Payment error: use correct Razorpay test keys and check provider dashboard.
- For media or CSS missing, run development server with `DJANGO_DEBUG=1` and copy original media if restoring prior data.

## Verification performed

Python AST syntax check and Django template parsing passed in the build environment. Full `manage.py check`, migrations and integration tests could not be executed here because required third-party packages were unavailable and network installation failed. PostgreSQL server and external provider credentials were not available. This is an updated source project with test cases, not a guarantee of zero runtime bugs or production readiness.
