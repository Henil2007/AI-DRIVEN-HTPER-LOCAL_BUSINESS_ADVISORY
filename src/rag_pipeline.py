"""
RAG Pipeline — Vector DB → Gemini AI Advisory
===============================================
End-to-end Retrieval-Augmented Generation pipeline:

  User Query
      │
      ▼
  [1] Embed query  ──── Gemini text-embedding-004
      │
      ▼
  [2] Retrieve top-k chunks ──── ChromaDB cosine search (all 7 collections)
      │
      ▼
  [3] Build context block  ──── ranked, deduplicated passages
      │
      ▼
  [4] Inject into prompt   ──── structured RAG prompt template
      │
      ▼
  [5] Gemini LLM inference ──── gemini-2.5-flash (with fallback chain)
      │
      ▼
  Grounded, data-backed advisory answer

Usage (CLI):
    python src/rag_pipeline.py "What is the best business to start in Visnagar Mehsana?"
    python src/rag_pipeline.py --query "dairy farming subsidy" --collections schemes financial --top_k 5
    python src/rag_pipeline.py --interactive

Usage (import):
    from rag_pipeline import query_rag
    answer = query_rag("PMEGP subsidy for grocery shop in Mehsana")
    print(answer)
"""

import os
import sys
import argparse
import logging
import textwrap
from typing import List, Optional, Dict, Any

import numpy as np
import pandas as pd

# UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# Sibling imports
sys.path.insert(0, os.path.dirname(__file__))
from embed_data import (
    retrieve_chunks,
    retrieve_multi_collection,
    get_chroma_client,
    _get_gemini_client,
    embed_texts,
    DATASETS,
)

# ═══════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════

DEFAULT_TOP_K_PER_COLLECTION = 4
MAX_CONTEXT_CHUNKS = 15

GENERATION_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]

COLLECTION_LABELS = {
    "population"   : "Census Demographics",
    "msme"         : "MSME Enterprise Registry",
    "agriculture"  : "Agricultural Data",
    "financial"    : "Financial Benchmarks",
    "schemes"      : "Government Schemes & Subsidies",
    "market_prices": "Market & MSP Commodity Prices",
    "literacy"     : "District Literacy Statistics",
}

ALL_COLLECTIONS = [d["collection"] for d in DATASETS]


# ═══════════════════════════════════════════════════════════════════════════
# STEP 1 — RETRIEVAL
# ═══════════════════════════════════════════════════════════════════════════

def retrieve_context(
    query: str,
    collections: Optional[List[str]] = None,
    top_k_per_collection: int = DEFAULT_TOP_K_PER_COLLECTION,
    max_chunks: int = MAX_CONTEXT_CHUNKS,
    gemini_client=None,   # kept for API compatibility, not used for embedding
    chroma_client=None,
) -> List[Dict[str, Any]]:
    """
    Embed the query locally (no API key needed) and retrieve top-k
    semantically similar chunks from ChromaDB collections.

    Returns a ranked list of chunk dicts:
        {document, metadata, distance, id, collection, label}
    """
    if collections is None:
        collections = ALL_COLLECTIONS
    if chroma_client is None:
        chroma_client = get_chroma_client()

    log.info("Retrieving context for: '%s'", query[:80])
    log.info("Searching %d collections (top %d each)...", len(collections), top_k_per_collection)

    # Embed query using LOCAL model (no API key needed)
    q_vector = embed_texts([query])[0].tolist()

    all_chunks: List[Dict[str, Any]] = []

    for col_name in collections:
        try:
            collection = chroma_client.get_collection(name=col_name)
            n = min(top_k_per_collection, collection.count())
            results = collection.query(
                query_embeddings=[q_vector],
                n_results=n,
            )
            for doc, meta, dist, rid in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
                results["ids"][0],
            ):
                all_chunks.append({
                    "document"  : doc,
                    "metadata"  : meta,
                    "distance"  : dist,
                    "id"        : rid,
                    "collection": col_name,
                    "label"     : COLLECTION_LABELS.get(col_name, col_name),
                })
        except Exception as exc:
            log.warning("Collection '%s' skipped: %s", col_name, exc)

    # Sort by cosine distance (ascending = most relevant first)
    all_chunks.sort(key=lambda x: x["distance"])

    # Deduplicate by first 120 chars of document text
    seen, unique = set(), []
    for chunk in all_chunks:
        key = chunk["document"][:120]
        if key not in seen:
            seen.add(key)
            unique.append(chunk)

    top_chunks = unique[:max_chunks]
    log.info("Returning %d unique chunks (from %d raw).", len(top_chunks), len(all_chunks))
    return top_chunks


