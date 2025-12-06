import streamlit as st
import pulp
import pandas as pd

# ==========================================
# PAGE CONFIGURATION
# ==========================================
st.set_page_config(page_title="Paul's Scheduler", layout="wide")

st.title("🧩 The 'Paul' Optimized Scheduler")
st.markdown("Use Linear Programming to maximize bookings while respecting availability and quotas.")

# ==========================================
# SIDEBAR: INPUT DATA
# ==========================================
st.sidebar.header("1. Define Schedule")
days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
times = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00"]

st.sidebar.header("2. Add Client")
client_name = st.sidebar.text_input("Client Name", "New Client")
quota = st.sidebar.number_input("Weekly Classes Wanted", min_value=1, max_value=5, value=2)

st.sidebar.subheader("Select Availability")
# Create a mini-form for availability checkboxes
selected_slots = []
with st.sidebar.expander("Click to open Time Slots"):
    for d in days:
        st.write(f"**{d}**")
        cols = st.columns(3)  # Make it look compact
        for i, t in enumerate(times):
            # Create a unique key for every checkbox
            if cols[i % 3].checkbox(t, key=f"{client_name}_{d}_{t}"):
                selected_slots.append((d, t))

# Session State to hold the list of clients across reloads
if 'clients' not in st.session_state:
    st.session_state['clients'] = {}

if st.sidebar.button("Add Client to List"):
    if not selected_slots:
        st.error("Please select at least one time slot.")
    else:
        st.session_state['clients'][client_name] = {
            "quota": quota,
            "availability": selected_slots
        }
        st.sidebar.success(f"Added {client_name}!")

# ==========================================
# MAIN AREA: DISPLAY & SOLVE
# ==========================================

# 1. Show Current Clients
st.subheader("📋 Current Client Requests")

if st.session_state['clients']:
    client_df_data = []
    for name, data in st.session_state['clients'].items():
        # Format availability for display
        avail_str = ", ".join([f"{d} {t}" for d, t in data['availability']])
        client_df_data.append({"Name": name, "Quota": data['quota'], "Availability": avail_str})

    st.dataframe(pd.DataFrame(client_df_data))

    if st.button("Clear All Clients"):
        st.session_state['clients'] = {}
        st.rerun()

else:
    st.info("No clients added yet. Use the sidebar to add them.")

# 2. THE SOLVER BUTTON
if st.button("🚀 Run Optimization", type="primary"):
    if not st.session_state['clients']:
        st.warning("Add clients first!")
    else:
        with st.spinner("Calculating optimal schedule..."):
            # --- PULP LOGIC STARTS HERE ---
            prob = pulp.LpProblem("Streamlit_Scheduler", pulp.LpMaximize)
            schedule_vars = {}