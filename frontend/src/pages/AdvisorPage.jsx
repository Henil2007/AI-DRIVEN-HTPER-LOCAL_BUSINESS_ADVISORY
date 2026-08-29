import { useState } from 'react'
import Navbar from '../components/Navbar'
import LoadingSpinner from '../components/LoadingSpinner'
import ResultCard from '../components/ResultCard'
import CompetitorTable from '../components/CompetitorTable'
import RoadmapTimeline from '../components/RoadmapTimeline'

const CATEGORIES = [
  'Retail / Grocery',
  'Dairy & Milk Processing',
  'Textile & Garments',
  'Spice Trading & Processing',
  'Food & Restaurant',
  'Agriculture & Farming',
  'Automobile & Repair',
]

const INR = (n) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(n)

export default function AdvisorPage() {
  const [form, setForm] = useState({
    village: '',
    investment: '',
    category: CATEGORIES[0],
    state: '',
    district: '',
  })
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [mockMode, setMockMode] = useState(false)
  const [showForm, setShowForm] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    if (!form.village || !form.investment) {
      setError('Village name and Investment amount are required.')
      return
    }
    setError('')
    setLoading(true)
    setResult(null)

    try {
      if (mockMode) {
        await new Promise((r) => setTimeout(r, 1500))
        setResult(getMockResult(form))
        return
      }

      const res = await fetch('/api/advice', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          village: form.village,
          investment: parseFloat(form.investment),
          category: form.category,
          state: form.state || null,
          district: form.district || null,
        }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        const detail = err.detail
        const msg = typeof detail === 'object'
          ? (detail.error || JSON.stringify(detail))
          : (detail || `Server error ${res.status}`)
        throw new Error(msg)
      }
      setResult(await res.json())
    } catch (err) {
      setError(err.message || 'Something went wrong. Enable Mock Mode to test.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-app min-h-screen flex flex-col">
      <Navbar />

      {/* ── Page header ── */}
      <div className="mx-auto flex w-full max-w-4xl items-start justify-between px-6 pt-8 pb-6 md:px-0">
        <div className="animate-fade-in-left">
          <p
            className="text-xs font-semibold tracking-widest uppercase mb-3"
            style={{ color: '#c4613a' }}
          >
            AI Business Advisor
          </p>
          <h1 className="font-serif text-5xl leading-tight text-gray-900 max-w-lg">
            A thoughtful place to plan.
          </h1>
        </div>

        {/* Mock mode badge */}
        <button
          id="mock-mode-btn"
          onClick={() => setMockMode((m) => !m)}
          className="mt-2 px-3 py-1.5 rounded-md text-xs font-semibold border transition-all cursor-pointer"
          style={{
            background: mockMode ? '#1a3d2b' : 'white',
            color: mockMode ? 'white' : '#1a3d2b',
            borderColor: '#1a3d2b',
          }}
        >
          {mockMode ? '● MOCK MODE' : '○ MOCK MODE'}
        </button>
      </div>

      {/* ── Main card ── */}
      <div className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-4 px-6 pb-12 animate-fade-in animate-delay-100 md:px-0">
        <div className="bg-white rounded-2xl border border-gray-100 shadow-sm flex flex-col min-h-[420px]">
          {/* Body area */}
          <div className="flex-1 flex flex-col items-center justify-center py-12 px-8">
            {loading ? (
              <LoadingSpinner message="Analyzing your business — this may take a minute…" />
            ) : result ? null : (
              /* Empty state */
              <div className="text-center animate-fade-in">
                {/* Diamond icon */}
                <div
                  className="w-12 h-12 rounded-xl rotate-45 flex items-center justify-center mx-auto mb-6"
                  style={{ background: '#c4613a' }}
                >
                  <span className="text-white font-bold text-lg -rotate-45">✕</span>
                </div>
                <h2 className="font-serif text-2xl text-gray-900 mb-2">
                  What are you building?
                </h2>
                <p className="text-sm text-gray-400 max-w-xs mx-auto leading-relaxed">
                  Ask a question about your business, customers, or local market.
                </p>
              </div>
            )}
          </div>

          {/* ── Structured input form (appears on click or always shown) ── */}
          {!result && !loading && (
            <>
              {showForm ? (
                /* Expanded structured form */
                <form
                  onSubmit={handleSubmit}
                  className="border-t border-gray-100 px-6 py-5 space-y-4"
                >
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs font-medium text-gray-500 mb-1">
                        Village / Town *
                      </label>
                      <input
                        id="village-input"
                        type="text"
                        autoFocus
                        placeholder="e.g. Visnagar, Baramati…"
                        value={form.village}
                        onChange={(e) => setForm((f) => ({ ...f, village: e.target.value }))}
                        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 transition-all"
                        style={{ '--tw-ring-color': '#1a3d2b' }}
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-500 mb-1">
                        Investment ₹ *
                      </label>
                      <input
                        id="investment-input"
                        type="number"
                        placeholder="e.g. 100000"
                        value={form.investment}
                        onChange={(e) =>
                          setForm((f) => ({ ...f, investment: e.target.value }))
                        }
                        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 transition-all"
                        style={{ '--tw-ring-color': '#1a3d2b' }}
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-500 mb-1">
                        Business Category
                      </label>
                      <select
                        id="category-select"
                        value={form.category}
                        onChange={(e) =>
                          setForm((f) => ({ ...f, category: e.target.value }))
                        }
                        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 transition-all bg-white"
                        style={{ '--tw-ring-color': '#1a3d2b' }}
                      >
                        {CATEGORIES.map((c) => (
                          <option key={c}>{c}</option>
                        ))}
                      </select>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs font-medium text-gray-500 mb-1">
                          State
                        </label>
                        <input
                          id="state-input"
                          type="text"
                          placeholder="Gujarat…"
                          value={form.state}
                          onChange={(e) =>
                            setForm((f) => ({ ...f, state: e.target.value }))
                          }
                          className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 transition-all"
                          style={{ '--tw-ring-color': '#1a3d2b' }}
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-gray-500 mb-1">
                          District
                        </label>
                        <input
                          id="district-input"
                          type="text"
                          placeholder="Mahesana…"
                          value={form.district}
                          onChange={(e) =>
                            setForm((f) => ({ ...f, district: e.target.value }))
                          }
                          className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 transition-all"
                          style={{ '--tw-ring-color': '#1a3d2b' }}
                        />
                      </div>
                    </div>
                  </div>

                  {error && (
                    <p className="text-xs font-medium" style={{ color: '#c4613a' }}>
                      {error}
                    </p>
                  )}

                  <div className="flex justify-end gap-3">
                    <button
                      type="button"
                      onClick={() => setShowForm(false)}
                      className="px-4 py-2 rounded-lg text-sm text-gray-500 hover:text-gray-700 transition-colors cursor-pointer bg-transparent border-none"
                    >
                      Cancel
                    </button>
                    <button
                      id="analyze-btn"
                      type="submit"
                      className="flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-semibold text-white transition-all duration-200 hover:opacity-90 active:scale-[0.98]"
                      style={{ background: '#1a3d2b' }}
                    >
                      Analyze →
                    </button>
                  </div>
                </form>
              ) : (
                /* Chat-style bar (screenshot look) */
                <div
                  className="border-t border-gray-100 px-5 py-3 flex items-center gap-3"
                  onClick={() => setShowForm(true)}
                >
                  <input
                    readOnly
                    placeholder="Ask your business question…"
                    className="flex-1 text-sm text-gray-400 bg-transparent border-none outline-none cursor-pointer"
                  />
                  <button
                    id="send-btn"
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      setShowForm(true)
                    }}
                    className="flex items-center gap-1.5 px-5 py-2 rounded-lg text-sm font-semibold text-white transition-all hover:opacity-90 active:scale-[0.98]"
                    style={{ background: '#1a3d2b' }}
                  >
                    Send →
                  </button>
                </div>
              )}
            </>
          )}

          {/* Show Send bar while loading too, disabled */}
          {loading && (
            <div className="border-t border-gray-100 px-5 py-3 flex items-center gap-3 opacity-40">
              <input
                readOnly
                placeholder="Ask your business question…"
                className="flex-1 text-sm text-gray-400 bg-transparent border-none outline-none"
              />
              <button
                disabled
                className="flex items-center gap-1.5 px-5 py-2 rounded-lg text-sm font-semibold text-white"
                style={{ background: '#1a3d2b' }}
              >
                Send →
              </button>
            </div>
          )}
        </div>

        {/* ── Results Dashboard ── */}
        {result && <ResultsDashboard data={result} onReset={() => setResult(null)} />}
      </div>
    </div>
  )
}