# ═══════════════════════════════════════════════════════════════════════════
# STEP 2 — CONTEXT BUILDER
# ═══════════════════════════════════════════════════════════════════════════

def build_context_block(chunks: List[Dict[str, Any]]) -> str:
    """
    Format retrieved chunks into a structured, LLM-readable context block,
    grouped by source collection for clarity.
    """
    if not chunks:
        return "No relevant data retrieved from the vector database."

    grouped: Dict[str, List[Dict]] = {}
    for chunk in chunks:
        grouped.setdefault(chunk["label"], []).append(chunk)

    lines = [
        "=" * 70,
        "RETRIEVED KNOWLEDGE BASE CONTEXT (from local datasets)",
        "=" * 70,
    ]

    for label, group in grouped.items():
        lines.append(f"\n[{label.upper()}]")
        for i, c in enumerate(group, 1):
            passage = c["document"].strip()
            if len(passage) > 300:
                passage = passage[:297] + "..."
            similarity = round((1 - c["distance"]) * 100, 1)
            lines.append(f"  {i}. (relevance: {similarity}%) {passage}")

    lines.append("\n" + "=" * 70)
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════
# STEP 3 — PROMPT BUILDER
# ═══════════════════════════════════════════════════════════════════════════

RAG_SYSTEM_PROMPT = (
    "You are an expert AI Business Advisor for small and micro enterprises in India, "
    "specializing in Mehsana district, Gujarat. You have access to real local data including:\n"
    "- Census demographics of villages and towns (715 locations)\n"
    "- 63,925 registered MSME enterprises in Mehsana district\n"
    "- Agricultural crop data and mandi prices\n"
    "- Government schemes (PMEGP, MUDRA, PMFME, state subsidies)\n"
    "- Financial benchmarks for various business sectors\n"
    "- Market commodity prices and MSP rates (2026-27)\n"
    "- District literacy and socio-economic indicators\n\n"
    "Your advice must be:\n"
    "1. GROUNDED - cite specific data points from the context\n"
    "2. ACTIONABLE - give concrete next steps, not generic advice\n"
    "3. HYPER-LOCAL - reference Mehsana district specifics whenever available\n"
    "4. FINANCIALLY PRECISE - use actual figures from the retrieved data\n"
)


def build_rag_prompt(query: str, context_block: str) -> str:
    """Compose the final prompt injecting retrieved context + user query."""
    return (
        f"{RAG_SYSTEM_PROMPT}\n"
        f"{context_block}\n\n"
        f"{'=' * 70}\n"
        f"USER QUESTION:\n"
        f"{'=' * 70}\n"
        f"{query}\n\n"
        f"{'=' * 70}\n"
        f"INSTRUCTIONS:\n"
        f"{'=' * 70}\n"
        "- Use the RETRIEVED KNOWLEDGE BASE CONTEXT above as your PRIMARY source.\n"
        "- Explicitly reference specific data points (enterprise names, scheme %, "
        "  commodity prices, population figures) from the context.\n"
        "- If context is insufficient, supplement with general India MSME knowledge "
        "  and label those parts as '[General Knowledge]'.\n"
        "- Format with clean markdown: ## headings, bullet points, tables where helpful.\n"
        "- End with a concise '## Key Takeaway' in 2-3 sentences.\n\n"
        "Answer:"
    )


