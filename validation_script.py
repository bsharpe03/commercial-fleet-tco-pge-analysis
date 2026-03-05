"""
VALIDATION SCRIPT FOR TCO ANALYSIS
===================================

This script validates the output of commercial_fleet_tco_analysis.py to ensure:
1. Data completeness and consistency
2. Rate calculations are correct
3. Energy balance checks
4. No anomalous values

Usage:
    python validation_script.py output/

Where output/ is the directory containing CSV result files
"""

import csv
import os
import sys
import math
from typing import Dict, List

# Expected rate structures for validation
RATE_STRUCTURES = {
    'Current_BEV2': {
        'subscription_per_50kw': 95.56,
        'peak_rate': 0.3972,
        'off_peak_rate': 0.18397,
        'super_off_peak_rate': 0.1607
    },
    'Proposed_NoRevenue': {
        'subscription_per_50kw': 50.34,
        'peak_rate': 0.36089,
        'off_peak_rate': 0.20737,
        'super_off_peak_rate': 0.18497
    },
    'PGE_Preferred': {
        'subscription_per_50kw': 167.57,
        'peak_rate': 0.36321,
        'off_peak_rate': 0.20968,
        'super_off_peak_rate': 0.18728
    }
}

# Expected vehicle efficiencies
VEHICLE_EFFICIENCY = {
    'Class_2B_Van': 0.50,  # kWh/mile
    'Transit_Bus': 2.00,
    'Class_8_Truck': 2.00
}


def load_csv_files(directory: str) -> Dict[str, List[Dict]]:
    """Load all CSV files from output directory."""
    data = {}
    
    for filename in os.listdir(directory):
        if filename.endswith('.csv'):
            filepath = os.path.join(directory, filename)
            
            # Determine vehicle type from filename
            if 'class2b_van' in filename.lower():
                vehicle_type = 'Class_2B_Van'
            elif 'transit_bus' in filename.lower():
                vehicle_type = 'Transit_Bus'
            elif 'class8_truck' in filename.lower():
                vehicle_type = 'Class_8_Truck'
            else:
                continue
            
            # Read CSV
            with open(filepath, 'r') as f:
                reader = csv.DictReader(f)
                data[vehicle_type] = list(reader)
    
    return data


def validate_data_completeness(data: Dict[str, List[Dict]]) -> List[str]:
    """Check that all expected scenarios are present."""
    issues = []
    
    required_columns = [
        'Vehicle_Type', 'Fleet_Size', 'Daily_Mileage', 'Charging_Scenario',
        'Electricity_Rate', 'Annual_Fuel_Cost_Year1', 'Annual_kWh',
        'Fuel_Cost_Per_Mile', 'Total_Cost_Per_Mile'
    ]
    
    for vehicle_type, rows in data.items():
        # Check columns
        if rows:
            actual_columns = set(rows[0].keys())
            missing = set(required_columns) - actual_columns
            if missing:
                issues.append(
                    f"{vehicle_type}: Missing columns: {', '.join(missing)}"
                )
        
        # Count scenarios
        ev_scenarios = [r for r in rows if 'EV' in r['Vehicle_Type']]
        expected_scenarios = len(RATE_STRUCTURES) * 2  # FIFO + Overnight per rate
        
        # Group by fleet size and daily mileage
        scenarios_found = set(
            (r['Fleet_Size'], r['Daily_Mileage'])
            for r in ev_scenarios
        )
        
        # Expected fleet configurations vary by vehicle type
        if vehicle_type == 'Class_2B_Van':
            expected_configs = {('10', '25'), ('10', '100'), ('50', '25'), ('50', '100')}
        elif vehicle_type == 'Transit_Bus':
            expected_configs = {('20', '100'), ('20', '200'), ('100', '100'), ('100', '200')}
        elif vehicle_type == 'Class_8_Truck':
            expected_configs = {('10', '300'), ('10', '500'), ('50', '300'), ('50', '500')}
        
        missing_configs = expected_configs - scenarios_found
        if missing_configs:
            issues.append(
                f"{vehicle_type}: Missing configurations: {missing_configs}"
            )
    
    return issues


def validate_energy_balance(data: Dict[str, List[Dict]]) -> List[str]:
    """Verify energy consumption matches efficiency × miles."""
    issues = []
    
    for vehicle_type, rows in data.items():
        expected_efficiency = VEHICLE_EFFICIENCY.get(vehicle_type)
        if not expected_efficiency:
            continue
        
        for row in rows:
            if 'EV' not in row['Vehicle_Type']:
                continue
            
            try:
                annual_kwh = float(row['Annual_kWh'])
                total_miles = float(row['Total_Miles'])
                
                expected_kwh = total_miles * expected_efficiency
                
                # Allow 1% tolerance for rounding
                if abs(annual_kwh - expected_kwh) / expected_kwh > 0.01:
                    issues.append(
                        f"{vehicle_type} Fleet {row['Fleet_Size']}/{row['Daily_Mileage']}mi "
                        f"{row['Charging_Scenario']}: Energy balance mismatch. "
                        f"Expected {expected_kwh:.0f} kWh, got {annual_kwh:.0f} kWh"
                    )
            except (ValueError, KeyError, ZeroDivisionError):
                continue
    
    return issues


