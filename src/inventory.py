from src.database import get_connection

def add_product(user_id, name, sku, category, price, quantity, min_stock):
    with get_connection() as con:
        con.execute("""INSERT INTO products(user_id,name,sku,category,unit_price,quantity,min_stock)
                       VALUES(?,?,?,?,?,?,?)""",
                    (user_id,name.strip(),sku.strip().upper(),category.strip(),float(price),int(quantity),int(min_stock)))

def list_products(user_id, search=""):
    with get_connection() as con:
        return con.execute("""SELECT * FROM products WHERE user_id=? AND
          (name LIKE ? OR sku LIKE ? OR category LIKE ?) ORDER BY name""",
          (user_id,f"%{search}%",f"%{search}%",f"%{search}%")).fetchall()

def update_product(user_id, product_id, name, sku, category, price, min_stock):
    with get_connection() as con:
        cur = con.execute("""UPDATE products SET name=?,sku=?,category=?,unit_price=?,min_stock=?
                             WHERE id=? AND user_id=?""",
                          (name.strip(),sku.strip().upper(),category.strip(),float(price),int(min_stock),product_id,user_id))
        return cur.rowcount > 0

def delete_product(user_id, product_id):
    with get_connection() as con:
        cur = con.execute("DELETE FROM products WHERE id=? AND user_id=?", (product_id,user_id))
        return cur.rowcount > 0

def add_supplier(user_id, name, email, phone):
    with get_connection() as con:
        con.execute("INSERT INTO suppliers(user_id,name,email,phone) VALUES(?,?,?,?)",
                    (user_id,name.strip(),email.strip(),phone.strip()))

def list_suppliers(user_id):
    with get_connection() as con:
        return con.execute("SELECT * FROM suppliers WHERE user_id=? ORDER BY name",(user_id,)).fetchall()

def _movement(user_id, product_id, kind, qty, price, reference):
    qty, price = int(qty), float(price)
    if qty <= 0 or price < 0:
        raise ValueError("Quantity must be positive and price cannot be negative.")
    with get_connection() as con:
        con.execute("BEGIN IMMEDIATE")
        product = con.execute("SELECT * FROM products WHERE id=? AND user_id=?", (product_id,user_id)).fetchone()
        if not product:
            raise ValueError("Product not found or access denied.")
        if kind == "SALE" and product["quantity"] < qty:
            raise ValueError(f"Insufficient stock. Available: {product['quantity']}.")
        delta = qty if kind == "PURCHASE" else -qty
        con.execute("UPDATE products SET quantity=quantity+? WHERE id=? AND user_id=?",
                    (delta,product_id,user_id))
        con.execute("""INSERT INTO movements(user_id,product_id,movement_type,quantity,unit_price,reference)
                       VALUES(?,?,?,?,?,?)""",(user_id,product_id,kind,qty,price,reference.strip()))

def record_purchase(user_id, product_id, qty, price, reference=""):
    _movement(user_id,product_id,"PURCHASE",qty,price,reference)

def record_sale(user_id, product_id, qty, price, reference=""):
    _movement(user_id,product_id,"SALE",qty,price,reference)

def list_movements(user_id, limit=500):
    with get_connection() as con:
        return con.execute("""SELECT m.*,p.name product_name,p.sku FROM movements m
          JOIN products p ON p.id=m.product_id WHERE m.user_id=? ORDER BY m.created_at DESC,m.id DESC LIMIT ?""",
          (user_id,limit)).fetchall()

def dashboard_metrics(user_id):
    with get_connection() as con:
        p = con.execute("""SELECT COUNT(*) products, COALESCE(SUM(quantity),0) units,
          COALESCE(SUM(quantity*unit_price),0) stock_value,
          SUM(CASE WHEN quantity<=min_stock THEN 1 ELSE 0 END) low
          FROM products WHERE user_id=?""",(user_id,)).fetchone()
        m = con.execute("""SELECT COALESCE(SUM(CASE WHEN movement_type='SALE' THEN quantity*unit_price ELSE 0 END),0) sales,
          COALESCE(SUM(CASE WHEN movement_type='PURCHASE' THEN quantity*unit_price ELSE 0 END),0) purchases
          FROM movements WHERE user_id=? AND date(created_at)>=date('now','start of month')""",(user_id,)).fetchone()
        return {**dict(p), **dict(m)}

def low_stock_products(user_id):
    with get_connection() as con:
        return con.execute("SELECT * FROM products WHERE user_id=? AND quantity<=min_stock ORDER BY quantity",
                           (user_id,)).fetchall()

def sales_by_month(user_id):
    with get_connection() as con:
        return con.execute("""SELECT strftime('%Y-%m',created_at) month,
          SUM(quantity*unit_price) revenue FROM movements
          WHERE user_id=? AND movement_type='SALE' GROUP BY month ORDER BY month""",(user_id,)).fetchall()

def category_stock_value(user_id):
    with get_connection() as con:
        return con.execute("""SELECT category,SUM(quantity*unit_price) value FROM products
          WHERE user_id=? GROUP BY category ORDER BY value DESC""",(user_id,)).fetchall()

def export_transactions(user_id):
    import pandas as pd
    return pd.DataFrame([dict(x) for x in list_movements(user_id)])
