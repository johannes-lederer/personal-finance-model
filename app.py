import streamlit as st
import os
import shutil
import plotly.express as px
import plotly.graph_objects as go
from engine import load_config, run_projection

# --- Configuration & Path Setup ---
DATA_DIR = "data"
CONFIG_TEMPLATE = "config_template.yaml"
CONFIG_FILE = os.path.join(DATA_DIR, "config.yaml")

def setup_config():
    """Ensure data directory and config file exists."""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        
    if not os.path.exists(CONFIG_FILE):
        if os.path.exists(CONFIG_TEMPLATE):
            shutil.copy2(CONFIG_TEMPLATE, CONFIG_FILE)
            return True, "Created new configuration file from template."
        else:
            return False, "config_template.yaml not found!"
    return True, "Configuration loaded successfully."

# --- Streamlit UI ---
st.set_page_config(page_title="Personal Finance Projection", layout="wide")
st.title("💸 30-Year Financial Model")

# Setup config
success, msg = setup_config()
if not success:
    st.error(msg)
    st.stop()

# Load Data
try:
    config = load_config(CONFIG_FILE)
    df = run_projection(config)
except Exception as e:
    st.error(f"Error loading or running the model: {e}")
    st.info("Please check your data/config.yaml for correct formatting.")
    st.stop()

# --- Top Key Metrics ---
st.header("Key Highlights")
person_a_name = config.get("person_a", {}).get("name", "Person A")
person_b_name = config.get("person_b", {}).get("name", "Person B")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Final Total Net Worth", f"€{df['Total_Net_Worth'].iloc[-1]:,.0f}")
with col2:
    st.metric(f"Final {person_a_name} Net Worth", f"€{df['A_Net_Worth'].iloc[-1]:,.0f}")
with col3:
    st.metric(f"Final {person_b_name} Net Worth", f"€{df['B_Net_Worth'].iloc[-1]:,.0f}")

st.divider()

# --- Tabs for different views ---
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Net Worth Growth", "Cash Flow Analysis", "Savings Rates", "Raw Data"])

with tab1:
    st.subheader("Model Configuration Information")
    st.markdown("Edit `data/config.yaml` to change assumptions.")
    sim = config.get('simulation', {})
    st.write(f"**Period:** {sim.get('start_year')} to {sim.get('end_year')}")
    st.write(f"**Inflation Rate:** {sim.get('inflation_rate', 0)*100:.1f}%")
    st.write(f"**Market Return:** {sim.get('market_return_rate', 0)*100:.1f}%")

with tab2:
    st.subheader("Net Worth Projection")
    # Interactive Plotly Chart for Net Worth
    fig_nw = go.Figure()
    fig_nw.add_trace(go.Scatter(x=df["Year"], y=df["Total_Net_Worth"], mode='lines', name='Total Net Worth', line=dict(color='green', width=3)))
    fig_nw.add_trace(go.Scatter(x=df["Year"], y=df["A_Net_Worth"], mode='lines', name=f'{person_a_name} Net Worth', line=dict(dash='dash')))
    fig_nw.add_trace(go.Scatter(x=df["Year"], y=df["B_Net_Worth"], mode='lines', name=f'{person_b_name} Net Worth', line=dict(dash='dash')))
    fig_nw.update_layout(title="Projected Net Worth Over Time", xaxis_title="Year", yaxis_title="Euros", hovermode='x unified')
    st.plotly_chart(fig_nw, width=True)

with tab3:
    st.subheader("Aggregate Cash Flow (Incomes vs Expenses)")
    # Bar chart for Income vs Expenses
    fig_cf = go.Figure()
    fig_cf.add_trace(go.Bar(x=df["Year"], y=df["Total_Net_Income"], name='Total Net Income', marker_color='blue'))
    fig_cf.add_trace(go.Bar(x=df["Year"], y=df["Total_Expenses"], name='Total Expenses', marker_color='red'))
    fig_cf.update_layout(title="Income vs Expenses (Aggregate)", xaxis_title="Year", yaxis_title="Euros", barmode='group')
    st.plotly_chart(fig_cf, width=True)

with tab4:
    st.subheader("Savings Rate Dynamics")
    # Savings Rate Plot
    fig_sr = go.Figure()
    fig_sr.add_trace(go.Scatter(x=df["Year"], y=df["Total_Savings_Rate"], mode='lines+markers', name='Aggregate Savings Rate'))
    fig_sr.add_trace(go.Scatter(x=df["Year"], y=df["A_Savings_Rate"], mode='lines', name=f'{person_a_name} Savings Rate', line=dict(dash='dot')))
    fig_sr.add_trace(go.Scatter(x=df["Year"], y=df["B_Savings_Rate"], mode='lines', name=f'{person_b_name} Savings Rate', line=dict(dash='dot')))
    fig_sr.update_layout(title="Savings Rate over Time", xaxis_title="Year", yaxis_title="Rate (as decimal)", yaxis_tickformat='.1%')
    st.plotly_chart(fig_sr, width=True)

with tab5:
    st.subheader("Tabular Data")
    st.dataframe(df.style.format("{:,.0f}"))
