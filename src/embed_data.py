"""
Dataset Chunking & Vector Embedding Pipeline
============================================
Loads all 7 CSV datasets from data/, converts each row into a rich
human-readable text passage (chunk), embeds via a LOCAL sentence-transformers
model (no API key required), and persists into a ChromaDB vector store at
data/vector_db/.

Embedding backend  : sentence-transformers  all-MiniLM-L6-v2  (runs on CPU)
Generation backend : Google Gemini  (used by rag_engine.py / rag_pipeline.py)

Collections created:
  - population        : Mahesana_Population.csv
  - msme              : Mehsana_MSME_Data.csv
  - agriculture       : Agricultural_Data.csv
  - financial         : financial_data.csv
  - schemes           : gujarat_business_schemes.csv
  - market_prices     : market_wise_price_report.csv
  - literacy          : mehsana_district_literacy_2011.csv

Usage:
  python src/embed_data.py              # embed all datasets
  python src/embed_data.py --test       # quick smoke-test retrieve only
  python src/embed_data.py --force      # re-embed everything from scratch

Dependencies: chromadb, pandas, numpy, tqdm, sentence-transformers
"""

import os
import sys
import time
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

import numpy as np
import pandas as pd
from tqdm import tqdm

# ── paths ──────────────────────────────────────────────────────────────────
ROOT_DIR   = Path(__file__).resolve().parent.parent
DATA_DIR   = ROOT_DIR / "data"
VECTOR_DIR = DATA_DIR / "vector_db"

# ── Local embedding config (sentence-transformers, no API key needed) ───────
LOCAL_EMBED_MODEL = "all-MiniLM-L6-v2"   # 80 MB model, fast on CPU
EMBED_DIM         = 384                   # output dimension of MiniLM-L6-v2
BATCH_SIZE        = 256                   # sentences per encoding batch

# ── logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════════
# 1.  GEMINI CLIENT (used only for GENERATION in rag_engine / rag_pipeline)
# ══════════════════════════════════════════════════════════════════════════

def _get_gemini_client():
    """
    Return a google.genai Client for text GENERATION (not embedding).
    Works with both OAuth tokens (AQ./ya29.) and permanent API keys (AIzaSy.).
    Called by rag_pipeline.py for the answer-generation step.
    """
    from google import genai  # type: ignore
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY environment variable is not set."
        )
    return genai.Client(api_key=api_key)


# ══════════════════════════════════════════════════════════════════════════
# 2.  LOCAL SENTENCE-TRANSFORMERS EMBEDDER  (no API key required)
# ══════════════════════════════════════════════════════════════════════════

_LOCAL_MODEL = None   # lazy-loaded singleton


def _get_local_model():
    """
    Lazy-load the sentence-transformers model (downloaded once, cached locally).
    Uses all-MiniLM-L6-v2: 80 MB, 384-dim, very fast on CPU.
    """
    global _LOCAL_MODEL
    if _LOCAL_MODEL is None:
        from sentence_transformers import SentenceTransformer  # type: ignore
        log.info("Loading local embedding model: %s ...", LOCAL_EMBED_MODEL)
        _LOCAL_MODEL = SentenceTransformer(LOCAL_EMBED_MODEL)
        log.info("Model loaded.")
    return _LOCAL_MODEL


def embed_texts(texts: List[str], client=None) -> np.ndarray:
    """
    Embed a list of texts using the LOCAL sentence-transformers model.
    Returns float32 numpy array of shape (len(texts), EMBED_DIM=384).
    No API key or internet connection required after first download.

    The 'client' parameter is accepted for API compatibility but unused.
    """
    model = _get_local_model()
    log.info("  Encoding %d texts locally (batch_size=%d)...", len(texts), BATCH_SIZE)
    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,   # cosine similarity ready
    )
    return embeddings.astype(np.float32)


# ══════════════════════════════════════════════════════════════════════════
# 2.  CHROMADB SETUP
# ══════════════════════════════════════════════════════════════════════════

def get_chroma_client():
    """Return a persistent ChromaDB client stored at VECTOR_DIR."""
    import chromadb  # type: ignore
    VECTOR_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(VECTOR_DIR))


