"""Reciprocal Rank Fusion implementation.

Combines multiple ranked retrieval result sets using RRF scoring.

RRF Formula:
    RRF_score(d) = Σ 1 / (k + rank(d))
    
Where:
    - k is a constant (default 60)
    - rank(d) is the 1-based rank of document d
    - The sum is over all retrieval methods

Why RRF instead of score averaging:
    1. Score normalization: Different retrieval methods (BM25, vector similarity)
       produce scores on different scales. RRF normalizes by rank position.
    2. Robustness: RRF is less sensitive to extreme scores from one method.
    3. Consensus ranking: Documents ranked high by multiple methods get boosted.
    4. Simplicity: No need to calibrate relative weights between methods.
    5. Interpretability: A document's RRF score directly reflects its consensus
       ranking across all retrieval methods.
"""

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class RRFResult:
    """Result from RRF fusion."""

    rank: int
    """Fused rank position (0-based)."""
    item_id: str
    """Item identifier (e.g., chunk_id)."""
    rrf_score: float
    """RRF fusion score."""
    data: Any
    """Original data (e.g., chunk)."""
    source_ranks: dict[str, int | None]
    """Rank in each source retrieval method (None if not retrieved)."""


class ReciprocalRankFusion:
    """Reciprocal Rank Fusion scorer for combining multiple rankings.
    
    Implements RRF as described in:
    "Reciprocal Rank Fusion outperforms Condorcet and Individual Rank Learning
    Methods for Evaluating Web Search Relevance" (Cormack et al., 2009)
    """

    def __init__(self, k: int = 60) -> None:
        """Initialize RRF scorer.
        
        Args:
            k: Constant for RRF formula. Default 60 based on research.
               Higher k gives more weight to retrieval agreement.
        """
        self.k = k
        logger.debug(f"Initialized RRF with k={k}")

    def fuse(
        self,
        result_sets: dict[str, list[tuple[str, Any]]],
        default_rank_penalty: int = 1000,
    ) -> list[RRFResult]:
        """Fuse multiple ranked result sets using RRF.
        
        Args:
            result_sets: Dictionary mapping retrieval method names to lists of
                        (item_id, item_data) tuples in ranked order.
            default_rank_penalty: Rank assigned to items not in a result set.
        
        Returns:
            List of RRFResult objects sorted by RRF score (descending).
        """
        # Collect all unique items and their ranks in each result set
        all_items = {}  # item_id -> {method_name -> rank}

        for method_name, results in result_sets.items():
            for rank, (item_id, item_data) in enumerate(results):
                if item_id not in all_items:
                    all_items[item_id] = {
                        "data": item_data,
                        "source_ranks": {},
                    }
                # Store 1-based rank for RRF formula
                all_items[item_id]["source_ranks"][method_name] = rank + 1

        # Calculate RRF scores
        rrf_scores = {}
        for item_id, item_info in all_items.items():
            score = 0.0
            source_ranks = {}

            for method_name in result_sets.keys():
                rank = item_info["source_ranks"].get(method_name)
                source_ranks[method_name] = rank
                
                if rank is not None:
                    # RRF formula: 1 / (k + rank)
                    score += 1.0 / (self.k + rank)

            rrf_scores[item_id] = {
                "score": score,
                "data": item_info["data"],
                "source_ranks": source_ranks,
            }

        # Sort by RRF score descending
        sorted_items = sorted(
            rrf_scores.items(),
            key=lambda x: x[1]["score"],
            reverse=True,
        )

        # Create RRFResult objects
        results = []
        for rank, (item_id, item_info) in enumerate(sorted_items):
            results.append(
                RRFResult(
                    rank=rank,
                    item_id=item_id,
                    rrf_score=item_info["score"],
                    data=item_info["data"],
                    source_ranks=item_info["source_ranks"],
                )
            )

        logger.info(
            "RRF fusion completed",
            extra={
                "total_items": len(results),
                "methods_count": len(result_sets),
                "top_score": results[0].rrf_score if results else 0,
            },
        )

        return results
