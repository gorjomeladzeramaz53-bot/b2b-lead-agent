"""Competitor comparison and SWOT-style summary builders.

All functions accept plain dicts (or ORM objects converted to dicts) and
return structured, JSON-serialisable dicts. No database calls are made here.
"""

from typing import Any


def _clean_value(value: Any) -> Any:
    """Return value or None if it is missing/empty string."""
    if value is None or value == "":
        return None
    return value


def compare_competitors(competitors: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a structured comparison matrix for a list of competitor dicts.

    Each competitor dict may contain keys like:
        company_name, website, main_product, price_range,
        target_market, strengths, weaknesses, market_share_estimate

    Returns:
        {
            "total_competitors": int,
            "summary": {
                "with_price": int,
                "with_market_share": int,
                "avg_market_share": float | None,
            },
            "comparison_matrix": [ {...}, ... ]
        }
    """
    matrix = []
    market_shares: list[float] = []
    with_price = 0
    with_market_share = 0

    for c in competitors:
        company_name = _clean_value(c.get("company_name")) or "Unknown"
        market_share = c.get("market_share_estimate")
        if isinstance(market_share, (int, float)):
            market_shares.append(float(market_share))
            with_market_share += 1

        if _clean_value(c.get("price_range")):
            with_price += 1

        matrix.append(
            {
                "company_name": company_name,
                "website": _clean_value(c.get("website")),
                "main_product": _clean_value(c.get("main_product")),
                "price_range": _clean_value(c.get("price_range")),
                "target_market": _clean_value(c.get("target_market")),
                "market_share_estimate": (
                    float(market_share) if isinstance(market_share, (int, float)) else None
                ),
                "strengths": _clean_value(c.get("strengths")),
                "weaknesses": _clean_value(c.get("weaknesses")),
            }
        )

    # Sort by market share descending (None values last).
    matrix.sort(
        key=lambda x: (
            x["market_share_estimate"] is None,
            -x["market_share_estimate"] if x["market_share_estimate"] is not None else 0,
        )
    )

    avg_market_share = (
        round(sum(market_shares) / len(market_shares), 2) if market_shares else None
    )

    return {
        "total_competitors": len(matrix),
        "summary": {
            "with_price": with_price,
            "with_market_share": with_market_share,
            "avg_market_share": avg_market_share,
        },
        "comparison_matrix": matrix,
    }


def build_swot_summary(competitor: dict[str, Any]) -> dict[str, Any]:
    """Build a SWOT-style summary for a single competitor.

    Input dict may include: strengths, weaknesses, main_product,
    price_range, target_market, market_share_estimate.

    Returns:
        {
            "company_name": str,
            "strengths": str,
            "weaknesses": str,
            "opportunities": [str, ...],
            "threats": [str, ...],
        }
    """
    company_name = _clean_value(competitor.get("company_name")) or "Unknown"
    strengths = _clean_value(competitor.get("strengths")) or "Not specified"
    weaknesses = _clean_value(competitor.get("weaknesses")) or "Not specified"

    opportunities: list[str] = []
    threats: list[str] = []

    price_range = _clean_value(competitor.get("price_range"))
    if price_range:
        opportunities.append(f"Price positioning: {price_range}")
    else:
        threats.append("Pricing information not available")

    market_share = competitor.get("market_share_estimate")
    if isinstance(market_share, (int, float)):
        opportunities.append(f"Estimated market share: {market_share}%")
    else:
        threats.append("Market share unknown")

    target_market = _clean_value(competitor.get("target_market"))
    if target_market:
        opportunities.append(f"Target market defined: {target_market}")
    else:
        threats.append("Target market not defined")

    main_product = _clean_value(competitor.get("main_product"))
    if main_product:
        opportunities.append(f"Clear main product: {main_product}")
    else:
        threats.append("Main product not specified")

    website = _clean_value(competitor.get("website"))
    if website:
        opportunities.append(f"Online presence: {website}")
    else:
        threats.append("Website not provided")

    return {
        "company_name": company_name,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "opportunities": opportunities,
        "threats": threats,
    }