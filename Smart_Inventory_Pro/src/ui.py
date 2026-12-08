import streamlit as st
import pandas as pd
import plotly.express as px
from src.inventory import *

def money(value):
    return f"Rs. {float(value or 0):,.0f}"

def render_dashboard(user):
    uid=user["id"]
    st.title("Overview")
    st.caption("Your inventory performance at a glance.")
    m=dashboard_metrics(uid)
    cols=st.columns(4)
    cols[0].metric("Total products",f"{m['products']:,}")
    cols[1].metric("Units in stock",f"{m['units']:,}")
    cols[2].metric("Inventory value",money(m["stock_value"]))
    cols[3].metric("Low-stock items",f"{m['low'] or 0}",delta="Needs attention" if m["low"] else "All healthy",
                   delta_color="inverse" if m["low"] else "normal")
    st.subheader("Business snapshot")
    c1,c2=st.columns(2)
    with c1:
        st.metric("Sales this month",money(m["sales"]))
        st.metric("Purchases this month",money(m["purchases"]))
        cats=category_stock_value(uid)
        if cats:
            df=pd.DataFrame([dict(x) for x in cats])
            fig=px.pie(df,names="category",values="value",hole=.55,title="Stock value by category")
            fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",font_color="#dce8fa")
            st.plotly_chart(fig,use_container_width=True)
    with c2:
        low=low_stock_products(uid)
        st.markdown("#### ⚠️ Low-stock watchlist")
        if low:
            st.dataframe(pd.DataFrame([{"Product":x["name"],"SKU":x["sku"],"Available":x["quantity"],"Minimum":x["min_stock"]} for x in low]),use_container_width=True,hide_index=True)
        else:
            st.success("No low-stock products.")
        sales=sales_by_month(uid)
        if sales:
            df=pd.DataFrame([dict(x) for x in sales])
            fig=px.bar(df,x="month",y="revenue",title="Monthly sales revenue",text_auto=".2s")
            fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",font_color="#dce8fa")
            st.plotly_chart(fig,use_container_width=True)

def render_products(user):
    uid=user["id"]
    st.title("Product management")
    with st.expander("＋ Add a product",expanded=False):
        with st.form("add_product"):
            a,b,c=st.columns(3)
            name=a.text_input("Product name")
            sku=b.text_input("SKU / product code")
            category=c.text_input("Category")
            price=a.number_input("Unit price (PKR)",min_value=0.0,step=100.0)
            qty=b.number_input("Opening quantity",min_value=0,step=1)
            minimum=c.number_input("Minimum stock alert",min_value=0,step=1,value=5)
            if st.form_submit_button("Save product",type="primary"):
                try:
                    if not name.strip() or not sku.strip() or not category.strip(): raise ValueError("Complete all required fields.")
                    add_product(uid,name,sku,category,price,qty,minimum)
                    st.success("Product added."); st.rerun()
                except Exception as e: st.error(str(e))
    search=st.text_input("Search products",placeholder="Search by name, SKU or category...")
    products=list_products(uid,search)
    st.dataframe(pd.DataFrame([{"ID":p["id"],"Product":p["name"],"SKU":p["sku"],"Category":p["category"],
      "Unit price (PKR)":p["unit_price"],"Quantity":p["quantity"],"Minimum":p["min_stock"],
      "Status":"LOW STOCK" if p["quantity"]<=p["min_stock"] else "In stock"} for p in products]),
      use_container_width=True,hide_index=True)
    if products:
        st.markdown("#### Edit or remove product")
        selected=st.selectbox("Select product",products,format_func=lambda x:f"{x['name']} ({x['sku']})")
        with st.form("edit_product"):
            a,b,c=st.columns(3)
            n=a.text_input("Name",selected["name"]); s=b.text_input("SKU",selected["sku"]); cat=c.text_input("Category",selected["category"])
            price=a.number_input("Unit price",min_value=0.0,value=float(selected["unit_price"]),step=100.0)
            minimum=b.number_input("Minimum stock",min_value=0,value=int(selected["min_stock"]))
            if st.form_submit_button("Update product"):
                try:
                    update_product(uid,selected["id"],n,s,cat,price,minimum); st.success("Updated."); st.rerun()
                except Exception as e: st.error(str(e))
        if st.button("Delete selected product",type="secondary"):
            delete_product(uid,selected["id"]); st.warning("Product deleted."); st.rerun()

