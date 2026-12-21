import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
import streamlit as st
import pandas as pd
import requests
from datetime import date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from backend.db import get_db, init_db
from backend.analytics import clean_sales, business_recommendations, inventory_status

init_db()
API = "https://agrinexa-backend-o8a6.onrender.com"
st.set_page_config(page_title="Agri Nexa", page_icon="🌿", layout="wide")

st.markdown("""
<style>
.stApp{background:#f4f7f1}
.block-container{max-width:1280px;padding-top:1.4rem}
.hero{background:linear-gradient(115deg,#103c2d,#28754c);padding:28px 32px;border-radius:18px;color:#fff;margin-bottom:20px}
.hero h1{font-size:2.65rem;margin:0 0 5px 0}
.hero p{font-size:1.05rem;margin:0;opacity:.93}
div[data-testid="stMetric"]{background:white;border:1px solid #e1e9df;padding:15px;border-radius:13px}
section[data-testid="stSidebar"]{background:#eaf1e7}
.info-card{background:white;padding:17px;border:1px solid #e1e9df;border-radius:14px}
</style>
""", unsafe_allow_html=True)

def db():
    return get_db()

def api_status():
    try:
        return requests.get(API + "/api/health", timeout=2).ok
    except requests.RequestException:
        return False

def user_products(uid):
    con=db()
    rows=con.execute("SELECT * FROM products WHERE user_id=? ORDER BY name",(uid,)).fetchall()
    con.close()
    return [dict(x) for x in rows]

def user_sales(uid):
    con=db()
    rows=con.execute("""SELECT s.*, p.name AS product_name, s.product_id
                        FROM sales s JOIN products p ON p.id=s.product_id
                        WHERE s.user_id=? ORDER BY s.sale_date""",(uid,)).fetchall()
    con.close()
    return [dict(x) for x in rows]

def user_market(uid):
    con=db()
    rows=con.execute("SELECT * FROM market_observations WHERE user_id=? ORDER BY observation_date DESC",(uid,)).fetchall()
    con.close()
    return [dict(x) for x in rows]

def login_screen():
    st.markdown('<div class="hero"><h1>🌿 Agri Nexa</h1><p>Hyper-local business intelligence for rural micro-enterprises</p></div>',unsafe_allow_html=True)
    left,right=st.columns(2)
    with left:
        st.subheader("Login")
        with st.form("login"):
            email=st.text_input("Email")
            password=st.text_input("Password",type="password")
            go=st.form_submit_button("Login",type="primary",use_container_width=True)
        if go:
            con=db(); row=con.execute("SELECT * FROM users WHERE email=?",(email.strip().lower(),)).fetchone(); con.close()
            if row and check_password_hash(row["password_hash"],password):
                print("[SUCCESS] User logged in successfully")
                st.session_state.user=dict(row); st.rerun()
            else: st.error("Email or password is incorrect.")
    with right:
        st.subheader("Create business account")
        with st.form("register"):
            name=st.text_input("Your name")
            email2=st.text_input("Email address")
            password2=st.text_input("Create password",type="password")
            business=st.selectbox("Business type",["Grocery shop","Tailoring unit","Dairy business","Local vendor","Small retail store","Agricultural products","Other"])
            location=st.text_input("Village / town / district", "Davangere")
            create=st.form_submit_button("Register",type="primary",use_container_width=True)
        if create:
            if not name.strip() or not email2.strip() or len(password2)<6 or not location.strip():
                st.error("Enter all details. Password must contain at least 6 characters.")
            else:
                con=db()
                try:
                    con.execute("INSERT INTO users(name,email,password_hash,business_type,location) VALUES(?,?,?,?,?)",
                                (name.strip(),email2.strip().lower(),generate_password_hash(password2),business,location.strip()))
                    con.commit(); st.success("Account created. You can now log in.")
                    print("[SUCCESS] New business profile registered")
                except Exception:
                    st.error("This email may already be registered.")
                finally: con.close()

if "user" not in st.session_state:
    login_screen()
    st.stop()

u=st.session_state.user
uid=u["id"]
with st.sidebar:
    st.markdown("## 🌿 Agri Nexa")
    st.caption("Rural Business Advisory")
    st.write(f"**{u['name']}**")
    st.write(f"{u['business_type']}")
    st.write(f"📍 {u['location']}")
    st.divider()
    st.success("Backend connected" if api_status() else "Backend offline")
    if st.button("Logout",use_container_width=True):
        del st.session_state.user; st.rerun()
    st.caption("Prototype: local records are stored in SQLite on this computer.")

