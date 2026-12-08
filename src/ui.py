import streamlit as st
import pandas as pd
import plotly.express as px
from src.inventory import *

ACCENT = "#7C5CFC"


def money(value):
    return f"Rs. {float(value or 0):,.0f}"


def page_header(eyebrow, title, subtitle, icon):
    st.markdown(
        f'''<div class="page-heading"><div class="page-eyebrow">{icon} &nbsp; {eyebrow}</div>
        <div class="page-title">{title}</div><div class="page-subtitle">{subtitle}</div></div>''',
        unsafe_allow_html=True,
    )


def section_heading(title, subtitle=None):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.caption(subtitle)


def style_chart(fig, height=320):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font_color="#DCE3F5",
        title_font_size=16, title_font_color="#F3F5FC",
        margin=dict(l=12, r=12, t=48, b=12), height=height,
        legend_title_text="", colorway=["#8B75FF", "#35C9A5", "#F5B95F", "#55A8FF"],
    )
    return fig


def render_dashboard(user):
    uid = user["id"]
    page_header("WORKSPACE / OVERVIEW", "Inventory overview", "A live snapshot of your stock, sales and purchasing activity.", "✦")
    m = dashboard_metrics(uid)
    cols = st.columns(4)
    metrics = [
        ("TOTAL PRODUCTS", f"{m['products']:,}", "▦", "Products in your catalogue"),
        ("UNITS IN STOCK", f"{m['units']:,}", "◫", "Available inventory units"),
        ("INVENTORY VALUE", money(m["stock_value"]), "◈", "Current stock at unit price"),
        ("LOW STOCK ALERTS", f"{m['low'] or 0:,}", "⚑", "Items at or below minimum"),
    ]
    for col, (label, value, icon, hint) in zip(cols, metrics):
        with col:
            st.markdown(f'''<div class="metric-card"><div class="metric-top"><span>{label}</span><span class="metric-icon">{icon}</span></div>
            <div class="metric-value">{value}</div><div class="metric-hint">{hint}</div></div>''', unsafe_allow_html=True)

    st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
    left, right = st.columns([1, 1], gap="large")
    with left:
        section_heading("Stock value by category", "How your current inventory value is distributed")
        cats = category_stock_value(uid)
        if cats:
            df = pd.DataFrame([dict(x) for x in cats])
            fig = px.pie(df, names="category", values="value", hole=.68)
            fig.update_traces(textposition="inside", textinfo="percent", marker=dict(line=dict(color="#111827", width=3)))
            st.plotly_chart(style_chart(fig, 310), use_container_width=True, config={"displayModeBar": False})
        else:
            st.markdown('<div class="empty-state">No category data yet. Add products to see your stock breakdown.</div>', unsafe_allow_html=True)
    with right:
        section_heading("Low-stock watchlist", "Products that may need replenishment")
        low = low_stock_products(uid)
        if low:
            for item in low[:6]:
                qty, minimum = int(item["quantity"]), int(item["min_stock"])
                pct = min(100, int(qty / max(minimum, 1) * 100))
                st.markdown(f'''<div class="watch-row"><div><div class="watch-name">{item['name']}</div>
                <div class="watch-meta">{item['sku']} · Minimum {minimum}</div></div>
                <div class="watch-stock"><b>{qty}</b><span> units</span></div></div>
                <div class="stock-track"><div class="stock-fill" style="width:{pct}%"></div></div>''', unsafe_allow_html=True)
        else:
            st.markdown('<div class="empty-state success-state">✓ &nbsp; All products are above their minimum stock level.</div>', unsafe_allow_html=True)

    st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
    a, b = st.columns(2, gap="large")
    with a:
        section_heading("Monthly sales revenue", "Revenue recorded from sales transactions")
        sales = sales_by_month(uid)
        if sales:
            df = pd.DataFrame([dict(x) for x in sales])
            fig = px.bar(df, x="month", y="revenue")
            fig.update_traces(marker_color="#8067F7", marker_line_width=0, opacity=.92)
            fig.update_xaxes(showgrid=False, title="", tickfont=dict(color="#9AA6C2"))
            fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,.12)", title="Revenue (PKR)")
            st.plotly_chart(style_chart(fig, 290), use_container_width=True, config={"displayModeBar": False})
        else:
            st.markdown('<div class="empty-state">Sales activity will appear here after your first sale.</div>', unsafe_allow_html=True)
    with b:
        section_heading("Business snapshot", "This month’s recorded activity")
        st.markdown(f'''<div class="summary-card"><div class="summary-line"><span>Sales this month</span><b>{money(m['sales'])}</b></div>
        <div class="summary-line"><span>Purchases this month</span><b>{money(m['purchases'])}</b></div>
        <div class="summary-foot">Keep your stock movements up to date for accurate reporting.</div></div>''', unsafe_allow_html=True)


