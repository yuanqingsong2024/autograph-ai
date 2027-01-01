from datetime import date
import pytest

from backend.scripts.review_paid_retests import summarize


def row(n, renew=False):
    return dict(
        client_ref=f"C{n}", due=f"2026-01-{n:02}", diagnosis_ref=f"D{n}", diagnosis_paid="2025-12-20",
        diagnosis_fen="2000", diagnosis_refund_fen="0", retest_ref=f"R{n}" if renew else "",
        retest_paid="2026-01-10" if renew else "", retest_fen="1200" if renew else "",
        retest_refund_fen="100" if renew else "", finance_ref="F01",
    )


END = date(2026, 1, 31)


def test_first_five_not_best_five():
    rows = [row(n, n in (1, 2, 6)) for n in range(1, 7)]
    assert not summarize([], END)["threshold_met"]
    assert not summarize(rows[:4], END)["threshold_met"]
    result = summarize(reversed(rows), END)
    assert result["threshold_met"] and result["retest_net_fen"] == 2200
    rows[0]["retest_refund_fen"] = "1200"
    assert not summarize(rows, END)["threshold_met"]
    rows[2]["diagnosis_refund_fen"] = "2000"
    assert summarize(rows, END)["threshold_met"]
    rows[5]["due"] = "2026-02-01"
    assert summarize(rows, END)["first_group"] == 4


@pytest.mark.parametrize("patch", [
    {"client_ref": "C1"}, {"retest_ref": "D1"}, {"diagnosis_ref": "R1"},
    {"finance_ref": ""}, {"retest_refund_fen": "1201"}, {"retest_paid": "2026-02-15"},
    {"retest_paid": "2025-11-01"}, {"retest_fen": ""}, {"diagnosis_fen": "-1"},
])
def test_malformed_export_never_counts(patch):
    with pytest.raises(ValueError, match="第 3 行"):
        summarize([row(1, True), dict(row(2, True), **patch)], END)
