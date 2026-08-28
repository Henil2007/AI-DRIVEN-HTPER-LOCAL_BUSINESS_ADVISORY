"""
Universal Graph RAG Engine & Gemini Advisory System
===================================================
Delivers location-aware Tax, Financial & Customer Attraction Advisory
for any State, District, Taluka/Block, and Village across India.

Key Capabilities:
  1. Universal Spatial Subgraph Extraction across All-India Datasets
  2. Competitor Profiling & Vulnerability Matrix in Clean Tabular Format
  3. Actionable Customer Attraction & Differentiation Strategies ("What to do differently")
  4. State & Central Scheme Routing (PMEGP, MUDRA, PMFME, State Industrial Policies)
  5. Multi-model Gemini LLM integration with dynamic offline fallback
"""

import os
import sys
import json
from typing import Dict, Any, List, Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from knowledge_graph import get_knowledge_graph, SubgraphResult

try:
    from embed_data import retrieve_multi_collection
    _VECTOR_DB_AVAILABLE = True
except Exception:
    _VECTOR_DB_AVAILABLE = False
    retrieve_multi_collection = None


def format_competitor_matrix_table(competitors: List[Dict[str, Any]], format_type: str = "markdown") -> str:
    """
    Renders Competitor Profiling & Vulnerability Matrix in a clean, perfectly aligned tabular format.
    Supports 'markdown' and 'ascii' table rendering with proper tabs and spacing.
    """
    if not competitors:
        return "  *No direct registered competitor stores found in immediate locality (High First-Mover Advantage).*"

    if format_type == "markdown":
        headers = ["#", "Competitor Enterprise Name", "Activity / Sector", "Key Vulnerability / Weakness", "Strategic Attack Vector / Opportunity"]
        rows = [
            "| # | Competitor Enterprise Name | Activity / Sector | Key Vulnerability / Weakness | Strategic Attack Vector / Opportunity |",
            "|:---|:---|:---|:---|:---|",
        ]
        for idx, c in enumerate(competitors, 1):
            name = c.get("name", "Local Enterprise").strip()
            act = c.get("activity", c.get("category", "General Trade")).strip()
            vuln = c.get("vulnerability", "Manual billing / no digital payments / high distributor markup").strip()
            opp = c.get("attack_vector", "Deploy UPI Soundbox, free WhatsApp delivery, direct farmer sourcing").strip()
            rows.append(f"| {idx} | **{name}** | {act} | {vuln} | {opp} |")
        return "\n".join(rows)

    else:
        # ASCII Table for terminal & offline plain text
        w_num = 4
        w_name = 30
        w_act = 26
        w_vuln = 38
        w_opp = 42

        border_top = f"+{'-'*(w_num+2)}+{'-'*(w_name+2)}+{'-'*(w_act+2)}+{'-'*(w_vuln+2)}+{'-'*(w_opp+2)}+"
        header = f"| {'#':<{w_num}} | {'Competitor Enterprise Name':<{w_name}} | {'Activity / Sector':<{w_act}} | {'Key Vulnerability / Weakness':<{w_vuln}} | {'Strategic Attack Vector / Opportunity':<{w_opp}} |"
        border_mid = f"+{'='*(w_num+2)}+{'='*(w_name+2)}+{'='*(w_act+2)}+{'='*(w_vuln+2)}+{'='*(w_opp+2)}+"
        border_bot = border_top

        lines = [border_top, header, border_mid]
        for idx, c in enumerate(competitors, 1):
            name = (c.get("name") or "Local Enterprise")[:w_name]
            act = (c.get("activity") or c.get("category") or "General Trade")[:w_act]
            vuln = (c.get("vulnerability") or "Manual cash ledger, no home delivery")[:w_vuln]
            opp = (c.get("attack_vector") or "Deploy QR soundbox, 15% mandi savings")[:w_opp]
            row = f"| {idx:<{w_num}} | {name:<{w_name}} | {act:<{w_act}} | {vuln:<{w_vuln}} | {opp:<{w_opp}} |"
            lines.append(row)
        lines.append(border_bot)
        return "\n".join(lines)


