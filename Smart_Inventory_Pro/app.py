import streamlit as st
from src.auth import login_user, register_user, issue_token, verify_token
from src.database import init_db, seed_demo_data
from src.inventory import (
    add_product, list_products, update_product, delete_product,
    add_supplier, list_suppliers, record_purchase, record_sale,
    list_movements, dashboard_metrics, low_stock_products, sales_by_month,
    category_stock_value, export_transactions
)
from src.ui import render_dashboard, render_products, render_suppliers, render_transactions, render_reports

st.set_page_config(page_title="Smart Inventory Pro", page_icon="📦", layout="wide")
init_db()
seed_demo_data()

if "user" not in st.session_state:
    st.session_state.user = None
if "jwt" not in st.session_state:
    st.session_state.jwt = None

def logout():
    st.session_state.user = None
    st.session_state.jwt = None
    st.rerun()

def auth_screen():
    st.markdown("""
    <style>
    .stApp {background: linear-gradient(135deg,#0b1220 0%,#101b31 100%);}
    .main .block-container {padding-top:2rem; max-width:1200px;}
    [data-testid="stMetric"] {background:#17243a;padding:18px;border:1px solid #263a59;border-radius:14px;}
    div[data-testid="stSidebar"] {background:#101b2d;}
    </style>
    """, unsafe_allow_html=True)
    st.markdown("<h1 style='text-align:center;color:#e8f1ff'>📦 Smart Inventory Pro</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#91a8c8'>Intelligent Inventory & Stock Management Dashboard</p>", unsafe_allow_html=True)
    left, center, right = st.columns([1,1.25,1])
    with center:
        tab1, tab2 = st.tabs(["Sign in", "Create account"])
        with tab1:
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            if st.button("Sign in", type="primary", use_container_width=True):
                user = login_user(username, password)
                if user:
                    token = issue_token(user["id"], user["username"])
                    st.session_state.user, st.session_state.jwt = user, token
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
            st.caption("Demo login: admin / Admin123!")
        with tab2:
            new_user = st.text_input("Choose username", key="reg_username")
            new_pass = st.text_input("Choose password", type="password", key="reg_password")
            confirm = st.text_input("Confirm password", type="password", key="reg_confirm")
            if st.button("Create account", use_container_width=True):
                if len(new_pass) < 8:
                    st.error("Password must contain at least 8 characters.")
                elif new_pass != confirm:
                    st.error("Passwords do not match.")
                else:
                    ok, message = register_user(new_user, new_pass)
                    (st.success if ok else st.error)(message)

if not st.session_state.user:
    auth_screen()
    st.stop()

# Revalidate session token on every rerun.
claims = verify_token(st.session_state.jwt)
if not claims or claims.get("user_id") != st.session_state.user["id"]:
    st.session_state.user = None
    st.session_state.jwt = None
    st.error("Your session expired. Please sign in again.")
    st.stop()

user = st.session_state.user
with st.sidebar:
    st.markdown("# 📦 Smart Inventory Pro")
    st.caption("INVENTORY CONTROL CENTER")
    st.markdown(f"Signed in as **{user['username']}**")
    page = st.radio("NAVIGATION", ["Overview", "Products", "Suppliers", "Purchases & Sales", "Reports"], label_visibility="collapsed")
    st.divider()
    st.caption("Local mode · SQLite")
    if st.button("Log out", use_container_width=True):
        logout()

if page == "Overview":
    render_dashboard(user)
elif page == "Products":
    render_products(user)
elif page == "Suppliers":
    render_suppliers(user)
elif page == "Purchases & Sales":
    render_transactions(user)
elif page == "Reports":
    render_reports(user)
