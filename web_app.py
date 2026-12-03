
import streamlit as st
import pandas as pd
import json
import csv
import io
from pathlib import Path
from datetime import date, timedelta

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Smart Canteen Tracker",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_FILE = Path(__file__).parent / "records.json"

# =========================================================
# CUSTOM DESIGN / CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 10% 0%, rgba(91, 76, 210, 0.17), transparent 28%),
        radial-gradient(circle at 95% 15%, rgba(34, 130, 180, 0.12), transparent 25%),
        #0b1020;
    color: #f1f5f9;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: #10172a;
    border-right: 1px solid rgba(255,255,255,0.08);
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
    background: linear-gradient(120deg, #191f3c, #25204b 55%, #172d48);
    border: 1px solid rgba(255,255,255,0.10);
    border-radius: 22px;
    padding: 30px;
    margin-bottom: 25px;
    box-shadow: 0 12px 40px rgba(0,0,0,0.20);
}

.hero-tag {
    color: #a5b4fc;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.hero h1 {
    color: white;
    font-size: clamp(26px, 4vw, 38px);
    font-weight: 800;
    margin: 10px 0 5px 0;
}

.hero p {
    color: #cbd5e1;
    font-size: 14px;
    margin-bottom: 0;
}

.metric-card {
    background: linear-gradient(145deg, #1a2440, #151c32);
    border: 1px solid rgba(148,163,184,0.16);
    border-radius: 17px;
    padding: 21px;
    min-height: 125px;
    transition: 0.2s ease;
}

.metric-card:hover {
    transform: translateY(-3px);
    border-color: rgba(167,139,250,0.55);
}

.metric-label {
    color: #aab6cc;
    font-size: 13px;
    font-weight: 600;
}

.metric-value {
    color: #ffffff;
    font-size: 27px;
    font-weight: 800;
    margin-top: 10px;
}

.metric-icon {
    font-size: 23px;
    margin-bottom: 8px;
}

.section-heading {
    color: #f8fafc;
    font-size: 21px;
    font-weight: 800;
    margin: 22px 0 12px 0;
}

div[data-testid="stForm"] {
    background: rgba(24, 34, 58, 0.78);
    border: 1px solid rgba(148,163,184,0.15);
    border-radius: 16px;
    padding: 20px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: #121a2e;
    padding: 8px;
    border-radius: 13px;
}

.stTabs [data-baseweb="tab"] {
    color: #aebbd0;
    border-radius: 9px;
    padding: 10px 18px;
    font-weight: 700;
}

.stTabs [aria-selected="true"] {
    background: #5545b8 !important;
    color: white !important;
}

.stButton > button,
.stDownloadButton > button,
button[kind="primary"] {
    background: linear-gradient(100deg, #6555d9, #8b5cf6);
    color: white;
    border: 0;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
    transition: 0.2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    border: 0;
    color: white;
    filter: brightness(1.12);
    transform: translateY(-1px);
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
    border: 1px solid rgba(148,163,184,0.18);
    border-radius: 12px;
    overflow: hidden;
}

.stAlert {
    border-radius: 12px;
}

hr {
    border-color: rgba(148,163,184,0.15);
}

.small-note {
    color: #94a3b8;
    font-size: 12px;
}

.sidebar-brand {
    background: linear-gradient(135deg, #30276d, #1d3c5b);
    border: 1px solid rgba(255,255,255,0.12);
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

@media (max-width: 700px) {
    .hero {
        padding: 20px;
    }
    .metric-value {
        font-size: 22px;
    }
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# DATA MANAGEMENT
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

        if float(item["price"]) < 0:
            raise ValueError("Price cannot be negative.")

        if int(item["prepared"]) < 0 or int(item["sold"]) < 0:
            raise ValueError("Quantity cannot be negative.")

        if int(item["sold"]) > int(item["prepared"]):
            raise ValueError("Sold quantity cannot exceed prepared quantity.")

    return items


def load_records():
    if not DATA_FILE.exists():
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        return validate_records(data)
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


# =========================================================
# SESSION STATE
# =========================================================

if "records" not in st.session_state:
    st.session_state.records = load_records()

if "editing_index" not in st.session_state:
    st.session_state.editing_index = None

if "delete_index" not in st.session_state:
    st.session_state.delete_index = None

records = st.session_state.records


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <div style="font-size:28px;">🍽️</div>
        <h3>Smart Canteen</h3>
        <p>Food & Sales Management System</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📌 Project Information")
    st.write("**Developer:** Sanket")
    st.write("**Technology:** Python + Streamlit")
    st.write("**Storage:** JSON")

    st.divider()

    st.markdown("### 📊 Quick Summary")
    st.metric("Total Records", len(records))
    st.metric(
        "Total Revenue",
        f"₹{sum(get_sales(r) for r in records):,.2f}"
    )

    st.divider()
    st.caption("Smart Canteen Tracker | Version 2.0")


# =========================================================
# HEADER
# =========================================================

st.markdown("""
<div class="hero">
    <div class="hero-tag">CANTEEN MANAGEMENT SYSTEM</div>
    <h1>🍽️ Smart Canteen Tracker</h1>
    <p>Manage food sales, monitor leftovers and make smarter food preparation decisions.</p>
    <p style="margin-top:13px; color:#a5b4fc; font-weight:700;">
        Developed by Sanket
    </p>
</div>
""", unsafe_allow_html=True)


# =========================================================
# DASHBOARD METRICS
# =========================================================

total_revenue = sum(get_sales(r) for r in records)
total_sold = sum(int(r["sold"]) for r in records)
total_leftover = sum(get_leftover(r) for r in records)

m1, m2, m3, m4 = st.columns(4)

metrics = [
    (m1, "💰", "Total Revenue", f"₹{total_revenue:,.2f}"),
    (m2, "🛒", "Items Sold", f"{total_sold:,}"),
    (m3, "🍱", "Leftover Food", f"{total_leftover:,}"),
    (m4, "📋", "Total Records", f"{len(records):,}")
]

for column, icon, label, value in metrics:
    with column:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-icon">{icon}</div>
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# =========================================================
# MAIN TABS
# =========================================================

tab_records, tab_reports, tab_demand, tab_backup = st.tabs([
    "🧾 Records",
    "📊 Reports",
    "🔮 Demand",
    "💾 Backup"
])


# =========================================================
# RECORDS TAB
# =========================================================

with tab_records:

    st.markdown('<div class="section-heading">➕ Add Food Record</div>',
                unsafe_allow_html=True)

    with st.form("add_record_form", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            new_date = st.date_input("Record Date", value=date.today())
            new_food = st.text_input("Food Name", placeholder="Example: Veg Thali")

        with col2:
            new_price = st.number_input(
                "Price per Item (₹)", min_value=0.0,
                value=50.0, step=5.0
            )
            new_prepared = st.number_input(
                "Quantity Prepared", min_value=0,
                value=10, step=1
            )

        new_sold = st.number_input(
            "Quantity Sold", min_value=0,
            value=0, step=1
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
                        new_date, new_food, new_price,
                        new_prepared, new_sold
                    )
                )
                save_records(records)
                st.success("Record added successfully!")
                st.rerun()

    st.divider()

    st.markdown('<div class="section-heading">🔍 Search Records</div>',
                unsafe_allow_html=True)

    search = st.text_input(
        "Search by food name",
        placeholder="Type food name..."
    )

    filtered = [
        (index, record)
        for index, record in enumerate(records)
        if search.lower() in record["food"].lower()
    ]

    st.caption(f"Showing {len(filtered)} record(s)")

    if not filtered:
        st.info("No records found. Add a new food record above.")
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

        if index < len(records):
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
                    "Price (₹)", min_value=0.0,
                    value=float(old["price"]), step=5.0
                )
                edit_prepared = st.number_input(
                    "Prepared", min_value=0,
                    value=int(old["prepared"]), step=1
                )
                edit_sold = st.number_input(
                    "Sold", min_value=0,
                    value=int(old["sold"]), step=1
                )

                save_button = st.form_submit_button(
                    "💾 Save Changes",
                    use_container_width=True
                )

                if save_button:
                    if not edit_food.strip():
                        st.error("Food name cannot be empty.")
                    elif edit_sold > edit_prepared:
                        st.error("Sold quantity cannot exceed prepared quantity.")
                    else:
                        records[index] = make_record(
                            edit_date, edit_food, edit_price,
                            edit_prepared, edit_sold
                        )
                        save_records(records)
                        st.session_state.editing_index = None
                        st.success("Record updated successfully!")
                        st.rerun()

            if st.button("Cancel Editing"):
                st.session_state.editing_index = None
                st.rerun()

    # DELETE CONFIRMATION

    if st.session_state.delete_index is not None:
        index = st.session_state.delete_index

        if index < len(records):
            st.warning(
                f"Are you sure you want to delete "
                f"{records[index]['food']}?"
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:
                if st.button("Yes, Delete", type="primary"):
                    records.pop(index)
                    save_records(records)
                    st.session_state.delete_index = None
                    st.success("Record deleted.")
                    st.rerun()

            with cancel_col:
                if st.button("Cancel Delete"):
                    st.session_state.delete_index = None
                    st.rerun()


# =========================================================
# REPORTS TAB
# =========================================================

with tab_reports:

    st.markdown('<div class="section-heading">📊 Sales Reports</div>',
                unsafe_allow_html=True)

    if not records:
        st.info("Add records to see reports and charts.")
    else:
        df = to_dataframe(records)
        df["Date"] = pd.to_datetime(df["Date"]).dt.date

        min_date = min(df["Date"])
        max_date = max(df["Date"])

        selected_date = st.date_input(
            "Select Report Date",
            value=max_date,
            min_value=min_date,
            max_value=max_date
        )

        daily = df[df["Date"] == selected_date]

        st.markdown("### 📅 Daily Performance")

        a, b, c = st.columns(3)

        a.metric(
            "Daily Revenue",
            f"₹{daily['Revenue'].sum():,.2f}"
        )
        b.metric(
            "Items Sold",
            int(daily["Sold"].sum())
        )
        c.metric(
            "Leftover Items",
            int(daily["Leftover"].sum())
        )

        if daily.empty:
            st.info("No records found for this date.")
        else:
            st.dataframe(
                daily,
                use_container_width=True,
                hide_index=True
            )

        st.divider()

        st.markdown("### 📈 Food Performance")

        food_sales = (
            df.groupby("Food")["Revenue"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(food_sales)

        st.markdown("### 📉 Daily Revenue Trend")

        daily_sales = (
            df.groupby("Date")["Revenue"]
            .sum()
            .sort_index()
        )

        st.line_chart(daily_sales)

        st.markdown("### 🍱 Leftover Analysis")

        leftover_by_food = (
            df.groupby("Food")["Leftover"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(leftover_by_food)

        st.divider()

        st.markdown("### 📥 Export Reports")

        col1, col2 = st.columns(2)

        with col1:
            st.download_button(
                "⬇️ Download Selected Day CSV",
                data=create_csv(
                    daily.to_dict(orient="records")
                    if not daily.empty else []
                ),
                file_name=f"canteen_report_{selected_date}.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col2:
            st.download_button(
                "⬇️ Download All Records CSV",
                data=create_csv(records),
                file_name="smart_canteen_all_records.csv",
                mime="text/csv",
                use_container_width=True
            )


# =========================================================
# DEMAND PREDICTION TAB
# =========================================================

with tab_demand:

    st.markdown('<div class="section-heading">🔮 Food Demand Estimation</div>',
                unsafe_allow_html=True)

    st.write(
        "Estimate how much food to prepare using recent sales history."
    )

    if not records:
        st.info("Add food records to calculate demand.")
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

        today = date.today()
        recent_start = today - timedelta(days=7)

        food_history = df[
            (df["Food"] == selected_food) &
            (df["Date"] >= recent_start) &
            (df["Date"] < today)
        ]

        if food_history.empty:
            st.warning(
                "No sales history found in the last 7 days before today. "
                "Add recent dated records for this food item."
            )
        else:
            average_demand = food_history["Sold"].mean()
            estimated = round(
                average_demand * (1 + buffer / 100)
            )

            st.markdown("### 🎯 Demand Estimate")

            x, y, z = st.columns(3)

            x.metric(
                "Average Daily Sales",
                f"{average_demand:.1f}"
            )

            y.metric(
                "Extra Buffer",
                f"{buffer}%"
            )

            z.metric(
                "Suggested Preparation",
                f"{estimated} items"
            )

            st.success(
                f"Suggested preparation for {selected_food}: "
                f"{estimated} items."
            )

            st.markdown("### 📊 Recent Sales History")

            history_chart = (
                food_history.groupby("Date")["Sold"]
                .sum()
                .sort_index()
            )

            st.bar_chart(history_chart)

            st.caption(
                "This is a simple average-based estimate, not a "
                "machine-learning prediction."
            )


# =========================================================
# BACKUP TAB
# =========================================================

with tab_backup:

    st.markdown('<div class="section-heading">💾 Data Backup & Restore</div>',
                unsafe_allow_html=True)

    st.write(
        "Download your records as a JSON backup or restore them later."
    )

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
        "Upload a JSON backup file",
        type=["json"]
    )

    if uploaded_file is not None:
        try:
            backup_data = json.load(uploaded_file)
            validate_records(backup_data)

            st.success(
                f"Valid backup found: {len(backup_data)} records."
            )

            confirm_restore = st.checkbox(
                "I understand that restoring will replace my current records."
            )

            if st.button(
                "🔄 Restore Backup",
                disabled=not confirm_restore,
                use_container_width=True
            ):
                st.session_state.records = backup_data
                save_records(backup_data)
                st.session_state.editing_index = None
                st.session_state.delete_index = None
                st.success("Backup restored successfully!")
                st.rerun()

        except Exception as error:
            st.error(f"Invalid backup file: {error}")


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown("""
<div style="text-align:center; padding:15px 0; color:#94a3b8;">
    <div style="font-size:20px;">🍽️</div>
    <b style="color:#e2e8f0;">Smart Canteen Tracker</b>
    <p style="font-size:12px; margin-top:5px;">
        Designed & Developed by Sanket | Python + Streamlit
    </p>
</div>
""", unsafe_allow_html=True)