def upsert_collection(
    chroma_client,
    collection_name: str,
    ids: List[str],
    documents: List[str],
    embeddings: np.ndarray,
    metadatas: List[Dict[str, Any]],
) -> None:
    """
    Create (or get) a ChromaDB collection and upsert all documents.
    Uses cosine similarity by default.
    """
    collection = chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )
    # ChromaDB expects plain Python lists
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings.tolist(),
        metadatas=metadatas,
    )
    log.info("  ✓ Upserted %d docs into collection '%s'", len(ids), collection_name)


# ══════════════════════════════════════════════════════════════════════════
# 3.  PER-DATASET CHUNKING FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════

def _safe_str(val) -> str:
    """Convert any value to a clean string, empty on NaN."""
    if pd.isna(val):
        return ""
    return str(val).strip()


# ── 3a. Mahesana Population ───────────────────────────────────────────────

def chunk_population(df: pd.DataFrame):
    """One text passage per village/town row summarising demographics."""
    docs, metas, ids = [], [], []
    for idx, row in df.iterrows():
        name      = _safe_str(row.get("Name", ""))
        level     = _safe_str(row.get("Level", ""))
        tru       = _safe_str(row.get("TRU", ""))
        subdist   = _safe_str(row.get("Subdistt", ""))
        district  = _safe_str(row.get("District", "Mahesana"))
        state     = _safe_str(row.get("State", "Gujarat"))
        tot_p     = _safe_str(row.get("TOT_P", "0"))
        no_hh     = _safe_str(row.get("No_HH", "0"))
        p_lit     = _safe_str(row.get("P_LIT", "0"))
        tot_work  = _safe_str(row.get("TOT_WORK_P", "0"))
        main_cl   = _safe_str(row.get("MAIN_CL_P", "0"))   # cultivators
        main_al   = _safe_str(row.get("MAIN_AL_P", "0"))   # agri labourers
        main_hh   = _safe_str(row.get("MAIN_HH_P", "0"))   # household industry
        main_ot   = _safe_str(row.get("MAIN_OT_P", "0"))   # other workers
        p_sc      = _safe_str(row.get("P_SC", "0"))
        p_st      = _safe_str(row.get("P_ST", "0"))

        text = (
            f"Location: {name} ({level}, {tru}). "
            f"Sub-district: {subdist}. District: {district}. State: {state}. "
            f"Total Population: {tot_p}. Households: {no_hh}. "
            f"Literate persons: {p_lit}. Total workers: {tot_work}. "
            f"Cultivators: {main_cl}. Agricultural labourers: {main_al}. "
            f"Household industry workers: {main_hh}. Other workers: {main_ot}. "
            f"SC population: {p_sc}. ST population: {p_st}."
        )
        uid = f"pop_{idx}"
        meta = {
            "source": "Mahesana_Population",
            "name": name, "level": level, "tru": tru,
            "subdistrict": subdist, "district": district, "state": state,
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ── 3b. MSME Enterprises ─────────────────────────────────────────────────

def chunk_msme(df: pd.DataFrame):
    """One passage per MSME enterprise registration record."""
    docs, metas, ids = [], [], []
    for idx, row in df.iterrows():
        ent_name  = _safe_str(row.get("EnterpriseName", ""))
        activity  = _safe_str(row.get("NIC2008MainActivityDescription", ""))
        nic_code  = _safe_str(row.get("NIC2008MainActivity", ""))
        district  = _safe_str(row.get("District", ""))
        state     = _safe_str(row.get("State", ""))
        pincode   = _safe_str(row.get("Pincode", ""))
        address   = _safe_str(row.get("CommunicationAddress", ""))
        invest    = _safe_str(row.get("InvestmentInPlantAndMachinery", ""))
        turnover  = _safe_str(row.get("Turnover", ""))
        category  = _safe_str(row.get("MajorActivityCategory", ""))
        msme_cat  = _safe_str(row.get("MSMECategory", ""))
        reg_date  = _safe_str(row.get("RegistrationDate", ""))

        text = (
            f"Enterprise: {ent_name}. "
            f"Activity: {activity} (NIC code: {nic_code}). "
            f"Category: {category}. MSME type: {msme_cat}. "
            f"District: {district}, State: {state}. Pincode: {pincode}. "
            f"Address: {address}. "
            f"Investment in plant & machinery: ₹{invest}. Turnover: ₹{turnover}. "
            f"Registration date: {reg_date}."
        )
        uid = f"msme_{idx}"
        meta = {
            "source": "Mehsana_MSME_Data",
            "enterprise": ent_name[:100],
            "activity": activity[:100],
            "district": district, "state": state,
            "pincode": pincode, "msme_category": msme_cat,
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ── 3c. Agricultural Data ─────────────────────────────────────────────────

def chunk_agriculture(df: pd.DataFrame):
    """One passage per village row covering crop area and household data."""
    docs, metas, ids = [], [], []
    col_names = df.columns.tolist()
    for idx, row in df.iterrows():
        vill_name = _safe_str(row.get("VILL_NAME", ""))
        area      = _safe_str(row.get("AREA", ""))
        t_hh      = _safe_str(row.get("T_HH", ""))
        # Collect remaining numeric columns as context
        extra_parts = []
        skip_cols = {"ST_CODE","DIST_CODE","THSIL_CODE","BLOCK_CODE","V_CT_CODE","VILL_NAME"}
        for col in col_names:
            if col in skip_cols:
                continue
            val = _safe_str(row.get(col, ""))
            if val:
                extra_parts.append(f"{col}: {val}")
        extra = ". ".join(extra_parts[:15])   # cap to avoid oversized passages

        text = (
            f"Agricultural profile of village: {vill_name}. "
            f"Total area: {area} hectares. Households: {t_hh}. "
            f"{extra}."
        )
        uid = f"agri_{idx}"
        meta = {
            "source": "Agricultural_Data",
            "village": vill_name,
            "block_code": _safe_str(row.get("BLOCK_CODE", "")),
            "dist_code": _safe_str(row.get("DIST_CODE", "")),
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ── 3d. Financial Benchmarks ──────────────────────────────────────────────

def chunk_financial(df: pd.DataFrame):
    """One passage per business benchmark profile."""
    docs, metas, ids = [], [], []
    for idx, row in df.iterrows():
        district  = _safe_str(row.get("district", ""))
        taluka    = _safe_str(row.get("taluka", ""))
        sector    = _safe_str(row.get("business_sector", ""))
        biz_type  = _safe_str(row.get("business_type", ""))
        msme_cat  = _safe_str(row.get("msme_category", ""))
        turnover  = _safe_str(row.get("annual_turnover_inr", ""))
        gst_rate  = _safe_str(row.get("gst_rate_percent", ""))
        scheme    = _safe_str(row.get("scheme_name", ""))
        interest  = _safe_str(row.get("interest_rate_percent", ""))
        subsidy   = _safe_str(row.get("subsidy_percent", ""))
        loan      = _safe_str(row.get("indicative_loan_inr", ""))

        text = (
            f"Business benchmark — Sector: {sector}. Type: {biz_type}. "
            f"MSME category: {msme_cat}. "
            f"District: {district}. Taluka/Block: {taluka}. "
            f"Annual turnover: ₹{turnover}. GST rate: {gst_rate}%. "
            f"Scheme: {scheme}. Interest rate: {interest}%. "
            f"Subsidy: {subsidy}%. Indicative loan: ₹{loan}."
        )
        uid = f"fin_{idx}"
        meta = {
            "source": "financial_data",
            "district": district, "taluka": taluka,
            "sector": sector, "business_type": biz_type,
            "msme_category": msme_cat,
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ── 3e. Gujarat Business Schemes ─────────────────────────────────────────

def chunk_schemes(df: pd.DataFrame):
    """One passage per government scheme."""
    docs, metas, ids = [], [], []
    for idx, row in df.iterrows():
        name      = _safe_str(row.get("scheme_name", ""))
        agency    = _safe_str(row.get("implementing_agency", ""))
        level     = _safe_str(row.get("scheme_level", ""))
        target    = _safe_str(row.get("target_group", ""))
        min_cost  = _safe_str(row.get("min_project_cost_inr", ""))
        max_cost  = _safe_str(row.get("max_project_cost_inr", ""))
        margin_g  = _safe_str(row.get("margin_percent_general", ""))
        margin_sc = _safe_str(row.get("margin_percent_sc_st_women", ""))
        subsidy_g = _safe_str(row.get("subsidy_percent_general", ""))
        subsidy_r = _safe_str(row.get("subsidy_percent_rural", ""))
        interest  = _safe_str(row.get("interest_rate_percent", ""))
        tenure    = _safe_str(row.get("tenure_years", ""))
        morat     = _safe_str(row.get("moratorium_months", ""))
        desc      = _safe_str(row.get("description", ""))

        text = (
            f"Government scheme: {name}. Implementing agency: {agency}. "
            f"Level: {level}. Target group: {target}. "
            f"Project cost range: ₹{min_cost} – ₹{max_cost}. "
            f"Margin (general): {margin_g}%. Margin (SC/ST/Women): {margin_sc}%. "
            f"Subsidy (general): {subsidy_g}%. Subsidy (rural): {subsidy_r}%. "
            f"Interest rate: {interest}%. Loan tenure: {tenure} years. "
            f"Moratorium: {morat} months. "
            f"Description: {desc}."
        )
        uid = f"scheme_{idx}"
        meta = {
            "source": "gujarat_business_schemes",
            "scheme_name": name, "agency": agency,
            "level": level, "target": target,
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ── 3f. Market Prices ────────────────────────────────────────────────────

def chunk_market_prices(df: pd.DataFrame):
    """One passage per commodity MSP & market price record."""
    docs, metas, ids = [], [], []
    for idx, row in df.iterrows():
        group     = _safe_str(row.get("commodity_group", ""))
        commodity = _safe_str(row.get("commodity", ""))
        msp       = _safe_str(row.get("msp_rs_per_quintal_2026_27", ""))
        price     = _safe_str(row.get("price_rs_per_quintal_25_aug_2026", ""))

        text = (
            f"Commodity: {commodity}. Group: {group}. "
            f"MSP (2026-27): ₹{msp} per quintal. "
            f"Market price (25 Aug 2026): ₹{price} per quintal."
        )
        uid = f"price_{idx}"
        meta = {
            "source": "market_wise_price_report",
            "commodity": commodity, "commodity_group": group,
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ── 3g. Literacy Data ─────────────────────────────────────────────────────

def chunk_literacy(df: pd.DataFrame):
    """One passage per literacy metric row."""
    docs, metas, ids = [], [], []
    for idx, row in df.iterrows():
        district = _safe_str(row.get("district", ""))
        state    = _safe_str(row.get("state", ""))
        area     = _safe_str(row.get("area", ""))
        metric   = _safe_str(row.get("metric", ""))
        value    = _safe_str(row.get("value", ""))
        source   = _safe_str(row.get("source", ""))

        text = (
            f"Literacy data — District: {district}. State: {state}. "
            f"Area type: {area}. Metric: {metric}. Value: {value}. "
            f"Source: {source} (Census 2011)."
        )
        uid = f"lit_{idx}"
        meta = {
            "source": "literacy_2011",
            "district": district, "state": state,
            "area": area, "metric": metric,
        }
        docs.append(text); metas.append(meta); ids.append(uid)
    return docs, metas, ids


# ══════════════════════════════════════════════════════════════════════════
# 4.  DATASET REGISTRY
# ══════════════════════════════════════════════════════════════════════════

DATASETS = [
    {
        "file"       : "Mahesana_Population.csv",
        "collection" : "population",
        "chunker"    : chunk_population,
        "encoding"   : "utf-8",
    },
    {
        "file"       : "Mehsana_MSME_Data.csv",
        "collection" : "msme",
        "chunker"    : chunk_msme,
        "encoding"   : "utf-8",
        "nrows"      : None,   # set to e.g. 5000 to limit during testing
    },
    {
        "file"       : "Agricultural_Data.csv",
        "collection" : "agriculture",
        "chunker"    : chunk_agriculture,
        "encoding"   : "utf-8",
    },
    {
        "file"       : "financial_data.csv",
        "collection" : "financial",
        "chunker"    : chunk_financial,
        "encoding"   : "utf-8",
    },
    {
        "file"       : "gujarat_business_schemes.csv",
        "collection" : "schemes",
        "chunker"    : chunk_schemes,
        "encoding"   : "utf-8",
    },
    {
        "file"       : "market_wise_price_report.csv",
        "collection" : "market_prices",
        "chunker"    : chunk_market_prices,
        "encoding"   : "utf-8",
    },
    {
        "file"       : "mehsana_district_literacy_2011.csv",
        "collection" : "literacy",
        "chunker"    : chunk_literacy,
        "encoding"   : "utf-8",
    },
]


# ══════════════════════════════════════════════════════════════════════════
# 5.  RETRIEVAL HELPER (used by rag_engine.py)
# ══════════════════════════════════════════════════════════════════════════

def retrieve_chunks(
    query: str,
    collection_name: str,
    n: int = 5,
    where: Optional[Dict[str, str]] = None,
    client=None,
    chroma_client=None,
) -> List[Dict[str, Any]]:
    """
    Semantic search over a ChromaDB collection.

    Args:
        query           : Natural-language question / context string.
        collection_name : One of the DATASETS collection names.
        n               : Number of top results to return.
        where           : Optional metadata filter dict, e.g. {"district": "Mehsana"}.
        client          : Gemini client (auto-created if None).
        chroma_client   : ChromaDB client (auto-created if None).

    Returns:
        List of dicts with keys: document, metadata, distance, id.
    """
    if chroma_client is None:
        chroma_client = get_chroma_client()
    if client is None:
        client = _get_gemini_client()

    collection = chroma_client.get_collection(name=collection_name)
    q_emb = embed_texts([query], client=client)[0].tolist()

    kwargs: Dict[str, Any] = {"query_embeddings": [q_emb], "n_results": n}
    if where:
        kwargs["where"] = where

    results = collection.query(**kwargs)

    output = []
    for doc, meta, dist, rid in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
        results["ids"][0],
    ):
        output.append({"document": doc, "metadata": meta, "distance": dist, "id": rid})
    return output


def retrieve_multi_collection(
    query: str,
    collection_names: Optional[List[str]] = None,
    n_per_collection: int = 3,
) -> List[Dict[str, Any]]:
    """
    Query multiple collections at once and return merged, distance-sorted results.
    Defaults to all registered collections.
    """
    if collection_names is None:
        collection_names = [d["collection"] for d in DATASETS]

    chroma_client = get_chroma_client()
    gemini_client = _get_gemini_client()
    all_results: List[Dict[str, Any]] = []

    for col in collection_names:
        try:
            results = retrieve_chunks(
                query, col, n=n_per_collection,
                client=gemini_client, chroma_client=chroma_client,
            )
            all_results.extend(results)
        except Exception as exc:
            log.warning("Skipping collection '%s': %s", col, exc)

    # Sort by ascending distance (closer = more relevant)
    all_results.sort(key=lambda x: x["distance"])
    return all_results


# ══════════════════════════════════════════════════════════════════════════
# 6.  MAIN INGESTION PIPELINE
# ══════════════════════════════════════════════════════════════════════════

def ingest_dataset(ds: Dict[str, Any], chroma_client, gemini_client) -> int:
    """
    Full pipeline for one dataset: load → chunk → embed → upsert.
    Returns number of documents indexed.
    """
    csv_path = DATA_DIR / ds["file"]
    collection_name = ds["collection"]
    chunker = ds["chunker"]
    encoding = ds.get("encoding", "utf-8")
    nrows = ds.get("nrows", None)

    log.info("▶ Loading  %s", ds["file"])
    df = pd.read_csv(
        csv_path,
        encoding=encoding,
        encoding_errors="replace",
        low_memory=False,
        nrows=nrows,
    )
    log.info("  Loaded %d rows × %d columns", len(df), len(df.columns))

    # Replace NaN with empty string across the board for cleaner chunks
    df = df.fillna("")

    log.info("  Chunking rows → text passages …")
    docs, metas, ids = chunker(df)
    log.info("  Generated %d passages", len(docs))

    log.info("  Embedding via Gemini text-embedding-004 …")
    embeddings = embed_texts(docs, client=gemini_client)   # shape (N, 768)

    log.info("  Upserting into ChromaDB collection '%s' …", collection_name)
    upsert_collection(chroma_client, collection_name, ids, docs, embeddings, metas)

    return len(docs)


def run_ingestion(skip_existing: bool = True) -> None:
    """Ingest all registered datasets into ChromaDB."""
    log.info("=== Dataset Chunking & Vector Embedding Pipeline ===")
    log.info("Vector store path: %s", VECTOR_DIR)

    gemini_client = _get_gemini_client()
    chroma_client = get_chroma_client()

    # Existing collection names
    existing = {c.name for c in chroma_client.list_collections()}
    log.info("Existing collections: %s", existing or "none")

    summary: Dict[str, int] = {}
    for ds in DATASETS:
        col = ds["collection"]
        if skip_existing and col in existing:
            coll = chroma_client.get_collection(col)
            cnt = coll.count()
            log.info("⏭ Skipping '%s' (already has %d docs). Use --force to re-embed.", col, cnt)
            summary[col] = cnt
            continue
        try:
            n = ingest_dataset(ds, chroma_client, gemini_client)
            summary[col] = n
        except Exception as exc:
            log.error("✗ Failed to ingest '%s': %s", ds["file"], exc)
            summary[ds["collection"]] = 0

    log.info("\n══════════════════════════════════")
    log.info("  INGESTION SUMMARY")
    log.info("══════════════════════════════════")
    total = 0
    for col, cnt in summary.items():
        log.info("  %-20s : %6d docs", col, cnt)
        total += cnt
    log.info("  ─────────────────────────────")
    log.info("  %-20s : %6d docs", "TOTAL", total)
    log.info("══════════════════════════════════")
    log.info("Vector DB saved at: %s", VECTOR_DIR)


def run_smoke_test() -> None:
    """Quick retrieval test after ingestion."""
    test_queries = [
        ("dairy farming subsidy Mehsana",        "schemes"),
        ("grocery kirana shop Visnagar",          "msme"),
        ("wheat MSP price per quintal 2026",      "market_prices"),
        ("population literacy rate Unjha",        "population"),
        ("interest rate PMEGP loan rural",        "financial"),
    ]
    log.info("\n=== SMOKE TEST: Semantic Retrieval ===")
    for query, col in test_queries:
        log.info("\nQuery [%s]: %s", col, query)
        try:
            results = retrieve_chunks(query, col, n=2)
            for i, r in enumerate(results, 1):
                log.info("  #%d (dist=%.4f): %s", i, r["distance"], r["document"][:120])
        except Exception as exc:
            log.warning("  ✗ %s", exc)


# ══════════════════════════════════════════════════════════════════════════
# 7.  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Embed all datasets into ChromaDB")
    parser.add_argument(
        "--force",  action="store_true",
        help="Re-embed even if collection already exists",
    )
    parser.add_argument(
        "--test",   action="store_true",
        help="Skip ingestion; run smoke-test retrieval only",
    )
    parser.add_argument(
        "--dataset", type=str, default=None,
        help="Embed a single dataset by collection name (e.g. msme)",
    )
    args = parser.parse_args()

    if args.test:
        run_smoke_test()
    elif args.dataset:
        ds_map = {d["collection"]: d for d in DATASETS}
        if args.dataset not in ds_map:
            log.error("Unknown dataset '%s'. Choose from: %s", args.dataset, list(ds_map))
            sys.exit(1)
        g_client = _get_gemini_client()
        c_client = get_chroma_client()
        ingest_dataset(ds_map[args.dataset], c_client, g_client)
    else:
        run_ingestion(skip_existing=not args.force)