/* ─────────────────────────────────────────────────────────────────────── */
/*  Results Dashboard                                                       */
/* ─────────────────────────────────────────────────────────────────────── */
function ResultsDashboard({ data, onReset }) {
  const { location, competitors, loan, profit, tax, subsidy, recommendation, roadmap } = data

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Location banner */}
      <div
        className="rounded-2xl px-6 py-4 flex flex-wrap gap-6 text-sm border items-center"
        style={{ background: '#e8f4ee', borderColor: '#c8e2d4' }}
      >
        <div className="flex-1">
          <span className="text-xs text-gray-500 block mb-0.5">Location</span>
          <span className="font-semibold text-gray-800">
            {location.name}, {location.district}, {location.state}
          </span>
        </div>
        <StatChip label="Population" value={location.population?.toLocaleString('en-IN')} />
        <StatChip label="Market Saturation" value={location.saturation_level} green />
        <StatChip label="Direct Competitors" value={location.direct_competitors} />
        <StatChip label="Surrounding MSMEs" value={location.surrounding_stores?.toLocaleString('en-IN')} />
        <button
          onClick={onReset}
          className="ml-auto text-xs text-gray-400 hover:text-gray-700 transition-colors cursor-pointer bg-transparent border-none"
        >
          ← New query
        </button>
      </div>

      {/* Row 1: Loan + Tax */}
      <div className="grid grid-cols-2 gap-5">
        <ResultCard title="Loan & EMI Structure" badge="Financing">
          <div className="space-y-1.5 text-sm">
            <Row label="Scheme" value={loan.scheme_name} />
            <Row label="Project Cost" value={INR(loan.project_cost)} />
            <Row label="Loan Amount" value={INR(loan.loan_amount)} highlight />
            <Row label="Govt. Subsidy" value={`${INR(loan.subsidy_amount)} (${subsidy.subsidy_pct}%)`} />
            <Row label="Effective Net Loan" value={INR(loan.effective_loan)} />
            <Row label="Interest Rate" value={`${loan.interest_rate_annual}% p.a.`} />
            <Row label="Tenure" value={`${loan.tenure_years} yrs (${loan.moratorium_months}m moratorium)`} />
            <Row label="Quarterly EMI" value={INR(loan.quarterly_emi)} highlight />
            <Row label="Total Interest" value={INR(loan.total_interest_payable)} />
          </div>
        </ResultCard>

        <ResultCard title="Tax Liability" badge="Taxation">
          <div className="space-y-1.5 text-sm">
            <Row label="GST Regime" value={tax.gst_regime} />
            <Row label="Annual GST" value={INR(tax.estimated_annual_gst)} highlight />
            <Row label="Income Tax Scheme" value={tax.income_tax_regime} />
            <Row label="Presumptive Income (44AD)" value={INR(tax.presumptive_income)} />
            <Row label="Estimated Income Tax" value={INR(tax.estimated_annual_income_tax)} highlight />
            <Row label="Total Annual Tax" value={INR(tax.total_annual_tax)} />
          </div>
        </ResultCard>
      </div>

      {/* Row 2: P&L + Subsidy */}
      <div className="grid grid-cols-2 gap-5">
        <ResultCard title="Projected P&L Statement" badge="Profit">
          <div className="space-y-1.5 text-sm">
            <Row label="Annual Revenue" value={INR(profit.projected_annual_revenue)} highlight />
            <Row label="COGS" value={INR(profit.cogs_amount)} />
            <Row label="Gross Profit" value={`${INR(profit.gross_profit)} (${profit.gross_margin_pct}%)`} />
            <Row label="Operating Expenses" value={INR(profit.operating_expenses)} />
            <Row label="EBITDA" value={INR(profit.ebitda)} highlight />
            <Row label="DSCR" value={`${profit.dscr}x`} />
            <Row label="Break-Even Revenue" value={INR(profit.break_even_revenue)} />
            <Row label="Net Profit (Pre-Tax)" value={INR(profit.net_profit_before_tax)} />
            <Row label="Net Profit (After Tax)" value={INR(profit.net_profit_after_tax)} highlight />
            <Row label="ROI on Capital" value={`${profit.return_on_margin_pct}% p.a.`} />
          </div>
        </ResultCard>

        <ResultCard title="Government Subsidy" badge="Subsidy">
          <div className="space-y-4">
            <div className="rounded-xl p-5 text-center" style={{ background: '#e8f4ee' }}>
              <p className="text-xs text-gray-500 mb-1">Eligible Capital Subsidy</p>
              <p className="font-serif text-4xl font-bold" style={{ color: '#1a3d2b' }}>
                {INR(subsidy.subsidy_amount)}
              </p>
              <p className="text-xs text-gray-500 mt-1">{subsidy.subsidy_pct}% of project cost</p>
            </div>
            <div className="space-y-1.5 text-sm">
              <Row label="Scheme" value={subsidy.scheme_name} />
              <Row label="Tier" value={subsidy.subsidy_tier} highlight />
            </div>
          </div>
        </ResultCard>
      </div>

      {/* Competitors */}
      <ResultCard title="Competitor Analysis" badge="Competitors">
        <div className="mb-3 text-sm text-gray-500">
          <span className="font-medium text-gray-700">{location.category_stores}</span> businesses
          in your category ·{' '}
          <span className="font-medium text-gray-700">{location.direct_competitors}</span> direct
          local competitors
        </div>
        <CompetitorTable competitors={competitors} />
      </ResultCard>

      {/* Gemini Recommendation */}
      {recommendation && (
        <ResultCard title="Business Recommendation" badge="AI Advisory">
          <div className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">
            {recommendation}
          </div>
        </ResultCard>
      )}

      {/* 30-day Roadmap */}
      {roadmap?.length > 0 && (
        <ResultCard title="30-Day Action Roadmap" badge="Roadmap">
          <RoadmapTimeline weeks={roadmap} />
        </ResultCard>
      )}
    </div>
  )
}