def generate_with_gemini(prompt: str) -> str:
    """Calls Google Gemini with fallback model support."""
    # pyrefly: ignore [missing-import]
    from google import genai

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable not set.")

    client = genai.Client(api_key=api_key)
    
    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-3.6-flash"]
    last_error = None
    
    for model_name in models_to_try:
        try:
            chat = client.chats.create(model=model_name)
            response = chat.send_message(prompt)
            if response.text:
                return response.text
        except Exception as e:
            last_error = e
            continue
            
    raise RuntimeError(f"Gemini API invocation failed across models: {last_error}")


def generate_advisory_report(
    plan,
    market_profile: dict,
    location: str,
    sector: str,
    subgraph: Optional[SubgraphResult] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    retrieved_chunks: Optional[list] = None,
) -> str:
    """
    Builds an interconnected Graph RAG context and queries Gemini to generate
    a comprehensive business feasibility, competitor analysis, customer attraction,
    and tax advisory report for ANY location in India.
    """
    if subgraph is None:
        kg = get_knowledge_graph()
        subgraph = kg.query_subgraph(location, sector, plan.margin_capital, state=state, district=district)

    loc = subgraph.location
    state_name = loc.state
    district_name = loc.district
    subdistrict_name = loc.subdistrict

    # 1. Competitor Table Format for Prompt
    competitor_table_md = format_competitor_matrix_table(subgraph.top_competitors, format_type="markdown")

    # 2. Local Agriculture & Commodities
    agri_commodities = ", ".join(subgraph.agriculture.major_commodities) if (subgraph.agriculture and subgraph.agriculture.major_commodities) else "Cereals, Pulses, Oilseeds, Spices, Dairy"

    # 3. Commodity Prices & MSP
    price_lines = []
    for cp in subgraph.commodity_prices[:5]:
        price_lines.append(f"  - {cp.commodity} ({cp.commodity_group}): MSP = ₹{cp.msp_per_quintal:,.0f}/Qtl, Current Market Price = ₹{cp.market_price_per_quintal:,.0f}/Qtl")
    price_text = "\n".join(price_lines) if price_lines else f"  - Regional {district_name} APMC Mandi rates applicable"

    # 4. Financial Benchmarks from Dataset
    bm_lines = []
    for bm in subgraph.sector_benchmarks[:3]:
        bm_lines.append(f"  - {bm.business_sector} ({bm.business_type}, Location: {bm.subdistrict}, {bm.district}): Benchmark Turnover ₹{bm.annual_turnover:,.0f}, Loan ₹{bm.indicative_loan:,.0f} @ {bm.interest_rate_percent}%, Subsidy {bm.subsidy_percent}% ({bm.scheme_name})")
    bm_text = "\n".join(bm_lines) if bm_lines else "  - National RBI / MSME benchmark metrics applied"

    # 5. Financial Statement Summary
    fs_text = f"""- Project Cost: ₹{plan.project_cost:,.2f} (Promoter Margin Capital: ₹{plan.margin_capital:,.2f})
- Loan Sanction: ₹{plan.loan_amount:,.2f} under {plan.scheme_name}
- Interest Rate: {plan.interest_rate_annual}% p.a. | Tenure: {plan.tenure_years} Years (Moratorium: {plan.moratorium_months} Months)
- Eligible Capital Subsidy: ₹{plan.subsidy_amount:,.2f} | Effective Net Loan: ₹{plan.effective_loan:,.2f}
- Quarterly EMI: ₹{plan.quarterly_emi:,.2f} | Annual Debt Service: ₹{plan.annual_debt_service:,.2f}
- Projected Annual Revenue: ₹{plan.projected_annual_revenue:,.2f}
- Cost of Goods (COGS): ₹{plan.cogs_amount:,.2f} | Gross Margin: {plan.gross_margin_pct}% (₹{plan.gross_profit:,.2f})
- Operating Expenses: ₹{plan.operating_expenses:,.2f} | EBITDA (Cash Profit): ₹{plan.ebitda:,.2f}
- Annual Debt Coverage (DSCR): {plan.dscr}x | Break-Even Annual Turnover: ₹{plan.break_even_revenue:,.2f}
- Estimated Annual GST: ₹{plan.estimated_annual_gst:,.2f} ({plan.gst_regime})
- Presumptive Income u/s 44AD: ₹{plan.presumptive_income:,.2f} | Estimated Income Tax: ₹{plan.estimated_annual_income_tax:,.2f}
- Total Annual Tax: ₹{plan.total_annual_tax:,.2f} | Net Profit After Tax: ₹{plan.net_profit_after_tax:,.2f}
- Projected Return on Margin (ROI): {plan.return_on_margin_pct}% p.a."""

    # ── Vector RAG: inject semantically retrieved passages ──────────────────
    rag_context_block = ""
    if _VECTOR_DB_AVAILABLE and retrieve_multi_collection is not None:
        try:
            rag_query = f"{sector} business {location} {district_name} {state_name}"
            chunks = retrieved_chunks if retrieved_chunks else retrieve_multi_collection(
                rag_query, n_per_collection=3
            )
            if chunks:
                rag_lines = []
                for i, c in enumerate(chunks[:12], 1):
                    rag_lines.append(f"  [{i}] {c['document'][:200]}")
                rag_context_block = (
                    "\n======================================================================\n"
                    "0. VECTOR DB RAG — SEMANTICALLY RETRIEVED PASSAGES\n"
                    "======================================================================\n"
                    + "\n".join(rag_lines)
                    + "\n"
                )
        except Exception:
            pass  # gracefully skip if vector DB not yet built

    prompt = f"""You are an elite hyper-local business advisory AI and chartered enterprise consultant specializing in India's micro, small, and medium enterprise (MSME) ecosystem.
A local entrepreneur is establishing a **{sector}** enterprise at **{location}**, Block/Taluka: {subdistrict_name}, District: {district_name}, State: {state_name}, India.
{rag_context_block}

======================================================================
1. INTERCONNECTED GRAPH RAG KNOWLEDGE BASE & LOCAL SPATIAL CONTEXT
======================================================================
[LOCAL DEMOGRAPHICS & CONSUMER BASE]:
- Location: {loc.name} ({loc.level}, {loc.tru})
- Block/Taluka: {subdistrict_name} | District: {district_name} | State: {state_name}
- Total Population: {loc.population:,} | Households: {loc.households:,}
- Literacy Rate: {loc.literacy_rate}% | SC/ST Ratio: {loc.sc_st_ratio_pct}%
- Local Economy: {loc.dominant_economy} | Consumer Base Scale: {loc.consumer_base_size}
- Workforce: Cultivators ({loc.cultivators}), Agri Labourers ({loc.agri_labourers}), Household Industry ({loc.household_industry}), Other/Trade ({loc.other_workers})

[SURROUNDING STORE CENSUS & LOCAL COMPETITION (MSME & Udyam Database)]:
- Total Registered Stores in {subdistrict_name} / {district_name}: {subgraph.surrounding_stores_in_subdistrict:,} stores
- Registered Stores in this Category in Block/Subdistrict: {subgraph.category_stores_in_subdistrict:,} stores
- Direct Registered Competitors in Immediate Locality/Village: {subgraph.category_stores_in_village} stores
- Competition Density & Saturation: {subgraph.market_signals.get('competition_density', 'Moderate')}

[IDENTIFIED LOCAL COMPETITORS IN KNOWLEDGE GRAPH]:
{competitor_table_md}

[AGRICULTURAL RAW MATERIAL SUPPLY & 2026 COMMODITY MANDI PRICES]:
- Locally Sourced / Regional Commodities: {agri_commodities}
- Prevailing 2026 Mandi & MSP Rates:
{price_text}

[FINANCIAL BENCHMARKS & SCHEMES]:
{bm_text}
- Scheme & Subsidy Tier: {subgraph.market_signals.get('subsidy_tier')}

======================================================================
2. PROJECTED FINANCIAL MODEL & TAX BASELINE
======================================================================
{fs_text}

======================================================================
YOUR TASK & REPORT REQUIREMENTS:
======================================================================
Generate an authoritative, detailed, and visually structured **HYPER-LOCAL BUSINESS FEASIBILITY, COMPETITOR ANALYSIS & TAX ADVISORY REPORT** for {location} ({state_name}) containing the following specific sections:

### 1. SURROUNDING STORES & COMPETITOR CENSUS
- Explicitly report the exact number of surrounding stores in this category ({subgraph.category_stores_in_subdistrict:,} in Block/Taluka, {subgraph.category_stores_in_village} in village/town) and evaluate the competitive saturation level in {district_name}, {state_name}.

### Competitor Profiling & Vulnerability Matrix
**CRITICAL REQUIREMENT**: You MUST render this section in a clean, comprehensive **Markdown Table** with proper spacing and column alignment:
| # | Competitor Enterprise Name | Activity / Sector | Key Vulnerability / Weakness | Strategic Attack Vector / Opportunity |
|---|---|---|---|---|
(Include the identified competitors from the knowledge graph and provide exact vulnerabilities such as lack of digital billing, high margins, no delivery, poor hygiene, and how the new business will exploit each vulnerability).

### 2. CUSTOMER ATTRACTION & DIFFERENTIATION BLUEPRINT (WHAT TO DO DIFFERENT FROM OTHERS)
Provide 5 concrete, actionable strategies the entrepreneur must execute to stand out from rivals and attract massive customer footfall:
1. **Product & Quality Edge**: Sourcing advantages (leveraging local {agri_commodities} at Mandi prices), premium grading, freshness guarantee, or product bundles competitors do not provide.
2. **Pricing & Value Proposition**: Introductory incentives, volume discounts, festive bundles tailored to local harvesting/festival cycles in {state_name}.
3. **Digital & Modern Convenience**: UPI/QR billing, WhatsApp order booking/home delivery in surrounding villages, digital khata/credit ledger.
4. **Store Ambience & Customer Experience**: Clean hygienic layout, transparent digital weighing, hospitable customer service, instant grievance resolution.
5. **Community Outreach & Word-of-Mouth**: Partnership with local dairy cooperatives/APMC mandis, village head/panchayat outreach, local weekly market (haat) presence.

### 3. FINANCIAL FEASIBILITY & PROFITABILITY ASSESSMENT
- Revenue and gross margin viability (₹{plan.projected_annual_revenue:,.0f} turnover @ {plan.gross_margin_pct}% margin).
- Debt service health ({plan.dscr}x DSCR) and break-even monthly turnover requirements (₹{plan.break_even_revenue/12:,.0f}/month).
- Recommended Capital Deployment of the ₹{plan.project_cost:,.0f} Outlay:
  * Fixed Equipment & Infrastructure (50%): ₹{plan.project_cost*0.50:,.0f}
  * Initial Inventory & Working Capital (30%): ₹{plan.project_cost*0.30:,.0f}
  * Marketing, Signage & Customer Launch (10%): ₹{plan.project_cost*0.10:,.0f}
  * Emergency EMI Reserve (10%): ₹{plan.project_cost*0.10:,.0f}

### 4. COMPREHENSIVE TAX OPTIMIZATION & GOVERNMENT SUBSIDY ROADMAP
- **GST Strategy**: {plan.gst_regime} — Explain why Composition / Exemption is ideal under the CGST/SGST Act and filing frequency (CMP-08 quarterly).
- **Income Tax u/s 44AD**: How declaring presumptive profit saves audit fees and compliance burden under Section 44AD of the Income Tax Act, 1961.
- **Subsidy Claim Guide**: Step-by-step procedure to claim the ₹{plan.subsidy_amount:,.0f} government subsidy via District Industries Centre (DIC) {district_name} / State MSME Directorate / PMEGP e-Portal.

### 5. 30-DAY OPERATIONAL LAUNCH TIMELINE
- Day 1-10: Udyam registration, bank loan sanction & subsidy application.
- Day 11-20: Sourcing machinery/stock, store setup, digital payment QR setup.
- Day 21-30: Soft launch, community flyer distribution, grand opening event with inaugural offers.

Format your response with clean markdown headings, structured bullet points, and data tables."""

    try:
        return generate_with_gemini(prompt)
    except Exception as e:
        return _fallback_universal_advisory_report(plan, subgraph, location, sector, reason=str(e))


