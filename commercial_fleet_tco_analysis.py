"""
COMMERCIAL FLEET TCO ANALYSIS - PG&E RATE IMPACT STUDY
=======================================================

This script analyzes the total cost of ownership (TCO) for commercial electric 
vehicle fleets under different PG&E rate structures for NRDC testimony.

Author: Atlas Public Policy (analysis conducted for NRDC)
Date: March 2026
Purpose: Formal testimony supporting NRDC's position in PG&E rate case proceeding

METHODOLOGY:
-----------
Monte Carlo simulation approach with 100 iterations per scenario to capture:
- Probabilistic charging event timing based on NREL fleet return patterns
- Queuing effects when multiple vehicles compete for limited chargers
- Time-of-use (TOU) rate exposure variability across different operational patterns
- Demand charge impacts from peak loading variations

The analysis compares:
- Vehicle Types: Class 2B vans, Transit buses, Class 8 trucks
- Fleet Sizes: 10, 20, 50, 100 vehicles
- Daily Mileages: 25-500 miles per vehicle
- Charging Scenarios: FIFO (First-In-First-Out) vs. Overnight Optimized
- Rate Structures: Current BEV-2, Proposed NoRevenue, PGE Preferred

OUTPUT DATASETS:
---------------
CSV files containing per-scenario costs including:
- Annual fuel/electricity costs
- Maintenance, insurance, tax/fee costs
- Infrastructure and capital costs
- Total cost of ownership (10-year NPV at 8%)
- Per-mile cost breakdowns

VALIDATION:
----------
Results can be validated by:
1. Verifying rate calculations match PG&E tariff schedules
2. Checking vehicle efficiency assumptions against manufacturer specs
3. Confirming Monte Carlo convergence (std dev < 5% of mean after 100 iterations)
4. Cross-checking sample scenarios with deterministic hand calculations

"""

import random
import math
import csv
import os
from datetime import datetime
from typing import Dict, List, Tuple
import statistics

# ==============================================================================
# SECTION 1: HOURLY PROBABILITY DISTRIBUTIONS
# ==============================================================================
# Source: NREL Transportation Secure Data Center (TSDC) commercial fleet data
# Represents probability that a vehicle returns to depot during each hour
# Based on aggregated return patterns from medium/heavy-duty fleet operations

HOURLY_RETURN_PROBABILITIES = {
    0: 0.0114,  # 12am-1am: 1.14% of returns
    1: 0.0063,  # 1am-2am
    2: 0.0044,  # 2am-3am
    3: 0.0033,  # 3am-4am
    4: 0.0038,  # 4am-5am
    5: 0.0067,  # 5am-6am
    6: 0.0146,  # 6am-7am
    7: 0.0263,  # 7am-8am
    8: 0.0369,  # 8am-9am
    9: 0.0445,  # 9am-10am: Morning peak
    10: 0.0493, # 10am-11am
    11: 0.0527, # 11am-12pm
    12: 0.0548, # 12pm-1pm: Midday peak
    13: 0.0555, # 1pm-2pm: Highest probability hour
    14: 0.0553, # 2pm-3pm
    15: 0.0548, # 3pm-4pm
    16: 0.0542, # 4pm-5pm: Afternoon returns begin
    17: 0.0538, # 5pm-6pm
    18: 0.0536, # 6pm-7pm
    19: 0.0533, # 7pm-8pm
    20: 0.0523, # 8pm-9pm
    21: 0.0496, # 9pm-10pm
    22: 0.0393, # 10pm-11pm
    23: 0.0234  # 11pm-12am
}

# ==============================================================================
# SECTION 2: PG&E RATE STRUCTURES
# ==============================================================================
# Source: PG&E-3, Table 7-5 (Errata II for updated PGE Preferred rates)
# All rates for BEV-2 Secondary service level
# Rates effective as of PG&E's 2023 General Rate Case filing

RATE_STRUCTURES = {
    'Current_BEV2': {
        'name': 'Current BEV-2 Secondary',
        'description': 'Existing commercial EV rate (baseline for comparison)',
        # Subscription-based demand charge structure
        'subscription_per_50kw_month': 95.56,  # $/50kW/month
        # Time-of-Use energy rates ($/kWh)
        'peak_rate': 0.3972,           # 4pm-9pm weekdays
        'off_peak_rate': 0.18397,      # Weekday hours not peak/super-off-peak
        'super_off_peak_rate': 0.1607, # 9am-2pm weekdays
        # TOU differential
        'tou_spread': 2.16  # peak/off-peak ratio (calculated)
    },
    'Proposed_NoRevenue': {
        'name': 'Proposed Rate (No Revenue Allocation)',
        'description': 'Proposed rate with 4 years revenue allocation impacts',
        'subscription_per_50kw_month': 50.34,  # 47% reduction from Current
        'peak_rate': 0.36089,          # 9% reduction from Current
        'off_peak_rate': 0.20737,      # 13% increase from Current  
        'super_off_peak_rate': 0.18497, # 15% increase from Current
        'tou_spread': 1.74  # Compressed differential (19% flatter)
    },
    'PGE_Preferred': {
        'name': 'PGE Preferred Rate',
        'description': 'PGE preferred rate (original filing, not Errata II)',
        'subscription_per_50kw_month': 167.57, # 75% increase from Current
        'peak_rate': 0.36321,          # 9% reduction from Current
        'off_peak_rate': 0.20968,      # 14% increase from Current
        'super_off_peak_rate': 0.18728, # 16% increase from Current  
        'tou_spread': 1.73  # Compressed differential (20% flatter)
    }
}

