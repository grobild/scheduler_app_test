import streamlit as st
import pulp
import pandas as pd

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================
st.set_page_config(page_title="Paul's Scheduler", layout="wide")

st.title("🧩 The 'Paul' Optimized Scheduler")
st.markdown("Use Linear Programming to maximize bookings while respecting availability and quotas.")

# ==========================================
# 2. SIDEBAR: INPUT DATA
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
            # Create a unique key for every checkbox to avoid conflicts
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
# 3. MAIN AREA: DISPLAY CURRENT DATA
# ==========================================

st.subheader("📋 Current Client Requests")

if st.session_state['clients']:
    client_df_data = []
    for name, data in st.session_state['clients'].items():
        # Format availability for nice display
        avail_str = ", ".join([f"{d} {t}" for d, t in data['availability']])
        client_df_data.append({"Name": name, "Quota": data['quota'], "Availability": avail_str})

    st.dataframe(pd.DataFrame(client_df_data), use_container_width=True)

    if st.button("Clear All Clients"):
        st.session_state['clients'] = {}
        st.rerun()

else:
    st.info("No clients added yet. Use the sidebar to add them.")

# ==========================================
# 4. THE OPTIMIZER ENGINE (The "Missing" Part)
# ==========================================

if st.button("🚀 Run Optimization", type="primary"):
    if not st.session_state['clients']:
        st.warning("Add clients first!")
    else:
        with st.spinner("Calculating optimal schedule..."):

            # --- START OF MATH LOGIC ---

            # 1. Initialize the Problem
            prob = pulp.LpProblem("Streamlit_Scheduler", pulp.LpMaximize)
            schedule_vars = {}
            client_profiles = st.session_state['clients']

            # 2. Create Decision Variables
            # We only create variables for times the client actually said they are available
            for client, profile in client_profiles.items():
                for (day, time) in profile["availability"]:
                    var_name = f"x_{client}_{day}_{time}"
                    # Binary Variable: 1 if booked, 0 if not
                    schedule_vars[(client, day, time)] = pulp.LpVariable(var_name, cat='Binary')

            # 3. Objective Function: Maximize total sessions booked
            prob += pulp.lpSum(schedule_vars.values())

            # 4. Constraint A: Slot Capacity
            # Only 1 person per Time Slot per Day
            for day in days:
                for time in times:
                    # Find all variables associated with this specific day/time
                    vars_in_slot = [var for (c, d, t), var in schedule_vars.items() if d == day and t == time]
                    if vars_in_slot:
                        prob += pulp.lpSum(vars_in_slot) <= 1

            # 5. Constraint B: Daily Limit
            # A client cannot be booked twice in one day (optional rule, but good for fairness)
            for client in client_profiles:
                for day in days:
                    vars_client_day = [var for (c, d, t), var in schedule_vars.items() if c == client and d == day]
                    if vars_client_day:
                        prob += pulp.lpSum(vars_client_day) <= 1

            # 6. Constraint C: Weekly Quota
            # Do not book more than the client paid for/requested
            for client, profile in client_profiles.items():
                all_client_vars = [var for (c, d, t), var in schedule_vars.items() if c == client]
                prob += pulp.lpSum(all_client_vars) <= profile["quota"]

            # 7. Solve
            prob.solve()

            # --- END OF MATH LOGIC ---

            # ==========================================
            # 5. DISPLAY RESULTS
            # ==========================================

            if pulp.LpStatus[prob.status] == "Optimal":
                st.success("Optimization Complete! Here is the best possible schedule:")

                # Build the Grid for Display
                # Create an empty DataFrame with Times as Index and Days as Columns
                grid = pd.DataFrame(index=times, columns=days).fillna("")

                total_filled = 0

                # Fill the grid with names where the variable result is 1
                for (client, day, time), var in schedule_vars.items():
                    if pulp.value(var) == 1:
                        grid.at[time, day] = client
                        total_filled += 1

                # Display the Grid with a little styling
                st.subheader("📅 Final Schedule")


                def color_cells(val):
                    return 'background-color: #d4edda; color: black' if val != "" else ''


                st.dataframe(grid.style.map(color_cells), use_container_width=True)

                # Display Statistics
                st.subheader("📊 Performance Report")
                col1, col2 = st.columns(2)
                col1.metric("Total Classes Scheduled", total_filled)

                # Check for missed quotas
                missing_report = []
                for client, profile in client_profiles.items():
                    got = sum(pulp.value(var) for (c, d, t), var in schedule_vars.items() if c == client)
                    wanted = profile["quota"]
                    if got < wanted:
                        missing_report.append(f"⚠️ **{client}** wanted {wanted} but got {int(got)}")

                if missing_report:
                    col2.error("\n".join(missing_report))
                else:
                    col2.success("Perfect! All client quotas were met.")

            else:
                st.error("The solver could not find a solution. Check for conflicting constraints.")