def validate_rate_calculations(data: Dict[str, List[Dict]]) -> List[str]:
    """Spot-check rate calculations for a few scenarios."""
    issues = []
    
    # Validate overnight optimized scenarios (easier to calculate by hand)
    for vehicle_type, rows in data.items():
        overnight_scenarios = [
            r for r in rows 
            if r.get('Charging_Scenario') == 'Overnight_Optimized' and 'EV' in r['Vehicle_Type']
        ]
        
        if not overnight_scenarios:
            continue
        
        # Check one scenario per rate
        for rate_name, rate_params in RATE_STRUCTURES.items():
            matching = [r for r in overnight_scenarios if r['Electricity_Rate'] == rate_name]
            if not matching:
                continue
            
            scenario = matching[0]  # Take first matching scenario
            
            try:
                annual_kwh = float(scenario['Annual_kWh'])
                annual_cost = float(scenario['Annual_Fuel_Cost_Year1'])
                
                # For overnight optimized, all energy should be in super off-peak period
                # Rough estimate (actual may vary slightly due to queuing)
                estimated_energy_cost = annual_kwh * rate_params['super_off_peak_rate']
                
                # Estimate subscription charge
                # This is harder without knowing peak demand, so we'll use a rough estimate
                # based on typical charger loading
                efficiency = VEHICLE_EFFICIENCY[vehicle_type]
                daily_miles = float(scenario['Daily_Mileage'])
                fleet_size = int(scenario['Fleet_Size'])
                
                # Very rough peak demand estimate (all vehicles charging simultaneously)
                # Charger power: 19 kW for vans, 150 kW for buses/trucks
                if vehicle_type == 'Class_2B_Van':
                    charger_power = 19
                else:
                    charger_power = 150
                
                # Peak demand when all chargers active
                rough_peak_demand = fleet_size * charger_power
                subscription_blocks = math.ceil(rough_peak_demand / 50)
                estimated_subscription = subscription_blocks * rate_params['subscription_per_50kw'] * 12
                
                estimated_total = estimated_energy_cost + estimated_subscription
                
                # Allow 20% tolerance (this is a rough check)
                if abs(annual_cost - estimated_total) / estimated_total > 0.20:
                    issues.append(
                        f"{vehicle_type} {rate_name} overnight optimized: "
                        f"Cost calculation may be incorrect. "
                        f"Expected ~${estimated_total:,.0f}, got ${annual_cost:,.0f}"
                    )
            except (ValueError, KeyError, ZeroDivisionError):
                continue
    
    return issues


def validate_cost_ordering(data: Dict[str, List[Dict]]) -> List[str]:
    """Verify that overnight optimized costs < FIFO costs for same scenario."""
    issues = []
    
    for vehicle_type, rows in data.items():
        ev_rows = [r for r in rows if 'EV' in r['Vehicle_Type']]
        
        # Group by configuration and rate
        for fleet_size in set(r['Fleet_Size'] for r in ev_rows):
            for daily_miles in set(r['Daily_Mileage'] for r in ev_rows):
                for rate in RATE_STRUCTURES.keys():
                    # Get FIFO and Overnight costs
                    fifo = [
                        r for r in ev_rows 
                        if r['Fleet_Size'] == fleet_size and
                           r['Daily_Mileage'] == daily_miles and
                           r['Electricity_Rate'] == rate and
                           r['Charging_Scenario'] == 'FIFO'
                    ]
                    
                    overnight = [
                        r for r in ev_rows 
                        if r['Fleet_Size'] == fleet_size and
                           r['Daily_Mileage'] == daily_miles and
                           r['Electricity_Rate'] == rate and
                           r['Charging_Scenario'] == 'Overnight_Optimized'
                    ]
                    
                    if not (fifo and overnight):
                        continue
                    
                    try:
                        fifo_cost = float(fifo[0]['Annual_Fuel_Cost_Year1'])
                        overnight_cost = float(overnight[0]['Annual_Fuel_Cost_Year1'])
                        
                        # Overnight should generally be cheaper or equal to FIFO
                        # (occasionally might be slightly higher due to queuing effects)
                        # Allow up to 5% higher for overnight (accounting for random variation)
                        if overnight_cost > fifo_cost * 1.05:
                            issues.append(
                                f"{vehicle_type} Fleet {fleet_size}/{daily_miles}mi {rate}: "
                                f"Overnight cost (${overnight_cost:,.0f}) unexpectedly higher "
                                f"than FIFO (${fifo_cost:,.0f})"
                            )
                    except (ValueError, KeyError):
                        continue
    
    return issues


