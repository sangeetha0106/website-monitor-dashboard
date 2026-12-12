
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px

from datetime import datetime
from monitor import check_website


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Website Monitoring Dashboard",
    page_icon="🌐",
    layout="wide"
)

DB_NAME = "monitoring.db"


# ==========================================
# 2. DATABASE FUNCTIONS
# ==========================================

def create_database():

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            website TEXT,
            status TEXT,
            http_code TEXT,
            response_time REAL,
            message TEXT,
            checked_at TEXT
        )
    """)

    connection.commit()
    connection.close()


def save_result(result):

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO monitoring_history
        (website, status, http_code, response_time,
         message, checked_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        result["Website"],
        result["Status"],
        str(result["HTTP Code"]),
        result["Response Time"],
        result["Message"],
        result["Checked At"]
    ))

    connection.commit()
    connection.close()


def get_history():

    connection = sqlite3.connect(DB_NAME)

    df = pd.read_sql_query("""
        SELECT
            website AS Website,
            status AS Status,
            http_code AS 'HTTP Code',
            response_time AS 'Response Time',
            message AS Message,
            checked_at AS 'Checked At'
        FROM monitoring_history
        ORDER BY id DESC
    """, connection)

    connection.close()

    return df


# Create database automatically
create_database()


# ==========================================
# 3. DASHBOARD HEADER
# ==========================================

st.title("🌐 Website Monitoring Dashboard")

st.write(
    "Monitor websites and APIs, analyze performance "
    "and track availability."
)

st.divider()


# ==========================================
# 4. ADD WEBSITES
# ==========================================

st.subheader("Add Websites to Monitor")

st.write("Enter one website URL per line.")

urls_input = st.text_area(
    "Website URLs",
    value=(
        "https://www.google.com\n"
        "https://www.youtube.com\n"
        "https://github.com\n"
        "https://www.wikipedia.org"
    ),
    height=130
)


# ==========================================
# 5. MONITOR ALL WEBSITES
# ==========================================

if st.button("🔍 Monitor All Websites", type="primary"):

    urls = [
        url.strip()
        for url in urls_input.splitlines()
        if url.strip()
    ]

    if not urls:

        st.warning("Please enter at least one website URL.")

    else:

        results = []

        progress = st.progress(0)

        status_text = st.empty()

        for index, url in enumerate(urls):

            status_text.write(
                f"Checking website {index + 1} "
                f"of {len(urls)}..."
            )

            result = check_website(url)

            result["Checked At"] = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            # Save result in SQLite
            save_result(result)

            results.append(result)

            progress.progress(
                (index + 1) / len(urls)
            )

        # Store current results
        st.session_state["monitoring_results"] = results

        status_text.success(
            "All website checks completed and saved!"
        )


# ==========================================
# 6. CURRENT MONITORING OVERVIEW
# ==========================================

if "monitoring_results" in st.session_state:

    df = pd.DataFrame(
        st.session_state["monitoring_results"]
    )

    st.divider()

    st.subheader("📊 Current Monitoring Overview")

    total = len(df)

    online = len(
        df[df["Status"] == "Online"]
    )

    offline = len(
        df[df["Status"] == "Offline"]
    )

    response_values = pd.to_numeric(
        df["Response Time"],
        errors="coerce"
    )

    average = response_values.mean()

    if pd.isna(average):
        average = 0

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Websites",
        total
    )

    col2.metric(
        "Online",
        online
    )

    col3.metric(
        "Offline",
        offline
    )

    col4.metric(
        "Average Response",
        f"{average:.2f} ms"
    )

    st.subheader("🌍 Website Monitoring Results")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# 7. LOAD MONITORING HISTORY
# ==========================================

history = get_history()

st.divider()

st.header("📈 Advanced Analytics")

if history.empty:

    st.info(
        "No monitoring records available. "
        "Check websites to generate analytics."
    )

else:

    history["Response Time"] = pd.to_numeric(
        history["Response Time"],
        errors="coerce"
    )

    history["Checked At"] = pd.to_datetime(
        history["Checked At"],
        errors="coerce"
    )


    # ======================================
    # 8. WEBSITE UPTIME ANALYSIS
    # ======================================

    st.subheader("Website Uptime Analysis")

    uptime_data = history.groupby("Website").agg(
        Total_Checks=("Status", "count"),

        Successful_Checks=(
            "Status",
            lambda values: (values == "Online").sum()
        )

    ).reset_index()

    uptime_data["Uptime (%)"] = (
        uptime_data["Successful_Checks"]
        / uptime_data["Total_Checks"]
    ) * 100

    st.dataframe(
        uptime_data,
        use_container_width=True,
        hide_index=True
    )

    uptime_chart = px.bar(
        uptime_data,
        x="Website",
        y="Uptime (%)",
        title="Website Uptime Percentage",
        text="Uptime (%)",
        range_y=[0, 100]
    )

    st.plotly_chart(
        uptime_chart,
        use_container_width=True
    )


    # ======================================
    # 9. RESPONSE TIME HISTORY
    # ======================================

    st.subheader("Response Time History")

    available_websites = sorted(
        history["Website"].dropna().unique().tolist()
    )

    selected_website = st.selectbox(
        "Select a website",
        available_websites
    )

    website_history = history[
        history["Website"] == selected_website
    ].copy()

    website_history = website_history.dropna(
        subset=["Checked At", "Response Time"]
    ).sort_values("Checked At")

    if not website_history.empty:

        response_chart = px.line(
            website_history,
            x="Checked At",
            y="Response Time",
            markers=True,
            title=f"Response Time History - {selected_website}",
            labels={
                "Checked At": "Check Date and Time",
                "Response Time": "Response Time (ms)"
            }
        )

        st.plotly_chart(
            response_chart,
            use_container_width=True
        )

    else:

        st.info("No response-time data available.")


    # ======================================
    # 10. WEBSITE PERFORMANCE COMPARISON
    # ======================================

    st.subheader("Website Performance Comparison")

    performance = (
        history.groupby("Website")["Response Time"]
        .mean()
        .reset_index()
    )

    performance.columns = [
        "Website",
        "Average Response Time"
    ]

    performance = performance.dropna()

    if not performance.empty:

        comparison_chart = px.bar(
            performance,
            x="Website",
            y="Average Response Time",
            title="Average Response Time by Website",
            text="Average Response Time"
        )

        st.plotly_chart(
            comparison_chart,
            use_container_width=True
        )

    else:

        st.info("No response-time data available.")


    # ======================================
    # 11. MONITORING HISTORY FILTER
    # ======================================

    st.divider()

    st.header("🕒 Monitoring History")

    filter_options = [
        "All Websites"
    ] + available_websites

    selected_filter = st.selectbox(
        "Filter monitoring history",
        filter_options
    )

    if selected_filter == "All Websites":

        filtered_history = history.copy()

    else:

        filtered_history = history[
            history["Website"] == selected_filter
        ].copy()

    st.dataframe(
        filtered_history.sort_values(
            "Checked At",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )


    # ======================================
    # 12. DOWNLOAD CSV REPORT
    # ======================================

    st.subheader("📥 Download Monitoring Report")

    csv_data = filtered_history.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download CSV Report",
        data=csv_data,
        file_name="website_monitoring_report.csv",
        mime="text/csv"
    )

    st.caption(
        f"Total saved monitoring records: {len(history)}"
    )


# ==========================================
# 13. FOOTER
# ==========================================

st.divider()

st.caption(
    "Website Monitoring Dashboard | "
    "Python • Streamlit • Requests • SQLite • Plotly • Pytest"
)