# Time-of-Use period definitions (24-hour clock)
TOU_PERIODS = {
    'peak': list(range(16, 21)),        # 4pm-9pm (hours 16-20 inclusive)
    'super_off_peak': list(range(9, 14)), # 9am-2pm (hours 9-13 inclusive)
    'off_peak': list(range(0, 9)) + list(range(14, 16)) + list(range(21, 24))
}

# ==============================================================================
# SECTION 3: VEHICLE PARAMETERS
# ==============================================================================
# Sources: Manufacturer specifications, NREL fleet data, industry reports

VEHICLE_SPECIFICATIONS = {
    # Class 2B Vans (e.g., Ford E-Transit vs. Ford Transit 250)
    'Class_2B_Van': {
        'EV': {
            'model': 'Ford E-Transit',
            'purchase_price': 62000,        # MSRP ($)
            'hvip_incentive': 7500,         # California HVIP incentive
            'net_price': 54500,             # After incentives
            'efficiency_kwh_per_mile': 0.50, # kWh/mile (manufacturer rating)
            'battery_capacity_kwh': 68,     # Usable battery capacity
            'range_miles': 126,             # EPA range estimate
            'charger_type': 'Level2',       # Typical depot charging
            'charger_power_kw': 19,         # Level 2 charger rating
            'charger_cost': 9352            # Installed cost net of incentives
        },
        'ICE': {
            'model': 'Ford Transit 250',
            'purchase_price': 51500,        # MSRP ($)
            'net_price': 51500,             # No EV incentives
            'efficiency_gal_per_mile': 0.067, # Gallons/mile (EPA combined)
            'fuel_type': 'gasoline'
        },
        # Operating costs ($/mile, excluding fuel/electricity)
        'maintenance_ev': 0.047,     # Lower than ICE (fewer moving parts)
        'maintenance_ice': 0.101,    # Standard ICE maintenance
        'insurance_ev': 0.272,       # Slightly higher due to battery value
        'insurance_ice': 0.247,      
        'tax_fees_ev': 0.019,        # Annual registration/taxes
        'tax_fees_ice': 0.018
    },
    
    # Transit Buses (40-foot battery-electric vs. diesel)
    'Transit_Bus': {
        'EV': {
            'model': 'Proterra ZX5 / New Flyer Xcelsior',
            'purchase_price': 750000,       # Typical BEV bus cost
            'hvip_incentive': 156000,       # HVIP heavy-duty incentive
            'net_price': 594000,
            'efficiency_kwh_per_mile': 2.0, # kWh/mile (manufacturer/fleet data)
            'battery_capacity_kwh': 440,    # Typical capacity for 40-ft bus
            'range_miles': 200,             # Operating range
            'charger_type': 'DCFC',         # DC Fast Charging required
            'charger_power_kw': 150,        # Depot charger rating
            'charger_cost': 128700          # Installed cost net of incentives
        },
        'ICE': {
            'model': 'Diesel 40-foot transit bus',
            'purchase_price': 470000,       # Typical diesel bus cost
            'net_price': 470000,
            'efficiency_gal_per_mile': 0.120, # Gallons/mile (fleet average)
            'fuel_type': 'diesel'
        },
        'maintenance_ev': 0.233,
        'maintenance_ice': 0.354,    # Higher due to engine/transmission
        'insurance_ev': 0.249,
        'insurance_ice': 0.226,
        'tax_fees_ev': 0.023,
        'tax_fees_ice': 0.021
    },
    
    # Class 8 Trucks (battery-electric tractor vs. diesel tractor)
    'Class_8_Truck': {
        'EV': {
            'model': 'Freightliner eCascadia / Volvo VNR Electric',
            'purchase_price': 430000,       # BEV Class 8 tractor
            'hvip_incentive': 120000,       # HVIP Class 8 incentive
            'net_price': 310000,
            'efficiency_kwh_per_mile': 2.0, # kWh/mile (regional haul)
            'battery_capacity_kwh': 550,    # Typical capacity
            'range_miles': 250,             # Operating range
            'charger_type': 'DCFC',
            'charger_power_kw': 150,
            'charger_cost': 128700
        },
        'ICE': {
            'model': 'Diesel Class 8 tractor',
            'purchase_price': 200000,       # Diesel tractor cost
            'net_price': 200000,
            'efficiency_gal_per_mile': 0.133, # Gallons/mile (regional haul)
            'fuel_type': 'diesel'
        },
        'maintenance_ev': 0.131,
        'maintenance_ice': 0.158,
        'insurance_ev': 0.091,
        'insurance_ice': 0.083,
        'tax_fees_ev': 0.012,
        'tax_fees_ice': 0.011
    }
}

