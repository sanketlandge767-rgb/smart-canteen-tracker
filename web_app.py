
import streamlit as st
import pandas as pd
import json
import csv
import io
from pathlib import Path
from datetime import date, timedelta

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="Smart Canteen Tracker",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_FILE = Path(__file__).parent / "records.json"

PAGES = [
    "Dashboard",
    "Food Records",
    "Reports & Analytics",
    "Inventory",
    "Demand Forecast",
    "Backup & Settings"
]

# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 10% 0%, rgba(91,76,210,.16), transparent 28%),
        radial-gradient(circle at 95% 15%, rgba(34,130,180,.10), transparent 25%),
        #0b1020;
    color: #f1f5f9;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: #10172a;
    border-right: 1px solid rgba(255,255,255,.08);
}

[data-testid="stSidebar"] * {
    color: #e2e8f0;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

.hero {
    background: linear-gradient(120deg,#191f3c,#25204b 55%,#172d48);
    border: 1px solid rgba(255,255,255,.10);
    border-radius: 22px;
    padding: 28px;
    margin-bottom: 24px;
    box-shadow: 0 12px 40px rgba(0,0,0,.20);
}

.hero-tag {
    color: #a5b4fc;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
}

.hero h1 {
    color: white;
    font-size: clamp(25px,4vw,36px);
    font-weight: 800;
    margin: 10px 0 5px;
}

.hero p {
    color: #cbd5e1;
    font-size: 14px;
}

.metric-card {
    background: linear-gradient(145deg,#1a2440,#151c32);
    border: 1px solid rgba(148,163,184,.16);
    border-radius: 17px;
    padding: 20px;
    min-height: 125px;
    transition: .2s ease;
}

.metric-card:hover {
    transform: translateY(-3px);
    border-color: rgba(167,139,250,.55);
}

.metric-label {
    color: #aab6cc;
    font-size: 13px;
    font-weight: 600;
}

.metric-value {
    color: white;
    font-size: 26px;
    font-weight: 800;
    margin-top: 10px;
}

.metric-icon {
    font-size: 22px;
    margin-bottom: 8px;
}

.section-heading {
    color: #f8fafc;
    font-size: 21px;
    font-weight: 800;
    margin: 20px 0 12px;
}

div[data-testid="stForm"] {
    background: rgba(24,34,58,.78);
    border: 1px solid rgba(148,163,184,.15);
    border-radius: 16px;
    padding: 20px;
}

.stButton > button,
.stDownloadButton > button,
button[kind="primary"] {
    background: linear-gradient(100deg,#6555d9,#8b5cf6);
    color: white;
    border: 0;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
    transition: .2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    color: white;
    filter: brightness(1.12);
    transform: translateY(-1px);
    border: 0;
}

.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stSelectbox div[data-baseweb="select"],
.stTextArea textarea {
    background: #111a2d;
    color: white;
    border-radius: 9px;
}

[data-testid="stDataFrame"] {
    border: 1px solid rgba(148,163,184,.18);
    border-radius: 12px;
    overflow: hidden;
}

.stAlert {
    border-radius: 12px;
}

hr {
    border-color: rgba(148,163,184,.15);
}

.sidebar-brand {
    background: linear-gradient(135deg,#30276d,#1d3c5b);
    border: 1px solid rgba(255,255,255,.12);
    padding: 18px;
    border-radius: 15px;
    margin-bottom: 18px;
}

.sidebar-brand h3 {
    color: white;
    margin: 5px 0;
}

.sidebar-brand p {
    color: #cbd5e1;
    font-size: 12px;
    margin: 0;
}

.quick-card {
    background: #151e34;
    border: 1px solid rgba(148,163,184,.15);
    border-radius: 14px;
    padding: 16px;
    min-height: 95px;
}

.quick-card h4 {
    color: white;
    margin: 0 0 5px;
}

.quick-card p {
    color: #94a3b8;
    font-size: 12px;
    margin: 0;
}

.status-good {
    color: #86efac;
    font-weight: 700;
}

.status-warning {
    color: #fbbf24;
    font-weight: 700;
}

@media (max-width:700px) {
    .hero { padding: 20px; }
    .metric-value { font-size: 21px; }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# DATA FUNCTIONS
# =========================================================

def validate_records(items):
    if not isinstance(items, list):
        raise ValueError("Backup must contain a list of records.")

    required = ["date", "food", "price", "prepared", "sold"]

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid record format.")

        for key in required:
            if key not in item:
                raise ValueError(f"Missing field: {key}")

        if not str(item["food"]).strip():
            raise ValueError("Food name cannot be empty.")

        price = float(item["price"])
        prepared = int(item["prepared"])
        sold = int(item["sold"])

        if price < 0 or prepared < 0 or sold < 0:
            raise ValueError("Price and quantities cannot be negative.")

        if sold > prepared:
            raise ValueError("Sold quantity cannot exceed prepared quantity.")

        date.fromisoformat(str(item["date"]))

    return items


def load_records():
    if not DATA_FILE.exists():
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return validate_records(json.load(file))
    except Exception as error:
        st.error(f"Could not load records: {error}")
        return []


def save_records(items):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(items, file, indent=4, ensure_ascii=False)


def make_record(record_date, food, price, prepared, sold):
    return {
        "date": record_date.isoformat(),
        "food": food.strip(),
        "price": float(price),
        "prepared": int(prepared),
        "sold": int(sold)
    }


def get_sales(record):
    return float(record["price"]) * int(record["sold"])


def get_leftover(record):
    return int(record["prepared"]) - int(record["sold"])


def to_dataframe(items):
    rows = []

    for record in items:
        rows.append({
            "Date": record["date"],
            "Food": record["food"],
            "Price": float(record["price"]),
            "Prepared": int(record["prepared"]),
            "Sold": int(record["sold"]),
            "Leftover": get_leftover(record),
            "Revenue": get_sales(record)
        })

    return pd.DataFrame(rows)


def create_csv(items):
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Date", "Food", "Price", "Prepared",
        "Sold", "Leftover", "Revenue"
    ])

    for record in items:
        writer.writerow([
            record["date"],
            record["food"],
            record["price"],
            record["prepared"],
            record["sold"],
            get_leftover(record),
            get_sales(record)
        ])

    return output.getvalue().encode("utf-8")


def get_period_records(items, period):
    today = date.today()

    if period == "Today":
        start = today
    elif period == "This Week":
        start = today - timedelta(days=today.weekday())
    elif period == "This Month":
        start = today.replace(day=1)
    else:
        return items

    return [
        item for item in items
        if start <= date.fromisoformat(item["date"]) <= today
    ]


# =========================================================
# SESSION STATE
# =========================================================

if "records" not in st.session_state:
    st.session_state.records = load_records()

if "editing_index" not in st.session_state:
    st.session_state.editing_index = None

if "delete_index" not in st.session_state:
    st.session_state.delete_index = None

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

if "restore_confirmed" not in st.session_state:
    st.session_state.restore_confirmed = False

records = st.session_state.records


# =========================================================
# COMMON METRICS
# =========================================================

total_revenue = sum(get_sales(r) for r in records)
total_sold = sum(int(r["sold"]) for r in records)
total_prepared = sum(int(r["prepared"]) for r in records)
total_leftover = sum(get_leftover(r) for r in records)

today_records = [
    r for r in records
    if r["date"] == date.today().isoformat()
]

today_revenue = sum(get_sales(r) for r in today_records)
today_sold = sum(int(r["sold"]) for r in today_records)


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown("""
    <div class="sidebar-brand">
        <div style="font-size:30px;">🍽️</div>
        <h3>Smart Canteen</h3>
        <p>Food & Sales Management System</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### MENU")

    selected_page = st.radio(
        "Navigation",
        PAGES,
        index=PAGES.index(st.session_state.page),
        format_func=lambda x: {
            "Dashboard": "🏠  Dashboard",
            "Food Records": "🧾  Food Records",
            "Reports & Analytics": "📊  Reports & Analytics",
            "Inventory": "📦  Inventory",
            "Demand Forecast": "🔮  Demand Forecast",
            "Backup & Settings": "⚙️  Backup & Settings"
        }[x],
        label_visibility="collapsed"
    )

    st.session_state.page = selected_page

    st.divider()

    st.markdown("### QUICK SUMMARY")
    st.metric("Total Records", len(records))
    st.metric("Total Revenue", f"₹{total_revenue:,.2f}")
    st.metric("Today's Sales", f"₹{today_revenue:,.2f}")

    st.divider()

    st.caption("Developed by Sanket")
    st.caption("Smart Canteen Tracker | Version 3.0")


# =========================================================
# PAGE HEADER
# =========================================================

page = st.session_state.page

st.markdown(f"""
<div class="hero">
    <div class="hero-tag">CANTEEN MANAGEMENT SYSTEM</div>
    <h1>🍽️ Smart Canteen Tracker</h1>
    <p>{page} | Manage your canteen operations smarter.</p>
    <p style="color:#a5b4fc;font-weight:700;">
        Developed by Sanket
    </p>
</div>
""", unsafe_allow_html=True)


# =========================================================
# REUSABLE METRIC CARDS
# =========================================================

def show_metrics(items):
    columns = st.columns(len(items))

    for column, item in zip(columns, items):
        icon, label, value = item

        with column:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-icon">{icon}</div>
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
            </div>
            """, unsafe_allow_html=True)


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.markdown(
        '<div class="section-heading">📊 Dashboard Overview</div>',
        unsafe_allow_html=True
    )

    show_metrics([
        ("💰", "Total Revenue", f"₹{total_revenue:,.2f}"),
        ("🛒", "Items Sold", f"{total_sold:,}"),
        ("🍱", "Leftover Food", f"{total_leftover:,}"),
        ("📋", "Total Records", f"{len(records):,}")
    ])

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("### ⚡ Quick Actions")

    q1, q2, q3 = st.columns(3)

    with q1:
        st.markdown("""
        <div class="quick-card">
            <h4>➕ Add Food</h4>
            <p>Create a new food sales record.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Add New Record", use_container_width=True):
            st.session_state.page = "Food Records"
            st.rerun()

    with q2:
        st.markdown("""
        <div class="quick-card">
            <h4>📊 View Reports</h4>
            <p>Explore sales and business analytics.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Open Reports", use_container_width=True):
            st.session_state.page = "Reports & Analytics"
            st.rerun()

    with q3:
        st.markdown("""
        <div class="quick-card">
            <h4>🔮 Demand Forecast</h4>
            <p>Estimate food preparation quantities.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Check Demand", use_container_width=True):
            st.session_state.page = "Demand Forecast"
            st.rerun()

    st.divider()

    left, right = st.columns(2)

    with left:
        st.markdown("### 📈 Revenue by Food")

        if records:
            df = to_dataframe(records)
            food_sales = (
                df.groupby("Food")["Revenue"]
                .sum()
                .sort_values(ascending=False)
            )
            st.bar_chart(food_sales)
        else:
            st.info("Add records to see your revenue chart.")

    with right:
        st.markdown("### 📉 Daily Sales Trend")

        if records:
            df = to_dataframe(records)
            df["Date"] = pd.to_datetime(df["Date"])
            daily = df.groupby("Date")["Revenue"].sum().sort_index()
            st.line_chart(daily)
        else:
            st.info("Your sales trend will appear here.")

    st.divider()

    st.markdown("### 🕒 Recent Activity")

    if records:
        recent = sorted(
            records,
            key=lambda x: x["date"],
            reverse=True
        )[:5]

        recent_df = to_dataframe(recent)
        st.dataframe(
            recent_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No activity yet. Add your first food record.")


# =========================================================
# FOOD RECORDS
# =========================================================

elif page == "Food Records":

    st.markdown("### ➕ Add New Food Record")

    with st.form("add_record_form", clear_on_submit=True):

        col1, col2 = st.columns(2)

        with col1:
            new_date = st.date_input("Record Date", value=date.today())
            new_food = st.text_input(
                "Food Name",
                placeholder="Example: Veg Thali"
            )

        with col2:
            new_price = st.number_input(
                "Price per Item (₹)",
                min_value=0.0,
                value=50.0,
                step=5.0
            )

            new_prepared = st.number_input(
                "Quantity Prepared",
                min_value=0,
                value=10,
                step=1
            )

        new_sold = st.number_input(
            "Quantity Sold",
            min_value=0,
            value=0,
            step=1
        )

        submitted = st.form_submit_button(
            "➕ Add Record",
            use_container_width=True
        )

        if submitted:
            if not new_food.strip():
                st.error("Please enter a food name.")
            elif new_sold > new_prepared:
                st.error("Sold quantity cannot exceed prepared quantity.")
            else:
                records.append(
                    make_record(
                        new_date,
                        new_food,
                        new_price,
                        new_prepared,
                        new_sold
                    )
                )
                save_records(records)
                st.success("Record added successfully!")
                st.rerun()

    st.divider()

    st.markdown("### 🔍 Search & Manage Records")

    search_col, sort_col = st.columns(2)

    with search_col:
        search = st.text_input(
            "Search food",
            placeholder="Type food name..."
        )

    with sort_col:
        sort_by = st.selectbox(
            "Sort records",
            ["Newest First", "Oldest First", "Highest Revenue"]
        )

    filtered = [
        (index, record)
        for index, record in enumerate(records)
        if search.lower() in record["food"].lower()
    ]

    if sort_by == "Newest First":
        filtered.sort(key=lambda x: x[1]["date"], reverse=True)
    elif sort_by == "Oldest First":
        filtered.sort(key=lambda x: x[1]["date"])
    else:
        filtered.sort(key=lambda x: get_sales(x[1]), reverse=True)

    st.caption(f"Showing {len(filtered)} record(s)")

    if not filtered:
        st.info("No matching records found.")
    else:
        for index, record in filtered:

            with st.container(border=True):

                left, middle, right = st.columns([3, 2, 2])

                with left:
                    st.markdown(f"### 🍛 {record['food']}")
                    st.caption(f"📅 {record['date']}")

                with middle:
                    st.write(f"**Price:** ₹{record['price']:.2f}")
                    st.write(f"**Prepared:** {record['prepared']}")
                    st.write(f"**Sold:** {record['sold']}")

                with right:
                    st.write(f"**Leftover:** {get_leftover(record)}")
                    st.write(f"**Revenue:** ₹{get_sales(record):,.2f}")

                    edit_col, delete_col = st.columns(2)

                    with edit_col:
                        if st.button("✏️ Edit", key=f"edit_{index}"):
                            st.session_state.editing_index = index
                            st.session_state.delete_index = None
                            st.rerun()

                    with delete_col:
                        if st.button("🗑️ Delete", key=f"delete_{index}"):
                            st.session_state.delete_index = index
                            st.session_state.editing_index = None
                            st.rerun()

    # EDIT FORM

    if st.session_state.editing_index is not None:

        index = st.session_state.editing_index

        if 0 <= index < len(records):

            old = records[index]

            st.divider()
            st.markdown("### ✏️ Edit Food Record")

            with st.form("edit_record_form"):

                try:
                    old_date = date.fromisoformat(old["date"])
                except Exception:
                    old_date = date.today()

                edit_date = st.date_input("Date", value=old_date)
                edit_food = st.text_input("Food Name", value=old["food"])

                edit_price = st.number_input(
                    "Price (₹)",
                    min_value=0.0,
                    value=float(old["price"]),
                    step=5.0
                )

                edit_prepared = st.number_input(
                    "Prepared",
                    min_value=0,
                    value=int(old["prepared"]),
                    step=1
                )

                edit_sold = st.number_input(
                    "Sold",
                    min_value=0,
                    value=int(old["sold"]),
                    step=1
                )

                save_button = st.form_submit_button(
                    "💾 Save Changes",
                    use_container_width=True
                )

                if save_button:

                    if not edit_food.strip():
                        st.error("Food name cannot be empty.")

                    elif edit_sold > edit_prepared:
                        st.error("Sold cannot exceed prepared quantity.")

                    else:
                        records[index] = make_record(
                            edit_date,
                            edit_food,
                            edit_price,
                            edit_prepared,
                            edit_sold
                        )

                        save_records(records)
                        st.session_state.editing_index = None
                        st.success("Record updated!")
                        st.rerun()

            if st.button("Cancel Editing"):
                st.session_state.editing_index = None
                st.rerun()

    # DELETE CONFIRMATION

    if st.session_state.delete_index is not None:

        index = st.session_state.delete_index

        if 0 <= index < len(records):

            st.warning(
                f"Are you sure you want to delete "
                f"{records[index]['food']}?"
            )

            c1, c2 = st.columns(2)

            with c1:
                if st.button("Yes, Delete", type="primary"):
                    records.pop(index)
                    save_records(records)
                    st.session_state.delete_index = None
                    st.success("Record deleted.")
                    st.rerun()

            with c2:
                if st.button("Cancel Delete"):
                    st.session_state.delete_index = None
                    st.rerun()


# =========================================================
# REPORTS & ANALYTICS
# =========================================================

elif page == "Reports & Analytics":

    st.markdown("### 📊 Sales & Business Analytics")

    if not records:
        st.info("Add records to generate reports.")

    else:

        period = st.selectbox(
            "Select Report Period",
            ["All Time", "Today", "This Week", "This Month"]
        )

        report_records = get_period_records(records, period)

        df = to_dataframe(report_records)

        show_metrics([
            ("💰", "Revenue", f"₹{df['Revenue'].sum():,.2f}"),
            ("🛒", "Items Sold", f"{int(df['Sold'].sum()):,}"),
            ("🍱", "Leftovers", f"{int(df['Leftover'].sum()):,}"),
            ("📋", "Records", f"{len(df):,}")
        ])

        st.divider()

        st.markdown("### 📈 Revenue by Food")

        food_sales = (
            df.groupby("Food")["Revenue"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(food_sales)

        st.markdown("### 📉 Daily Revenue Trend")

        df["Date"] = pd.to_datetime(df["Date"])

        daily_sales = (
            df.groupby("Date")["Revenue"]
            .sum()
            .sort_index()
        )

        st.line_chart(daily_sales)

        st.markdown("### 🍱 Leftover Analysis")

        leftover = (
            df.groupby("Food")["Leftover"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(leftover)

        st.divider()

        st.markdown("### 📋 Detailed Report")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### 📥 Download Reports")

        c1, c2 = st.columns(2)

        with c1:
            st.download_button(
                "⬇️ Download Period CSV",
                data=create_csv(report_records),
                file_name=f"canteen_{period.lower().replace(' ', '_')}.csv",
                mime="text/csv",
                use_container_width=True
            )

        with c2:
            st.download_button(
                "⬇️ Download All Records",
                data=create_csv(records),
                file_name="smart_canteen_all_records.csv",
                mime="text/csv",
                use_container_width=True
            )


# =========================================================
# INVENTORY
# =========================================================

elif page == "Inventory":

    st.markdown("### 📦 Food Inventory Overview")

    st.info(
        "Inventory is calculated from your recorded prepared, sold and "
        "leftover quantities. It is a record-based overview, not a "
        "live ingredient stock system."
    )

    if not records:
        st.info("Add food records to view inventory.")

    else:

        df = to_dataframe(records)

        inventory = (
            df.groupby("Food")
            .agg({
                "Prepared": "sum",
                "Sold": "sum",
                "Leftover": "sum"
            })
            .reset_index()
        )

        show_metrics([
            ("📦", "Total Prepared", f"{int(inventory['Prepared'].sum()):,}"),
            ("🛒", "Total Sold", f"{int(inventory['Sold'].sum()):,}"),
            ("🍱", "Total Leftover", f"{int(inventory['Leftover'].sum()):,}")
        ])

        st.divider()

        st.markdown("### 📋 Food-wise Inventory")

        st.dataframe(
            inventory,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### ⚠️ Leftover Monitoring")

        high_leftover = inventory[
            inventory["Leftover"] > 0
        ].sort_values("Leftover", ascending=False)

        if high_leftover.empty:
            st.success("No leftover quantities recorded.")
        else:
            for _, row in high_leftover.iterrows():
                st.warning(
                    f"{row['Food']}: {int(row['Leftover'])} "
                    f"leftover item(s)"
                )


# =========================================================
# DEMAND FORECAST
# =========================================================

elif page == "Demand Forecast":

    st.markdown("### 🔮 Food Demand Estimation")

    st.write(
        "Estimate preparation quantities using recent sales history."
    )

    if not records:
        st.info("Add records to calculate demand.")

    else:

        df = to_dataframe(records)
        df["Date"] = pd.to_datetime(df["Date"]).dt.date

        food_options = sorted(df["Food"].unique().tolist())

        selected_food = st.selectbox(
            "Select Food Item",
            food_options
        )

        buffer = st.slider(
            "Extra Preparation Buffer (%)",
            min_value=0,
            max_value=50,
            value=10,
            step=5
        )

        days = st.selectbox(
            "Sales History",
            [7, 14, 30],
            format_func=lambda x: f"Last {x} days"
        )

        today = date.today()
        recent_start = today - timedelta(days=days)

        food_history = df[
            (df["Food"] == selected_food) &
            (df["Date"] >= recent_start) &
            (df["Date"] < today)
        ]

        if food_history.empty:

            st.warning(
                "No previous sales history found in this period. "
                "Add dated records before generating a forecast."
            )

        else:

            # Sum sales by date, including days without sales as zero
            daily_history = (
                food_history.groupby("Date")["Sold"]
                .sum()
            )

            average_demand = daily_history.sum() / days

            estimated = round(
                average_demand * (1 + buffer / 100)
            )

            show_metrics([
                ("📊", "Average Daily Sales", f"{average_demand:.1f}"),
                ("➕", "Extra Buffer", f"{buffer}%"),
                ("🎯", "Suggested Preparation", f"{estimated} items")
            ])

            st.success(
                f"Suggested preparation for {selected_food}: "
                f"{estimated} items."
            )

            st.markdown("### 📈 Sales History")

            st.bar_chart(daily_history)

            st.caption(
                "This is a basic average-based estimate, not a "
                "machine-learning prediction."
            )


# =========================================================
# BACKUP & SETTINGS
# =========================================================

elif page == "Backup & Settings":

    st.markdown("### 💾 Backup & Restore")

    st.write("Protect your canteen records by downloading regular backups.")

    backup_json = json.dumps(
        records,
        indent=4,
        ensure_ascii=False
    )

    st.download_button(
        "⬇️ Download JSON Backup",
        data=backup_json,
        file_name="smart_canteen_backup.json",
        mime="application/json",
        use_container_width=True
    )

    st.divider()

    st.markdown("### 📤 Restore Backup")

    uploaded_file = st.file_uploader(
        "Upload JSON backup",
        type=["json"]
    )

    if uploaded_file is not None:

        try:
            backup_data = json.load(uploaded_file)
            validate_records(backup_data)

            st.success(
                f"Valid backup: {len(backup_data)} records found."
            )

            confirm_restore = st.checkbox(
                "I understand that restoring will replace my current records.",
                key="confirm_restore"
            )

            if st.button(
                "🔄 Restore Backup",
                disabled=not confirm_restore,
                use_container_width=True
            ):

                save_records(backup_data)

                st.session_state.records = backup_data
                st.session_state.editing_index = None
                st.session_state.delete_index = None

                st.success("Backup restored successfully!")
                st.rerun()

        except Exception as error:
            st.error(f"Invalid backup file: {error}")

    st.divider()

    st.markdown("### ⚙️ Application Information")

    st.write("**Application:** Smart Canteen Tracker")
    st.write("**Version:** 3.0")
    st.write("**Developer:** Sanket")
    st.write("**Framework:** Python + Streamlit")
    st.write("**Data format:** JSON")

    st.warning(
        "Important: This app currently uses a local JSON file. "
        "Streamlit Cloud local storage may not reliably preserve "
        "data after restarts or redeployments. Download backups regularly."
    )

    st.divider()

    st.markdown("### 🧹 Data Management")

    st.write(
        "Delete all records only if you are certain. Download a backup first."
    )

    confirm_delete_all = st.checkbox(
        "I understand that this will permanently clear all current records."
    )

    if st.button(
        "🗑️ Clear All Records",
        type="primary",
        disabled=not confirm_delete_all
    ):

        st.session_state.records = []
        st.session_state.editing_index = None
        st.session_state.delete_index = None

        save_records([])

        st.success("All records cleared.")
        st.rerun()


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:15px 0;color:#94a3b8;">
    <div style="font-size:22px;">🍽️</div>
    <b style="color:#e2e8f0;">Smart Canteen Tracker</b>
    <p style="font-size:12px;margin-top:5px;">
        Designed & Developed by Sanket | Python + Streamlit
    </p>
</div>
""", unsafe_allow_html=True)
