import streamlit as st
import pandas as pd
import sqlite3
import os
import json
import time
import razorpay
import streamlit.components.v1 as components

RAZORPAY_KEY_ID = "rzp_test_SCjSqFy26x5lZO"
RAZORPAY_KEY_SECRET = "a6fXVZt53yDNgC5NRiNk41Be"

razorpay_client = razorpay.Client(
    auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)
)

# --- DATABASE SETUP ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "bookstore.db")

def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY,
        title TEXT,
        author TEXT,
        price REAL,
        category TEXT,
        rating REAL,
        image TEXT,
        desc TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        name TEXT,
        mobile TEXT,
        password TEXT,
        is_admin INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        user_email TEXT,
        items TEXT,
        total REAL,
        address TEXT,
        status TEXT,
        timestamp TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

def create_default_admin():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE email = ?", ("admin@bookhub.com",))
    admin = cursor.fetchone()

    if not admin:
        cursor.execute("""
        INSERT INTO users (email, name, mobile, password, is_admin)
        VALUES (?, ?, ?, ?, ?)
        """, (
            "admin@bookhub.com",
            "Admin",
            "9999999999",
            "admin123",
            1
        ))
        conn.commit()

    conn.close()

create_default_admin()

def load_books():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM books", conn)
    conn.close()
    return df.to_dict("records")


def save_books(books_list):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books")

    for b in books_list:
        cursor.execute("""
        INSERT INTO books (id, title, author, price, category, rating, image, desc)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            b['id'], b['title'], b['author'], b['price'],
            b['category'], b.get('rating', 0),
            b['image'], b.get('desc', "")
        ))

    conn.commit()
    conn.close()

def load_users():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM users", conn)
    conn.close()

    users = {}
    for _, row in df.iterrows():
        users[row['email']] = {
            'password': row['password'],
            'name': row['name'],
            'mobile': row['mobile'],
            'is_admin': bool(row['is_admin'])
        }
    return users


def save_users(users_dict):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users")

    for email, data in users_dict.items():
        cursor.execute("""
        INSERT INTO users (email, name, mobile, password, is_admin)
        VALUES (?, ?, ?, ?, ?)
        """, (
            email,
            data['name'],
            data['mobile'],
            data['password'],
            int(data.get('is_admin', False))
        ))

    conn.commit()
    conn.close()

def load_orders():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM orders", conn)
    conn.close()

    orders = []
    for _, row in df.iterrows():
        orders.append({
            "id": row['order_id'],
            "user_email": row['user_email'],
            "items": json.loads(row['items']) if row['items'] else {},
            "total": row['total'],
            "address": row['address'],
            "status": row['status'],
            "timestamp": row['timestamp']
        })
    return orders


def save_orders(orders_list):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM orders")

    for o in orders_list:
        cursor.execute("""
        INSERT INTO orders (order_id, user_email, items, total, address, status, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            o['id'],
            o['user_email'],
            json.dumps(o['items']),
            o['total'],
            o['address'],
            o['status'],
            o['timestamp']
        ))

    conn.commit()
    conn.close()


# --- Page Configuration ---
st.set_page_config(page_title="BookHub Pro", page_icon="📚", layout="wide")


# --- Load data ---
books_db = load_books()

# --- ☕ COFFEE & BEIGE PREMIUM THEME CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --primary: #0F172A;    
    --accent: #C4161C;     
    --text: #2C1B10;       
    --muted: #5D4037;
    --border: #D7CCC8;
    --bg: #F5F5DC;         
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg);
}
[data-testid="stImage"] img {
    height: 250px !important; 
    object-fit: cover !important; 
    border-radius: 8px;
}
div[data-testid="column"] {
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    background: #FFFFFF;
    box-shadow: 2px 2px 10px rgba(0,0,0,0.05);
    display: flex;
    flex-direction: column;
    min-height: 520px !important; 
    justify-content: space-between;
}
section[data-testid="stSidebar"] {
    background: #EFEBE9 !important;
    border-right: 2px solid var(--border);
}
h1, h2, h3, p, label, .stMarkdown, span {
    color: var(--text) !important;
}
.stButton>button {
    background: var(--accent) !important;
    color: #FFFFFF !important;
    border-radius: 8px;        
    font-weight: 600;
    width: 100%;
}
.stButton>button:hover {
    background: var(--accent) !important;
    color: #FFFFFF !important;
}
div[data-testid="stSidebar"] div[role="radiogroup"] [data-testid="stWidgetLabel"] div:first-child {
    display: none !important;
}

