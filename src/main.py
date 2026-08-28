"""
SIH26091 — AI-Driven Hyper-Local Business Advisory & Universal India Graph RAG
==============================================================================
A National-Scale Business Feasibility, Competitor Analysis, and Tax Advisory System.
Engineered to operate seamlessly for all 28 States, 8 UTs, 750+ Districts, and 650,000+ Villages in India.

Pipeline Flow:
  1. Universal Spatial Hierarchy Lookup & Ingestion (Census of India, MSME, Mandi Rates, Schemes)
  2. Subgraph Extraction: Surrounding store competitor counts, local crops, financial baselines
  3. Dynamic Financial Statement & Loan Amortization (P&L, DSCR, Break-Even)
  4. Unified Tax Liability Statement (GST Composition Scheme + Income Tax u/s 44AD / 87A)
  5. Google Gemini AI Strategic Advisory (Surrounding store analysis, Customer attraction & differentiation playbook)
"""

import sys
import os
import argparse

# Ensure Windows terminal handles UTF-8 (Rupee symbol ₹, unicode lines)
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from knowledge_graph import get_knowledge_graph
from financial_calculator import build_financial_plan
from rag_engine import generate_advisory_report, format_competitor_matrix_table

try:
    from rag_pipeline import run_advisory_rag
    _RAG_PIPELINE_AVAILABLE = True
except Exception:
    _RAG_PIPELINE_AVAILABLE = False