def render_suppliers(user):
    uid=user["id"]
    st.title("Supplier directory")
    with st.form("supplier_form"):
        a,b,c=st.columns(3)
        name=a.text_input("Supplier name"); email=b.text_input("Email"); phone=c.text_input("Phone")
        if st.form_submit_button("Add supplier",type="primary"):
            if name.strip():
                add_supplier(uid,name,email,phone); st.success("Supplier saved."); st.rerun()
            else: st.error("Supplier name is required.")
    rows=list_suppliers(uid)
    st.dataframe(pd.DataFrame([{"Supplier":x["name"],"Email":x["email"],"Phone":x["phone"]} for x in rows]),
                 use_container_width=True,hide_index=True)

def render_transactions(user):
    uid=user["id"]
    st.title("Purchases & sales")
    products=list_products(uid)
    if not products:
        st.info("Add a product before recording stock movements."); return
    tab1,tab2=st.tabs(["＋ Record purchase","− Record sale"])
    with tab1:
        with st.form("purchase_form"):
            p=st.selectbox("Product",products,format_func=lambda x:f"{x['name']} · {x['sku']}")
            q=st.number_input("Quantity received",min_value=1,step=1)
            price=st.number_input("Purchase unit cost (PKR)",min_value=0.0,step=100.0)
            ref=st.text_input("Purchase reference")
            if st.form_submit_button("Record purchase",type="primary"):
                try: record_purchase(uid,p["id"],q,price,ref); st.success("Stock increased."); st.rerun()
                except Exception as e: st.error(str(e))
    with tab2:
        with st.form("sale_form"):
            p=st.selectbox("Product to sell",products,format_func=lambda x:f"{x['name']} · {x['sku']} (available: {x['quantity']})")
            q=st.number_input("Quantity sold",min_value=1,step=1)
            price=st.number_input("Selling unit price (PKR)",min_value=0.0,step=100.0)
            ref=st.text_input("Sales reference")
            if st.form_submit_button("Record sale",type="primary"):
                try: record_sale(uid,p["id"],q,price,ref); st.success("Sale recorded and stock deducted."); st.rerun()
                except Exception as e: st.error(str(e))
    st.subheader("Recent stock movements")
    rows=list_movements(uid)
    st.dataframe(pd.DataFrame([{"Date":x["created_at"],"Product":x["product_name"],"SKU":x["sku"],
      "Type":x["movement_type"],"Quantity":x["quantity"],"Unit price":x["unit_price"],"Reference":x["reference"]} for x in rows]),
      use_container_width=True,hide_index=True)

def render_reports(user):
    st.title("Reports & exports")
    uid=user["id"]
    rows=list_movements(uid)
    if rows:
        df=pd.DataFrame([dict(x) for x in rows])
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("⬇ Download movements as CSV",df.to_csv(index=False).encode("utf-8"),
                           "inventory_movements.csv","text/csv",use_container_width=True)
    else: st.info("No transactions available yet.")
    st.subheader("Replenishment recommendations")
    low=low_stock_products(uid)
    if low:
        rec=pd.DataFrame([{"Product":x["name"],"Current stock":x["quantity"],"Minimum stock":x["min_stock"],
                           "Suggested reorder":max(0,x["min_stock"]*2-x["quantity"])} for x in low])
        st.dataframe(rec,use_container_width=True,hide_index=True)
        st.caption("Suggested reorder is a simple documented rule: replenish toward twice the configured minimum stock.")
    else: st.success("No replenishment required.")