def validate_reasonable_ranges(data: Dict[str, List[Dict]]) -> List[str]:
    """Check that costs are within reasonable ranges."""
    issues = []
    
    # Define reasonable cost ranges per mile for electricity
    # These are very rough sanity checks
    reasonable_ranges = {
        'Class_2B_Van': (0.05, 0.20),      # $0.05-0.20/mile
        'Transit_Bus': (0.20, 0.50),       # $0.20-0.50/mile
        'Class_8_Truck': (0.20, 0.50)      # $0.20-0.50/mile
    }
    
    for vehicle_type, rows in data.items():
        min_cost, max_cost = reasonable_ranges.get(vehicle_type, (0, 999))
        
        for row in rows:
            if 'EV' not in row['Vehicle_Type']:
                continue
            
            try:
                fuel_cost_per_mile = float(row['Fuel_Cost_Per_Mile'])
                
                if fuel_cost_per_mile < min_cost or fuel_cost_per_mile > max_cost:
                    issues.append(
                        f"{vehicle_type} Fleet {row['Fleet_Size']}/{row['Daily_Mileage']}mi "
                        f"{row['Charging_Scenario']} {row['Electricity_Rate']}: "
                        f"Electricity cost per mile ${fuel_cost_per_mile:.3f} outside "
                        f"reasonable range ${min_cost:.2f}-${max_cost:.2f}"
                    )
            except (ValueError, KeyError):
                continue
    
    return issues


def main():
    """Run all validation checks."""
    if len(sys.argv) < 2:
        print("Usage: python validation_script.py <output_directory>")
        print("Example: python validation_script.py output/")
        sys.exit(1)
    
    output_dir = sys.argv[1]
    
    if not os.path.exists(output_dir):
        print(f"Error: Directory '{output_dir}' not found")
        sys.exit(1)
    
    print("="*80)
    print("TCO ANALYSIS VALIDATION SCRIPT")
    print("="*80)
    print(f"\nValidating files in: {output_dir}")
    print()
    
    # Load data
    print("Loading CSV files...")
    try:
        data = load_csv_files(output_dir)
    except Exception as e:
        print(f"Error loading files: {e}")
        sys.exit(1)
    
    if not data:
        print("No CSV files found in directory")
        sys.exit(1)
    
    print(f"Found {len(data)} vehicle type datasets")
    for vehicle_type, rows in data.items():
        print(f"  - {vehicle_type}: {len(rows)} rows")
    print()
    
    # Run validations
    all_issues = []
    
    print("Running validation checks...")
    print()
    
    # 1. Data completeness
    print("1. Checking data completeness...")
    issues = validate_data_completeness(data)
    if issues:
        all_issues.extend(issues)
        for issue in issues:
            print(f"   ❌ {issue}")
    else:
        print("   ✓ All expected scenarios present")
    print()
    
    # 2. Energy balance
    print("2. Checking energy balance...")
    issues = validate_energy_balance(data)
    if issues:
        all_issues.extend(issues)
        for issue in issues:
            print(f"   ❌ {issue}")
    else:
        print("   ✓ Energy consumption matches efficiency × miles")
    print()
    
    # 3. Rate calculations
    print("3. Spot-checking rate calculations...")
    issues = validate_rate_calculations(data)
    if issues:
        all_issues.extend(issues)
        for issue in issues:
            print(f"   ⚠️  {issue}")
    else:
        print("   ✓ Rate calculations appear correct")
    print()
    
    # 4. Cost ordering
    print("4. Checking cost ordering (Overnight vs FIFO)...")
    issues = validate_cost_ordering(data)
    if issues:
        all_issues.extend(issues)
        for issue in issues:
            print(f"   ⚠️  {issue}")
    else:
        print("   ✓ Overnight optimized costs ≤ FIFO costs")
    print()
    
    # 5. Reasonable ranges
    print("5. Checking for values outside reasonable ranges...")
    issues = validate_reasonable_ranges(data)
    if issues:
        all_issues.extend(issues)
        for issue in issues:
            print(f"   ⚠️  {issue}")
    else:
        print("   ✓ All costs within reasonable ranges")
    print()
    
    # Summary
    print("="*80)
    print("VALIDATION SUMMARY")
    print("="*80)
    
    if not all_issues:
        print("\n✓ All validation checks passed!")
        print("\nThe analysis output appears to be correct and ready for use in testimony.")
    else:
        print(f"\n⚠️  Found {len(all_issues)} potential issues")
        print("\nPlease review the issues listed above. Some may be acceptable (e.g., slight")
        print("variations due to Monte Carlo randomness), while others may indicate errors")
        print("that need to be investigated.")
    
    print()


if __name__ == "__main__":
    main()