# Fuel prices (California averages, 2026)
FUEL_PRICES = {
    'gasoline': 4.50,  # $/gallon
    'diesel': 4.62,    # $/gallon
    'escalation_rate': 0.03  # 3% annual fuel price escalation
}

# Financial parameters
FINANCIAL_PARAMS = {
    'analysis_period_years': 10,  # TCO calculation horizon
    'discount_rate': 0.08,         # 8% discount rate for NPV
    'operating_days_per_year': 250 # Weekday operation assumption
}

# ==============================================================================
# SECTION 4: FLEET CONFIGURATION SCENARIOS
# ==============================================================================
# These scenarios cover the range of commercial fleet sizes and utilization
# patterns analyzed in the NRDC testimony

FLEET_SCENARIOS = {
    'Class_2B_Van': [
        {'fleet_size': 10, 'daily_miles_per_vehicle': 25},
        {'fleet_size': 10, 'daily_miles_per_vehicle': 100},
        {'fleet_size': 50, 'daily_miles_per_vehicle': 25},
        {'fleet_size': 50, 'daily_miles_per_vehicle': 100}
    ],
    'Transit_Bus': [
        {'fleet_size': 20, 'daily_miles_per_vehicle': 100},
        {'fleet_size': 20, 'daily_miles_per_vehicle': 200},
        {'fleet_size': 100, 'daily_miles_per_vehicle': 100},
        {'fleet_size': 100, 'daily_miles_per_vehicle': 200}
    ],
    'Class_8_Truck': [
        {'fleet_size': 10, 'daily_miles_per_vehicle': 300},
        {'fleet_size': 10, 'daily_miles_per_vehicle': 500},
        {'fleet_size': 50, 'daily_miles_per_vehicle': 300},
        {'fleet_size': 50, 'daily_miles_per_vehicle': 500}
    ]
}


# ==============================================================================
# SECTION 5: MONTE CARLO SIMULATION FUNCTIONS
# ==============================================================================

def generate_vehicle_returns_fifo(fleet_size: int, seed: int = None) -> List[float]:
    """
    Generate vehicle return times using FIFO (First-In-First-Out) approach.
    
    In FIFO charging, vehicles begin charging immediately upon return to depot.
    This represents unoptimized charging behavior where no load management
    or scheduling is performed.
    
    Parameters:
    -----------
    fleet_size : int
        Number of vehicles in the fleet
    seed : int, optional
        Random seed for reproducibility
        
    Returns:
    --------
    List[float]
        List of return times in fractional hours (0-24), sorted chronologically
        
    Methodology:
    ------------
    1. Sample return hour for each vehicle from hourly probability distribution
    2. Add random minutes within selected hour (0-59 for hours 0-22, 0-30 for hour 23)
    3. Convert to fractional hours (e.g., 14:30 = 14.5)
    4. Sort chronologically to process in return order
    
    Example:
    --------
    For fleet_size=10, might generate returns like:
    [8.5, 9.2, 12.7, 13.1, 14.8, 15.3, 16.9, 17.4, 18.2, 19.1]
    representing vehicles returning throughout the day
    """
    if seed is not None:
        random.seed(seed)
    
    # Extract probability distribution
    hours = list(HOURLY_RETURN_PROBABILITIES.keys())
    probabilities = list(HOURLY_RETURN_PROBABILITIES.values())
    
    # Normalize probabilities to sum to 1.0
    total_prob = sum(probabilities)
    normalized_probs = [p / total_prob for p in probabilities]
    
    return_times = []
    for _ in range(fleet_size):
        # Select hour based on probability distribution
        hour = random.choices(hours, weights=normalized_probs)[0]
        
        # Add random minutes within the hour
        # Limit to 30 minutes in hour 23 to avoid spillover past midnight
        if hour < 23:
            minutes = random.uniform(0, 60)
        else:
            minutes = random.uniform(0, 30)
        
        # Convert to fractional hours
        return_time = hour + (minutes / 60.0)
        return_times.append(return_time)
    
    return sorted(return_times)


def generate_vehicle_returns_overnight_optimized(fleet_size: int, 
                                                  daily_miles: float,
                                                  efficiency_kwh_per_mile: float) -> List[float]:
    """
    Generate overnight optimized charging schedule.
    
    In overnight optimized charging, all vehicles are scheduled to charge during
    the lowest-cost period (super off-peak: 9am-2pm in PG&E's BEV-2 structure).
    This represents optimal load management where fleet operators have full
    control over charging timing.
    
    Parameters:
    -----------
    fleet_size : int
        Number of vehicles in the fleet
    daily_miles : float
        Daily miles driven per vehicle
    efficiency_kwh_per_mile : float
        Vehicle energy consumption (kWh/mile)
        
    Returns:
    --------
    List[float]
        List of charging start times, all during super off-peak period
        
    Methodology:
    ------------
    1. Calculate energy needed per vehicle: daily_miles × efficiency
    2. Calculate charging duration at charger power rating
    3. Schedule all charging to start at beginning of super off-peak period (9am)
    4. Spread starts slightly to avoid simultaneous demand spikes
    
    Assumptions:
    ------------
    - All vehicles can wait until super off-peak period to charge
    - Sufficient time window to fully charge all vehicles before next departure
    - Represents best-case scenario for TOU cost optimization
    """
    # All vehicles scheduled to begin charging at start of super off-peak
    # Add small random variation (0-30 minutes) to avoid perfect simultaneity
    super_off_peak_start = 9.0  # 9am
    
    charging_starts = []
    for i in range(fleet_size):
        # Stagger starts slightly across first 30 minutes
        start_variation = (i / fleet_size) * 0.5  # Spread over 30 minutes
        start_time = super_off_peak_start + start_variation
        charging_starts.append(start_time)
    
    return sorted(charging_starts)


