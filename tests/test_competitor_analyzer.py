from app.services.competitor_analyzer import build_swot_summary, compare_competitors


def test_compare_competitors_basic():
    comps = [
        {
            "company_name": "A",
            "price_range": "$$",
            "market_share_estimate": 30.0,
            "strengths": "Big",
            "weaknesses": "Slow",
        },
        {
            "company_name": "B",
            "price_range": "$",
            "market_share_estimate": 10.0,
        },
        {"company_name": "C"},
    ]
    result = compare_competitors(comps)
    assert result["total_competitors"] == 3
    assert result["summary"]["with_price"] == 2
    assert result["summary"]["with_market_share"] == 2
    assert result["summary"]["avg_market_share"] == 20.0
    assert result["comparison_matrix"][0]["company_name"] == "A"


def test_build_swot_summary_full():
    comp = {
        "company_name": "TestCo",
        "strengths": "Strong brand",
        "weaknesses": "High price",
        "price_range": "$$$",
        "target_market": "Enterprise",
        "market_share_estimate": 15.0,
        "main_product": "Widget X",
        "website": "https://testco.com",
    }
    swot = build_swot_summary(comp)
    assert swot["company_name"] == "TestCo"
    assert swot["strengths"] == "Strong brand"
    assert len(swot["opportunities"]) >= 3
    assert len(swot["threats"]) == 0


def test_build_swot_summary_missing():
    comp = {"company_name": "EmptyCo"}
    swot = build_swot_summary(comp)
    assert swot["company_name"] == "EmptyCo"
    assert len(swot["threats"]) >= 3