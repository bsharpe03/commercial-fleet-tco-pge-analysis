# Commercial Fleet TCO Analysis - PG&E Rate Impact Study

**Analysis conducted by Atlas Public Policy for NRDC**  
**Purpose:** Formal testimony in PG&E General Rate Case proceeding

---

## Overview

This repository contains the complete analytical methodology and code used to evaluate the impact of proposed PG&E commercial electric vehicle rate changes on fleet electrification economics. The analysis supports NRDC's testimony demonstrating how rate structure changes affect total cost of ownership (TCO) for commercial fleets.

## Executive Summary of Findings

- **Current BEV-2 rates** enable commercial EV adoption across vehicle classes
- **Proposed rate changes** increase electricity costs by 3-9% (Proposed) to 18-24% (PGE Preferred)
- **Medium/heavy-duty fleets** (50-100 vehicles) face $34K-$361K annual cost increases under PGE Preferred
- **TCO impacts** vary by vehicle class: vans maintain cost parity; buses/trucks face increased premiums

## Repository Contents

```
commercial-fleet-tco/
├── commercial_fleet_tco_analysis.py   # Main simulation script
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── METHODOLOGY.md                     # Detailed methodology documentation
├── validation_script.py               # Output validation tool
├── github_setup_guide.md             # GitHub instructions for first-time users
└── output/                           # Results directory (created on first run)
    ├── class2b_van_tco_results_*.csv
    ├── transit_bus_tco_results_*.csv
    └── class8_truck_tco_results_*.csv
```

## Quick Start

### Prerequisites

- Python 3.8 or higher
- Basic familiarity with command line/terminal

### Installation

1. **Clone this repository:**
   ```bash
   git clone https://github.com/[organization]/commercial-fleet-tco.git
   cd commercial-fleet-tco
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Analysis

**Run the complete analysis:**
```bash
python commercial_fleet_tco_analysis.py
```

This will:
- Simulate all vehicle types (Class 2B vans, transit buses, Class 8 trucks)
- Test all fleet configurations (10, 20, 50, 100 vehicles)
- Evaluate both charging scenarios (FIFO and Overnight Optimized)
- Calculate costs under all rate structures (Current BEV-2, Proposed, PGE Preferred)
- Run 100 Monte Carlo iterations per scenario for statistical rigor
- Save results to `output/` directory

**Expected runtime:** ~10-15 minutes for complete analysis

**Specify custom output directory:**
```bash
python commercial_fleet_tco_analysis.py /path/to/output
```

## Methodology Overview

### Vehicle Types Analyzed

| Vehicle Class | EV Model | Efficiency | Charger Type |
|--------------|----------|------------|--------------|
| Class 2B Van | Ford E-Transit | 0.5 kWh/mile | Level 2 (19 kW) |
| Transit Bus | Proterra/New Flyer | 2.0 kWh/mile | DCFC (150 kW) |
| Class 8 Truck | Freightliner/Volvo | 2.0 kWh/mile | DCFC (150 kW) |

### Rate Structures Compared

**Current BEV-2 Secondary:**
- Subscription: $95.56 per 50kW/month
- Peak (4pm-9pm): $0.3972/kWh
- Off-Peak: $0.1840/kWh
- Super Off-Peak (9am-2pm): $0.1607/kWh
- TOU Spread: 2.16x peak/off-peak

**Proposed (No Revenue Allocation):**
- Subscription: $50.34 per 50kW/month (47% reduction)
- Peak: $0.3609/kWh (9% reduction)
- Off-Peak: $0.2074/kWh (13% increase)
- Super Off-Peak: $0.1850/kWh (15% increase)
- TOU Spread: 1.74x (19% flatter)

**PGE Preferred:**
- Subscription: $167.57 per 50kW/month (75% increase)
- Peak: $0.3632/kWh (9% reduction)
- Off-Peak: $0.2097/kWh (14% increase)
- Super Off-Peak: $0.1873/kWh (17% increase)
- TOU Spread: 1.73x (20% flatter)

### Charging Scenarios

**FIFO (First-In-First-Out):**
- Vehicles charge immediately upon depot return
- Return times sampled from NREL fleet probability distribution
- Represents unoptimized/unmanaged charging behavior
- Higher TOU period exposure leads to higher costs

**Overnight Optimized:**
- All charging scheduled during super off-peak period (9am-2pm)
- Represents optimal load management with full operational flexibility
- Minimizes TOU rate exposure
- Best-case scenario for electricity cost minimization

### Monte Carlo Simulation Approach

**Why Monte Carlo?**
- Captures natural variability in fleet operations
- Models queuing effects when vehicles compete for limited chargers
- Provides statistical confidence intervals for cost estimates
- More realistic than deterministic single-point estimates

**Simulation Process:**
1. For each iteration:
   - Generate random vehicle return times from probability distribution
   - Simulate charging with queuing dynamics
   - Calculate energy delivered in each TOU period
   - Compute electricity costs under each rate structure
2. Repeat 100 times per scenario
3. Report mean costs across iterations

**Validation:** Standard deviation across iterations typically <5% of mean, indicating convergence.

### Total Cost of Ownership Calculation

TCO includes all costs over 10-year analysis period:

**Capital Costs (Year 0):**
- Vehicle purchase price (net of HVIP incentives for EVs)
- Charging infrastructure (EVs only)

**Annual Operating Costs (Years 1-10):**
- Fuel/electricity (3% annual escalation)
- Maintenance (per-mile rates)
- Insurance (per-mile rates)
- Taxes and fees (per-mile rates)

**Financial Parameters:**
- Analysis period: 10 years
- Discount rate: 8%
- Operating days: 250/year (weekday operation)

**NPV Calculation:**
```
NPV = Capital₀ + Σ(Operating Costs_t / (1 + 0.08)^t) for t=1 to 10
```

## Output Files

### CSV Structure

Each output CSV contains the following columns:

| Column | Description |
|--------|-------------|
| `Vehicle_Type` | EV model identifier |
| `Fleet_Size` | Number of vehicles (10, 20, 50, or 100) |
| `Daily_Mileage` | Miles per vehicle per day |
| `Charging_Scenario` | FIFO or Overnight_Optimized |
| `Electricity_Rate` | Current_BEV2, Proposed_NoRevenue, or PGE_Preferred |
| `Annual_Fuel_Cost_Year1` | First year electricity cost ($) |
| `Annual_kWh` | Annual energy consumption (kWh) |
| `Fuel_Cost_Per_Mile` | Electricity cost per mile ($/mile) |
| `Maintenance_Cost_Per_Mile` | Maintenance cost per mile ($/mile) |
| `Insurance_Cost_Per_Mile` | Insurance cost per mile ($/mile) |
| `TaxFees_Cost_Per_Mile` | Tax and fee cost per mile ($/mile) |
| `Total_Cost_Per_Mile` | Total operating cost per mile ($/mile) |
| `Total_10yr_NPV` | 10-year NPV of all costs ($) |
| `Total_Miles` | Annual miles traveled |

### Using the Results

**Example: Calculate percentage increase from Current BEV-2 to PGE Preferred**

```python
import pandas as pd