def simulate_charging_session(vehicle_returns: List[float],
                               fleet_size: int,
                               daily_miles_per_vehicle: float,
                               charger_power_kw: float,
                               efficiency_kwh_per_mile: float,
                               num_chargers: int = None) -> Dict:
    """
    Simulate a day of fleet charging with queuing dynamics.
    
    This function models the actual charging operations when multiple vehicles
    compete for limited chargers, capturing:
    - Queuing delays when all chargers are occupied
    - Time-of-use period exposure for each kWh delivered
    - Peak demand loading effects
    
    Parameters:
    -----------
    vehicle_returns : List[float]
        Chronologically sorted list of vehicle return times (fractional hours 0-24)
    fleet_size : int
        Total number of vehicles in fleet
    daily_miles_per_vehicle : float
        Miles driven per vehicle per day
    charger_power_kw : float
        Charging power per charger (kW)
    efficiency_kwh_per_mile : float
        Vehicle energy consumption (kWh/mile)
    num_chargers : int, optional
        Number of chargers available. If None, assumes 1 charger per vehicle.
        
    Returns:
    --------
    Dict containing:
        - 'total_daily_kwh': Total energy delivered (kWh)
        - 'peak_demand_kw': Maximum 15-minute average demand (kW)
        - 'hourly_energy': Dict mapping hour (0-23) to kWh delivered in that hour
        - 'charging_sessions': List of dicts with start/end times for each vehicle
        
    Methodology:
    ------------
    1. Calculate energy needed per vehicle: daily_miles × efficiency
    2. Calculate charging duration: energy_needed / charger_power
    3. For each returning vehicle:
       a. Find earliest available charger
       b. If all chargers busy, vehicle queues until one becomes available
       c. Record charging session (start, end, energy, TOU period exposure)
    4. Aggregate energy by hour for TOU rate calculations
    5. Calculate peak 15-minute demand by sampling at 15-min intervals
    
    Queuing Example:
    ----------------
    If 10 vehicles return at 5pm but only 5 chargers available:
    - Vehicles 1-5 start charging immediately at 5pm
    - Vehicles 6-10 queue and start charging as chargers become available
    - This queuing can push charging into higher-cost TOU periods
    """
    # Default: 1 charger per vehicle (no queuing)
    if num_chargers is None:
        num_chargers = fleet_size
    
    # Calculate energy needed per vehicle (kWh)
    energy_per_vehicle = daily_miles_per_vehicle * efficiency_kwh_per_mile
    
    # Calculate charging duration (hours)
    charging_duration_hours = energy_per_vehicle / charger_power_kw
    
    # Track when each charger becomes available
    charger_available_times = [0.0] * num_chargers
    
    # Record all charging sessions
    charging_sessions = []
    
    # Process each vehicle return in chronological order
    for return_time in vehicle_returns:
        # Find earliest available charger
        earliest_available_time = min(charger_available_times)
        earliest_charger_idx = charger_available_times.index(earliest_available_time)
        
        # Actual charging start time (max of return time and charger availability)
        actual_start = max(return_time, earliest_available_time)
        actual_end = actual_start + charging_duration_hours
        
        # Cap end time at 24 hours (midnight)
        actual_end_capped = min(actual_end, 24.0)
        
        # Update charger availability
        charger_available_times[earliest_charger_idx] = actual_end
        
        # Record session
        charging_sessions.append({
            'requested_start': return_time,
            'actual_start': actual_start,
            'actual_end': actual_end_capped,
            'charger_id': earliest_charger_idx,
            'energy_kwh': energy_per_vehicle,
            'power_kw': charger_power_kw
        })
    
    # Calculate total daily energy (only count energy delivered before midnight)
    total_daily_kwh = sum(
        session['energy_kwh'] * (
            (min(session['actual_end'], 24.0) - session['actual_start']) / 
            charging_duration_hours
        )
        for session in charging_sessions
        if session['actual_start'] < 24.0
    )
    
    # Calculate hourly energy distribution for TOU rate calculations
    hourly_energy = {hour: 0.0 for hour in range(24)}
    
    for session in charging_sessions:
        if session['actual_start'] >= 24.0:
            continue
            
        # For each hour the session spans
        session_start_hour = int(session['actual_start'])
        session_end_hour = int(math.ceil(min(session['actual_end'], 24.0)))
        
        for hour in range(session_start_hour, min(session_end_hour, 24)):
            # Calculate overlap between session and this hour
            hour_start = float(hour)
            hour_end = float(hour + 1)
            
            overlap_start = max(session['actual_start'], hour_start)
            overlap_end = min(min(session['actual_end'], 24.0), hour_end)
            
            if overlap_end > overlap_start:
                # Energy delivered during this hour (kWh)
                hour_kwh = (overlap_end - overlap_start) * session['power_kw']
                hourly_energy[hour] += hour_kwh
    
    # Calculate peak 15-minute demand (kW)
    # Sample every 15 minutes to find maximum concurrent charging load
    peak_demand_kw = 0.0
    time_step = 0.25  # 15 minutes = 0.25 hours
    
    for sample_time in [i * time_step for i in range(int(24 / time_step))]:
        # Sum power of all sessions active at this time
        concurrent_power = sum(
            session['power_kw']
            for session in charging_sessions
            if session['actual_start'] <= sample_time < min(session['actual_end'], 24.0)
        )
        peak_demand_kw = max(peak_demand_kw, concurrent_power)
    
    return {
        'total_daily_kwh': total_daily_kwh,
        'peak_demand_kw': peak_demand_kw,
        'hourly_energy': hourly_energy,
        'charging_sessions': charging_sessions
    }