function StatChip({ label, value, green = false }) {
  return (
    <div>
      <span className="text-xs text-gray-500 block mb-0.5">{label}</span>
      <span className="font-semibold" style={green ? { color: '#1a3d2b' } : { color: '#1c1c1c' }}>
        {value}
      </span>
    </div>
  )
}

function Row({ label, value, highlight = false }) {
  return (
    <div className="flex justify-between items-center py-1 border-b border-gray-50">
      <span className="text-gray-500">{label}</span>
      <span
        className="font-medium text-right max-w-[55%]"
        style={highlight ? { color: '#1a3d2b' } : { color: '#374151' }}
      >
        {value}
      </span>
    </div>
  )
}

/* ─── Mock Data ─────────────────────────────────────────────────────── */
function getMockResult(form) {
  const inv = parseFloat(form.investment) || 100000
  return {
    location: {
      name: form.village || 'Visnagar',
      level: 'Town',
      state: form.state || 'Gujarat',
      district: form.district || 'Mahesana',
      subdistrict: 'Visnagar',
      population: 42500,
      households: 9800,
      literacy_rate: 78.4,
      dominant_economy: 'Agriculture & Trade',
      consumer_base_size: 'Medium',
      surrounding_stores: 1247,
      category_stores: 38,
      direct_competitors: 5,
      saturation_level: 'Moderate',
      agri_commodities: ['Cumin', 'Fennel', 'Cotton', 'Wheat'],
    },
    competitors: [
      {
        rank: 1,
        name: 'Mahesh Kirana Store',
        activity: form.category,
        vulnerability: 'Manual billing, no UPI',
        attack_vector: 'Deploy QR soundbox, home delivery via WhatsApp',
      },
      {
        rank: 2,
        name: 'Raju General Stores',
        activity: form.category,
        vulnerability: 'Limited stock variety',
        attack_vector: 'Broader SKU range, direct mandi sourcing',
      },
      {
        rank: 3,
        name: 'Patel Provisionals',
        activity: form.category,
        vulnerability: 'No loyalty program',
        attack_vector: 'ONDC integration, digital loyalty card',
      },
    ],
    loan: {
      scheme_name: 'MUDRA Kishore — Gujarat MSME Policy 2023',
      project_cost: inv * 2.5,
      margin_capital: inv,
      loan_amount: inv * 1.5,
      subsidy_amount: inv * 0.35,
      effective_loan: inv * 1.15,
      interest_rate_annual: 8.5,
      tenure_years: 5,
      moratorium_months: 6,
      quarterly_emi: inv * 0.08,
      annual_debt_service: inv * 0.3,
      total_interest_payable: inv * 0.42,
    },
    profit: {
      projected_annual_revenue: inv * 4.8,
      cogs_amount: inv * 3.0,
      gross_profit: inv * 1.8,
      gross_margin_pct: 37.5,
      operating_expenses: inv * 0.9,
      ebitda: inv * 0.9,
      dscr: 1.8,
      break_even_revenue: inv * 2.4,
      net_profit_before_tax: inv * 0.75,
      net_profit_after_tax: inv * 0.62,
      return_on_margin_pct: 62,
    },
    tax: {
      gst_regime: 'GST Composition Scheme @ 1%',
      estimated_annual_gst: inv * 0.048,
      income_tax_regime: 'Presumptive Taxation u/s 44AD',
      presumptive_income: inv * 0.384,
      estimated_annual_income_tax: inv * 0.02,
      total_annual_tax: inv * 0.068,
    },
    subsidy: {
      subsidy_amount: inv * 0.35,
      subsidy_tier: 'PMEGP — General Category',
      subsidy_pct: 15,
      scheme_name: 'MUDRA Kishore + PMEGP',
    },
    recommendation: `Based on your investment of ₹${inv.toLocaleString('en-IN')} in ${form.category} at ${form.village || 'your location'}, here is your AI-powered strategic advisory:\n\n✅ MARKET OPPORTUNITY: The area shows Moderate competition with strong first-mover advantages in digital payments and home delivery.\n\n📦 DIFFERENTIATION STRATEGY: Integrate UPI Soundbox for cashless payments, partner with local farmers for direct procurement (saving 15–20% on input costs), and launch a WhatsApp ordering system for regular customers.\n\n🎯 CUSTOMER ACQUISITION: Target the 9,800 households within 3km radius. Offer credit facilities to 50 regular customers to build loyalty. Festival-season inventory build-up can capture 35% higher revenue.\n\n⚠️ RISK FACTORS: Seasonal crop-cycle demand fluctuations. Maintain 30-day working capital buffer. Monitor APMC mandi prices weekly.`,
    roadmap: [
      {
        label: 'Week 1 — Registration & Setup',
        tasks: [
          'Register as MSME on Udyam portal',
          'Open current account with Bank of Baroda / SBI',
          'Apply for MUDRA Kishore loan',
          'Finalize shop location and lease agreement',
          'Order initial inventory from district mandi',
        ],
      },
      {
        label: 'Week 2 — Infrastructure',
        tasks: [
          'Install UPI Soundbox and POS terminal',
          'Set up billing software (Vyapar / Tally)',
          'Create WhatsApp Business account',
          'Paint signboard and set up display racks',
          'List on ONDC network via Seller App',
        ],
      },
      {
        label: 'Week 3 — Launch & Marketing',
        tasks: [
          'Grand opening with 10% launch discount',
          'Distribute pamphlets in 1km radius',
          'Register 50 loyal customers in credit book',
          'Partner with 2 local farmers for direct supply',
          'Post daily on WhatsApp Status',
        ],
      },
      {
        label: 'Week 4 — Optimize & Track',
        tasks: [
          'Review daily sales vs break-even target',
          'Calculate weekly COGS and gross margin',
          'Submit GST composition return',
          'Identify fast-moving vs dead stock',
          'Plan month-2 inventory based on data',
        ],
      },
    ],
  }
}