def render_products(user):
    uid = user["id"]
    page_header("CATALOGUE / PRODUCTS", "Product management", "Create, search and maintain the products in your inventory.", "▦")
    with st.expander("＋  Add a new product", expanded=False):
        with st.form("add_product"):
            a, b, c = st.columns(3)
            name = a.text_input("Product name")
            sku = b.text_input("SKU / product code")
            category = c.text_input("Category")
            price = a.number_input("Unit price (PKR)", min_value=0.0, step=100.0)
            qty = b.number_input("Opening quantity", min_value=0, step=1)
            minimum = c.number_input("Minimum stock alert", min_value=0, step=1, value=5)
            if st.form_submit_button("Save product", type="primary", use_container_width=True):
                try:
                    if not name.strip() or not sku.strip() or not category.strip():
                        raise ValueError("Complete all required fields.")
                    add_product(uid, name, sku, category, price, qty, minimum)
                    st.success("Product added successfully.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    search = st.text_input("⌕  Search products", placeholder="Search by product name, SKU or category...")
    products = list_products(uid, search)
    st.caption(f"{len(products)} product(s) found")
    if products:
        data = [{"ID": p["id"], "Product": p["name"], "SKU": p["sku"], "Category": p["category"],
                 "Unit price (PKR)": p["unit_price"], "Quantity": p["quantity"], "Minimum": p["min_stock"],
                 "Status": "LOW STOCK" if p["quantity"] <= p["min_stock"] else "IN STOCK"} for p in products]
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
        section_heading("Edit product details", "Select a product to update its catalogue information")
        # Streamlit pickles selectbox options internally. sqlite3.Row is not
        # picklable, so expose stable primitive IDs and resolve the row locally.
        product_by_id = {int(product["id"]): product for product in products}
        selected_id = st.selectbox(
            "Select product",
            options=list(product_by_id.keys()),
            format_func=lambda product_id: f"{product_by_id[product_id]['name']} ({product_by_id[product_id]['sku']})",
            key="edit_product_selector",
        )
        selected = product_by_id[selected_id]
        with st.form("edit_product"):
            a, b, c = st.columns(3)
            n = a.text_input("Name", selected["name"])
            s = b.text_input("SKU", selected["sku"])
            cat = c.text_input("Category", selected["category"])
            price = a.number_input("Unit price", min_value=0.0, value=float(selected["unit_price"]), step=100.0)
            minimum = b.number_input("Minimum stock", min_value=0, value=int(selected["min_stock"]))
            if st.form_submit_button("Update product", type="primary"):
                try:
                    update_product(uid, selected["id"], n, s, cat, price, minimum)
                    st.success("Product updated.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
        with st.popover("Danger zone · Delete product"):
            st.warning("This action permanently removes the selected product.")
            if st.button("Confirm delete", type="primary"):
                delete_product(uid, selected["id"])
                st.success("Product deleted.")
                st.rerun()
    else:
        st.markdown('<div class="empty-state">No products found. Add your first product to build your catalogue.</div>', unsafe_allow_html=True)


def render_suppliers(user):
    uid = user["id"]
    page_header("PARTNERS / SUPPLIERS", "Supplier directory", "Keep supplier contact information organised in one place.", "♧")
    with st.expander("＋  Add supplier", expanded=True):
        with st.form("supplier_form"):
            a, b, c = st.columns(3)
            name = a.text_input("Supplier name")
            email = b.text_input("Email address")
            phone = c.text_input("Phone number")
            if st.form_submit_button("Save supplier", type="primary"):
                if name.strip():
                    add_supplier(uid, name, email, phone)
                    st.success("Supplier saved.")
                    st.rerun()
                else:
                    st.error("Supplier name is required.")
    rows = list_suppliers(uid)
    st.caption(f"{len(rows)} supplier(s) in your directory")
    if rows:
        st.dataframe(pd.DataFrame([{"Supplier": x["name"], "Email": x["email"], "Phone": x["phone"]} for x in rows]),
                     use_container_width=True, hide_index=True)
    else:
        st.markdown('<div class="empty-state">Your supplier directory is empty. Add a supplier above.</div>', unsafe_allow_html=True)


def render_transactions(user):
    uid = user["id"]
    page_header("STOCK FLOW / MOVEMENTS", "Purchases & sales", "Record incoming stock and outgoing sales with automatic stock updates.", "⇄")
    products = list_products(uid)
    if not products:
        st.info("Add a product before recording stock movements.")
        return
    tab1, tab2 = st.tabs(["＋  Record purchase", "−  Record sale"])
    with tab1:
        with st.form("purchase_form"):
            st.markdown("#### Receive stock")
            product_by_id = {int(product["id"]): product for product in products}
            purchase_product_id = st.selectbox(
                "Product", options=list(product_by_id.keys()),
                format_func=lambda product_id: f"{product_by_id[product_id]['name']} · {product_by_id[product_id]['sku']}",
                key="purchase_product_selector",
            )
            p = product_by_id[purchase_product_id]
            a, b = st.columns(2)
            q = a.number_input("Quantity received", min_value=1, step=1)
            price = b.number_input("Purchase unit cost (PKR)", min_value=0.0, step=100.0)
            ref = st.text_input("Purchase reference (optional)")
            if st.form_submit_button("Confirm purchase", type="primary", use_container_width=True):
                try:
                    record_purchase(uid, p["id"], q, price, ref)
                    st.success("Purchase recorded. Stock increased.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    with tab2:
        with st.form("sale_form"):
            st.markdown("#### Process a sale")
            product_by_id = {int(product["id"]): product for product in products}
            sale_product_id = st.selectbox(
                "Product to sell", options=list(product_by_id.keys()),
                format_func=lambda product_id: f"{product_by_id[product_id]['name']} · {product_by_id[product_id]['sku']}  (available: {product_by_id[product_id]['quantity']})",
                key="sale_product_selector",
            )
            p = product_by_id[sale_product_id]
            a, b = st.columns(2)
            q = a.number_input("Quantity sold", min_value=1, step=1)
            price = b.number_input("Selling unit price (PKR)", min_value=0.0, step=100.0)
            ref = st.text_input("Sales reference (optional)")
            if st.form_submit_button("Confirm sale", type="primary", use_container_width=True):
                try:
                    record_sale(uid, p["id"], q, price, ref)
                    st.success("Sale recorded and stock deducted.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    section_heading("Recent stock movements", "A chronological record of inventory changes")
    rows = list_movements(uid)
    if rows:
        st.dataframe(pd.DataFrame([{"Date": x["created_at"], "Product": x["product_name"], "SKU": x["sku"],
          "Type": x["movement_type"], "Quantity": x["quantity"], "Unit price": x["unit_price"], "Reference": x["reference"]} for x in rows]),
          use_container_width=True, hide_index=True)
    else:
        st.markdown('<div class="empty-state">No stock movements have been recorded yet.</div>', unsafe_allow_html=True)


def render_reports(user):
    page_header("INSIGHTS / EXPORTS", "Reports & analytics", "Review stock movements and plan replenishment before products run out.", "▤")
    uid = user["id"]
    rows = list_movements(uid)
    if rows:
        df = pd.DataFrame([dict(x) for x in rows])
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("↓  Download movements as CSV", df.to_csv(index=False).encode("utf-8"),
                           "inventory_movements.csv", "text/csv", use_container_width=True)
    else:
        st.markdown('<div class="empty-state">No transactions available yet. Your reports will appear here.</div>', unsafe_allow_html=True)
    section_heading("Replenishment recommendations", "Suggested quantities based on your minimum stock settings")
    low = low_stock_products(uid)
    if low:
        rec = pd.DataFrame([{"Product": x["name"], "Current stock": x["quantity"], "Minimum stock": x["min_stock"],
                             "Suggested reorder": max(0, x["min_stock"] * 2 - x["quantity"])} for x in low])
        st.dataframe(rec, use_container_width=True, hide_index=True)
        st.caption("Rule: replenish toward twice the configured minimum stock level.")
    else:
        st.markdown('<div class="empty-state success-state">✓ &nbsp; No replenishment required right now.</div>', unsafe_allow_html=True)