def calculate_electricity_cost(hourly_energy: Dict[int, float],
                                peak_demand_kw: float,
                                rate_structure: Dict,
                                operating_days: int = 250) -> Dict:
    """
    Calculate annual electricity costs under specified PG&E rate structure.
    
    This function implements PG&E BEV-2 Secondary rate calculations including:
    - Subscription-based demand charges (50 kW blocks)
    - Time-of-use energy charges (peak, off-peak, super off-peak)
    
    Parameters:
    -----------
    hourly_energy : Dict[int, float]
        Energy delivered (kWh) in each hour of the day (keys 0-23)
    peak_demand_kw : float
        Maximum 15-minute average demand (kW) for the day
    rate_structure : Dict
        Rate structure dictionary from RATE_STRUCTURES
    operating_days : int
        Number of operating days per year (default 250 = weekdays only)
        
    Returns:
    --------
    Dict containing:
        - 'subscription_charge': Annual subscription/demand charge ($)
        - 'energy_charge_peak': Annual peak period energy cost ($)
        - 'energy_charge_off_peak': Annual off-peak period energy cost ($)
        - 'energy_charge_super_off_peak': Annual super off-peak energy cost ($)
        - 'total_energy_charge': Total annual energy cost ($)
        - 'total_annual_cost': Total annual electricity cost ($)
        - 'cost_per_kwh': Average cost per kWh ($/kWh)
        
    Rate Structure Details:
    ----------------------
    Subscription Charge:
    - Charged in 50 kW blocks
    - Based on peak demand: subscription_blocks = ceiling(peak_demand / 50)
    - Annual cost = blocks × $/block/month × 12 months
    
    Energy Charges:
    - Peak (4pm-9pm): Highest $/kWh rate
    - Off-peak (other hours): Medium $/kWh rate
    - Super off-peak (9am-2pm): Lowest $/kWh rate
    - Annual cost = Σ(hourly_kWh × rate × operating_days)
    
    Example Calculation:
    -------------------
    For peak_demand = 175 kW under Current BEV-2:
    - Subscription blocks = ceiling(175/50) = 4 blocks
    - Annual subscription = 4 × $95.56 × 12 = $4,587
    
    For 100 kWh delivered during peak hours:
    - Daily peak energy cost = 100 × $0.3972 = $39.72
    - Annual peak energy cost = $39.72 × 250 days = $9,930
    """
    # Calculate subscription level (50 kW blocks, round up)
    subscription_blocks = math.ceil(peak_demand_kw / 50.0)
    annual_subscription_charge = (
        subscription_blocks * 
        rate_structure['subscription_per_50kw_month'] * 
        12  # months per year
    )
    
    # Allocate hourly energy to TOU periods
    peak_kwh = sum(hourly_energy[h] for h in TOU_PERIODS['peak'])
    super_off_peak_kwh = sum(hourly_energy[h] for h in TOU_PERIODS['super_off_peak'])
    off_peak_kwh = sum(hourly_energy[h] for h in TOU_PERIODS['off_peak'])
    
    # Calculate annual energy costs by TOU period
    annual_peak_cost = peak_kwh * rate_structure['peak_rate'] * operating_days
    annual_super_off_peak_cost = (
        super_off_peak_kwh * 
        rate_structure['super_off_peak_rate'] * 
        operating_days
    )
    annual_off_peak_cost = (
        off_peak_kwh * 
        rate_structure['off_peak_rate'] * 
        operating_days
    )
    
    # Total energy charge
    total_energy_charge = (
        annual_peak_cost + 
        annual_off_peak_cost + 
        annual_super_off_peak_cost
    )
    
    # Total annual cost
    total_annual_cost = annual_subscription_charge + total_energy_charge
    
    # Calculate average cost per kWh
    total_daily_kwh = sum(hourly_energy.values())
    annual_kwh = total_daily_kwh * operating_days
    cost_per_kwh = total_annual_cost / annual_kwh if annual_kwh > 0 else 0
    
    return {
        'subscription_charge': annual_subscription_charge,
        'energy_charge_peak': annual_peak_cost,
        'energy_charge_off_peak': annual_off_peak_cost,
        'energy_charge_super_off_peak': annual_super_off_peak_cost,
        'total_energy_charge': total_energy_charge,
        'total_annual_cost': total_annual_cost,
        'cost_per_kwh': cost_per_kwh,
        'annual_kwh': annual_kwh
    }


