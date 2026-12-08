# Smart Inventory Pro
**Intelligent Inventory & Stock Management Dashboard**

A local, multi-user inventory management application built with Python, Streamlit, SQLite, Plotly and JWT authentication. Designed to run on Kali Linux, Ubuntu and other Python-supported systems.

## Features
- User registration and login with Werkzeug password hashing
- Signed JWT session token with expiry validation
- Per-user product and supplier records
- Product create, read, update and delete
- Purchase and sales recording with stock updates
- Prevents sales when available stock is insufficient
- Low-stock alerts and simple replenishment recommendations
- Interactive stock-category and monthly sales charts
- CSV export of inventory movement history
- Demo data for two fictional accounts
- Unit tests and GitHub Actions CI workflow

## Demo accounts
| Username | Password |
|---|---|
| admin | Admin123! |
| demo | Demo123! |

Change the demo passwords and JWT secret before using this application with any real business data. Demo data is fictional.

## Kali Linux installation
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
cd Smart_Inventory_Pro
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```
Open the local URL printed by Streamlit (normally http://localhost:8501).

## Configure JWT secret
For a local shell session, set a strong secret before starting:
```bash
export SIP_JWT_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
streamlit run app.py
```
The built-in fallback secret is for local demonstration only. Use a private secret in any shared environment.

## Tests
```bash
pytest -q
```
Tests use an isolated temporary SQLite database and do not modify the demo database.

## Project structure
```text
Smart_Inventory_Pro/
├── app.py
├── src/
│   ├── auth.py
│   ├── database.py
│   ├── inventory.py
│   └── ui.py
├── tests/
│   └── test_inventory.py
├── .github/workflows/tests.yml
├── requirements.txt
└── README.md
```

## Architecture
- **Presentation:** Streamlit interface (`app.py`, `src/ui.py`)
- **Authentication:** password hashing and JWT issue/validation (`src/auth.py`)
- **Business/data layer:** inventory operations and ownership filters (`src/inventory.py`)
- **Persistence:** SQLite schema and fictional seed data (`src/database.py`)

## Important scope notes
- This is a local academic demonstration, not commercial accounting software.
- Replenishment suggestions use a transparent rule (target twice minimum stock), not machine learning.
- Supplier information is stored, while purchase movements currently reference a free-text purchase reference rather than a supplier foreign key.
- All money values are displayed in PKR.