# ═══════════════════════════════════════════════════════════════════════════
# STEP 4 — GEMINI GENERATION
# ═══════════════════════════════════════════════════════════════════════════

def generate_answer(prompt: str, gemini_client=None) -> str:
    """
    Send the RAG prompt to Gemini and return generated text.
    Tries multiple models with automatic fallback.
    """
    if gemini_client is None:
        gemini_client = _get_gemini_client()

    last_error = None
    for model_name in GENERATION_MODELS:
        try:
            log.info("Calling Gemini model: %s", model_name)
            response = gemini_client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response.text:
                log.info("Response received from %s.", model_name)
                return response.text
        except Exception as exc:
            log.warning("Model %s failed: %s", model_name, exc)
            last_error = exc

    log.error("All Gemini models failed. Returning offline summary.")
    return (
        f"[OFFLINE MODE - Gemini API unavailable: {last_error}]\n\n"
        "The vector database retrieved the following context:\n\n"
        + "\n".join(
            l for l in prompt.split("\n")
            if l.strip() and not l.startswith("=") and not l.startswith("USER") and not l.startswith("INSTR")
        )[:2000]
        + "\n\n**Please check your GEMINI_API_KEY (needs AIzaSy... format from aistudio.google.com) and retry.**"
    )


# ═══════════════════════════════════════════════════════════════════════════
# STEP 5 — PUBLIC API (full pipeline)
# ═══════════════════════════════════════════════════════════════════════════

def query_rag(
    query: str,
    collections: Optional[List[str]] = None,
    top_k_per_collection: int = DEFAULT_TOP_K_PER_COLLECTION,
    max_chunks: int = MAX_CONTEXT_CHUNKS,
    verbose: bool = False,
) -> str:
    """
    Full RAG pipeline: query -> retrieve (local embed) -> build context -> generate (Gemini).

    Embedding uses local sentence-transformers (no API key needed).
    Generation uses Gemini via GEMINI_API_KEY (works with AQ. OAuth tokens too).
    """
    gemini_client = _get_gemini_client()   # for generation only
    chroma_client = get_chroma_client()

    chunks = retrieve_context(
        query=query,
        collections=collections,
        top_k_per_collection=top_k_per_collection,
        max_chunks=max_chunks,
        chroma_client=chroma_client,
    )

    context_block = build_context_block(chunks)

    if verbose:
        print("\n" + context_block + "\n")

    prompt = build_rag_prompt(query, context_block)
    return generate_answer(prompt, gemini_client=gemini_client)


def query_rag_with_details(
    query: str,
    collections: Optional[List[str]] = None,
    top_k_per_collection: int = DEFAULT_TOP_K_PER_COLLECTION,
    max_chunks: int = MAX_CONTEXT_CHUNKS,
) -> Dict[str, Any]:
    """
    Same as query_rag() but returns a rich dict with all pipeline details
    (chunks, context block, full prompt, answer) — useful for debugging or UI.
    """
    gemini_client = _get_gemini_client()
    chroma_client = get_chroma_client()

    chunks = retrieve_context(
        query, collections=collections,
        top_k_per_collection=top_k_per_collection, max_chunks=max_chunks,
        gemini_client=gemini_client, chroma_client=chroma_client,
    )
    context_block = build_context_block(chunks)
    prompt = build_rag_prompt(query, context_block)
    answer = generate_answer(prompt, gemini_client=gemini_client)

    return {
        "query"               : query,
        "chunks"              : chunks,
        "context_block"       : context_block,
        "prompt"              : prompt,
        "answer"              : answer,
        "collections_searched": collections or ALL_COLLECTIONS,
        "chunks_retrieved"    : len(chunks),
    }


# ═══════════════════════════════════════════════════════════════════════════
# MAIN.PY / RAG_ENGINE INTEGRATION HELPER
# ═══════════════════════════════════════════════════════════════════════════

