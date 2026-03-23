import fastf1
import streamlit as st
import os

# Create cache directory if it doesn't exist
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'cache') if not os.path.exists('cache') else 'cache'
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

fastf1.Cache.enable_cache(CACHE_DIR)

@st.cache_data(ttl=3600)
def load_session_data(year, gp, session_identifier):
    """
    Loads session data and caching it using Streamlit's cache_data.
    """
    try:
        session = fastf1.get_session(year, gp, session_identifier)
        # We need weather for track temperature metrics
        session.load(telemetry=False, weather=True, messages=True)
        return session
    except Exception as e:
        st.error(f"Error loading session data: {e}")
        return None

@st.cache_data(ttl=3600)
def get_event_schedule(year):
    """
    Returns a list of Grand Prix names for the given year.
    """
    try:
        schedule = fastf1.get_event_schedule(year)
        # Filter out pre-season testing if needed, or keep them.
        # EventFormat == 'testing' covers tests.
        valid_events = schedule[schedule['EventFormat'] != 'testing']
        return valid_events['EventName'].tolist()
    except Exception as e:
        st.error(f"Error loading event schedule: {e}")
        return []

@st.cache_data(ttl=3600)
def get_laps_data(year, gp, session_identifier):
    """
    Returns pandas dataframe of the laps from the session.
    """
    session = load_session_data(year, gp, session_identifier)
    if session is not None:
        # We drop some of the heavier columns to keep the dataframe lightweight for streamlit caching
        laps = session.laps
        return laps
    return None

def get_available_drivers(laps_data):
    if laps_data is not None:
        return laps_data['Driver'].unique().tolist()
    return []
