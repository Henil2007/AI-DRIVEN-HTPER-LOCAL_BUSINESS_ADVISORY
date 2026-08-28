# SIH26091 — AI-Driven Hyper-Local Business Advisory & Graph RAG System

An intelligent, location-aware financial advisory, competitor intelligence, and tax planning system for micro and small enterprises in **Mahesana District, Gujarat**. 

The system builds an interconnected **Graph RAG Knowledge Engine across 7 real CSV datasets** (covering 63,925 registered MSMEs, village demographics, agricultural commodities, commodity MSPs, financial benchmarks, literacy baselines, and government schemes) integrated with **Google Gemini** to calculate financial plans, count surrounding stores, and deliver an actionable **Customer Attraction & Differentiation Playbook** ("What to do differently from others").

---

## System Architecture

```
                                  [ 7 CSV DATASETS ]
  ┌───────────────────────┬────────────────────────┬─────────────────────────┐
  │ Mahesana_Population   │ Agricultural_Data      │ Mehsana_MSME_Data       │
  │ (Demographics/Taluka) │ (Crops, Milk, Land)    │ (63k Registered MSMEs)  │
  ├───────────────────────┼────────────────────────┼─────────────────────────┤
  │ financial_data        │ gujarat_business_schemes│ market_wise_price_report│
  │ (Sector Benchmarks)   │ (PMEGP, Subsidies)     │ (Commodity MSP & Price) │
  └───────────────────────┴────────────────────────┴─────────────────────────┘
  │ mehsana_district_literacy_2011 (Literacy & Digital Readiness)            │
  └──────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
                        [ 1. GRAPH RAG ENGINE ]
            Interconnects datasets via Graph Nodes & Relationships
       (Village ↔ Taluka ↔ Agriculture ↔ Surrounding Stores ↔ Financials ↔ Schemes ↔ Prices)
                                      │
  ┌───────────────────────────────────┴───────────────────────────────────┐
  │ User Inputs:                                                          │
  │  • Village / Town Location (e.g. Visnagar, Kheralu, Vadnagar, etc.)   │
  │  • Promoter Business Margin Capital (₹) (e.g. ₹50,000, ₹1,00,000)      │
  │  • Business Category / Sector (e.g. Retail/Grocery, Dairy, Textiles)  │
  └───────────────────────────────────┬───────────────────────────────────┘
                                      │
                                      ▼
           [ 2. LOCAL SUBGRAPH RETRIEVAL & COMPETITOR ANALYSIS ]
  • Surrounding Store Census: Exact count of existing stores in Village & Taluka
  • Top Competitor Enterprises & Registered Activities
  • Local Raw Material Supply (Milk, Grains, Spices, Cotton) & 2026 Market Prices
  • Financial Baseline Ratios (Turnover, COGS, Opex, Loan, Subsidy)
  • Eligible Schemes (PMEGP, MUDRA, Gujarat Khadi/MSME policy, Subsidies 15-35%)
                                      │
                                      ▼
             [ 3. DYNAMIC FINANCIAL & TAX MODELING ENGINE ]
  • Project Outlay & Promoter Margin (10% / 5%)
  • Loan Sanction, Government Capital Subsidy & Effective Loan Burden
  • Reducing-balance Loan Amortization (Quarterly/Monthly EMI, Moratorium)
  • Projected Annual P&L (Revenue, COGS, Gross Margin, Opex, EBITDA, DSCR, Break-Even)
  • Estimated Annual Tax (GST Composition 1-2% / Agri Exempt + Presumptive Tax u/s 44AD)
                                      │
                                      ▼
               [ 4. GEMINI LLM ADVISORY & STRATEGY REPORT ]
  • Surrounding Store & Market Saturation Report
  • Customer Attraction & Differentiation Playbook (What to do differently from rivals)
  • Capital Allocation Blueprint (Equipment, Working Capital, Marketing, Reserve)
  • Loan, Subsidy Claim & 30-Day Operational Roadmap
                                      │
                                      ▼
                   [ 5. STRUCTURED TERMINAL & JSON OUTPUT ]
```

---

## 7 CSV Datasets

| Dataset | Records / Scope | Role in Graph RAG |
|---|---|---|
| [`data/Mahesana_Population.csv`](file:///d:/Project_SIH/data/Mahesana_Population.csv) | 715 villages & towns | Demographics, population, literacy, workforce composition (cultivators, agri labourers, artisan, trade). |
| [`data/Agricultural_Data.csv`](file:///d:/Project_SIH/data/Agricultural_Data.csv) | 579 agricultural villages | Crop profiles, commodities produced (Milk, Grains, Spices, Cotton), land use, irrigation, town proximity. |
| [`data/Mehsana_MSME_Data.csv`](file:///d:/Project_SIH/data/Mehsana_MSME_Data.csv) | 63,925 MSMEs | Surrounding store census, competitor names, addresses, and NIC 5-digit business activity classifications. |
| [`data/financial_data.csv`](file:///d:/Project_SIH/data/financial_data.csv) | 62 sector benchmarks | Turnover, loan benchmarks, interest rates, interest subsidy %, EMI benchmarks by taluka & sector. |
| [`data/gujarat_business_schemes.csv`](file:///d:/Project_SIH/data/gujarat_business_schemes.csv) | 10 state & central schemes | PMEGP, MUDRA, Gujarat MSME/Cottage Industry, subsidy % (15-35%), margin %, portal links. |
| [`data/market_wise_price_report.csv`](file:///d:/Project_SIH/data/market_wise_price_report.csv) | 15 commodity trackers | 2026 Mandi prices and MSP (Bajra, Wheat, Cotton, Mustard, Castor seed, etc.) for input costing. |
| [`data/mehsana_district_literacy_2011.csv`](file:///d:/Project_SIH/data/mehsana_district_literacy_2011.csv) | Rural vs Urban splits | District literacy baselines and fintech/digital tax compliance adoption readiness. |

---

## Step-by-Step Guide to Run

### Step 1: Open Terminal and Navigate to Project
```powershell
cd d:\Project_SIH
```

### Step 2: Set Your Gemini API Key (Optional for Live Gemini LLM)
```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

### Step 3: Run Interactive Mode
```powershell
.\env\Scripts\python.exe src/main.py --interactive
```
You will be prompted to enter:
1. Village/Town Location (e.g. `Visnagar`, `Kheralu`, `Vadnagar`, `Sudasana`, `Chelana`, `Mehsana`)
2. Promoter Business Margin Capital in INR (e.g. `100000`, `50000`, `200000`)
3. Business Category (e.g. `Retail / Grocery`, `Dairy & Milk Processing`, `Textile & Garments`, `Spice Trading & Processing`)

### Step 4: Run Direct CLI Command
```powershell
.\env\Scripts\python.exe src/main.py --village "Visnagar" --margin 100000 --category "Retail / Grocery"
```
```powershell
.\env\Scripts\python.exe src/main.py --village "Kheralu" --margin 50000 --category "Dairy & Milk Processing"
```
```powershell
.\env\Scripts\python.exe src/main.py --village "Sudasana" --margin 150000 --category "Textile & Garments"
```