st.markdown('<div class="hero"><h1>Agri Nexa Dashboard</h1><p>Make informed decisions with your business records, local market observations and machine-learning analysis.</p></div>',unsafe_allow_html=True)
products=user_products(uid); sales=user_sales(uid); market=user_market(uid)
sales_df=clean_sales(sales)
revenue=float(sales_df["total"].sum()) if not sales_df.empty else 0
quantity=float(sales_df["quantity"].sum()) if not sales_df.empty else 0
c1,c2,c3,c4=st.columns(4)
c1.metric("Total recorded revenue",f"₹{revenue:,.2f}")
c2.metric("Units sold",f"{quantity:,.1f}")
c3.metric("Products registered",len(products))
c4.metric("Market observations",len(market))

tabs=st.tabs(["📦 Products & inventory","🧾 Record sales","📍 Local market","🤖 AI / ML advisory","📈 Forecast & reports"])

with tabs[0]:
    st.subheader("Business data collection — products and inventory")
    with st.form("product_form",clear_on_submit=True):
        a,b,c=st.columns(3)
        pname=a.text_input("Product / service name")
        category=b.text_input("Category", "General")
        stock=c.number_input("Current stock / available units",min_value=0.0,value=0.0)
        d,e,f=st.columns(3)
        cost=d.number_input("Cost per unit (₹)",min_value=0.0,value=0.0)
        price=e.number_input("Selling price (₹)",min_value=0.0,value=0.0)
        competitor=f.number_input("Competitor price (₹; 0 if unknown)",min_value=0.0,value=0.0)
        save=st.form_submit_button("Save product",type="primary")
        if save:
            if not pname.strip(): st.error("Enter a product name.")
            else:
                con=db(); con.execute("""INSERT INTO products(user_id,name,category,stock,unit_cost,selling_price,competitor_price)
                    VALUES(?,?,?,?,?,?,?)""",(uid,pname.strip(),category,stock,cost,price,competitor or None)); con.commit(); con.close()
                st.success("Product saved."); 
                print("[SUCCESS] Product added to inventory")
                st.rerun()
    if products:
        st.dataframe(pd.DataFrame(products)[["name","category","stock","unit_cost","selling_price","competitor_price"]],use_container_width=True,hide_index=True)
        st.caption("To update stock or price, add the revised product as a new record in this starter version; edit/delete controls can be added in the next iteration.")
    else: st.info("No products yet. Add your first product above.")

with tabs[1]:
    st.subheader("Daily sales data collection")
    if not products: st.warning("Add a product in Products & inventory before recording a sale.")
    else:
        names={f"{p['name']} (ID {p['id']})":p for p in products}
        with st.form("sale_form",clear_on_submit=True):
            selected=st.selectbox("Select product",list(names.keys()))
            a,b,c=st.columns(3)
            sdate=a.date_input("Sale date",date.today())
            qty=b.number_input("Quantity sold",min_value=0.1,value=1.0)
            unit=b.number_input("Selling price per unit (₹)",min_value=0.0,value=float(names[selected]["selling_price"]))
            note=c.text_input("Optional note")
            add=st.form_submit_button("Save sales record",type="primary")
            if add:
                p=names[selected]; total=qty*unit
                con=db(); con.execute("INSERT INTO sales(user_id,product_id,sale_date,quantity,unit_price,total) VALUES(?,?,?,?,?,?)",
                                      (uid,p["id"],sdate.isoformat(),qty,unit,total)); con.commit(); con.close()
                st.success(f"Sale recorded: ₹{total:,.2f}");
                print("[SUCCESS] Sales record saved")
                st.rerun()
    if sales:
        st.dataframe(pd.DataFrame(sales)[["sale_date","product_name","quantity","unit_price","total"]],use_container_width=True,hide_index=True)

