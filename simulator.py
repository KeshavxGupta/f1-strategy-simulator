from models.tire_model import calculate_degradation, get_average_pit_stop_time
import pandas as pd

def simulate_strategy(total_laps, strategy_stints, deg_model, pit_stop_loss, base_pace_override=None, sc_laps=0):
    """
    Simulates a race strategy.
    
    total_laps: int
    strategy_stints: list of dicts, [{'compound': 'SOFT', 'laps': 20}, {'compound': 'MEDIUM', 'laps': 30}]
    deg_model: dict from calculate_degradation
    pit_stop_loss: float in seconds
    sc_laps: int, number of laps to simulate under safety car conditions
    """
    
    laps_simulated = []
    current_lap = 1
    total_time = 0.0
    
    fuel_burn_per_lap = -0.07  # They get 0.07s faster per lap due to burning fuel
    
    # We will randomly distribute the SC laps throughout the race for a simplified simulation
    # Or simply apply them to the first X laps of the second stint as a guess
    import random
    sc_lap_numbers = set()
    if sc_laps > 0 and total_laps > sc_laps:
        sc_start = random.randint(5, max(5, total_laps - sc_laps - 5))
        sc_lap_numbers = set(range(sc_start, sc_start + sc_laps))
    
    for i, stint in enumerate(strategy_stints):
        compound = stint['compound']
        stint_laps = stint['laps']
        
        # If model doesn't have this compound, we do a fallback
        if compound in deg_model:
            base_pace = deg_model[compound]['base_pace']
            deg_per_lap = deg_model[compound]['deg_per_lap']
        else:
            base_pace = 90.0 # arbitrary fallback if no data
            deg_per_lap = 0.1
            
        if base_pace_override is not None:
            # We might want to normalize the base pace across strategies so we're comparing apples to apples
            base_pace = base_pace_override + (base_pace - list(deg_model.values())[0]['base_pace'])
            
        for stint_lap in range(1, stint_laps + 1):
            if current_lap > total_laps:
                break
                
            is_sc_lap = current_lap in sc_lap_numbers
            
            if is_sc_lap:
                # Under SC, cars are roughly 30-40% slower, and degradation/fuel burn is minimal
                lap_time = base_pace * 1.35
                # Don't add deg
            else:
                # Lap time = Base Pace + Tire Deg + Fuel Burn Effect
                lap_time = base_pace + (deg_per_lap * stint_lap) + (fuel_burn_per_lap * current_lap)
            
            # Add pit stop time loss if this is the start of a new stint (and not the first stint)
            if stint_lap == 1 and i > 0:
                if is_sc_lap:
                    # Pit stop under SC is less punishing relative to delta
                    lap_time += (pit_stop_loss * 0.6) 
                else:
                    lap_time += pit_stop_loss
                
            total_time += lap_time
            
            laps_simulated.append({
                'Lap': current_lap,
                'Stint': i + 1,
                'Compound': compound,
                'LapTime': lap_time,
                'CumulativeTime': total_time,
                'SC': is_sc_lap
            })
            current_lap += 1
            
    return pd.DataFrame(laps_simulated)
