"""The three risk types, and the rules that decide whether an outcome came true.

docs/outcome_rules.md explains these rules in words. Change both together, and
only before outcomes are labelled.
"""
import calendar
from datetime import date

RISK_TYPES = {
    "few_customers": {
        "title": "Few large customers",
        "definition": (
            "The company depends on one customer or a small group of customers for a "
            "significant part of its revenue. A risk about losing customers in general, "
            "with no dependence on a few of them, is 'other'."
        ),
    },
    "one_plant": {
        "title": "Dependence on one plant",
        "definition": (
            "All or most manufacturing happens at one plant, or at several plants in the "
            "same town or industrial area, so that one local event could stop most "
            "production. A risk about accidents or shutdowns that does not mention this "
            "concentration is 'other'. Plants in different towns of one state is 'other'."
        ),
    },
    "imported_materials": {
        "title": "Imported raw materials",
        "definition": (
            "The company depends on raw materials bought from other countries, so import "
            "limits, supply problems abroad or shipping costs could hurt it. A risk about "
            "raw material prices or suppliers that does not mention this dependence on "
            "imports is 'other'. A risk only about exchange rates is also 'other'."
        ),
    },
}
OUTCOMES = {"came_true": "came true", "did_not": "did not", "not_found": "not found"}

WINDOW_MONTHS = 24
# Provisional answers to the open question in the project plan. The team decides them.
CUSTOMER_SHARE_FALL_POINTS = 10.0
CUSTOMER_SALES_MUST_ALSO_FALL = True


def add_months(day, months):
    index = day.year * 12 + day.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def window_end(listed):
    return add_months(listed, WINDOW_MONTHS)


def customer_outcome(share_before, share_after, revenue_before, revenue_after):
    """Apply the customer share rule. Shares are percentages of revenue.

    A share can fall because other customers grew, which is not a loss. So by
    default the rupee sales to the same group must have fallen too.
    """
    if share_before is None or share_after is None:
        return "not_found"
    if round(share_before - share_after, 6) < CUSTOMER_SHARE_FALL_POINTS:
        return "did_not"
    if not CUSTOMER_SALES_MUST_ALSO_FALL:
        return "came_true"
    if revenue_before is None or revenue_after is None:
        return "not_found"
    fell = share_after * revenue_after < share_before * revenue_before
    return "came_true" if fell else "did_not"
