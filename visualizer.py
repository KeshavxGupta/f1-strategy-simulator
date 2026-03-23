import plotly.express as px
import plotly.graph_objects as go

COMPOUND_COLORS = {
    'SOFT': 'red',
    'MEDIUM': 'yellow',
    'HARD': 'white',
    'INTERMEDIATE': 'green',
    'WET': 'blue',
    'UNKNOWN': 'gray'
}

def plot_lap_times(simulated_df, actual_laps=None, driver_name=""):
    """
    Plots the lap times for a simulated strategy, optionally against actual lap times.
    """
    fig = go.Figure()

    # Plot simulated strategy
    for stint in simulated_df['Stint'].unique():
        stint_data = simulated_df[simulated_df['Stint'] == stint]
        compound = stint_data.iloc[0]['Compound']
        color = COMPOUND_COLORS.get(compound, 'gray')
        
        fig.add_trace(go.Scatter(
            x=stint_data['Lap'],
            y=stint_data['LapTime'],
            mode='lines+markers',
            name=f'Simulated Stint {stint} ({compound})',
            line=dict(color=color, dash='dash'),
            marker=dict(symbol='circle')
        ))

    # Plot actual laps if provided
    if actual_laps is not None and not actual_laps.empty:
        # filter out in and out laps which skew the graph significantly
        clean_laps = actual_laps.dropna(subset=['LapTime'])
        clean_laps['LapTime_s'] = clean_laps['LapTime'].dt.total_seconds()
        
        # We can also colour the actual laps by compound
        for compound in clean_laps['Compound'].unique():
            c_laps = clean_laps[clean_laps['Compound'] == compound]
            color = COMPOUND_COLORS.get(compound, 'gray')
            
            fig.add_trace(go.Scatter(
                x=c_laps['LapNumber'],
                y=c_laps['LapTime_s'],
                mode='markers',
                name=f'Actual {driver_name} ({compound})',
                marker=dict(color=color, symbol='x', size=8)
            ))

    fig.update_layout(
        title="Lap Time Comparison",
        xaxis_title="Lap Number",
        yaxis_title="Lap Time (seconds)",
        template="plotly_dark"
    )
    
    return fig

def plot_cumulative_time(simulated_df1, name1, simulated_df2=None, name2="Strategy 2"):
    """
    Plots cumulative race time to compare overall race finish time.
    """
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=simulated_df1['Lap'],
        y=simulated_df1['CumulativeTime'],
        mode='lines',
        name=name1,
        line=dict(color='cyan')
    ))
    
    if simulated_df2 is not None and not simulated_df2.empty:
        fig.add_trace(go.Scatter(
            x=simulated_df2['Lap'],
            y=simulated_df2['CumulativeTime'],
            mode='lines',
            name=name2,
            line=dict(color='magenta')
        ))

    fig.update_layout(
        title="Cumulative Race Time Comparison",
        xaxis_title="Lap Number",
        yaxis_title="Cumulative Time (seconds)",
        template="plotly_dark"
    )
    
    return fig
