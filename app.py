import sqlite3
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from monitor import check_website


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Website Monitoring Dashboard",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_NAME = "monitoring.db"

SAMPLE_URLS = (
    "https://www.google.com\n"
    "https://www.youtube.com\n"
    "https://github.com\n"
    "https://www.wikipedia.org"
)


# =========================================================
# 2. CUSTOM STYLING
# =========================================================

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1400px;
        }

        .main-heading {
            font-size: 2.15rem;
            font-weight: 750;
            letter-spacing: -0.7px;
            margin-bottom: 0.15rem;
        }

        .sub-heading {
            color: #64748b;
            font-size: 1rem;
            margin-bottom: 1.25rem;
        }

        div[data-testid="stMetric"] {
            background: rgba(128, 128, 128, 0.07);
            border: 1px solid rgba(128, 128, 128, 0.18);
            padding: 14px 16px;
            border-radius: 12px;
        }

        .section-note {
            color: #64748b;
            font-size: 0.9rem;
        }

        div.stButton > button[kind="primary"] {
            border-radius: 9px;
            font-weight: 650;
            min-height: 2.7rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# 3. DATABASE FUNCTIONS
# =========================================================

def create_database():
    """Create the monitoring history table if it does not exist."""
    with sqlite3.connect(DB_NAME) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS monitoring_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                website TEXT,
                status TEXT,
                http_code TEXT,
                response_time REAL,
                message TEXT,
                checked_at TEXT
            )
            """
        )


def save_result(result):
    """Save one website check result to the SQLite database."""
    with sqlite3.connect(DB_NAME) as connection:
        connection.execute(
            """
            INSERT INTO monitoring_history
            (website, status, http_code, response_time, message, checked_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                result.get("Website", ""),
                result.get("Status", "Error"),
                str(result.get("HTTP Code", "")),
                result.get("Response Time"),
                result.get("Message", ""),
                result.get("Checked At", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            ),
        )


def get_history():
    """Return all saved monitoring records, newest first."""
    with sqlite3.connect(DB_NAME) as connection:
        return pd.read_sql_query(
            """
            SELECT
                website AS Website,
                status AS Status,
                http_code AS 'HTTP Code',
                response_time AS 'Response Time',
                message AS Message,
                checked_at AS 'Checked At'
            FROM monitoring_history
            ORDER BY id DESC
            """,
            connection,
        )


# Create the database automatically when the app starts.
create_database()


# =========================================================
# 4. SIDEBAR
# =========================================================

with st.sidebar:
    st.title("🌐 Website Monitor")
    st.caption("Website and API availability tracker")
    st.divider()

    st.markdown("### How to use")
    st.markdown(
        """
        1. Review the sample URLs.
        2. Add, remove or replace URLs.
        3. Click **Monitor All Websites**.
        4. Review the status and analytics.
        5. Download your monitoring report.
        """
    )

    st.divider()
    st.markdown("### Status guide")
    st.markdown(
        """
        - 🟢 **Online:** HTTP success or redirect response
        - 🟠 **Client Error:** HTTP 4xx response
        - 🔴 **Server Error:** HTTP 5xx response
        - ⚫ **Offline / Error:** Connection or request problem
        """
    )

    st.caption(
        "Uptime is calculated from checks saved by this app. "
        "This is not continuous 24/7 monitoring."
    )


# =========================================================
# 5. DASHBOARD HEADER
# =========================================================

st.markdown(
    '<div class="main-heading">🌐 Website Monitoring Dashboard</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="sub-heading">'
    'Monitor website availability, measure response times, '
    'and explore performance history.'
    '</div>',
    unsafe_allow_html=True,
)

st.divider()


# =========================================================
# 6. WEBSITE INPUT SECTION
# =========================================================

st.subheader("🔗 Add Websites to Monitor")
st.write(
    "Sample websites are provided below so you can try the dashboard immediately."
)
st.caption(
    "Edit the examples, remove any URL, or enter your own websites. "
    "Enter one URL per line."
)

