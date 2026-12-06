"""SWOT-linked B2B outreach draft generation.

All functions accept plain dicts (or ORM objects converted to dicts) and return
structured, JSON-serialisable dicts. No database calls and no email sending are
performed here.
"""

from __future__ import annotations

from typing import Any


def _get(obj: dict[str, Any] | Any, key: str, default: Any = None) -> Any:
    """Read a key from a dict OR an object attribute, returning default if missing."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _swot_insights(report: dict[str, Any] | Any | None) -> dict[str, Any]:
    """Extract usable SWOT/competitor insights from an analysis report."""
    if report is None:
        return {}

    competitor = _get(report, "competitor") or {}
    insights: dict[str, Any] = {
        "competitor_name": _get(competitor, "company_name") or _get(report, "competitor_name"),
        "main_product": _get(competitor, "main_product"),
        "price_range": _get(competitor, "price_range"),
        "target_market": _get(competitor, "target_market"),
        "strengths": _get(competitor, "strengths"),
        "weaknesses": _get(competitor, "weaknesses"),
        "market_share": _get(competitor, "market_share_estimate"),
        "summary": _get(report, "summary"),
        "key_findings": _get(report, "key_findings"),
        "recommendations": _get(report, "recommendations"),
    }
    return {k: v for k, v in insights.items() if v not in (None, "")}


def generate_outreach_draft(
    lead: dict[str, Any] | Any,
    swot_report: dict[str, Any] | Any | None = None,
) -> dict[str, str]:
    """Build a personalized B2B outreach email draft (subject + body).

    The draft is personalized with the lead's details and, when a SWOT report
    (and its linked competitor) is available, references relevant competitor
    insights. No email is sent.
    """
    company = _get(lead, "company_name") or "there"
    website = _get(lead, "website")
    industry = _get(lead, "industry")
    lead_score = _get(lead, "lead_score")
    status = _get(lead, "status")

    insights = _swot_insights(swot_report)

    # ----- Subject line -----
    if insights.get("competitor_name") and insights.get("main_product"):
        subject = (
            f"A quick idea for {company} — alongside {insights['competitor_name']}"
        )
    elif insights.get("main_product"):
        subject = f"A quick idea for {company} ({insights['main_product']})"
    else:
        subject = f"A quick idea for {company}"

    # ----- Body -----
    lines: list[str] = []
    lines.append(f"Hi {company} team,")

    opening = "I came across "
    if website:
        opening += f"your site ({website})"
    else:
        opening += f"{company}"
    if industry:
        opening += f" and your work in the {industry} space"
    opening += "."
    lines.append(opening)
    lines.append("")

    # Value hook anchored in SWOT/competitor context when available.
    if insights.get("weaknesses"):
        lines.append(
            "I noticed that "
            f"{insights['competitor_name'] or 'some players in your market'}"
            f" have been challenged by: {insights['weaknesses']}. "
            "That's often where the biggest opportunity to stand out lies."
        )
    elif insights.get("main_product"):
        lines.append(
            f"With {insights['main_product']} shaping conversations in your "
            "market, now is a good time to make sure your own outreach "
            "lands as clearly as your product does."
        )
    else:
        lines.append(
            "I help B2B teams sharpen their outbound so the right "
            "conversations happen sooner."
        )
    lines.append("")

    if insights.get("recommendations"):
        lines.append("A few thoughts based on what I've seen:")
        lines.append(f"- {insights['recommendations']}")
        lines.append("")

    if website:
        lines.append(f"I'd love to show you what's possible for {company}.")
        lines.append(f"Are you open to a brief 15-minute chat next week?")
    else:
        lines.append(
            f"I'd love to learn more about {company} and share a few ideas "
            "that could help. Are you open to a brief 15-minute chat?"
        )
    lines.append("")

    lines.append("Best regards,")
    lines.append("B2B Lead Agent")

    body = "\n".join(lines)

    return {"subject": subject, "body": body}
