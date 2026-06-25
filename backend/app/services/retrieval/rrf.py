"""Reciprocal Rank Fusion implementation.

RRF combines ranked BM25 and vector search outputs without relying on score
normalization between retrieval methods.
"""

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class RRFResult:
    """Fused retrieval result."""

    rank: int
    item_id: str
    rrf_score: float
    data: Any
    source_ranks: dict[str, int | None]


class ReciprocalRankFusion:
    """Fuse multiple ranked result sets using the RRF formula."""

    def __init__(self, k: int = 60) -> None:
        self.k = k

    def fuse(self, result_sets: dict[str, list[tuple[str, Any]]]) -> list[RRFResult]:
        """Return fused results sorted by descending RRF score."""

        all_items: dict[str, dict[str, Any]] = {}

        for method_name, results in result_sets.items():
            for rank, (item_id, item_data) in enumerate(results, start=1):
                item = all_items.setdefault(
                    item_id,
                    {"data": item_data, "source_ranks": {}},
                )
                item["source_ranks"][method_name] = rank

        fused_items = []
        for item_id, item in all_items.items():
            source_ranks: dict[str, int | None] = {}
            score = 0.0
            for method_name in result_sets:
                rank = item["source_ranks"].get(method_name)
                source_ranks[method_name] = rank
                if rank is not None:
                    score += 1.0 / (self.k + rank)
            fused_items.append((item_id, score, item["data"], source_ranks))

        fused_items.sort(key=lambda item: item[1], reverse=True)

        results = [
            RRFResult(
                rank=rank,
                item_id=item_id,
                rrf_score=score,
                data=data,
                source_ranks=source_ranks,
            )
            for rank, (item_id, score, data, source_ranks) in enumerate(fused_items)
        ]
        logger.info("RRF fusion completed", extra={"result_count": len(results)})
        return results
