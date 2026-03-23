import pandas as pd
import numpy as np

def calculate_degradation(laps_data, driver):
    """
    Calculates the average degradation per lap for a driver on different compounds.
    """
    driver_laps = laps_data.pick_driver(driver).pick_quicklaps()
    
    compounds = driver_laps['Compound'].unique()
    deg_model = {}
    
    for compound in compounds:
        compound_laps = driver_laps[driver_laps['Compound'] == compound].copy()
        compound_laps = compound_laps.dropna(subset=['LapTime'])
        
        # Calculate LapTime in seconds
        compound_laps['LapTime_s'] = compound_laps['LapTime'].dt.total_seconds()
        
        if len(compound_laps) > 3:
            # Simple linear regression to find degradation per lap
            # X = stint lap number (proxy for tire age inside the stint)
            # Actually we can use TyreLife
            compound_laps = compound_laps.dropna(subset=['TyreLife'])
            if not compound_laps.empty:
                x = compound_laps['TyreLife'].values
                y = compound_laps['LapTime_s'].values
                
                # Fit a line (degree 1 polynomial)
                # y = mx + c -> m is the degradation per lap
                # Note: this is a very simplified model that ignores fuel burn effect
                coefficients = np.polyfit(x, y, 1)
                base_pace = coefficients[1]
                deg_per_lap = coefficients[0]
                
                # Filter out negative degradation (which is usually fuel burn overcoming deg)
                # For a pure tire deg model, we'd adjust for fuel burn (approx 0.05s-0.1s / lap)
                # Let's adjust for an average fuel burn of 0.07s / lap
                fuel_burn_effect = -0.07 
                adjusted_deg = deg_per_lap - fuel_burn_effect
                
                # Ensure it's not strongly negative, which would mean tires get faster and stay faster
                if adjusted_deg < 0:
                    adjusted_deg = 0.02 # fallback small degradation
                    
                deg_model[compound] = {
                    'base_pace': base_pace,
                    'deg_per_lap': adjusted_deg
                }
    
    return deg_model

def get_average_pit_stop_time(laps_data):
    """
    Estimates the average pit stop time loss for the session.
    It takes the median of PitOutTime - PitInTime, or uses a default if none exist.
    """
    pit_stops = laps_data.dropna(subset=['PitInTime', 'PitOutTime'])
    if not pit_stops.empty:
        time_loss = (pit_stops['PitOutTime'] - pit_stops['PitInTime']).dt.total_seconds().median()
        if pd.notna(time_loss):
            return time_loss
    return 22.0 # fallback default F1 pit lane loss

def get_safety_car_info(session):
    """
    Parses track status to find if a SC or VSC was deployed, returning the number of laps affected.
    Track Status Codes:
    1: Track clear, 2: Yellow, 3: Unused, 4: SC, 5: Red, 6: VSC Deployed, 7: VSC Ending
    """
    try:
        laps = session.laps
        
        # We can look at the TrackStatus column in laps if it exists and contains '4' or '6'
        sc_laps = 0
        vsc_laps = 0
        
        for index, lap in laps.iterrows():
            status = str(lap.get('TrackStatus', ''))
            if '4' in status:
                sc_laps += 1
            if '6' in status:
                vsc_laps += 1
                
        # To avoid double counting same SC period across drivers, we can divide by number of drivers
        drivers_count = len(laps['Driver'].unique())
        if drivers_count > 0:
             sc_laps = sc_laps // drivers_count
             vsc_laps = vsc_laps // drivers_count
        
        return {
            'sc_laps': sc_laps,
            'vsc_laps': vsc_laps,
            'total_sc_vsc_laps': sc_laps + vsc_laps
        }
    except Exception as e:
        return {'sc_laps': 0, 'vsc_laps': 0, 'total_sc_vsc_laps': 0}
