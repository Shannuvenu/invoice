import sqlite3
from fpdf import FPDF
from datetime import datetime

# -----------------------------
# DATABASE SETUP
# -----------------------------

conn = sqlite3.connect("billing.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS invoices(
    invoice_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT,
    product TEXT,
    quantity INTEGER,
    price REAL,
    gst REAL,
    total REAL,
    date TEXT
)
""")

conn.commit()


# -----------------------------
# CALCULATION FUNCTION
# -----------------------------

def calculate_total(quantity, price, gst):

    subtotal = quantity * price
    gst_amount = subtotal * (gst/100)
    total = subtotal + gst_amount

    return subtotal, gst_amount, total


# -----------------------------
# SAVE DATA TO DATABASE
# -----------------------------

def save_invoice(customer, product, quantity, price, gst, total):

    date = datetime.now().strftime("%Y-%m-%d")

    cursor.execute("""
    INSERT INTO invoices(customer_name,product,quantity,price,gst,total,date)
    VALUES(?,?,?,?,?,?,?)
    """,(customer,product,quantity,price,gst,total,date))

    conn.commit()

    return cursor.lastrowid


# -----------------------------
# GENERATE PDF INVOICE
# -----------------------------

def generate_invoice(invoice_id, customer, product, quantity, price, gst, subtotal, gst_amount, total):

    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Arial", size=16)
    pdf.cell(200,10,"Invoice",ln=True,align="C")

    pdf.set_font("Arial", size=12)

    pdf.cell(200,10,f"Invoice ID: {invoice_id}",ln=True)
    pdf.cell(200,10,f"Customer: {customer}",ln=True)
    pdf.cell(200,10,f"Date: {datetime.now().strftime('%Y-%m-%d')}",ln=True)

    pdf.cell(200,10,"",ln=True)

    pdf.cell(50,10,"Product")
    pdf.cell(30,10,"Qty")
    pdf.cell(30,10,"Price")
    pdf.cell(30,10,"GST%")
    pdf.ln()

    pdf.cell(50,10,product)
    pdf.cell(30,10,str(quantity))
    pdf.cell(30,10,str(price))
    pdf.cell(30,10,str(gst))
    pdf.ln()

    pdf.cell(200,10,"",ln=True)

    pdf.cell(200,10,f"Subtotal: {subtotal}",ln=True)
    pdf.cell(200,10,f"GST Amount: {gst_amount}",ln=True)
    pdf.cell(200,10,f"Total Amount: {total}",ln=True)

    filename = f"invoice_{invoice_id}.pdf"
    pdf.output(filename)

    print(f"Invoice saved as {filename}")


# -----------------------------
# MAIN PROGRAM
# -----------------------------

print("===== Invoice Automation System =====")

customer = input("Customer Name: ")
product = input("Product Name: ")

quantity = int(input("Quantity: "))
price = float(input("Price: "))
gst = float(input("GST %: "))

subtotal, gst_amount, total = calculate_total(quantity,price,gst)
invoice_id = save_invoice(customer,product,quantity,price,gst,total)

generate_invoice(invoice_id,customer,product,quantity,price,gst,subtotal,gst_amount,total)

print("Invoice created successfully!")