def run_advisory(
    village_name: str,
    margin_capital: float,
    category: str,
    state: str = None,
    district: str = None,
):
    print("\n" + "=" * 115)
    print(f"  AI-DRIVEN HYPER-LOCAL BUSINESS ADVISORY SYSTEM — ALL-INDIA EDITION")
    loc_header = f"{village_name.title()}"
    if district:
        loc_header += f", {district.title()}"
    if state:
        loc_header += f" ({state.title()})"
    print(f"  Location: {loc_header} | Margin: Rs.{margin_capital:,.0f} | Category: {category.title()}")
    print("=" * 115)

    # 1. Query Universal Graph RAG
    print("\n[Step 1] Querying Universal Graph RAG Knowledge Engine...")
    kg = get_knowledge_graph()
    subgraph = kg.query_subgraph(
        location_name=village_name,
        category=category,
        margin_capital=margin_capital,
        state=state,
        district=district,
    )

    loc = subgraph.location
    agri = subgraph.agriculture

    print(f" -> Spatial Hierarchy: State: {loc.state} | District: {loc.district} | Block/Taluka: {loc.subdistrict}")
    print(f" -> Location Profile : {loc.name} ({loc.level}, {loc.tru})")
    print(f" -> Demographics     : Population {loc.population:,} | Households {loc.households:,} | Literacy {loc.literacy_rate}%")
    print(f" -> Local Economy    : {loc.dominant_economy} (Consumer Base: {loc.consumer_base_size})")
    if agri and agri.major_commodities:
        print(f" -> Agri Output      : {', '.join(agri.major_commodities)} (Land: {agri.area_hectares} ha)")
    print(f" -> Surrounding MSMEs: {subgraph.surrounding_stores_in_subdistrict:,} in {loc.subdistrict} | {subgraph.category_stores_in_subdistrict:,} in Category")

    # 2. Dynamic Financial Modeling & Loan Plan
    print("\n[Step 2] Calculating Dynamic Financial & Tax Statements...")
    plan = build_financial_plan(margin_capital, sector=category, market_profile=subgraph.market_signals, subgraph_result=subgraph)

    # Render Statements
    print("\n" + "+" + "-" * 113 + "+")
    print("| 1. SURROUNDING COMPETITORS & LOCAL STORE CENSUS                                                                |")
    print("+" + "-" * 113 + "+")
    print(f"  Surrounding Stores in Block ({loc.subdistrict}) : {subgraph.surrounding_stores_in_subdistrict:,} registered businesses")
    print(f"  Stores in Category '{category.title()}' (Block)  : {subgraph.category_stores_in_subdistrict:,} stores")
    print(f"  Direct Competitors in Immediate Locality   : {subgraph.category_stores_in_village} stores")
    print(f"  Competition Saturation Level               : {subgraph.market_signals.get('saturation_level', 'Moderate')}")
    print("\n### Competitor Profiling & Vulnerability Matrix")
    print(format_competitor_matrix_table(subgraph.top_competitors, format_type="ascii"))

    print("\n" + "+" + "-" * 78 + "+")
    print("| 2. DYNAMIC FINANCIAL & LOAN STRUCTURE                                        |")
    print("+" + "-" * 78 + "+")
    print(f"  Selected Scheme      : {plan.scheme_name}")
    print(f"  Prevailing Lending Rate: {plan.interest_rate_annual}% p.a. (Calibrated for {loc.district}, {loc.state})")
    print(f"  Total Project Cost   : Rs.{plan.project_cost:,.2f}")
    print(f"  Promoter Margin Money: Rs.{plan.margin_capital:,.2f} ({round(plan.margin_capital/plan.project_cost*100, 1)}%)")
    print(f"  Sanctioned Bank Loan : Rs.{plan.loan_amount:,.2f}")
    print(f"  Government Subsidy   : Rs.{plan.subsidy_amount:,.2f} ({round(plan.subsidy_amount/plan.project_cost*100, 1)}% under {subgraph.market_signals.get('subsidy_tier')})")
    print(f"  Effective Net Loan   : Rs.{plan.effective_loan:,.2f}")
    print(f"  Tenure & Moratorium  : {plan.tenure_years} Years (Moratorium: {plan.moratorium_months} Months)")
    print(f"  Quarterly EMI        : Rs.{plan.quarterly_emi:,.2f} (Annual: Rs.{plan.annual_debt_service:,.2f})")
    print(f"  Total Interest Cost  : Rs.{plan.total_interest_payable:,.2f}")

    print("\n" + "+" + "-" * 78 + "+")
    print("| 3. PROJECTED ANNUAL PROFIT & LOSS (P&L) STATEMENT                            |")
    print("+" + "-" * 78 + "+")
    print(f"  Projected Annual Revenue : Rs.{plan.projected_annual_revenue:,.2f}")
    print(f"  Direct Cost of Goods (COGS): Rs.{plan.cogs_amount:,.2f}")
    print(f"  Gross Profit             : Rs.{plan.gross_profit:,.2f} ({plan.gross_margin_pct}% Gross Margin)")
    print(f"  Operating Expenses (Opex): Rs.{plan.operating_expenses:,.2f}")
    print(f"  Operating Profit (EBITDA): Rs.{plan.ebitda:,.2f}")
    print(f"  Debt Service Coverage    : {plan.dscr}x DSCR ({'Healthy debt safety' if plan.dscr >= 1.5 else 'Moderate coverage'})")
    print(f"  Break-Even Revenue       : Rs.{plan.break_even_revenue:,.2f} (Monthly Target: Rs.{plan.break_even_revenue/12:,.2f})")
    print(f"  Net Profit (Pre-Tax)     : Rs.{plan.net_profit_before_tax:,.2f}")

    print("\n" + "+" + "-" * 78 + "+")
    print("| 4. ESTIMATED ANNUAL TAX LIABILITY (ALL-INDIA UNIFIED TAXATION)               |")
    print("+" + "-" * 78 + "+")
    print(f"  GST Regime Applicable    : {plan.gst_regime}")
    print(f"  Estimated Annual GST     : Rs.{plan.estimated_annual_gst:,.2f}")
    print(f"  Income Tax Scheme        : {plan.income_tax_regime}")
    print(f"  Presumptive Income u/s 44AD: Rs.{plan.presumptive_income:,.2f}")
    print(f"  Estimated Income Tax     : Rs.{plan.estimated_annual_income_tax:,.2f} (Rebate u/s 87A applied)")
    print(f"  TOTAL ANNUAL TAX BURDEN  : Rs.{plan.total_annual_tax:,.2f}")
    print(f"  Net Annual Profit After Tax: Rs.{plan.net_profit_after_tax:,.2f}")
    print(f"  Return on Margin Capital : {plan.return_on_margin_pct}% p.a.")
    print("+" + "-" * 78 + "+")

    # 3a. Vector RAG — grounded answer from ChromaDB + Gemini
    if _RAG_PIPELINE_AVAILABLE:
        print(f"\n[Step 3a] Running Vector DB RAG Pipeline (ChromaDB + Gemini)...")
        try:
            rag_answer = run_advisory_rag(
                village_name=village_name,
                margin_capital=margin_capital,
                category=category,
                state=state or loc.state,
                district=district or loc.district,
            )
            print("\n" + "=" * 80)
            print(f"  VECTOR RAG ADVISORY (Data-Grounded from Local Datasets)")
            print("=" * 80)
            print(rag_answer)
        except Exception as rag_exc:
            print(f"  [Vector RAG skipped: {rag_exc}]")

    # 3b. Graph RAG — Gemini strategic advisory
    print(f"\n[Step 3b] Generating Graph RAG Advisory Report for {loc.name}, {loc.state}...")
    report = generate_advisory_report(
        plan=plan,
        market_profile=subgraph.market_signals,
        location=village_name,
        sector=category,
        subgraph=subgraph,
        state=state,
        district=district,
    )

    print("\n" + "=" * 80)
    print(f"  GEMINI AI HYPER-LOCAL STRATEGY & DIFFERENTIATION REPORT — {loc.state.upper()}")
    print("=" * 80)
    print(report)


