import streamlit as st
import pandas as pd
from data_loader import load_session_data, get_laps_data, get_available_drivers, get_event_schedule
from models.tire_model import calculate_degradation, get_average_pit_stop_time, get_safety_car_info
from simulator import simulate_strategy
from visualizer import plot_lap_times, plot_cumulative_time

st.set_page_config(page_title="F1 Race Strategy Simulator", layout="wide", page_icon="🏎️")

st.title("Formula 1 Race Strategy Simulator")
st.markdown("Analyze historical telemetry to build tire degradation models and compare alternate race strategies.")

# --- Sidebar Configuration ---
st.sidebar.header("Session Settings")
year = st.sidebar.number_input("Year", min_value=2018, max_value=2024, value=2023)

with st.spinner("Loading Event Schedule..."):
    events = get_event_schedule(year)

if not events:
    st.sidebar.error("Could not load events for this year.")
    gp = st.sidebar.text_input("Grand Prix", value="Monza")
else:
    # Try to default to Monza if it exists in the schedule to keep previous behavior smooth
    default_index = 0
    for i, event in enumerate(events):
        if "Monza" in event or "Italian" in event:
            default_index = i
            break
    gp = st.sidebar.selectbox("Grand Prix", events, index=default_index)

session_type = st.sidebar.selectbox("Session", ["R", "S", "Q"], index=0)

if st.sidebar.button("Load Data"):
    with st.spinner("Fetching FastF1 Data... (This takes a moment if not cached)"):
        # Load full session for weather/messages and laps for lap data
        session = load_session_data(year, gp, session_type)
        laps = get_laps_data(year, gp, session_type)
        
        if session is not None and laps is not None and not laps.empty:
            st.session_state['session'] = session
            st.session_state['laps'] = laps
            st.success("Data Loaded Successfully!")
        else:
            st.error("Failed to load data. Please check parameters.")

if 'session' in st.session_state and 'laps' in st.session_state:
    session = st.session_state['session']
    laps = st.session_state['laps']
    drivers = get_available_drivers(laps)
    
    # --- Session Context Metrics ---
    st.header("Session Context")
    wc1, wc2, wc3 = st.columns(3)
    
    weather = session.weather_data
    if not weather.empty:
        # FastF1 uses 'TrackTemp' and 'AirTemp'
        avg_track_temp = weather['TrackTemp'].mean() if 'TrackTemp' in weather.columns else 0.0
        avg_air_temp = weather['AirTemp'].mean() if 'AirTemp' in weather.columns else 0.0
        wc1.metric("Avg Track Temp", f"{avg_track_temp:.1f} °C")
        wc2.metric("Avg Air Temp", f"{avg_air_temp:.1f} °C")
    
    sc_info = get_safety_car_info(session)
    wc3.metric("Historical SC/VSC Laps", f"{sc_info['total_sc_vsc_laps']}")
    
    # --- Driver Selection and Modeling ---
    st.header("1. Model Building")
    col1, col2 = st.columns(2)
    
    with col1:
        driver = st.selectbox("Select Driver to Model", drivers)
        
    with col2:
        if st.button("Build Tire Degradation Model"):
            with st.spinner("Calculating degradation curves..."):
                deg_model = calculate_degradation(laps, driver)
                pit_loss = get_average_pit_stop_time(laps)
                
                st.session_state['deg_model'] = deg_model
                st.session_state['pit_loss'] = pit_loss
                st.session_state['driver'] = driver
                
                # Find total laps from actual data
                driver_laps = laps.pick_driver(driver)
                st.session_state['total_laps'] = int(driver_laps['LapNumber'].max())
                
                st.success("Model Built!")
                
    if 'deg_model' in st.session_state:
        st.subheader("Model Parameters")
        st.write(f"Estimated Pit Stop Time Loss: **{st.session_state['pit_loss']:.2f}s**")
        st.json(st.session_state['deg_model'])
        
        st.header("2. Strategy Simulation")
        st.markdown(f"Total Laps for {gp}: **{st.session_state['total_laps']}**")
        
        sim_sc_laps = st.number_input("Simulate under Safety Car (Laps)", min_value=0, max_value=st.session_state['total_laps'], value=sc_info['total_sc_vsc_laps'])
        
        c1, c2 = st.columns(2)
        
        # Strategy 1
        with c1:
            st.subheader("Strategy 1 (e.g., 1-Stop)")
            s1_stints = st.number_input("Number of Stints (S1)", min_value=1, max_value=4, value=2)
            strat1 = []
            for i in range(s1_stints):
                cc1, cc2 = st.columns(2)
                compound = cc1.selectbox(f"Compound Stint {i+1} (S1)", ["SOFT", "MEDIUM", "HARD"], key=f"s1_c_{i}")
                stint_laps = cc2.number_input(f"Laps for Stint {i+1} (S1)", min_value=1, value=20, key=f"s1_l_{i}")
                strat1.append({'compound': compound, 'laps': stint_laps})
                
        # Strategy 2
        with c2:
            st.subheader("Strategy 2 (e.g., 2-Stop)")
            s2_stints = st.number_input("Number of Stints (S2)", min_value=1, max_value=4, value=3)
            strat2 = []
            for i in range(s2_stints):
                cc1, cc2 = st.columns(2)
                compound = cc1.selectbox(f"Compound Stint {i+1} (S2)", ["SOFT", "MEDIUM", "HARD"], key=f"s2_c_{i}")
                stint_laps = cc2.number_input(f"Laps for Stint {i+1} (S2)", min_value=1, value=15, key=f"s2_l_{i}")
                strat2.append({'compound': compound, 'laps': stint_laps})
                
        if st.button("Simulate Strategies"):
            s1_df = simulate_strategy(st.session_state['total_laps'], strat1, st.session_state['deg_model'], st.session_state['pit_loss'], sc_laps=sim_sc_laps)
            s2_df = simulate_strategy(st.session_state['total_laps'], strat2, st.session_state['deg_model'], st.session_state['pit_loss'], sc_laps=sim_sc_laps)
            
            st.header("3. Results")
            
            # Compare total race times
            s1_total = s1_df['CumulativeTime'].iloc[-1]
            s2_total = s2_df['CumulativeTime'].iloc[-1]
            
            st.markdown(f"### Race Time Strategy 1: {s1_total:.2f}s")
            st.markdown(f"### Race Time Strategy 2: {s2_total:.2f}s")
            
            diff = abs(s1_total - s2_total)
            faster = "Strategy 1" if s1_total < s2_total else "Strategy 2"
            st.success(f"**{faster} is faster by {diff:.2f} seconds.**")
            
            tab1, tab2 = st.tabs(["Lap Times Comparison", "Cumulative Race Time"])
            
            with tab1:
                tc1, tc2 = st.columns(2)
                actual_driver_laps = laps.pick_driver(st.session_state['driver'])
                with tc1:
                    fig1 = plot_lap_times(s1_df, actual_driver_laps, st.session_state['driver'])
                    fig1.update_layout(title="Strategy 1 vs Actual")
                    st.plotly_chart(fig1, use_container_width=True)
                with tc2:
                    fig2 = plot_lap_times(s2_df, actual_driver_laps, st.session_state['driver'])
                    fig2.update_layout(title="Strategy 2 vs Actual")
                    st.plotly_chart(fig2, use_container_width=True)
            
            with tab2:
                fig3 = plot_cumulative_time(s1_df, "Strategy 1", s2_df, "Strategy 2")
                st.plotly_chart(fig3, use_container_width=True)