def run_advisory_rag(
    village_name: str,
    margin_capital: float,
    category: str,
    state: str = "Gujarat",
    district: str = "Mehsana",
) -> str:
    """
    Convenience wrapper called from main.py / rag_engine.py.
    Builds a structured business query and runs the full RAG pipeline.
    """
    query = (
        f"I want to start a {category} business in {village_name}, "
        f"{district} district, {state}. "
        f"My investment budget (margin capital) is Rs.{margin_capital:,.0f}. "
        f"Give me: "
        f"(1) Count of similar MSME enterprises nearby. "
        f"(2) Government schemes and subsidies I am eligible for. "
        f"(3) Current commodity and raw material prices for my sector. "
        f"(4) Financial benchmarks: turnover, loan amount, interest rate. "
        f"(5) Local demographics and consumer base analysis. "
        f"Provide a complete hyper-local business advisory."
    )
    return query_rag(query, verbose=False)


# ═══════════════════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def _div(char="=", w=72):
    print(char * w)


def interactive_mode():
    """Interactive REPL loop for RAG querying."""
    _div()
    print("  RAG PIPELINE - Interactive Query Mode")
    print("  Ask any business question about Mehsana district.")
    print("  Type 'exit' or 'quit' to stop.")
    _div()
    print(f"  Collections: {', '.join(ALL_COLLECTIONS)}")
    _div()

    while True:
        try:
            query = input("\n>> Your question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not query:
            continue
        if query.lower() in ("exit", "quit", "q"):
            print("Goodbye.")
            break

        print("\nSearching vector DB and generating answer...\n")
        try:
            answer = query_rag(query, verbose=True)
            _div("-")
            print("ANSWER:")
            _div("-")
            print(answer)
            _div()
        except Exception as exc:
            print(f"[ERROR] {exc}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="RAG Pipeline: query local vector DB + Gemini AI advisory"
    )
    parser.add_argument(
        "query", nargs="?", type=str,
        help="Natural-language question (positional).",
    )
    parser.add_argument(
        "--query", "-q", dest="query_flag", type=str,
        help="Natural-language question (flag form).",
    )
    parser.add_argument(
        "--collections", "-c", nargs="+", default=None,
        choices=ALL_COLLECTIONS + ["all"],
        help="Collections to search. E.g. --collections schemes financial",
    )
    parser.add_argument(
        "--top_k", "-k", type=int, default=DEFAULT_TOP_K_PER_COLLECTION,
        help=f"Chunks per collection (default: {DEFAULT_TOP_K_PER_COLLECTION})",
    )
    parser.add_argument(
        "--max_chunks", type=int, default=MAX_CONTEXT_CHUNKS,
        help=f"Max chunks in prompt (default: {MAX_CONTEXT_CHUNKS})",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Print retrieved context chunks before the answer.",
    )
    parser.add_argument(
        "--interactive", "-i", action="store_true",
        help="Launch interactive REPL query mode.",
    )
    parser.add_argument(
        "--details", action="store_true",
        help="Print full pipeline details: chunks + prompt + answer.",
    )

    args = parser.parse_args()
    final_query = args.query or args.query_flag
    cols = None if (not args.collections or "all" in args.collections) else args.collections

    if args.interactive or not final_query:
        interactive_mode()
    elif args.details:
        result = query_rag_with_details(
            final_query, collections=cols,
            top_k_per_collection=args.top_k, max_chunks=args.max_chunks,
        )
        _div()
        print(f"Query     : {result['query']}")
        print(f"Searched  : {result['collections_searched']}")
        print(f"Retrieved : {result['chunks_retrieved']} chunks")
        _div()
        print(result["context_block"])
        _div()
        print("ANSWER:")
        _div("-")
        print(result["answer"])
        _div()
    else:
        answer = query_rag(
            final_query, collections=cols,
            top_k_per_collection=args.top_k, max_chunks=args.max_chunks,
            verbose=args.verbose,
        )
        _div()
        print("ANSWER:")
        _div("-")
        print(answer)
        _div()