# Load results
df = pd.read_csv('output/transit_bus_tco_results_[timestamp].csv')

# Filter for specific scenario
scenario = df[
    (df['Fleet_Size'] == 100) &
    (df['Daily_Mileage'] == 200) &
    (df['Charging_Scenario'] == 'Overnight_Optimized')
]

# Get costs
bev2_cost = scenario[scenario['Electricity_Rate'] == 'Current_BEV2']['Annual_Fuel_Cost_Year1'].values[0]
pge_cost = scenario[scenario['Electricity_Rate'] == 'PGE_Preferred']['Annual_Fuel_Cost_Year1'].values[0]

# Calculate increase
pct_increase = ((pge_cost - bev2_cost) / bev2_cost) * 100
print(f"Electricity cost increase: {pct_increase:.1f}%")
# Output: Electricity cost increase: 17.6%
```

## Validation and Quality Assurance

### Built-in Validation Checks

The analysis includes several validation mechanisms:

1. **Rate calculation verification:** Compare computed costs against hand calculations for sample scenarios
2. **Monte Carlo convergence:** Verify standard deviation < 5% of mean after 100 iterations
3. **Energy balance:** Confirm total kWh = efficiency × miles across all scenarios
4. **Demand charge calculation:** Verify subscription blocks = ceiling(peak_demand/50)

### Running Validation

```bash
python validation_script.py output/
```

This will:
- Check all CSV files for data consistency
- Verify rate calculations for sample scenarios
- Generate validation report
- Flag any anomalies for review

### Manual Validation

For regulatory/audit purposes, you can manually validate any scenario:

**Example: Van Fleet 10 vehicles × 25 miles/day, Current BEV-2, Overnight Optimized**

Expected calculation:
```
Daily energy: 10 vehicles × 25 miles × 0.5 kWh/mile = 125 kWh
Annual energy: 125 kWh × 250 days = 31,250 kWh

Peak demand: ~19 kW (single charger active)
Subscription blocks: ceiling(19/50) = 1 block
Annual subscription: 1 × $95.56 × 12 = $1,147

TOU distribution (overnight optimized - all in super off-peak):
- Super off-peak: 31,250 kWh × $0.1607/kWh = $5,022

Total annual cost: $1,147 + $5,022 = $6,169