def _fallback_universal_advisory_report(plan, subgraph: SubgraphResult, location: str, sector: str, reason: str = "") -> str:
    """
    Dynamic, comprehensive Graph RAG fallback report when Gemini API is offline.
    Works for any State and District across India with clean tabular Competitor Matrix.
    """
    loc = subgraph.location
    agri_str = ", ".join(subgraph.agriculture.major_commodities) if (subgraph.agriculture and subgraph.agriculture.major_commodities) else "Cereals, Spices, Dairy"
    comp_ascii_table = format_competitor_matrix_table(subgraph.top_competitors, format_type="ascii")

    return f"""[UNIVERSAL GRAPH RAG ADVISORY MODE — All-India Local Intelligence Engine]
(Note: Gemini Live LLM status: {reason})

════════════════════════════════════════════════════════════════════════════════
    HYPER-LOCAL BUSINESS FEASIBILITY, COMPETITOR ANALYSIS & TAX ADVISORY
    Location: {location} (Block/Taluka: {loc.subdistrict}, District: {loc.district}, State: {loc.state})
    Sector  : {sector.title()}
════════════════════════════════════════════════════════════════════════════════

1. SURROUNDING STORES & COMPETITIVE LANDSCAPE CENSUS (National MSME Census)
────────────────────────────────────────────────────────────────────────────────
• Total Surrounding Registered Stores in {loc.subdistrict} / {loc.district} : {subgraph.surrounding_stores_in_subdistrict:,} stores
• Registered Stores in {sector.title()} Category (Block/Subdistrict) : {subgraph.category_stores_in_subdistrict:,} stores
• Registered Competitor Stores in Immediate Locality/Village         : {subgraph.category_stores_in_village} stores
• Market Saturation & Density Rating                               : {subgraph.market_signals.get('saturation_level', 'Moderate')} ({subgraph.market_signals.get('competition_density')})

### Competitor Profiling & Vulnerability Matrix
{comp_ascii_table}

2. CUSTOMER ATTRACTION & DIFFERENTIATION PLAYBOOK (WHAT TO DO DIFFERENTLY)
────────────────────────────────────────────────────────────────────────────────
To capture dominant market share and attract heavy customer footfall over rivals in {loc.district}, {loc.state}:
1. Product Assortment & Freshness:
   Directly procure locally grown {agri_str} from farmers at mandi benchmark rates, cutting middleman margins by 15-20% and passing savings to consumers.
2. Value Pricing & Bundling:
   Launch monthly household grocery/ration bundles with 5-8% savings compared to buying individual items from standard kiranas.
3. Digital Payments & Smart Khata:
   Deploy QR-code soundbox payments (Paytm/PhonePe/BHIM) and digital WhatsApp invoice receipts. This captures digital-savvy residents (Literacy: {loc.literacy_rate}%).
4. Free Local Home Delivery:
   Offer scheduled doorstep delivery for orders above ₹500 within a 5 km radius covering surrounding rural hamlets.
5. Customer Loyalty & Community Trust:
   Provide festive bonus tokens during major regional festivals in {loc.state}, and transparent computerized digital weighing scales to build lifetime trust.

3. DYNAMIC PROJECTED FINANCIAL & LOAN STATEMENT (P&L)
────────────────────────────────────────────────────────────────────────────────
• Total Project Outlay       : ₹{plan.project_cost:,.2f} (Promoter Margin: ₹{plan.margin_capital:,.2f})
• Scheme Selected            : {plan.scheme_name}
• Area Lending Rate          : {plan.interest_rate_annual}% p.a. (Tenure: {plan.tenure_years} Yrs, Moratorium: {plan.moratorium_months} Mos)
• Eligible Capital Subsidy   : ₹{plan.subsidy_amount:,.2f} ({subgraph.market_signals.get('default_subsidy_pct', 25.0)}% under {subgraph.market_signals.get('subsidy_tier')})
• Effective Net Loan Burden  : ₹{plan.effective_loan:,.2f}
• Quarterly EMI              : ₹{plan.quarterly_emi:,.2f} (Annual Debt Service: ₹{plan.annual_debt_service:,.2f})
• Projected Annual Revenue   : ₹{plan.projected_annual_revenue:,.2f}
• Direct Cost of Goods (COGS): ₹{plan.cogs_amount:,.2f} (Gross Profit: ₹{plan.gross_profit:,.2f} @ {plan.gross_margin_pct}%)
• Operating Expenses (Opex)  : ₹{plan.operating_expenses:,.2f}
• Operating Profit (EBITDA)  : ₹{plan.ebitda:,.2f}
• Debt Coverage Ratio (DSCR) : {plan.dscr}x (Healthy debt repayment capacity)
• Annual Break-Even Turnover : ₹{plan.break_even_revenue:,.2f} (Monthly Target: ₹{plan.break_even_revenue/12:,.2f})

4. ESTIMATED ANNUAL TAX LIABILITY & COMPLIANCE
────────────────────────────────────────────────────────────────────────────────
• GST Regime                 : {plan.gst_regime}
• Estimated Annual GST       : ₹{plan.estimated_annual_gst:,.2f}
• Income Tax Scheme          : {plan.income_tax_regime}
• Presumptive Income u/s 44AD: ₹{plan.presumptive_income:,.2f}
• Estimated Income Tax       : ₹{plan.estimated_annual_income_tax:,.2f} (Rebate u/s 87A applied)
• TOTAL ANNUAL TAX BURDEN    : ₹{plan.total_annual_tax:,.2f}
• Net Annual Profit Post-Tax : ₹{plan.net_profit_after_tax:,.2f}
• Projected Return on Margin : {plan.return_on_margin_pct}% p.a.

5. CAPITAL ALLOCATION & 30-DAY LAUNCH BLUEPRINT
────────────────────────────────────────────────────────────────────────────────
• Equipment & Fit-Out (50%)  : ₹{plan.project_cost * 0.50:,.0f} (Storage racks, digital weighing scale, refrigeration/machinery)
• Working Capital Buffer(30%): ₹{plan.project_cost * 0.30:,.0f} (Fast-moving inventory stock)
• Marketing & Branding (10%) : ₹{plan.project_cost * 0.10:,.0f} (Signboard, WhatsApp catalog, inaugural discount flyers)
• Emergency Reserve (10%)    : ₹{plan.project_cost * 0.10:,.0f} (3-month EMI & operational safety buffer)

How to Claim Subsidy in {loc.state}:
1. Register on Udyam Portal (udyamregistration.gov.in) with Aadhaar and Bank details.
2. Submit Detailed Project Report (DPR) to District Industries Centre (DIC) {loc.district} or apply on PMEGP e-Portal (kviconline.gov.in).
3. Bank sanctions loan with capital subsidy credited as 3-year term deposit lock-in before final adjustment.
════════════════════════════════════════════════════════════════════════════════"""


# Alias for backward compatibility
generate_feasibility_report = generate_advisory_report
_fallback_template_report = _fallback_universal_advisory_report


if __name__ == "__main__":
    from financial_calculator import build_financial_plan
    kg = get_knowledge_graph()
    subgraph = kg.query_subgraph("Visnagar", "retail", 100000)
    plan = build_financial_plan(100000, "retail", subgraph_result=subgraph)
    report = generate_advisory_report(plan, subgraph.market_signals, "Visnagar", "retail", subgraph=subgraph)
    print(report)
