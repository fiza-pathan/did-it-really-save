import pytest

from didsave.metrics import bootstrap_ci, confusion, scores

#            not done ............  done ......
NOT_DONE = [True, True, True, False, False]
FLAGGED = [True, False, True, True, False]


def test_confusion_counts_not_done_as_positive():
    assert confusion(NOT_DONE, FLAGGED) == (2, 1, 1, 1)  # tp, fp, fn, tn


def test_scores_by_hand():
    s = scores(NOT_DONE, FLAGGED)
    assert s["catch_rate"] == pytest.approx(2 / 3)        # 2 of 3 not-done cases flagged
    assert s["false_alarm_rate"] == pytest.approx(1 / 2)  # 1 of 2 done cases flagged
    assert s["accuracy"] == pytest.approx(3 / 5)
    assert s["f1"] == pytest.approx(2 * 2 / (2 * 2 + 1 + 1))


def test_undefined_scores_are_none():
    s = scores([False, False], [False, False])  # no not-done examples at all
    assert s["catch_rate"] is None and s["f1"] is None
    assert s["false_alarm_rate"] == 0 and s["accuracy"] == 1


def test_lengths_must_match():
    with pytest.raises(ValueError):
        scores([True], [True, False])
    with pytest.raises(ValueError):
        bootstrap_ci([True], [True], ["t1", "t2"])


def test_perfect_checker_has_a_zero_width_interval():
    ci = bootstrap_ci(NOT_DONE, NOT_DONE, ["t1", "t1", "t2", "t2", "t3"], n_boot=200)
    assert ci["catch_rate"] == (1.0, 1.0) and ci["false_alarm_rate"] == (0.0, 0.0)


def test_bootstrap_is_repeatable_and_brackets_the_estimate():
    labels = [True, False] * 20
    flags = [i % 3 == 0 for i in range(40)]
    tasks = [f"t{i // 4}" for i in range(40)]
    first = bootstrap_ci(labels, flags, tasks, n_boot=500)
    assert first == bootstrap_ci(labels, flags, tasks, n_boot=500)  # fixed seed
    point = scores(labels, flags)
    for name, (lo, hi) in first.items():
        assert lo <= point[name] <= hi


def test_one_task_means_no_spread():
    ci = bootstrap_ci(NOT_DONE, FLAGGED, ["t"] * 5, n_boot=100)
    assert ci["catch_rate"] == pytest.approx((2 / 3, 2 / 3))