def calculate_ice_fuel_cost(daily_miles: float,
                             efficiency_gal_per_mile: float,
                             fuel_type: str,
                             operating_days: int = 250) -> float:
    """
    Calculate annual fuel cost for ICE/diesel vehicle.
    
    Parameters:
    -----------
    daily_miles : float
        Miles driven per day
    efficiency_gal_per_mile : float
        Fuel consumption (gallons/mile)
    fuel_type : str
        'gasoline' or 'diesel'
    operating_days : int
        Operating days per year
        
    Returns:
    --------
    float : Annual fuel cost ($)
    """
    daily_gallons = daily_miles * efficiency_gal_per_mile
    fuel_price = FUEL_PRICES[fuel_type]
    annual_fuel_cost = daily_gallons * fuel_price * operating_days
    
    return annual_fuel_cost


def calculate_tco(vehicle_type: str,
                  fleet_size: int,
                  daily_miles: float,
                  ev_electricity_cost: float,
                  ice_fuel_cost: float,
                  ev_specs: Dict,
                  ice_specs: Dict) -> Dict:
    """
    Calculate 10-year total cost of ownership for EV vs. ICE fleet.
    
    TCO includes:
    - Vehicle capital costs
    - Charging infrastructure (EV only)
    - Fuel/electricity costs (with 3% annual escalation)
    - Maintenance, insurance, taxes/fees
    
    All costs discounted to present value at 8% discount rate.
    
    Parameters:
    -----------
    vehicle_type : str
        'Class_2B_Van', 'Transit_Bus', or 'Class_8_Truck'
    fleet_size : int
        Number of vehicles
    daily_miles : float
        Daily miles per vehicle
    ev_electricity_cost : float
        Annual electricity cost for EV fleet (Year 1)
    ice_fuel_cost : float
        Annual fuel cost for ICE fleet (Year 1)
    ev_specs : Dict
        EV specifications from VEHICLE_SPECIFICATIONS
    ice_specs : Dict
        ICE specifications from VEHICLE_SPECIFICATIONS
        
    Returns:
    --------
    Dict containing NPV costs for EV and ICE over 10 years
    """
    analysis_years = FINANCIAL_PARAMS['analysis_period_years']
    discount_rate = FINANCIAL_PARAMS['discount_rate']
    fuel_escalation = FUEL_PRICES['escalation_rate']
    operating_days = FINANCIAL_PARAMS['operating_days_per_year']
    
    # Get operating costs
    vehicle_params = VEHICLE_SPECIFICATIONS[vehicle_type]
    
    # Calculate annual miles
    annual_miles = daily_miles * fleet_size * operating_days
    
    # ==== EV COSTS ====
    # Capital costs (Year 0)
    ev_vehicle_capital = ev_specs['net_price'] * fleet_size
    
    # Infrastructure costs (Year 0)
    # Assume 1 charger per vehicle for simplicity
    # (More sophisticated analysis could optimize charger-to-vehicle ratio)
    num_chargers = fleet_size
    ev_infrastructure_cost = ev_specs['charger_cost'] * num_chargers
    
    # Total Year 0 costs
    ev_year0_cost = ev_vehicle_capital + ev_infrastructure_cost
    
    # Annual operating costs (discounted)
    ev_annual_opex_npv = 0
    for year in range(1, analysis_years + 1):
        # Electricity cost (escalates at fuel_escalation rate)
        electricity = ev_electricity_cost * ((1 + fuel_escalation) ** (year - 1))
        
        # Maintenance, insurance, taxes (per mile, escalate at 3%)
        maintenance = (vehicle_params['maintenance_ev'] * annual_miles * 
                      ((1 + fuel_escalation) ** (year - 1)))
        insurance = (vehicle_params['insurance_ev'] * annual_miles * 
                    ((1 + fuel_escalation) ** (year - 1)))
        taxes = (vehicle_params['tax_fees_ev'] * annual_miles * 
                ((1 + fuel_escalation) ** (year - 1)))
        
        year_opex = electricity + maintenance + insurance + taxes
        
        # Discount to present value
        discount_factor = 1 / ((1 + discount_rate) ** year)
        ev_annual_opex_npv += year_opex * discount_factor
    
    ev_total_npv = ev_year0_cost + ev_annual_opex_npv
    
    # ==== ICE COSTS ====
    # Capital costs (Year 0)
    ice_vehicle_capital = ice_specs['net_price'] * fleet_size
    
    # No infrastructure costs for ICE (existing fuel stations)
    ice_year0_cost = ice_vehicle_capital
    
    # Annual operating costs (discounted)
    ice_annual_opex_npv = 0
    for year in range(1, analysis_years + 1):
        # Fuel cost (escalates)
        fuel = ice_fuel_cost * ((1 + fuel_escalation) ** (year - 1))
        
        # Operating costs
        maintenance = (vehicle_params['maintenance_ice'] * annual_miles * 
                      ((1 + fuel_escalation) ** (year - 1)))
        insurance = (vehicle_params['insurance_ice'] * annual_miles * 
                    ((1 + fuel_escalation) ** (year - 1)))
        taxes = (vehicle_params['tax_fees_ice'] * annual_miles * 
                ((1 + fuel_escalation) ** (year - 1)))
        
        year_opex = fuel + maintenance + insurance + taxes
        
        discount_factor = 1 / ((1 + discount_rate) ** year)
        ice_annual_opex_npv += year_opex * discount_factor
    
    ice_total_npv = ice_year0_cost + ice_annual_opex_npv
    
    # Calculate per-mile costs
    total_miles_10yr = annual_miles * analysis_years
    ev_cost_per_mile = ev_total_npv / total_miles_10yr
    ice_cost_per_mile = ice_total_npv / total_miles_10yr
    
    return {
        'EV': {
            'capital_npv': ev_year0_cost,
            'opex_npv': ev_annual_opex_npv,
            'total_npv': ev_total_npv,
            'cost_per_mile': ev_cost_per_mile
        },
        'ICE': {
            'capital_npv': ice_year0_cost,
            'opex_npv': ice_annual_opex_npv,
            'total_npv': ice_total_npv,
            'cost_per_mile': ice_cost_per_mile
        },
        'difference': {
            'npv': ev_total_npv - ice_total_npv,
            'cost_per_mile': ev_cost_per_mile - ice_cost_per_mile,
            'percent': ((ev_total_npv - ice_total_npv) / ice_total_npv * 100)
        }
    }


