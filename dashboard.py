import streamlit as st
import json
import time
import pandas as pd
import os
import tempfile

# Define a common and safe path for both scripts
log_path = os.path.join(tempfile.gettempdir(), "event_history.json")
dash_path = os.path.join(tempfile.gettempdir(), "dashboard_data.json")

st.set_page_config(page_title="Industrial IoT Monitor", layout="wide")
st.title("🏭 Industrial Control Panel: AI Agent (AMD Cloud)")

if 'pressure_history' not in st.session_state:
    st.session_state.pressure_history = []

placeholder = st.empty()

while True:
    # 1. Read telemetry data
    if os.path.exists(dash_path):
        try:
            with open(dash_path, "r") as f:
                data = json.load(f)
            st.session_state.pressure_history.append(data['pressure'])
            if len(st.session_state.pressure_history) > 30:
                st.session_state.pressure_history.pop(0)
        except:
            data = {"pressure": 0, "state": "Loading...", "action": "---"}
    else:
        data = {"pressure": 0, "state": "Waiting for Agent...", "action": "---"}

    # 2. Read operation log
    events = []
    if os.path.exists(log_path):
        try:
            with open(log_path, "r") as f:
                events = json.load(f)
        except:
            events = []

    # 3. Render UI
    with placeholder.container():
        st.divider()
        c1, c2, c3 = st.columns(3)
        c1.metric("Current Pressure", f"{data['pressure']} PSI")
        color = "🟢" if data['state'] == "Normal" else "🔴"
        c2.metric("AI Diagnosis", f"{color} {data['state']}")
        c3.metric("Pump Power", data['action'])

        st.write("")
        col_chart, col_logs = st.columns([2, 1])
        
        with col_chart:
            st.subheader("📈 Pressure Trend")
            if st.session_state.pressure_history:
                st.line_chart(pd.DataFrame(st.session_state.pressure_history, columns=["PSI"]), height=300)
        
        with col_logs:
            st.subheader("📜 Operation Log")
            if os.path.exists(log_path):
                with open(log_path, "r") as f:
                    events = json.load(f)
        
                for e in events:
                    # Highlight pump usage
                    st.warning(f"🕒 **Start:** {e['time']}\n\n**State:** {e['pressure']}")
                    st.caption(e['analysis'])
                    st.divider()
            else:
                st.info("Waiting for first pump cycle...")
            
    time.sleep(1)