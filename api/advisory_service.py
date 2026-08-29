"""
advisory_service.py — Bridges FastAPI <-> existing RAG Engine
Returns structured JSON instead of printing to stdout.
Works fully OFFLINE — no Gemini API key required.
Gemini is used only as an enhancement if a valid key is available.
"""

import os
import sys
import logging

log = logging.getLogger(__name__)

# Load .env so GEMINI_API_KEY is available even if not set in shell
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
    load_dotenv(dotenv_path=_env_path, override=False)
except ImportError:
    pass

# Ensure src/ modules are importable when called from api/
_src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

from typing import Optional, Dict, Any

from knowledge_graph import get_knowledge_graph
from financial_calculator import build_financial_plan

# Check whether a valid-format Gemini key is available
_gemini_key = os.environ.get("GEMINI_API_KEY", "")
_GEMINI_AVAILABLE = bool(_gemini_key and _gemini_key.startswith("AIza"))

if _GEMINI_AVAILABLE:
    try:
        from rag_engine import generate_advisory_report as _generate_advisory_report
        _RAG_ENGINE_AVAILABLE = True
    except Exception as exc:
        # The offline report does not depend on rag_engine or its optional
        # vector-database dependencies, so keep the API usable if that import
        # is unavailable.
        log.warning("Gemini advisory enhancement is unavailable: %s", exc)
        _RAG_ENGINE_AVAILABLE = False
else:
    _RAG_ENGINE_AVAILABLE = False

# Never import rag_pipeline when Gemini is unavailable — it calls _get_gemini_client()
# which raises EnvironmentError immediately on import-time calls
_RAG_PIPELINE_AVAILABLE = False
if _GEMINI_AVAILABLE:
    try:
        from rag_pipeline import run_advisory_rag
        _RAG_PIPELINE_AVAILABLE = True
    except Exception:
        pass


