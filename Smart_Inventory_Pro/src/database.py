import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent.parent / "inventory.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL, email TEXT DEFAULT '', phone TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL, sku TEXT NOT NULL, category TEXT NOT NULL,
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            quantity INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
            min_stock INTEGER NOT NULL DEFAULT 5 CHECK(min_stock >= 0),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, sku)
        );
        CREATE TABLE IF NOT EXISTS movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            movement_type TEXT NOT NULL CHECK(movement_type IN ('PURCHASE','SALE')),
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            reference TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_products_user ON products(user_id);
        CREATE INDEX IF NOT EXISTS idx_movements_user_date ON movements(user_id, created_at);
        """)

def seed_demo_data():
    """Create a clearly fictional demo account and sample inventory once."""
    with get_connection() as con:
        row = con.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        if row:
            return
        cur = con.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                          ("admin", generate_password_hash("Admin123!")))
        uid = cur.lastrowid
        suppliers = [
            ("Northstar Supplies", "hello@northstar.example", "+92 300 0000001"),
            ("Vertex Wholesale", "sales@vertex.example", "+92 300 0000002"),
        ]
        con.executemany("INSERT INTO suppliers(user_id,name,email,phone) VALUES(?,?,?,?)",
                        [(uid,*s) for s in suppliers])
        products = [
            ("Wireless Mouse","ACC-001","Accessories",1800,42,10),
            ("Mechanical Keyboard","ACC-002","Accessories",6500,8,10),
            ("USB-C Hub","ACC-003","Accessories",4200,19,5),
            ("27-inch Monitor","DSP-001","Displays",48500,6,4),
            ("Laptop Stand","OFF-001","Office",3200,3,8),
            ("Webcam HD","ACC-004","Accessories",7200,25,7),
        ]
        con.executemany("""INSERT INTO products(user_id,name,sku,category,unit_price,quantity,min_stock)
                           VALUES(?,?,?,?,?,?,?)""", [(uid,*p) for p in products])
        for pid, qty, price in [(1,20,1800),(2,12,6500),(3,15,4200),(4,8,48500),(5,5,3200),(6,18,7200)]:
            con.execute("""INSERT INTO movements(user_id,product_id,movement_type,quantity,unit_price,reference)
                           VALUES(?,?,'PURCHASE',?,?,?)""", (uid,pid,qty,price,"DEMO-OPENING"))
        con.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                    ("demo", generate_password_hash("Demo123!")))
        demo_id = con.execute("SELECT id FROM users WHERE username='demo'").fetchone()["id"]
        con.execute("INSERT INTO products(user_id,name,sku,category,unit_price,quantity,min_stock) VALUES(?,?,?,?,?,?,?)",
                    (demo_id,"Notebook Pack","ST-101","Stationery",450,30,8))
