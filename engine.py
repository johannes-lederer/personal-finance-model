import pandas as pd
import yaml
import os

def load_config(config_path="data/config.yaml"):
    """Loads the YAML configuration file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def run_projection(config):
    """
    Runs a 30-year financial projection using pandas based on the provided configuration.
    Returns a DataFrame containing the yearly cash flows for Person A, Person B, and Aggregate.
    """
    sim_cfg = config.get("simulation", {})
    start_year = sim_cfg.get("start_year", 2025)
    end_year = sim_cfg.get("end_year", 2055)
    inflation_rate = sim_cfg.get("inflation_rate", 0.02)
    market_return = sim_cfg.get("market_return_rate", 0.05)
    tax_rate = sim_cfg.get("tax_rate", 0.25)
    
    epochs = end_year - start_year + 1
    years = list(range(start_year, end_year + 1))
    
    # Initialize DataFrame
    df = pd.DataFrame({"Year": years})
    
    # Trackers for each person
    for person_key, p_prefix in [("person_a", "A"), ("person_b", "B")]:
        p_cfg = config.get(person_key, {})
        
        # Initial values
        income = p_cfg.get("annual_income", 0)
        expenses = p_cfg.get("annual_expenses", 0)
        net_worth = p_cfg.get("initial_net_worth", 0)
        
        income_growth = p_cfg.get("income_growth_rate", inflation_rate)
        expense_growth = p_cfg.get("expense_growth_rate", inflation_rate)
        
        # Arrays for the dataframe
        incomes = []
        gross_incomes = [] # Before tax
        expenses_arr = []
        net_worths = []
        savings = []
        
        for year in years:
            # Check for events in this year
            year_events = [e for e in config.get("events", []) if e.get("year") == year]
            
            # Apply event adjustments
            event_cost = 0
            for ev in year_events:
                event_cost += ev.get(f"{person_key}_cost", 0)
                income += ev.get(f"{person_key}_income_change", 0)
                expenses += ev.get(f"{person_key}_expense_change", 0)
            
            # Calculate financials for the year
            gross_incomes.append(income)
            
            # Simplified tax calculation (applies to income)
            after_tax_income = income * (1 - tax_rate)
            incomes.append(after_tax_income)
            expenses_arr.append(expenses)
            
            # Savings for the year (can be negative if expenses + event costs > income)
            # Cost is usually represented as a negative number in config or positive expense
            # Let's assume cost is an outflow (so we add it, if it's negative in config)
            yearly_savings = after_tax_income - expenses + event_cost
            savings.append(yearly_savings)
            
            # Update net worth: previous net worth grows by market return, then add this year's savings
            net_worth = (net_worth * (1 + market_return)) + yearly_savings
            net_worths.append(net_worth)
            
            # Grow base income and expenses for next year
            income *= (1 + income_growth)
            expenses *= (1 + expense_growth)
            
        # Add to dataframe
        df[f"{p_prefix}_Gross_Income"] = gross_incomes
        df[f"{p_prefix}_Net_Income"] = incomes
        df[f"{p_prefix}_Expenses"] = expenses_arr
        df[f"{p_prefix}_Savings"] = savings
        df[f"{p_prefix}_Net_Worth"] = net_worths
        df[f"{p_prefix}_Savings_Rate"] = df[f"{p_prefix}_Savings"] / df[f"{p_prefix}_Net_Income"]

    # Calculate Aggregate Metrics
    df["Total_Gross_Income"] = df["A_Gross_Income"] + df["B_Gross_Income"]
    df["Total_Net_Income"] = df["A_Net_Income"] + df["B_Net_Income"]
    df["Total_Expenses"] = df["A_Expenses"] + df["B_Expenses"]
    df["Total_Savings"] = df["A_Savings"] + df["B_Savings"]
    df["Total_Net_Worth"] = df["A_Net_Worth"] + df["B_Net_Worth"]
    
    # Handle division by zero for savings rate if net income is 0
    df["Total_Savings_Rate"] = df["Total_Savings"] / df["Total_Net_Income"]
    df["Total_Savings_Rate"] = df["Total_Savings_Rate"].fillna(0)
    
    return df