def run_advisory_json(
    village_name: str,
    margin_capital: float,
    category: str,
    state: Optional[str] = None,
    district: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Runs the full advisory pipeline and returns a structured JSON dict.
    Works 100% offline using local CSV datasets.
    Gemini AI is used only as an optional enhancement when a valid key is available.
    """

    # ── 1. Query Knowledge Graph (pure local, no API needed) ──────────────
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

    # ── 2. Financial Modelling (pure local, no API needed) ────────────────
    plan = build_financial_plan(
        margin_capital,
        sector=category,
        market_profile=subgraph.market_signals,
        subgraph_result=subgraph,
    )

    # ── 3. Competitors ────────────────────────────────────────────────────
    competitors = []
    for idx, c in enumerate(subgraph.top_competitors, 1):
        competitors.append({
            "rank": idx,
            "name": c.get("name", "Local Enterprise"),
            "activity": c.get("activity", c.get("category", "General Trade")),
            "vulnerability": c.get("vulnerability", "Manual billing / no digital payments"),
            "attack_vector": c.get("attack_vector", "Deploy UPI Soundbox, free WhatsApp delivery"),
        })

    # ── 4. Loan / EMI ─────────────────────────────────────────────────────
    loan = {
        "scheme_name": plan.scheme_name,
        "project_cost": round(plan.project_cost, 2),
        "margin_capital": round(plan.margin_capital, 2),
        "loan_amount": round(plan.loan_amount, 2),
        "subsidy_amount": round(plan.subsidy_amount, 2),
        "effective_loan": round(plan.effective_loan, 2),
        "interest_rate_annual": plan.interest_rate_annual,
        "tenure_years": plan.tenure_years,
        "moratorium_months": plan.moratorium_months,
        "quarterly_emi": round(plan.quarterly_emi, 2),
        "annual_debt_service": round(plan.annual_debt_service, 2),
        "total_interest_payable": round(plan.total_interest_payable, 2),
    }

    # ── 5. Profit / P&L ───────────────────────────────────────────────────
    profit = {
        "projected_annual_revenue": round(plan.projected_annual_revenue, 2),
        "cogs_amount": round(plan.cogs_amount, 2),
        "gross_profit": round(plan.gross_profit, 2),
        "gross_margin_pct": plan.gross_margin_pct,
        "operating_expenses": round(plan.operating_expenses, 2),
        "ebitda": round(plan.ebitda, 2),
        "dscr": plan.dscr,
        "break_even_revenue": round(plan.break_even_revenue, 2),
        "net_profit_before_tax": round(plan.net_profit_before_tax, 2),
        "net_profit_after_tax": round(plan.net_profit_after_tax, 2),
        "return_on_margin_pct": plan.return_on_margin_pct,
    }

    # ── 6. Tax ────────────────────────────────────────────────────────────
    tax = {
        "gst_regime": plan.gst_regime,
        "estimated_annual_gst": round(plan.estimated_annual_gst, 2),
        "income_tax_regime": plan.income_tax_regime,
        "presumptive_income": round(plan.presumptive_income, 2),
        "estimated_annual_income_tax": round(plan.estimated_annual_income_tax, 2),
        "total_annual_tax": round(plan.total_annual_tax, 2),
    }

    # ── 7. Subsidy ────────────────────────────────────────────────────────
    subsidy = {
        "subsidy_amount": round(plan.subsidy_amount, 2),
        "subsidy_tier": subgraph.market_signals.get("subsidy_tier", "PMEGP"),
        "subsidy_pct": round(plan.subsidy_amount / plan.project_cost * 100, 1) if plan.project_cost else 0,
        "scheme_name": plan.scheme_name,
    }

    # ── 8. Location / Market profile ──────────────────────────────────────
    location_info = {
        "name": loc.name,
        "level": loc.level,
        "state": loc.state,
        "district": loc.district,
        "subdistrict": loc.subdistrict,
        "population": loc.population,
        "households": loc.households,
        "literacy_rate": loc.literacy_rate,
        "dominant_economy": loc.dominant_economy,
        "consumer_base_size": loc.consumer_base_size,
        "surrounding_stores": subgraph.surrounding_stores_in_subdistrict,
        "category_stores": subgraph.category_stores_in_subdistrict,
        "direct_competitors": subgraph.category_stores_in_village,
        "saturation_level": subgraph.market_signals.get("saturation_level", "Moderate"),
        "agri_commodities": list(agri.major_commodities) if (agri and agri.major_commodities) else [],
    }

    # ── 9. Advisory Report ────────────────────────────────────────────────
    # Try Gemini if key is valid, else use the rich offline fallback from rag_engine
    report_text = ""
    if _GEMINI_AVAILABLE and _RAG_ENGINE_AVAILABLE:
        try:
            report_text = _generate_advisory_report(
                plan=plan,
                market_profile=subgraph.market_signals,
                location=village_name,
                sector=category,
                subgraph=subgraph,
                state=state,
                district=district,
            )
            log.info("Gemini advisory generated successfully.")
        except Exception as e:
            log.warning(f"Gemini advisory failed, using offline report: {e}")
            report_text = ""

    # If Gemini unavailable or failed, use the rich local offline report
    if not report_text:
        report_text = _build_offline_advisory(
            plan=plan,
            subgraph=subgraph,
            location_info=location_info,
            category=category,
            village_name=village_name,
        )

    # ── 10. Vector RAG (Gemini-only enhancement, skip if no key) ──────────
    rag_advisory = ""
    if _GEMINI_AVAILABLE and _RAG_PIPELINE_AVAILABLE:
        try:
            rag_advisory = run_advisory_rag(
                village_name=village_name,
                margin_capital=margin_capital,
                category=category,
                state=state or loc.state,
                district=district or loc.district,
            )
        except Exception as e:
            log.warning(f"RAG pipeline skipped: {e}")
            rag_advisory = ""

    # ── 11. 30-day roadmap ────────────────────────────────────────────────
    roadmap = _build_offline_roadmap(plan, subgraph, category, village_name)

    return {
        "location": location_info,
        "competitors": competitors,
        "loan": loan,
        "profit": profit,
        "tax": tax,
        "subsidy": subsidy,
        "recommendation": report_text,
        "rag_advisory": rag_advisory,
        "roadmap": roadmap,
    }


def _build_offline_advisory(plan, subgraph, location_info, category, village_name) -> str:
    """
    Builds a comprehensive advisory report entirely from local CSV data.
    No Gemini API key required.
    """
    loc = subgraph.location
    agri = subgraph.agriculture
    agri_str = (
        ", ".join(agri.major_commodities)
        if (agri and agri.major_commodities)
        else "Cereals, Pulses, Spices, Dairy"
    )
    sat = subgraph.market_signals.get("saturation_level", "Moderate")

    return f"""HYPER-LOCAL BUSINESS ADVISORY — {village_name.upper()}, {loc.state.upper()}
{"═" * 72}

📍 LOCATION INTELLIGENCE ({loc.name}, {loc.district}, {loc.state})
• Population: {loc.population:,} | Households: {loc.households:,}
• Literacy Rate: {loc.literacy_rate}% | Economy Type: {loc.dominant_economy}
• Local Agriculture: {agri_str}

🏪 COMPETITIVE LANDSCAPE
• Surrounding MSMEs in {loc.subdistrict}: {subgraph.surrounding_stores_in_subdistrict:,} registered businesses
• {category} businesses in your block: {subgraph.category_stores_in_subdistrict:,}
• Direct competitors in immediate locality: {subgraph.category_stores_in_village}
• Market Saturation: {sat} — {"✅ Good entry conditions." if sat in ("Low", "Moderate") else "⚠️ Differentiation essential."}

🎯 CUSTOMER ATTRACTION & DIFFERENTIATION STRATEGY
1. Direct Sourcing: Procure {agri_str} directly from farmers at APMC mandi rates,
   cutting middleman margins by 15–20% and passing savings to customers.
2. Digital Payments: Deploy UPI Soundbox (PhonePe/Paytm/BHIM) and WhatsApp invoices.
   Captures the {loc.literacy_rate}% literate consumer base who prefer digital.
3. Home Delivery: Free scheduled delivery for orders above ₹500 within 5km radius,
   covering surrounding hamlets and rural households.
4. Bundle Offers: Monthly household ration bundles with 5–8% savings vs individual items.
5. Trust & Loyalty: Transparent digital weighing scales + festive discount tokens
   during major festivals in {loc.state} to build lifetime customer loyalty.
6. ONDC Registration: List on Open Network for Digital Commerce to reach online buyers.

💰 FINANCIAL SUMMARY
• Project Cost: ₹{plan.project_cost:,.0f} | Your Capital: ₹{plan.margin_capital:,.0f}
• Scheme: {plan.scheme_name}
• Loan: ₹{plan.loan_amount:,.0f} @ {plan.interest_rate_annual}% p.a. for {plan.tenure_years} years
• Government Subsidy: ₹{plan.subsidy_amount:,.0f} ({round(plan.subsidy_amount/plan.project_cost*100,1)}%)
• Quarterly EMI: ₹{plan.quarterly_emi:,.0f} | Annual Revenue Target: ₹{plan.projected_annual_revenue:,.0f}
• Break-Even Monthly Sales: ₹{plan.break_even_revenue/12:,.0f}
• Net Profit After Tax: ₹{plan.net_profit_after_tax:,.0f}/yr | ROI: {plan.return_on_margin_pct}% p.a.

📋 HOW TO CLAIM SUBSIDY IN {loc.state.upper()}
1. Register on Udyam Portal (udyamregistration.gov.in) with Aadhaar + Bank details.
2. Submit DPR to District Industries Centre (DIC), {loc.district}.
3. Apply online at PMEGP e-Portal (kviconline.gov.in) for capital subsidy.
4. Bank sanctions loan; subsidy credited as 3-year term deposit lock-in.

⚠️ KEY RISKS TO MONITOR
• Seasonal demand swings from crop cycles — maintain 30-day inventory buffer.
• Monitor APMC mandi prices weekly for procurement cost optimization.
• Regulatory: File GST Composition return quarterly (₹{plan.estimated_annual_gst:,.0f}/yr).
• Maintain DSCR above 1.5x — current projection: {plan.dscr}x ({"✅ Healthy" if plan.dscr >= 1.5 else "⚠️ Monitor closely"}).
{"═" * 72}"""


def _build_offline_roadmap(plan, subgraph, category, village_name) -> list:
    """
    Builds a structured 4-week 30-day action roadmap from local financial data.
    No Gemini required.
    """
    loc = subgraph.location
    return [
        {
            "label": "Week 1 — Legal & Financial Setup",
            "tasks": [
                f"Register as MSME on Udyam Portal (udyamregistration.gov.in)",
                f"Open current bank account (Bank of Baroda / SBI, {loc.district})",
                f"Apply for {plan.scheme_name} at District Industries Centre",
                f"Submit DPR and Aadhaar-linked application for subsidy (₹{plan.subsidy_amount:,.0f})",
                f"Finalize shop location, lease agreement, and NOC from local panchayat",
            ],
        },
        {
            "label": "Week 2 — Physical & Digital Infrastructure",
            "tasks": [
                f"Install UPI Soundbox (PhonePe/Paytm) and digital weighing scale",
                f"Set up billing software — Vyapar or Tally (free tier available)",
                f"Create WhatsApp Business account with product catalog",
                f"Paint signboard; arrange shelving, racks, and storage units",
                f"Register on ONDC as seller via any ONDC Seller App",
            ],
        },
        {
            "label": "Week 3 — Launch & First Customers",
            "tasks": [
                f"Grand opening with 10% inaugural discount for first 100 customers",
                f"Distribute flyers in 1km radius (target {loc.households:,} households)",
                f"Enroll 50 regular customers in digital credit (Khata) book",
                f"Partner with 2 local farmers for direct {subgraph.agriculture.major_commodities[0] if subgraph.agriculture and subgraph.agriculture.major_commodities else 'produce'} supply",
                f"Post daily on WhatsApp Status; share offers in local community groups",
            ],
        },
        {
            "label": "Week 4 — Track, Optimize & Scale",
            "tasks": [
                f"Review daily sales vs break-even target (₹{plan.break_even_revenue/30:,.0f}/day)",
                f"Calculate COGS and gross margin — target {plan.gross_margin_pct}%",
                f"File GST Composition return (quarterly, ₹{plan.estimated_annual_gst/4:,.0f} approx.)",
                f"Identify top-10 fast-moving SKUs; reorder based on sales velocity",
                f"Plan Month-2 inventory and EMI schedule (Quarterly EMI: ₹{plan.quarterly_emi:,.0f})",
            ],
        },
    ]