Model output should be within ±5% of this hand calculation.
```

## Data Sources and Assumptions

### Primary Data Sources

1. **PG&E Rate Schedules:** PG&E-3, Table 7-5 (2023 General Rate Case filing)
2. **Vehicle Specifications:** Manufacturer published specifications (Ford, Proterra, New Flyer, Freightliner, Volvo)
3. **Fleet Return Patterns:** NREL Transportation Secure Data Center (TSDC)
4. **Operating Costs:** Industry fleet studies and NREL commercial fleet data
5. **Fuel Prices:** California state averages (2026)
6. **HVIP Incentives:** California HVIP program current incentive levels

### Key Assumptions

- **Operating Days:** 250 days/year (weekday operation, commercial fleets typically don't operate weekends)
- **Charger Ratio:** 1 charger per vehicle (conservative; actual deployments may optimize this)
- **Fuel Escalation:** 3% annual for gasoline, diesel, and electricity
- **Discount Rate:** 8% (standard for public sector infrastructure analysis)
- **Battery Degradation:** Not modeled (assumes warranty replacement/performance guarantee)
- **Resale Value:** Not modeled (conservative assumption: zero salvage value)

## Limitations and Caveats

1. **Simplified Charging Infrastructure:** Assumes 1:1 charger-to-vehicle ratio. Actual deployments may optimize this based on dwell time analysis.

2. **Deterministic Vehicle Parameters:** Uses fixed efficiency values. Real-world efficiency varies with temperature, terrain, driving style.

3. **Weekend/Holiday Operation:** Model assumes 250 weekday operating days. Fleets with weekend/24-7 operation would see different cost patterns.

4. **Demand Response:** Does not model potential participation in utility demand response programs that could reduce costs.

5. **Battery Degradation:** Does not model battery capacity fade over 10 years. Assumes warranty/replacement maintains initial performance.

6. **Charger Utilization:** Overnight optimized scenario assumes sufficient time window to fully charge all vehicles overnight. May not be feasible for very large fleets or high-mileage operations.

## Reproducing Testimony Results

The testimony references specific scenarios. To reproduce Table 3 and Table 4 results:

### Table 3: Operating Cost Composition

**Methodology:**
- Extract results for Overnight_Optimized scenarios under Current_BEV2 rate
- Calculate average costs across all fleet sizes for each vehicle type
- Report per-mile breakdown: Electricity, Maintenance, Insurance, Tax/Fees

**Code:**
```python
df = pd.read_csv('output/class2b_van_tco_results_*.csv')
current_bev2 = df[
    (df['Electricity_Rate'] == 'Current_BEV2') &
    (df['Charging_Scenario'] == 'Overnight_Optimized')
]
avg_electricity = current_bev2['Fuel_Cost_Per_Mile'].mean()
avg_maintenance = current_bev2['Maintenance_Cost_Per_Mile'].mean()
# etc.
```

### Table 4: Annual Electricity Cost Increases

**Methodology:**
- Compare Current_BEV2 vs. PGE_Preferred for all scenarios
- Calculate dollar and percentage increases
- Calculate 10-year NPV at 8% discount rate

**Code:**
```python
# For each scenario, calculate increase
bev2_cost = scenario[scenario['Electricity_Rate'] == 'Current_BEV2']['Annual_Fuel_Cost_Year1']
pge_cost = scenario[scenario['Electricity_Rate'] == 'PGE_Preferred']['Annual_Fuel_Cost_Year1']
annual_increase = pge_cost - bev2_cost

# Calculate 10-year NPV (with 3% annual escalation, 8% discount)
npv_increase = sum(
    annual_increase * (1.03)**year / (1.08)**year 
    for year in range(1, 11)
)
```

## Contributing

This analysis was conducted for formal regulatory testimony. The methodology and code are provided for transparency and reproducibility.

**For questions or clarifications:**
- Email: [contact information]
- Issues: Use GitHub Issues for technical questions about code execution

**For data requests in the proceeding:**
- Formal data requests should be directed through the CPUC proceeding docket

## License

This analysis was conducted under contract for NRDC. Code is provided for transparency in regulatory proceedings.

## Citation

If referencing this analysis:

```
Atlas Public Policy (2026). Commercial Fleet TCO Analysis: Impact of PG&E 
Rate Changes on Electric Vehicle Economics. Analysis conducted for Natural 
Resources Defense Council (NRDC) in support of testimony in PG&E General 
Rate Case proceeding.
```

## Contact

**Conducting Organization:** Atlas Public Policy  
**Client:** Natural Resources Defense Council (NRDC)  
**Proceeding:** PG&E 2023 General Rate Case  
**Analysis Date:** March 2026

---

**Version:** 1.0  
**Last Updated:** March 2026  
**Status:** Complete - Supporting formal testimony