def prompt_user_input():
    """Interactive input prompt for any location across India."""
    print("=" * 80)
    print("  AI-DRIVEN HYPER-LOCAL BUSINESS ADVISORY SYSTEM — ALL-INDIA INPUT")
    print("=" * 80)
    print("Enter details for your new small business anywhere in India:")
    
    village = input("\n1. Enter Village / Town / City Name (e.g., Visnagar, Baramati, Varanasi, Kheralu, Jaipur): ").strip()
    if not village:
        village = "Visnagar"
        print(f"   (Defaulting to: {village})")

    state_input = input("2. Enter State Name (Press Enter to auto-detect e.g., Gujarat, Maharashtra, Uttar Pradesh): ").strip()
    state = state_input if state_input else None

    district_input = input("3. Enter District Name (Press Enter to auto-detect e.g., Mahesana, Pune, Varanasi): ").strip()
    district = district_input if district_input else None

    margin_str = input("4. Enter Your Promoter Margin Capital in INR (e.g., 50000, 100000, 200000): ").strip().replace(",", "")
    try:
        margin = float(margin_str) if margin_str else 100000.0
    except ValueError:
        margin = 100000.0
        print(f"   (Defaulting to: Rs.{margin:,.0f})")

    print("\n5. Select Business Category:")
    print("   [1] Retail / Grocery / Kirana Store")
    print("   [2] Dairy Farming & Milk Processing")
    print("   [3] Textile, Garments & Handloom")
    print("   [4] Spice Trading & Processing (Cumin/Fennel/Mustard)")
    print("   [5] Food Processing & Restaurant")
    print("   [6] Agriculture, Seeds & Farming")
    print("   [7] Automobile & Garage Repair")
    
    cat_choice = input("Enter Choice Number [1-7] or Custom Category: ").strip()
    cat_map = {
        "1": "Retail / Grocery",
        "2": "Dairy & Milk Processing",
        "3": "Textile & Garments",
        "4": "Spice Trading & Processing",
        "5": "Food & Restaurant",
        "6": "Agriculture & Farming",
        "7": "Automobile & Repair",
    }
    category = cat_map.get(cat_choice, cat_choice if cat_choice else "Retail / Grocery")

    run_advisory(village, margin, category, state=state, district=district)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI-Driven Hyper-Local Business Advisory System — All-India Edition")
    parser.add_argument("--village", "-v", type=str, help="Village / Town / City name anywhere in India")
    parser.add_argument("--district", "-d", type=str, help="District name")
    parser.add_argument("--state", "-s", type=str, help="State name")
    parser.add_argument("--margin", "-m", type=float, help="Margin capital contribution in INR")
    parser.add_argument("--category", "-c", type=str, help="Business sector/category")
    parser.add_argument("--interactive", "-i", action="store_true", help="Launch interactive prompt")

    args = parser.parse_args()

    if args.village or args.margin or args.category or args.state or args.district:
        v = args.village or "Visnagar"
        m = args.margin or 100000.0
        c = args.category or "Retail / Grocery"
        s = args.state
        d = args.district
        run_advisory(v, m, c, state=s, district=d)
    elif args.interactive or len(sys.argv) == 1:
        if sys.stdin.isatty():
            prompt_user_input()
        else:
            run_advisory(village_name="Visnagar", margin_capital=100000, category="Retail / Grocery")
    else:
        prompt_user_input()