div[data-testid="stSidebar"] div[role="radiogroup"] label [data-testid="stWidgetLabel"] p::before {
    content: "";
    display: inline-block;
    width: 18px;
    height: 18px;
    margin-right: 12px;
    border: 2px solid #A0AEC0;
    border-radius: 3px; /* Square shape */
    vertical-align: middle;
    background: white;
}
div[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) [data-testid="stWidgetLabel"] p::before {
    background-color: #2563EB;
    border-color: #2563EB;
    content: "✓";
    color: white;
    font-size: 14px;
    text-align: center;
    line-height: 16px;
}
div[data-testid="stSidebar"] div[role="radiogroup"] label p {
    color: #2C1B10 !important;
    font-size: 16px !important;
    display: inline-block;
}
</style>
""", unsafe_allow_html=True)

# --- Session State ---
if 'users' not in st.session_state:
    st.session_state.users = load_users()
if 'is_admin' not in st.session_state:
    st.session_state.is_admin = False
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.session_state.current_email = None
if 'page' not in st.session_state:
    st.session_state.page = 'login'
if 'cart' not in st.session_state:
    st.session_state.cart = {}
if 'wishlist' not in st.session_state:
    st.session_state.wishlist = set()
if 'orders' not in st.session_state:
    st.session_state.orders = load_orders()

# --- Helper Functions ---
def navigate_to(page_name):
    st.session_state.page = page_name
    st.rerun()

def add_to_cart(book_id):
    if book_id in st.session_state.cart:
        st.session_state.cart[book_id] += 1
    else:
        st.session_state.cart[book_id] = 1
    
    st.toast("Added to cart!", icon="🛒")
    
    # --- ADD THIS LINE TO REFRESH THE UI IMMEDIATELY ---
    st.rerun()

def update_qty(book_id, change):
    if book_id in st.session_state.cart:
        st.session_state.cart[book_id] += change
        if st.session_state.cart[book_id] <= 0:
            del st.session_state.cart[book_id]
    st.rerun()

def toggle_wishlist(book_id):
    if book_id in st.session_state.wishlist:
        st.session_state.wishlist.remove(book_id)
        st.toast("Removed from wishlist", icon="💔")
    else:
        st.session_state.wishlist.add(book_id)
        st.toast("Added to wishlist", icon="❤️")
    
    st.rerun()

def get_book_by_id(book_id):
    return next((b for b in books_db if b['id'] == book_id), None)

# ===================== VIEWS =====================

def login_page():
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        with st.container(border=True):
            st.markdown("""
                <div style="text-align:center; margin-bottom:20px;">
                    <h2 style="margin-bottom:5px;">BookHub</h2>
                    <p style="color:#6B7280; font-size:14px;">
                        Premium Bookstore Platform
                    </p>
                </div>
            """, unsafe_allow_html=True)

            tab1, tab2 = st.tabs(["Login", "Sign Up"])

            # ---------------- LOGIN ----------------
            with tab1:
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                if st.button("Login", use_container_width=True):
                    if email in st.session_state.users and \
                       st.session_state.users[email]['password'] == password:

                        user_data = st.session_state.users[email]

                        st.session_state.logged_in = True
                        st.session_state.current_user = user_data
                        st.session_state.current_email = email
                        st.session_state.is_admin = user_data.get('is_admin', False)

                        if st.session_state.is_admin:
                            navigate_to('admin')
                        else:
                            navigate_to('home')
                    else:
                        st.error("Invalid credentials")

            # ---------------- SIGNUP ----------------
            with tab2:
                name = st.text_input("Full Name")
                email = st.text_input("Email Address")
                password = st.text_input("Create Password", type="password")
                mobile = st.text_input("Mobile Number")
                if st.button("Create Account", use_container_width=True):
                    if name and email and password:
                        st.session_state.users[email] = {
                            'password': password,
                            'name': name,
                            'mobile': mobile,
                            'is_admin': False
                        }
                        save_users(st.session_state.users)
                        st.success("Account created. Please login.")
                    else:
                        st.warning("Please fill all required fields.")

def home_page():
    # --- Sidebar kulla intha callback function dhaan main ---
    def handle_change(category):
        # 1. First, ellathayum uncheck panniduvom
        for cat in ["All Books", "Educational", "Fiction", "Non-Fiction", "Romance", "Thriller"]:
            st.session_state[f"cb_{cat}"] = False
        
        # 2. Ippo neenga click panna box-ah mattum tick pannuvom
        st.session_state.selected_cat = category
        st.session_state[f"cb_{category}"] = True

    with st.sidebar:
        st.markdown(f"<h3>{st.session_state.current_user['name']}</h3>", unsafe_allow_html=True)
        st.markdown("---")
        st.markdown("### Browse Categories")
        
        categories = ["All Books", "Educational", "Fiction", "Non-Fiction", "Romance", "Thriller"]
        
        if 'selected_cat' not in st.session_state:
            st.session_state.selected_cat = "All Books"

        # --- RE-SYNC LOGIC ---
        for cat in categories:
            # Session state-la value eppovum current selection-oda match aaganum
            is_checked = (st.session_state.selected_cat == cat)
            
            st.checkbox(
                cat, 
                value=is_checked,
                key=f"cb_{cat}", # Intha key session state-la eppovum sync-la irukum
                on_change=handle_change,
                args=(cat,)
            )
        
        category_filter = st.session_state.selected_cat
        
        st.markdown("---")
        st.markdown(f"<div style='background-color: #D1E9F6; padding: 15px; border-radius: 10px; color: #1E293B;'>Selected: <b>{category_filter}</b></div>", unsafe_allow_html=True)
        
        st.markdown("---")
        if st.button("My Profile", use_container_width=True): navigate_to('profile')
        if st.button("Log Out", use_container_width=True):
            st.session_state.logged_in = False
            navigate_to('login')
    # ================= MAIN CONTENT =================
    st.markdown("## Discover Your Next Book")

    # Search and Cart Row
    cart_count = sum(st.session_state.cart.values())
    wishlist_count = len(st.session_state.wishlist)
    col_search, col_cart, col_wishlist = st.columns([6,1,1])

    with col_search:
        search_query = st.text_input("Search by title or author", label_visibility="collapsed", placeholder="Search books...")
    with col_cart:
        if st.button(f"🛒 {cart_count}", use_container_width=True): navigate_to('cart')
    with col_wishlist:
        if st.button(f"❤️ {wishlist_count}", use_container_width=True): navigate_to('wishlist')

    # Filter Logic
    filtered_books = books_db if category_filter == "All Books" else [
        b for b in books_db if b['category'] == category_filter
    ]
    if search_query:
        sq = search_query.lower()
        filtered_books = [b for b in filtered_books if sq in str(b['title']).lower() or sq in str(b['author']).lower()]

    # ================= BOOK GRID =================
    if not filtered_books:
        st.info("No books found.")
    else:
        cols = st.columns(4)
        for i, book in enumerate(filtered_books):
            with cols[i % 4]:
                with st.container(border=True):
                    st.image(book['image'], use_container_width=True)
                    st.markdown(f"**{book['title']}**")
                    st.caption(f"by {book['author']}")
                    st.markdown(f"**₹{float(book['price']):.0f}** | {book['category']}")
                    
                    c_add, c_fav = st.columns([3,1])
                    with c_add:
                        if st.button("Add to Cart", key=f"add_{book['id']}", use_container_width=True):
                            add_to_cart(book['id'])
                    with c_fav:
                        wish_icon = "❤️" if book['id'] in st.session_state.wishlist else "♡"
                        if st.button(wish_icon, key=f"fav_{book['id']}", use_container_width=True):
                            toggle_wishlist(book['id'])
def wishlist_page():
    st.markdown("<h2>My Wishlist</h2>", unsafe_allow_html=True)
    if not st.session_state.wishlist:
        st.info("Your wishlist is empty.")
        if st.button("Back to Store"):
            navigate_to('home')
        return

    cols = st.columns(4)

    for i, book_id in enumerate(st.session_state.wishlist):
        book = get_book_by_id(book_id)
        if book:
            with cols[i % 4]:
                with st.container(border=True):
                    st.image(book['image'], use_container_width=True)
                    st.markdown(f"**{book['title']}**")
                    st.caption(f"by {book['author']}")
                    st.markdown(f"**₹{float(book['price']):.0f}**")

                    if st.button("Remove",
                                 key=f"remove_{book_id}",
                                 use_container_width=True):
                        toggle_wishlist(book_id)
                        st.rerun()

    if st.button("Back to Store"):
        navigate_to('home')

def open_razorpay_payment(final_total, address):

    amount = int(final_total * 100)

    try:
        payment_order = razorpay_client.order.create({
            "amount": amount,
            "currency": "INR",
            "payment_capture": 1
        })

        razorpay_order_id = payment_order["id"]

        checkout_js = f"""
        <script src="https://checkout.razorpay.com/v1/checkout.js"></script>
        <script>
        var options = {{
            "key": "{RAZORPAY_KEY_ID}",
            "amount": "{amount}",
            "currency": "INR",
            "name": "BookHub",
            "description": "Secure Book Purchase",
            "order_id": "{razorpay_order_id}",
            "theme": {{
                "color": "#D32F2F"
            }},
            "handler": function (response){{
                alert("Payment Successful!");
                window.parent.location.reload();
            }}
        }};
        var rzp = new Razorpay(options);
        rzp.open();
        </script>
        """

        components.html(checkout_js, height=600)

    except Exception as e:
        st.error(f"Payment Error: {e}")


def place_order(total_amount, address):

    order = {
        "id": f"ORD-{int(time.time())}",
        "user_email": st.session_state.get('current_email', ''),
        "items": st.session_state.cart.copy(),
        "total": total_amount,
        "address": address,
        "status": "Processing",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    st.session_state.orders.append(order)
    save_orders(st.session_state.orders)

    st.session_state.cart = {}

    st.success("Order Placed Successfully!")
    st.balloons()
    navigate_to('profile')

def checkout_page():

    SHIPPING_CHARGE = 50
    base_total = st.session_state.get('checkout_total', 0)
    final_total = base_total + SHIPPING_CHARGE

    col1, col2 = st.columns([1.3, 1])

    # ================= LEFT SIDE =================
    with col1:
        st.markdown("### Shipping Details")

        with st.form("checkout_form"):

            name = st.text_input("Full Name", value=st.session_state.current_user['name'])
            mobile = st.text_input("Mobile Number", value=st.session_state.current_user['mobile'])
            address = st.text_area("Shipping Address")
            pincode = st.text_input("Pincode")

            payment = st.selectbox(
                "Payment Method",
                ["Razorpay (UPI / Card / Netbanking)", "Cash on Delivery"]
            )

            submitted = st.form_submit_button("Proceed")

    # ================= RIGHT SIDE =================
    with col2:
        st.markdown("### Order Summary")
        st.write(f"Books Total: ₹{base_total:.0f}")
        st.write(f"Shipping Charge: ₹{SHIPPING_CHARGE}")
        st.markdown("---")
        st.markdown(f"## Total Amount: ₹{final_total:.0f}")

    # ================= PAYMENT LOGIC =================
    if submitted:

        if not address or not pincode:
            st.error("Please fill in address details.")
            return

        if payment == "Cash on Delivery":
            place_order(final_total, address)

        else:
            st.session_state.razorpay_amount = final_total
            st.session_state.razorpay_address = address
            st.session_state.open_razorpay = True


    # ================= OPEN RAZORPAY AFTER RERUN =================
    if st.session_state.get("open_razorpay"):

        open_razorpay_payment(
            st.session_state.razorpay_amount,
            st.session_state.razorpay_address
        )

        st.session_state.open_razorpay = False



def profile_page():
    st.markdown("<h2 style='color:#2E2E2E;'>👤 My Profile</h2>", unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["My Info", "My Orders"])
    with tab1:
        st.text_input("Name", value=st.session_state.current_user['name'], disabled=True)
        st.text_input("Email", value=st.session_state.get('current_email', ''), disabled=True)
        st.text_input("Mobile", value=st.session_state.current_user['mobile'], disabled=True)
        st.text_area("Permanent Address", placeholder="Add your address here...")
    with tab2:
        user_orders = [o for o in st.session_state.orders if o.get('user_email') == st.session_state.get('current_email')]
        if not user_orders:
            st.write("No orders placed yet.")
        else:
            for order in reversed(user_orders):
                status_class = f"status-{order['status'].lower()}"
                with st.expander(f"Order {order['id']} — ₹{order['total']:.0f}"):
                    st.markdown(f"**Status:** <span class='{status_class}'>{order['status']}</span>", unsafe_allow_html=True)
                    st.write(f"**Shipping to:** {order['address']}")
                    st.write("**Items:**")
                    for bid, qty in order['items'].items():
                        b = get_book_by_id(int(bid) if isinstance(bid, str) else bid)
                        if b: st.write(f"- {b['title']} (×{qty})")
    if st.button("← Back to Home"): navigate_to('home')

def product_page():
    if 'selected_book' not in st.session_state:
        navigate_to('home')
        return
    book = st.session_state.selected_book
    if st.button("← Back to Browse"): navigate_to('home')
    c1, c2 = st.columns([1, 2])
    with c1:
        st.image(book['image'], width=300)
    with c2:
        st.title(book['title'])
        st.subheader(f"by {book['author']}")
        st.markdown(f"### <span style='color:#C4161C'>₹{float(book['price']):.0f}</span>", unsafe_allow_html=True)
        st.write(f"**Rating:** {'⭐' * int(float(book['rating']))} ({book['rating']}/5)")
        st.write(f"**Category:** {book['category']}")
        st.write(book['desc'])
        if st.button("Add to Cart", type="primary"): add_to_cart(book['id'])

# ===================== ADMIN PAGE =====================

def admin_page():
    global books_db

    with st.sidebar:
        st.markdown("""
        <div class="user-profile">
            <div class="avatar-glow">🛡️</div>
            <h3 style="margin:0; color:#2E2E2E; font-size:1rem;">Admin Panel</h3>
            <span class="admin-badge">Administrator</span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<p style='color:#6D6D6D; font-size:0.75rem; margin-bottom:8px;'>MANAGEMENT</p>", unsafe_allow_html=True)

        admin_section = st.radio(
            "Admin Nav",
            ["📊 Dashboard", "📚 Manage Books", "📦 Track Orders"],
            label_visibility="collapsed"
        )

        st.markdown("---")

        if st.button("🏠 Go to Store"):
            navigate_to('home')

        if st.button("🚪 Log Out"):
            st.session_state.logged_in = False
            st.session_state.is_admin = False
            navigate_to('login')

    # ================= DASHBOARD =================
    # --- DASHBOARD ---
    if admin_section == "📊 Dashboard":
        st.markdown("<h2 style='color:#2E2E2E; margin-bottom:4px;'>📊 Dashboard</h2>", unsafe_allow_html=True)
        st.caption("Overview of your bookstore")

        total_revenue = sum(o.get('total', 0) for o in st.session_state.orders)
        total_users = len([u for u, d in st.session_state.users.items() if not d.get('is_admin', False)])

        c1, c2, c3, c4 = st.columns(4)
        stats_data = [
            ("📚", len(books_db), "Total Books", c1),
            ("👥", total_users, "Customers", c2),
            ("📦", len(st.session_state.orders), "Orders", c3),
            ("💰", f"₹{total_revenue:.0f}", "Revenue", c4),
        ]

        for icon, val, label, col in stats_data:
            with col:
                st.markdown(f"""
                <div class="admin-stat-card">
                    <span class="stat-icon">{icon}</span>
                    <div class="stat-value">{val}</div>
                    <div class="stat-label">{label}</div>
                </div>
                """, unsafe_allow_html=True)

    elif admin_section == "📚 Manage Books":

        st.markdown("<h2 style='color:#2E2E2E;'>📚 Manage Books</h2>", unsafe_allow_html=True)

        book_tab1, book_tab2, book_tab3, book_tab4 = st.tabs(
            ["📋 All Books", "➕ Add Book", "✏️ Edit Book", "🗑️ Remove Book"]
        )

        # ================= ALL BOOKS =================
        with book_tab1:
            books_db = load_books()

            if books_db:
                rows = ""
                for b in books_db:
                    rows += f"<tr><td>{b['id']}</td><td>{b['title']}</td><td>{b['author']}</td><td>₹{float(b['price']):.2f}</td><td>{b['category']}</td><td>⭐ {b['rating']}</td></tr>"

                st.markdown(f"""
                <div style="max-height:500px; overflow-y:auto;">
                    <table class="admin-table">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Title</th>
                                <th>Author</th>
                                <th>Price</th>
                                <th>Category</th>
                                <th>Rating</th>
                            </tr>
                        </thead>
                        <tbody>{rows}</tbody>
                    </table>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("No books available.")

        # ================= ADD BOOK =================
        with book_tab2:
            books_db = load_books()

            with st.form("add_book_form"):
                st.subheader("Add a New Book")

                ab_title = st.text_input("Title")
                ab_author = st.text_input("Author")
                ab_price = st.number_input("Price", min_value=0.0)
                ab_rating = st.slider("Rating", 1.0, 5.0, 4.0, 0.1)
                ab_cat = st.selectbox("Category", ["Educational", "Fiction", "Non-Fiction", "Romance", "Thriller"])

                ab_image_file = st.file_uploader("Upload Book Cover", type=["jpg", "jpeg", "png"])

                if ab_image_file:
                    os.makedirs("images", exist_ok=True)
                    image_path = os.path.join("images", ab_image_file.name)
                    with open(image_path, "wb") as f:
                        f.write(ab_image_file.getbuffer())
                else:
                    image_path = "https://placehold.co/400x600?text=Book"

                ab_desc = st.text_area("Description")

                if st.form_submit_button("Add Book"):
                    new_id = max(b['id'] for b in books_db) + 1 if books_db else 1

                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO books (id, title, author, price, category, rating, image, desc)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        new_id,
                        ab_title,
                        ab_author,
                        ab_price,
                        ab_cat,
                        ab_rating,
                        image_path,
                        ab_desc
                    ))
                    conn.commit()
                    conn.close()

                    st.success("Book added successfully!")
                    st.rerun()

        # ================= EDIT BOOK =================
        with book_tab3:
            books_db = load_books()

            if books_db:
                book_dict = {b['id']: f"{b['title']} by {b['author']}" for b in books_db}

                selected_id = st.selectbox(
                    "Select Book to Edit",
                    list(book_dict.keys()),
                    format_func=lambda x: book_dict[x]
                )

                book = next((b for b in books_db if b['id'] == selected_id), None)

                if book:
                    with st.form("edit_book_form"):
                        new_title = st.text_input("Title", value=book['title'])
                        new_author = st.text_input("Author", value=book['author'])
                        new_price = st.number_input("Price", value=float(book['price']))
                        new_rating = st.slider("Rating", 1.0, 5.0, float(book['rating']), 0.1)
                        new_category = st.selectbox(
                            "Category",
                            ["Educational", "Fiction", "Non-Fiction", "Romance", "Thriller"],
                            index=["Educational", "Fiction", "Non-Fiction", "Romance", "Thriller"].index(book['category'])
                        )

                        st.image(book['image'], width=150)

                        new_image_file = st.file_uploader("Change Book Cover", type=["jpg", "jpeg", "png"])

                        if new_image_file:
                            os.makedirs("images", exist_ok=True)
                            image_path = os.path.join("images", new_image_file.name)
                            with open(image_path, "wb") as f:
                                f.write(new_image_file.getbuffer())
                        else:
                            image_path = book['image']

                        new_desc = st.text_area("Description", value=book.get('desc', ""))

                        if st.form_submit_button("Update Book"):
                            conn = get_connection()
                            cursor = conn.cursor()

                            cursor.execute("""
                                UPDATE books
                                SET title=?, author=?, price=?, rating=?, category=?, desc=?, image=?
                                WHERE id=?
                            """, (
                                new_title,
                                new_author,
                                new_price,
                                new_rating,
                                new_category,
                                new_desc,
                                image_path,
                                selected_id
                            ))

                            conn.commit()
                            conn.close()

                            st.success("Book updated successfully!")
                            st.rerun()
            else:
                st.info("No books available to edit.")

        # ================= REMOVE BOOK =================
        with book_tab4:
            books_db = load_books()

            if books_db:
                book_names = {b['id']: f"{b['id']} — {b['title']}" for b in books_db}

                selected_id = st.selectbox(
                    "Select book to remove",
                    list(book_names.keys()),
                    format_func=lambda x: book_names[x]
                )

                if st.button("Delete Book"):
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM books WHERE id=?", (selected_id,))
                    conn.commit()
                    conn.close()

                    st.success("Book deleted successfully!")
                    st.rerun()
            else:
                st.info("No books available to delete.")

    elif admin_section == "📦 Track Orders":
        st.markdown("<h2 style='color:#2E2E2E; margin-bottom:4px;'>📦 Track Orders</h2>", unsafe_allow_html=True)

        if not st.session_state.orders:
            st.info("No orders have been placed yet.")
        else:
            for idx, order in enumerate(reversed(st.session_state.orders)):
                real_idx = len(st.session_state.orders) - 1 - idx
                with st.container(border=True):
                    oc1, oc2, oc3 = st.columns([2, 2, 1])

                    with oc1:
                        st.markdown(f"**{order['id']}**")
                        st.caption(f"Customer: {order.get('user_email', 'N/A')}")
                        st.caption(f"Total: ₹{order['total']:.2f}")

                    with oc2:
                        st.caption(f"📍 {order['address']}")
                        st.caption(f"🕐 {order.get('timestamp', 'N/A')}")

                    with oc3:
                        new_status = st.selectbox(
                            "Status",
                            ["Processing", "Shipped", "Delivered", "Cancelled"],
                            index=["Processing", "Shipped", "Delivered", "Cancelled"].index(order['status']),
                            key=f"status_{real_idx}"
                        )
                        if new_status != order['status']:
                            st.session_state.orders[real_idx]['status'] = new_status
                            save_orders(st.session_state.orders)
                            st.rerun()
def cart_page():
    st.markdown("<h2 style='margin-bottom:20px;'>Shopping Cart</h2>", unsafe_allow_html=True)
    if not st.session_state.cart:
        st.info("Your cart is empty.")
        if st.button("Back to Store"):
            navigate_to('home')
        return

    total_price = 0

    for book_id, qty in st.session_state.cart.items():
        book = get_book_by_id(book_id)
        if book:
            subtotal = float(book['price']) * qty
            total_price += subtotal

            with st.container(border=True):
                col_img, col_info, col_price, col_qty = st.columns([1, 3, 1, 1])
                with col_img:
                    st.image(book['image'], use_container_width=True)
                with col_info:
                    st.markdown(f"**{book['title']}**")
                    st.caption(f"by {book['author']}")
                with col_price:
                    st.markdown(f"**₹{float(book['price']):.0f}**")
                with col_qty:
                    q1, q2, q3 = st.columns([0.5,0.5,0.5])
                    if q1.button("➖", key=f"dec_{book_id}"): 
                       update_qty(book_id, -1)
                    q2.markdown(f"<div style='text-align:center; padding-top:10px; color:#2B2B2B;'>{qty}</div>", unsafe_allow_html=True)
                    if q3.button("➕", key=f"inc_{book_id}"): 
                       update_qty(book_id, 1)

    st.markdown("<hr>", unsafe_allow_html=True)
    col_total, col_actions = st.columns([2,1])
    with col_total:
        st.markdown(f"<h3>Total: ₹{total_price:.0f}</h3>", unsafe_allow_html=True)
    with col_actions:
        if st.button("Proceed to Checkout", use_container_width=True):
            st.session_state.checkout_total = total_price
            navigate_to('checkout')
        if st.button("Back to Store", use_container_width=True):
            navigate_to('home')

# ===================== ROUTING =====================

if not st.session_state.logged_in:
    login_page()
else:
    if st.session_state.page == 'admin': admin_page()
    elif st.session_state.page == 'home': home_page()
    elif st.session_state.page == 'cart': cart_page()
    elif st.session_state.page == 'wishlist': wishlist_page()
    elif st.session_state.page == 'checkout': checkout_page()
    elif st.session_state.page == 'profile': profile_page()
    elif st.session_state.page == 'product': product_page()
    elif st.session_state.page == 'login': login_page()