# ==============================================================================
# SECTION 6: MAIN SIMULATION LOOP
# ==============================================================================

def run_full_analysis(output_dir: str = "output"):
    """
    Run complete TCO analysis for all vehicle types, fleet sizes, and rate structures.
    
    This is the main entry point that:
    1. Creates output directory
    2. Loops through all scenarios (vehicle × fleet × mileage × charging × rate)
    3. Runs Monte Carlo simulations (100 iterations per scenario)
    4. Calculates TCO for each scenario
    5. Saves results to CSV files
    
    Output Files:
    ------------
    - class2b_van_tco_results_[timestamp].csv
    - transit_bus_tco_results_[timestamp].csv  
    - class8_truck_tco_results_[timestamp].csv
    
    Each file contains columns:
    - Vehicle_Type, Fleet_Size, Daily_Mileage, Charging_Scenario
    - Electricity_Rate, Annual_Fuel_Cost_Year1, Annual_kWh
    - Maintenance_Cost_Per_Mile, Insurance_Cost_Per_Mile, TaxFees_Cost_Per_Mile
    - Fuel_Cost_Per_Mile, Total_Cost_Per_Mile, Total_10yr_NPV
    """
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    print("="*80)
    print("COMMERCIAL FLEET TCO ANALYSIS - MONTE CARLO SIMULATION")
    print("="*80)
    print(f"\nStarting analysis at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Output directory: {output_dir}/")
    print(f"Iterations per scenario: 100")
    print()
    
    # Process each vehicle type
    for vehicle_type, scenarios in FLEET_SCENARIOS.items():
        print(f"\n{'='*80}")
        print(f"Processing: {vehicle_type}")
        print(f"{'='*80}")
        
        results = []
        total_scenarios = len(scenarios) * 2 * len(RATE_STRUCTURES)  # FIFO + Optimized × rates
        scenario_count = 0
        
        vehicle_specs = VEHICLE_SPECIFICATIONS[vehicle_type]
        ev_specs = vehicle_specs['EV']
        ice_specs = vehicle_specs['ICE']
        
        # Loop through fleet configurations
        for scenario in scenarios:
            fleet_size = scenario['fleet_size']
            daily_miles = scenario['daily_miles_per_vehicle']
            
            print(f"\n  Fleet {fleet_size} vehicles × {daily_miles} miles/day:")
            
            # Calculate ICE fuel cost (same for all charging scenarios/rates)
            ice_annual_fuel_cost = calculate_ice_fuel_cost(
                daily_miles * fleet_size,  # Total fleet daily miles
                ice_specs['efficiency_gal_per_mile'],
                ice_specs['fuel_type']
            )
            
            # Loop through charging scenarios
            for charging_scenario in ['FIFO', 'Overnight_Optimized']:
                # Loop through rate structures  
                for rate_name, rate_structure in RATE_STRUCTURES.items():
                    scenario_count += 1
                    print(f"    [{scenario_count}/{total_scenarios}] {charging_scenario} / {rate_name}...", end=" ")
                    
                    # Run Monte Carlo simulations (100 iterations)
                    iteration_results = []
                    
                    for iteration in range(100):
                        # Generate vehicle returns
                        if charging_scenario == 'FIFO':
                            vehicle_returns = generate_vehicle_returns_fifo(
                                fleet_size, 
                                seed=iteration  # Different seed per iteration
                            )
                        else:  # Overnight_Optimized
                            vehicle_returns = generate_vehicle_returns_overnight_optimized(
                                fleet_size,
                                daily_miles,
                                ev_specs['efficiency_kwh_per_mile']
                            )
                        
                        # Simulate charging
                        charging_results = simulate_charging_session(
                            vehicle_returns,
                            fleet_size,
                            daily_miles,
                            ev_specs['charger_power_kw'],
                            ev_specs['efficiency_kwh_per_mile']
                        )
                        
                        # Calculate electricity cost under this rate
                        elec_cost = calculate_electricity_cost(
                            charging_results['hourly_energy'],
                            charging_results['peak_demand_kw'],
                            rate_structure
                        )
                        
                        iteration_results.append({
                            'annual_electricity_cost': elec_cost['total_annual_cost'],
                            'annual_kwh': elec_cost['annual_kwh'],
                            'cost_per_kwh': elec_cost['cost_per_kwh']
                        })
                    
                    # Calculate mean results across iterations
                    mean_elec_cost = statistics.mean(
                        [r['annual_electricity_cost'] for r in iteration_results]
                    )
                    mean_kwh = statistics.mean(
                        [r['annual_kwh'] for r in iteration_results]
                    )
                    mean_cost_per_kwh = statistics.mean(
                        [r['cost_per_kwh'] for r in iteration_results]
                    )
                    
                    # Calculate TCO
                    tco = calculate_tco(
                        vehicle_type,
                        fleet_size,
                        daily_miles,
                        mean_elec_cost,
                        ice_annual_fuel_cost,
                        ev_specs,
                        ice_specs
                    )
                    
                    # Store result
                    results.append({
                        'Vehicle_Type': f"EV_{ev_specs['model'].split()[0]}",
                        'Fleet_Size': fleet_size,
                        'Daily_Mileage': daily_miles,
                        'Charging_Scenario': charging_scenario,
                        'Electricity_Rate': rate_name,
                        'Annual_Fuel_Cost_Year1': mean_elec_cost,
                        'Annual_kWh': mean_kwh,
                        'Fuel_Cost_Per_Mile': mean_cost_per_kwh * ev_specs['efficiency_kwh_per_mile'],
                        'Maintenance_Cost_Per_Mile': vehicle_specs['maintenance_ev'],
                        'Insurance_Cost_Per_Mile': vehicle_specs['insurance_ev'],
                        'TaxFees_Cost_Per_Mile': vehicle_specs['tax_fees_ev'],
                        'Total_Cost_Per_Mile': tco['EV']['cost_per_mile'],
                        'Total_10yr_NPV': tco['EV']['total_npv'],
                        'Total_Miles': daily_miles * fleet_size * FINANCIAL_PARAMS['operating_days_per_year']
                    })
                    
                    print(f"✓ ${mean_elec_cost:,.0f}/yr")
            
            # Also add ICE comparison results
            # (Same across all charging scenarios and rates)
            annual_miles = daily_miles * fleet_size * FINANCIAL_PARAMS['operating_days_per_year']
            
            results.append({
                'Vehicle_Type': f"ICE_{ice_specs['model'].split()[0]}",
                'Fleet_Size': fleet_size,
                'Daily_Mileage': daily_miles,
                'Charging_Scenario': 'N/A',
                'Electricity_Rate': 'N/A',
                'Annual_Fuel_Cost_Year1': ice_annual_fuel_cost,
                'Annual_kWh': 0,
                'Fuel_Cost_Per_Mile': ice_annual_fuel_cost / annual_miles,
                'Maintenance_Cost_Per_Mile': vehicle_specs['maintenance_ice'],
                'Insurance_Cost_Per_Mile': vehicle_specs['insurance_ice'],
                'TaxFees_Cost_Per_Mile': vehicle_specs['tax_fees_ice'],
                'Total_Cost_Per_Mile': ice_annual_fuel_cost / annual_miles + 
                                       vehicle_specs['maintenance_ice'] + 
                                       vehicle_specs['insurance_ice'] + 
                                       vehicle_specs['tax_fees_ice'],
                'Total_10yr_NPV': 0,  # Would calculate separately
                'Total_Miles': annual_miles
            })
        
        # Save results to CSV
        output_filename = f"{vehicle_type.lower()}_tco_results_{timestamp}.csv"
        output_path = os.path.join(output_dir, output_filename)
        
        # Write CSV
        if results:
            fieldnames = results[0].keys()
            with open(output_path, 'w', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results)
            
            print(f"\n  ✓ Results saved to: {output_filename}")
        
    print(f"\n{'='*80}")
    print(f"Analysis complete at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"All output files saved to: {output_dir}/")
    print(f"{'='*80}\n")


# ==============================================================================
# SECTION 7: COMMAND LINE INTERFACE
# ==============================================================================

if __name__ == "__main__":
    import sys
    
    print(__doc__)
    
    if len(sys.argv) > 1:
        output_directory = sys.argv[1]
    else:
        output_directory = "output"
    
    print(f"\nOutput will be saved to: {output_directory}/\n")
    print("Starting analysis in 3 seconds...")
    print("Press Ctrl+C to cancel\n")
    
    import time
    try:
        time.sleep(3)
        run_full_analysis(output_directory)
    except KeyboardInterrupt:
        print("\n\nAnalysis cancelled by user.\n")
        sys.exit(0)