with tabs[2]:
    st.subheader("Hyper-local market data collection")
    st.write("Record information gathered from local shops, customer conversations or market visits. This version does not automatically fetch live market feeds.")
    with st.form("market_form",clear_on_submit=True):
        a,b=st.columns(2)
        mp=a.text_input("Product being observed")
        obs_date=b.date_input("Observation date",date.today(),key="marketdate")
        c,d=st.columns(2)
        cp=c.number_input("Observed competitor price (₹)",min_value=0.0,value=0.0)
        demand=d.selectbox("Observed demand",["Not sure","Low","Moderate","High"])
        pref=st.text_input("Customer preference / feedback")
        notes=st.text_area("Market notes")
        add_market=st.form_submit_button("Save market observation",type="primary")
        if add_market:
            if not mp.strip(): st.error("Enter a product name.")
            else:
                con=db(); con.execute("""INSERT INTO market_observations(user_id,product_name,observation_date,competitor_price,customer_demand,customer_preference,notes)
                    VALUES(?,?,?,?,?,?,?)""",(uid,mp.strip(),obs_date.isoformat(),cp or None,demand,pref,notes)); con.commit(); con.close()
                st.success("Market observation saved.");
                print("[SUCCESS] Local market observation saved");
                st.rerun()
    if market:
        st.dataframe(pd.DataFrame(market)[["observation_date","product_name","competitor_price","customer_demand","customer_preference","notes"]],use_container_width=True,hide_index=True)

with tabs[3]:
    st.subheader("AI / ML business recommendations")
    st.write("Recommendations are generated from your recorded sales, stock, cost, selling price and local market observations.")
    if st.button("Analyse my business",type="primary"):
        suggestions=business_recommendations(products,sales,market)
        st.session_state["suggestions"]=suggestions
    for s in st.session_state.get("suggestions",[]):
        st.success(s)
    st.markdown("#### Inventory check")
    if products:
        chosen=st.selectbox("Choose product for stock analysis",[p["name"] for p in products],key="inv_product")
        p=next(x for x in products if x["name"]==chosen)
        ps=[x for x in sales if x["product_id"]==p["id"]]
        avg=float(pd.DataFrame(ps)["quantity"].mean()) if ps else 0
        lead=st.number_input("Supplier lead time (days)",min_value=0,value=3,key="lead")
        safety=st.number_input("Safety stock (units)",min_value=0.0,value=2.0,key="safety")
        if st.button("Calculate reorder level"):
            result=inventory_status(float(p["stock"]),avg,lead,safety)
            st.metric("Estimated reorder level",f'{result["reorder_level"]:.1f} units')
            if result["needs_reorder"]: st.warning("Stock is at or below the estimated reorder level. Consider checking supplier availability.")
            else: st.info("Stock is currently above the estimated reorder level.")
            if result["days_left"] is not None: st.write(f"Estimated stock cover: {result['days_left']} days")
        st.divider()
    st.subheader("🌿 Agri Nexa AI Business Advisor")
    st.write("Ask Gemini AI anything about your rural business.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Display previous messages
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    # Chat input
    prompt = st.chat_input("Ask your business question...")

    if prompt:
        st.session_state.chat_history.append({
            "role": "user",
            "content": prompt
        })

        try:
            response = requests.post(
                API + "/api/chat",
                json={"message": prompt},
                timeout=60
            )

            response.raise_for_status()
            answer = response.json().get("reply", "No response received.")

        except requests.RequestException as e:
            answer = f"AI connection error: {e}"

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer
        })

        st.rerun()

with tabs[4]:
    st.subheader("Sales forecasting and business reports")
    horizon=st.slider("Forecast period (days)",7,90,30)
    if st.button("Generate sales forecast",type="primary"):
        if not sales: st.warning("Record sales first.")
        else:
            try:
                response=requests.post(API+"/api/forecast",json={"sales":sales,"horizon":horizon},timeout=30)
                response.raise_for_status()
                result=response.json()
                st.session_state["forecast_result"]=result
            except requests.RequestException as e: st.error(f"Backend request failed: {e}. Check that Flask is running.")
    result=st.session_state.get("forecast_result")
    if result:
        st.metric("Total forecast units",f'{sum(result["values"]):,.1f}')
        st.caption(result["method"]+" · "+result["message"])
        if result["values"]:
            forecast_df=pd.DataFrame({"Day":range(1,len(result["values"])+1),"Forecast units":result["values"]})
            st.line_chart(forecast_df.set_index("Day"))
    if sales:
        report=pd.DataFrame(sales)[["sale_date","product_name","quantity","unit_price","total"]]
        st.markdown("#### Recorded sales report")
        st.dataframe(report,use_container_width=True,hide_index=True)
        st.download_button("Download sales report CSV",report.to_csv(index=False).encode("utf-8"),"agri_nexa_sales_report.csv","text/csv")
    st.markdown("#### Data processing summary")
    st.write(f"Raw sales rows: {len(sales)} · Cleaned sales rows: {len(sales_df)} · Duplicate/invalid rows are removed or normalized by the Pandas preprocessing step.")

st.divider()
st.caption("Agri Nexa · Mini-project prototype · Forecasts and suggestions are estimates. Validate decisions with actual local conditions.")