urls_input = st.text_area(
    "Websites to Monitor",
    value=SAMPLE_URLS,
    height=145,
    key="urls_input",
    help=(
        "You can edit, remove or replace these sample URLs. "
        "Include one website address on each line."
    ),
    placeholder="https://example.com",
)

left_info, right_info = st.columns([3, 1])
with left_info:
    st.markdown(
        '<div class="section-note">Tip: You can enter a domain such as '
        '<b>example.com</b>; the monitor will add HTTPS when needed.</div>',
        unsafe_allow_html=True,
    )
with right_info:
    entered_count = len(
        [line for line in urls_input.splitlines() if line.strip()]
    )
    st.caption(f"{entered_count} URL(s) entered")


# =========================================================
# 7. MONITOR WEBSITES
# =========================================================

if st.button("🔍 Monitor All Websites", type="primary", use_container_width=True):
    urls = []
    seen = set()

    for line in urls_input.splitlines():
        url = line.strip()
        if url and url not in seen:
            urls.append(url)
            seen.add(url)

    if not urls:
        st.warning("Please enter at least one website URL.")
    else:
        results = []
        progress = st.progress(0)
        status_text = st.empty()

        for index, url in enumerate(urls):
            status_text.info(
                f"Checking website {index + 1} of {len(urls)}: {url}"
            )

            try:
                result = check_website(url)

                # Ensure each result has the fields used by the dashboard.
                result.setdefault("Website", url)
                result.setdefault("Status", "Error")
                result.setdefault("HTTP Code", "")
                result.setdefault("Response Time", None)
                result.setdefault("Message", "No additional information returned.")
            except Exception as error:
                result = {
                    "Website": url,
                    "Status": "Error",
                    "HTTP Code": "",
                    "Response Time": None,
                    "Message": str(error),
                }

            result["Checked At"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            save_result(result)
            results.append(result)
            progress.progress((index + 1) / len(urls))

        st.session_state["monitoring_results"] = results
        status_text.success(
            f"Completed {len(results)} website check(s). Results saved to history."
        )


# =========================================================
# 8. CURRENT MONITORING OVERVIEW
# =========================================================

if "monitoring_results" in st.session_state:
    current_df = pd.DataFrame(st.session_state["monitoring_results"])

    st.divider()
    st.subheader("📊 Current Monitoring Overview")

    total = len(current_df)
    online = int((current_df["Status"] == "Online").sum())
    offline = int((current_df["Status"] == "Offline").sum())
    client_errors = int((current_df["Status"] == "Client Error").sum())
    server_errors = int((current_df["Status"] == "Server Error").sum())

    response_values = pd.to_numeric(
        current_df["Response Time"], errors="coerce"
    )
    average_response = response_values.mean()
    average_label = (
        f"{average_response:.2f} ms"
        if pd.notna(average_response)
        else "N/A"
    )

    metric1, metric2, metric3, metric4 = st.columns(4)
    metric1.metric("Total Websites", total)
    metric2.metric("Online", online)
    metric3.metric("Offline", offline)
    metric4.metric("Average Response", average_label)

    if client_errors or server_errors:
        st.info(
            f"Additional results: {client_errors} client error(s), "
            f"{server_errors} server error(s)."
        )

    st.subheader("🌍 Website Check Results")
    display_columns = [
        "Website",
        "Status",
        "HTTP Code",
        "Response Time",
        "Message",
        "Checked At",
    ]
    available_columns = [
        column for column in display_columns if column in current_df.columns
    ]
    st.dataframe(
        current_df[available_columns],
        use_container_width=True,
        hide_index=True,
    )


# =========================================================
# 9. ADVANCED ANALYTICS AND HISTORY
# =========================================================

history = get_history()

st.divider()
st.header("📈 Advanced Analytics")

if history.empty:
    st.info(
        "No monitoring records are available yet. "
        "Run a website check to start building your analytics."
    )
else:
    history["Response Time"] = pd.to_numeric(
        history["Response Time"], errors="coerce"
    )
    history["Checked At"] = pd.to_datetime(
        history["Checked At"], errors="coerce"
    )

    # -----------------------------------------------------
    # 9A. UPTIME ANALYSIS
    # -----------------------------------------------------

    st.subheader("📊 Website Uptime Analysis")
    st.caption(
        "Uptime is the percentage of saved checks that returned an Online status."
    )

    uptime_data = (
        history.groupby("Website")
        .agg(
            Total_Checks=("Status", "count"),
            Successful_Checks=("Status", lambda values: (values == "Online").sum()),
        )
        .reset_index()
    )

    uptime_data["Uptime (%)"] = (
        uptime_data["Successful_Checks"] / uptime_data["Total_Checks"]
    ) * 100

    uptime_display = uptime_data.copy()
    uptime_display["Uptime (%)"] = uptime_display["Uptime (%)"].map(
        lambda value: f"{value:.2f}%"
    )

    st.dataframe(
        uptime_display,
        use_container_width=True,
        hide_index=True,
    )

    uptime_chart = px.bar(
        uptime_data,
        x="Website",
        y="Uptime (%)",
        text="Uptime (%)",
        title="Website Uptime Percentage",
        range_y=[0, 100],
    )
    uptime_chart.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    uptime_chart.update_layout(yaxis_title="Uptime (%)", xaxis_title="Website")
    st.plotly_chart(uptime_chart, use_container_width=True)

    # -----------------------------------------------------
    # 9B. RESPONSE TIME HISTORY
    # -----------------------------------------------------

    st.subheader("⏱️ Response Time History")

    available_websites = sorted(
        history["Website"].dropna().unique().tolist()
    )

    if available_websites:
        selected_website = st.selectbox(
            "Select a website to view its response-time history",
            available_websites,
            key="response_website_filter",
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
                title=f"Response Time History — {selected_website}",
                labels={
                    "Checked At": "Check Date and Time",
                    "Response Time": "Response Time (ms)",
                },
            )
            st.plotly_chart(response_chart, use_container_width=True)
        else:
            st.info("No response-time data is available for this website.")

    # -----------------------------------------------------
    # 9C. PERFORMANCE COMPARISON
    # -----------------------------------------------------

    st.subheader("⚡ Website Performance Comparison")

    performance = (
        history.groupby("Website")["Response Time"]
        .mean()
        .reset_index()
        .dropna()
    )
    performance.columns = ["Website", "Average Response Time"]

    if not performance.empty:
        comparison_chart = px.bar(
            performance,
            x="Website",
            y="Average Response Time",
            text="Average Response Time",
            title="Average Response Time by Website",
        )
        comparison_chart.update_traces(
            texttemplate="%{text:.2f} ms",
            textposition="outside",
        )
        comparison_chart.update_layout(
            xaxis_title="Website",
            yaxis_title="Average Response Time (ms)",
        )
        st.plotly_chart(comparison_chart, use_container_width=True)
    else:
        st.info("No response-time data is available for comparison.")

    # -----------------------------------------------------
    # 9D. MONITORING HISTORY FILTER
    # -----------------------------------------------------

    st.divider()
    st.header("🕒 Monitoring History")

    filter_options = ["All Websites"] + available_websites
    selected_filter = st.selectbox(
        "Filter monitoring history",
        filter_options,
        key="history_website_filter",
    )

    if selected_filter == "All Websites":
        filtered_history = history.copy()
    else:
        filtered_history = history[
            history["Website"] == selected_filter
        ].copy()

    filtered_history = filtered_history.sort_values(
        "Checked At", ascending=False
    )

    st.dataframe(
        filtered_history,
        use_container_width=True,
        hide_index=True,
    )

    # -----------------------------------------------------
    # 9E. CSV DOWNLOAD
    # -----------------------------------------------------

    st.subheader("📥 Download Monitoring Report")

    csv_data = filtered_history.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="⬇️ Download CSV Report",
        data=csv_data,
        file_name="website_monitoring_report.csv",
        mime="text/csv",
        use_container_width=False,
    )

    st.caption(f"Total saved monitoring records: {len(history)}")


# =========================================================
# 10. FOOTER
# =========================================================

st.divider()
st.caption(
    "Website Monitoring Dashboard | "
    "Built with Python, Streamlit, Requests, SQLite, Pandas and Plotly"
)
