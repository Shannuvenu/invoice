import streamlit as st
import sqlite3
import pandas as pd
from fpdf import FPDF
from datetime import datetime
import hashlib

# ---------------- LOGIN ----------------
USER = "admin"
PASS = hashlib.sha256("admin123".encode()).hexdigest()

def login():
    st.title("🔐 Login")
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")

    if st.button("Login"):
        if u == USER and hashlib.sha256(p.encode()).hexdigest() == PASS:
            st.session_state["login"] = True
        else:
            st.error("Invalid credentials")

if "login" not in st.session_state:
    st.session_state["login"] = False

if not st.session_state["login"]:
    login()
    st.stop()

# ---------------- DB ----------------
conn = sqlite3.connect("billing.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT,
    product TEXT,
    quantity INTEGER,
    price REAL,
    gst REAL,
    total REAL,
    date TEXT
)
""")
conn.commit()

# ---------------- UI ----------------
st.set_page_config(page_title="Invoice System", layout="wide")

st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: white;
}
button {
    background-color: #1f6feb !important;
    color: white !important;
}
</style>
""", unsafe_allow_html=True)

st.title("🚀 Smart Invoice System")

# ---------------- CREATE ----------------
st.subheader("➕ Create Invoice")

col1, col2 = st.columns(2)

with col1:
    client = st.text_input("Client Name")
    product = st.text_input("Product")

with col2:
    qty = st.number_input("Quantity", min_value=1)
    price = st.number_input("Price", min_value=0.0)
    gst = st.number_input("GST %", min_value=0.0)

if st.button("Generate Invoice"):
    if not client or not product:
        st.warning("Fill all fields")
    else:
        subtotal = qty * price
        total = subtotal + (subtotal * gst / 100)

        cursor.execute("""
        INSERT INTO invoices (client_name, product, quantity, price, gst, total, date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (client, product, qty, price, gst, total, str(datetime.now().date())))

        conn.commit()
        st.success("Invoice created")

# ---------------- LOAD DATA ----------------
df = pd.read_sql("SELECT * FROM invoices", conn)
df.columns = [c.lower().strip() for c in df.columns]

# ---------------- FILTER ----------------
st.subheader("🔍 Filter")

date_filter = st.date_input("Filter by date")

if date_filter:
    df = df[df["date"] == str(date_filter)]

search = st.text_input("Search client")

if search:
    df = df[df["client_name"].str.contains(search, case=False, na=False)]

# ---------------- TABLE ----------------
st.subheader("📊 Data")
st.dataframe(df, use_container_width=True)

# ---------------- DELETE ----------------
st.subheader("🗑 Delete Invoice")

delete_id = st.number_input("Enter ID to delete", min_value=1)

if st.checkbox("Confirm delete"):
    if st.button("Delete"):
        cursor.execute("DELETE FROM invoices WHERE id=?", (delete_id,))
        conn.commit()
        st.success("Deleted successfully")

# ---------------- EDIT ----------------
st.subheader("✏️ Edit Invoice")

edit_id = st.number_input("Enter ID to edit", min_value=1)

if st.button("Load Invoice"):
    row = cursor.execute(
        "SELECT * FROM invoices WHERE id=?", (edit_id,)
    ).fetchone()

    if row is None:
        st.error("Invoice not found")
    else:
        st.session_state["edit_row"] = row

if "edit_row" in st.session_state and isinstance(st.session_state["edit_row"], tuple):

    data = st.session_state["edit_row"]

    new_client = st.text_input("Client", value=data[1])
    new_product = st.text_input("Product", value=data[2])
    new_qty = st.number_input("Quantity", value=int(data[3]))
    new_price = st.number_input("Price", value=float(data[4]))
    new_gst = st.number_input("GST", value=float(data[5]))

    if st.button("Update Invoice"):
        subtotal = new_qty * new_price
        total = subtotal + (subtotal * new_gst / 100)

        cursor.execute("""
        UPDATE invoices
        SET client_name=?, product=?, quantity=?, price=?, gst=?, total=?
        WHERE id=?
        """, (new_client, new_product, new_qty, new_price, new_gst, total, edit_id))

        conn.commit()
        st.success("Updated successfully")

        del st.session_state["edit_row"]

# ---------------- CSV EXPORT ----------------
st.subheader("⬇️ Export CSV")

csv = df.to_csv(index=False).encode("utf-8")
st.download_button("Download CSV", csv, "invoices.csv")

# ---------------- PDF ----------------
def create_pdf(row):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    pdf.cell(200, 10, txt="INVOICE", ln=True)
    pdf.cell(200, 10, txt=f"Client: {row['client_name']}", ln=True)
    pdf.cell(200, 10, txt=f"Product: {row['product']}", ln=True)
    pdf.cell(200, 10, txt=f"Quantity: {row['quantity']}", ln=True)
    pdf.cell(200, 10, txt=f"Price: {row['price']}", ln=True)
    pdf.cell(200, 10, txt=f"GST: {row['gst']}%", ln=True)
    pdf.cell(200, 10, txt=f"Total: {row['total']}", ln=True)

    filename = f"invoice_{row['id']}.pdf"
    pdf.output(filename)
    return filename

st.subheader("📄 Generate PDF")

pdf_id = st.number_input("Enter ID", min_value=1, key="pdf")

if st.button("Create PDF"):
    row = df[df["id"] == pdf_id]

    if not row.empty:
        file = create_pdf(row.iloc[0])
        with open(file, "rb") as f:
            st.download_button("Download PDF", f, file)
    else:
        st.error("Invalid ID")

# ---------------- INSIGHTS ----------------
st.subheader("📈 Business Insights")

if not df.empty:
    st.metric("Total Revenue", round(df["total"].sum(), 2))
    st.metric("Total Invoices", len(df))

    top = df.groupby("client_name")["total"].sum().reset_index()
    top = top.sort_values(by="total", ascending=False)

    st.subheader("🏆 Top Clients")
    st.dataframe(top, use_container_width=True)