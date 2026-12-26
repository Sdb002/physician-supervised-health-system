"""The recommender comparison is a nested cross-validation.

scripts/train_recommenders.py tunes two of the models it compares. These
tests hold it to what "nested" means there:

- a search fits and scores only on the rows it is given;
- every outer fold's searches are given that fold's training archetypes and
  nothing else, and the fold's models are fitted with what those searches
  chose;
- which tuned model counts as "selected" in a fold is decided by the fold's
  searches, not by how the models then score on the archetypes held out;
- no two archetypes are the same patient type, so an archetype held out has
  no copy in the training folds;
- no list a model is judged on has a twin among the rows the model was fitted
  on: a list the label scores alike, under another archetype's name.

So the archetypes a tuned model is judged on took no part in choosing its
hyperparameters, or in choosing it. Nothing is trained here: the tuned models
are stand-ins that record the rows they see.
"""

import hashlib
import importlib.util
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "train_recommenders.py"
NAMES = ("row_number", "signal", "distraction")


@pytest.fixture(scope="module")
def train():
    # scripts/ is not a package: load the training script from its file
    spec = importlib.util.spec_from_file_location("train_recommenders_under_test", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        module.SEARCH_JOBS = 1  # in this process, where the stand-ins keep their log
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _frame(train, archetypes=15, queries_each=2, items=6):
    """A small frame whose first feature is each row's own number, so a
    stand-in estimator can say exactly which rows it was shown."""
    rng = np.random.default_rng(0)
    rows = archetypes * queries_each * items
    signal, distraction = rng.normal(size=rows), rng.normal(size=rows)
    label = signal + 0.1 * rng.normal(size=rows)
    return train.Frame(
        X=np.column_stack([np.arange(rows, dtype=float), signal, distraction]),
        y=label + rng.normal(0.0, 0.05, size=rows),
        label=label,
        groups=np.repeat([f"archetype-{i:02d}" for i in range(archetypes)], queries_each * items),
        queries=np.repeat(np.arange(archetypes * queries_each), items),
        items=np.tile(np.arange(items), archetypes * queries_each),
        served=np.ones(rows, dtype=bool),
        weight=np.ones(rows),
        baseline=0.5 * signal + distraction,
        n_items=items,
        top_k=3,
    )


class _StandIn:
    """In place of an estimator: keeps the rows it was fitted on and asked to
    score, and ranks worse the larger its one hyperparameter is."""

    def __init__(self, log, name, params):
        self.log, self.name, self.params = log, name, params

    def fit(self, X, y):
        self.fitted = frozenset(X[:, 0].astype(int).tolist())
        return self

    def predict(self, X):
        self.log.append({"model": self.name, "params": dict(self.params), "fitted": self.fitted,
                         "scored": frozenset(X[:, 0].astype(int).tolist())})
        return X[:, 1] + self.params["blur"] * X[:, 2]


def _maker(log, name):
    return lambda params, feature_names: _StandIn(log, name, params)


def _archetypes(frame, rows) -> set:
    return {frame.groups[i] for i in rows}


def test_a_search_fits_and_scores_only_the_rows_it_is_given(train, monkeypatch):
    monkeypatch.setattr(train, "TUNING_ITER", 3)
    frame = _frame(train)
    given, held_out = train.held_out_folds(frame, 5)[0]
    log = []

    tuned = train.tune(_maker(log, "m"), {"blur": [0.0, 0.5, 2.0]}, frame, NAMES, rows=given)

    allowed = set(given.tolist())
    assert len(log) == 3 * train.TUNING_CV_FOLDS  # every candidate, on every fold of the search
    for step in log:
        assert step["fitted"] <= allowed and step["scored"] <= allowed
        # validated on archetypes the fit had not seen: the search is grouped too
        assert not _archetypes(frame, step["fitted"]) & _archetypes(frame, step["scored"])
    assert not set().union(*(step["fitted"] | step["scored"] for step in log)) & set(held_out.tolist())
    # each candidate was validated on every given row exactly once
    for blur in (0.0, 0.5, 2.0):
        validated = [step["scored"] for step in log if step["params"]["blur"] == blur]
        assert sorted(i for rows in validated for i in rows) == sorted(allowed)
    # and the candidate that ranks best is the one it settles on
    assert tuned.params == {"blur": 0.0} and 0.9 < tuned.score <= 1.0


def test_a_search_over_everything_uses_every_row(train, monkeypatch):
    monkeypatch.setattr(train, "TUNING_ITER", 3)
    frame = _frame(train)
    log = []
    train.tune(_maker(log, "m"), {"blur": [0.0, 0.5, 2.0]}, frame, NAMES)
    assert set().union(*(step["scored"] for step in log)) == set(range(len(frame.X)))


def test_every_outer_fold_is_tuned_on_its_own_training_archetypes(train, monkeypatch):
    frame = _frame(train)
    folds = train.held_out_folds(frame, train.N_FOLDS)
    log, searches = [], []
    models = {"random_forest": (_maker(log, "random_forest"), {}),
              "hist_gradient_boosting": (_maker(log, "hist_gradient_boosting"), {})}
    monkeypatch.setattr(train, "TUNED_MODELS", models)

    def tune(make_estimator, search_space, frame_, feature_names, rows=None):
        """Each search is given a result of its own, so that what a fold was
        tuned to can be told apart from every other fold's and from the
        shipped hyperparameters. The forest's searches score higher in the
        first two folds, the boosting's in the rest."""
        name = make_estimator(None, feature_names).name
        fold = len(searches) // len(models) + 1
        searches.append({"model": name, "rows": frozenset(rows.tolist())})
        forest_ahead = fold <= 2
        score = 0.9 if (name == "random_forest") == forest_ahead else 0.8
        blur = fold / 10 + (0.0 if name == "random_forest" else 0.05)
        return train.Tuned({"blur": blur}, score)

    monkeypatch.setattr(train, "tune", tune)
    shipped = {name: train.Tuned({"blur": 3.0}, 0.5) for name in models}

    evaluation = train.evaluate(frame, NAMES, shipped)

    # one search per tuned model per outer fold, each over that fold's
    # training rows: never a row of the archetypes the fold is judged on
    assert [search["rows"] for search in searches] == [
        frozenset(train_idx.tolist()) for train_idx, _ in folds for _ in models]
    for search, (_, test_idx) in zip(searches, [fold for fold in folds for _ in models]):
        assert not search["rows"] & set(test_idx.tolist())

    for number, (train_idx, test_idx) in enumerate(folds, 1):
        record = evaluation["folds"][number - 1]
        assert record["fold"] == number
        assert record["n_train_archetypes"] + record["n_test_archetypes"] == 15
        judged = [step for step in log if step["scored"] == frozenset(test_idx.tolist())]
        # every model judged on the fold was fitted on the fold's training rows
        assert all(step["fitted"] == frozenset(train_idx.tolist()) for step in judged)
        for name in models:
            chosen = record["models"][name]["params"]
            assert chosen == {"blur": pytest.approx(number / 10 + (0.0 if name == "random_forest" else 0.05))}
            used = [step["params"] for step in judged if step["model"] == name]
            # fitted with what this fold's search chose, and once more with the
            # shipped hyperparameters for the figure the script used to report
            assert used == [chosen, {"blur": 3.0}]
        assert record["preferred"] == ("random_forest" if number <= 2 else "hist_gradient_boosting")

    # the selected model is whichever tuned model each fold's search preferred
    # (here the one that then scores lower in the last three folds: the choice
    # does not look at the held-out scores)
    per_fold = [fold["models"][fold["preferred"]]["spearman"] for fold in evaluation["folds"]]
    assert evaluation["selected_model"]["spearman"]["mean"] == pytest.approx(np.mean(per_fold))
    assert evaluation["metrics"]["random_forest"]["spearman"]["mean"] == pytest.approx(
        np.mean([fold["models"]["random_forest"]["spearman"] for fold in evaluation["folds"]]))
    better = [max(model["spearman"] for model in fold["models"].values()) for fold in evaluation["folds"]]
    assert evaluation["selected_model"]["spearman"]["mean"] < np.mean(better)
    # the earlier, non-nested figure: the shipped hyperparameters on every fold
    assert evaluation["tuned_on_all_archetypes"]["random_forest"]["spearman"]["mean"] == pytest.approx(
        np.mean([fold["models"]["random_forest"]["spearman_tuned_on_all"] for fold in evaluation["folds"]]))
    assert set(evaluation["metrics"]) == set(train.MODEL_NAMES)
    assert evaluation["twins_in_training"]["as_split"] == 0


def test_lists_in_an_order_that_was_not_in_training_are_also_scored_by_themselves(train, monkeypatch):
    frame = _frame(train)
    models = {name: (_maker([], name), {}) for name in ("random_forest", "hist_gradient_boosting")}
    result = train.Tuned({"blur": 0.5}, 0.9)
    monkeypatch.setattr(train, "TUNED_MODELS", models)
    monkeypatch.setattr(train, "tune", lambda *args, **kwargs: result)
    evaluation = train.evaluate(frame, NAMES, {name: result for name in models})

    lists = [np.flatnonzero(frame.queries == query) for query in range(frame.queries.max() + 1)]
    order = [tuple(np.argsort(frame.label[rows])) for rows in lists]
    spearman = [spearmanr(frame.label[rows], frame.baseline[rows]).statistic for rows in lists]
    folds, seen = [], 0
    for fit, judge in train.held_out_folds(frame, train.N_FOLDS):
        in_training = {order[query] for query in set(frame.queries[fit])}
        judged = sorted(set(frame.queries[judge]))
        new = [query for query in judged if order[query] not in in_training]
        seen += len(judged) - len(new)
        folds.append(np.mean([spearman[query] for query in new]))
    assert 0 < seen < len(lists) / 2  # two of these random lists do come in the same order
    assert evaluation["order_in_training"] == pytest.approx(seen / len(lists))
    assert (evaluation["spearman_by_subset"]["hand_tuned_baseline"]["order_not_in_training"]
            == pytest.approx(np.mean(folds)))


def test_hyperparameters_a_fold_shares_with_the_shipped_model_are_not_fitted_twice(train, monkeypatch):
    frame = _frame(train)
    log = []
    models = {"random_forest": (_maker(log, "random_forest"), {"blur": [0.0, 0.5, 2.0]}),
              "hist_gradient_boosting": (_maker(log, "hist_gradient_boosting"), {"blur": [1.0, 3.0, 5.0]})}
    monkeypatch.setattr(train, "TUNED_MODELS", models)
    monkeypatch.setattr(train, "TUNING_ITER", 3)

    shipped = train.tune_models(frame, NAMES)
    assert {name: tuned.params for name, tuned in shipped.items()} == {
        "random_forest": {"blur": 0.0}, "hist_gradient_boosting": {"blur": 1.0}}
    assert train.preferred(shipped) == "random_forest"

    log.clear()
    evaluation = train.evaluate(frame, NAMES, shipped)
    folds = train.held_out_folds(frame, train.N_FOLDS)
    for _, test_idx in folds:
        judged = [step for step in log if step["scored"] == frozenset(test_idx.tolist())]
        assert len(judged) == len(models)  # the same search result: one fit serves both figures
    for name in models:
        assert evaluation["tuned_on_all_archetypes"][name] == evaluation["metrics"][name]
    assert evaluation["selected_model"] == evaluation["metrics"]["random_forest"]


# Holding out an archetype tests a patient type the model has not seen only
# if no other archetype is the same patient type: a copy in the training
# folds would be trained on. Until 2026-11-22 the food and recipe grid built
# copies: women 51-70 and over 70 have the same reference intakes (24 copies
# of 168 archetypes), and from engine 0.15.0 kidney disease and a high serum
# potassium took potassium out of the emphasis alike (80 of 224).

def test_no_two_food_and_recipe_archetypes_are_the_same_patient_type(train):
    archetypes = train.build_archetypes()
    types = [train._patient_type(a.findings, {"targets": a.targets, "limits": a.limits,
                                              "emphasize": a.emphasize}) for a in archetypes]
    assert len(set(types)) == len(types)
    assert len({a.archetype_id for a in archetypes}) == len(archetypes)


@pytest.fixture(scope="module")
def real_frame(train):
    """The frame each model is trained on, built once."""
    @lru_cache(maxsize=None)
    def build(kind):
        section = train.SECTIONS[kind]
        return (section.build_frame or train.build_training_frame)(
            section, np.random.default_rng(train.RANDOM_STATE))
    return build


def test_no_two_exercise_archetypes_show_a_model_the_same_rows(real_frame):
    frame = real_frame("exercise")
    rows = {}
    for i, archetype in enumerate(frame.groups):
        rows.setdefault(archetype, []).append(i)
    seen = {hashlib.sha1(frame.X[idx].tobytes()).hexdigest() for idx in rows.values()}
    assert len(seen) == len(rows)


# The label cannot tell every two patient types apart: a man and a woman of 35
# get the same exercises, scored alike, and with nothing emphasized every
# reference intake group gets the same foods. Until 2026-12-25 a list was held
# out while such a twin of it was trained on under another archetype's name:
# 56% of the food and recipe lists, and all but 4 of the 3,680 exercise lists.

def _lists(train, *lists):
    """A frame of hand-made lists, one query each: (archetype, {item: score})."""
    archetype, query, item, score = map(np.array, zip(*(
        (who, number, item, float(score))
        for number, (who, scores) in enumerate(lists) for item, score in scores.items())))
    rows = len(score)
    return train.Frame(X=np.zeros((rows, 1)), y=score, label=score, groups=archetype, queries=query,
                       items=item, served=np.ones(rows, dtype=bool), weight=np.ones(rows),
                       baseline=np.zeros(rows), n_items=int(item.max()) + 1, top_k=3)


def test_archetypes_with_a_twin_list_are_held_out_together(train):
    frame = _lists(train,
                   ("woman of 35", {0: 3, 1: 2, 2: 1}),
                   ("man of 35", {0: 3, 1: 2, 2: 1}),            # scored as hers is
                   ("man of 35", {3: 1, 4: 2, 5: 3}),
                   ("man of 55", {3: 5, 4: 6, 5: 7}),            # as his second, 4 higher throughout
                   ("obese man of 55", {3: 0, 4: 1, 5: 2, 6: 9}),  # the same with one more exercise
                   ("man of 72", {0: 9, 1: 2, 2: 1}),            # her order, not her margins
                   ("woman of 72", {0: 1, 1: 2, 2: 3}))
    alike = {"woman of 35", "man of 35", "man of 55", "obese man of 55"}
    block = dict(zip(frame.groups[np.unique(frame.queries, return_index=True)[1]], frame.blocks))
    assert len({block[who] for who in alike}) == 1
    assert len({block["woman of 35"], block["man of 72"], block["woman of 72"]}) == 3
    held_out = {frozenset(frame.groups[judge]) for _, judge in train.held_out_folds(frame, 3)}
    assert held_out == {frozenset(alike), frozenset({"man of 72"}), frozenset({"woman of 72"})}


def test_the_lists_whose_right_order_was_in_training_are_told_apart(train):
    frame = _lists(train,
                   ("asked", {0: 3, 1: 2, 2: 1}),
                   ("same order, other scores", {0: 9, 1: 8, 2: 1}),
                   ("same order inside a longer list", {0: 9, 7: 8, 1: 7, 2: 6}),
                   ("other order", {0: 1, 1: 2, 2: 3}),
                   ("a tie", {0: 3, 1: 3, 2: 1}),
                   ("two of the three", {0: 3, 1: 2}))
    number = {who: query for who, query in zip(frame.groups, frame.queries)}

    def known(who, *fitted_on):
        return frame.orders.known(np.array([number[who]]), np.array([number[w] for w in fitted_on])).tolist()

    assert known("asked", "same order, other scores") == [True]
    assert known("asked", "same order inside a longer list") == [True]
    assert known("asked", "other order", "a tie", "two of the three") == [False]
    # a shorter list has only part of a longer one's order
    assert known("same order inside a longer list", "asked", "two of the three") == [False]
    assert known("two of the three", "asked") == [True]


def _answers(frame) -> list[dict]:
    """Each query's right answer written out, without the script's own code
    for it: how far the label puts each item the app ranks behind the best."""
    score = np.where(frame.label > 0, frame.label * frame.weight, frame.label)
    answers = []
    for query in np.split(np.arange(len(score)), np.flatnonzero(np.diff(frame.queries)) + 1):
        query = query[frame.served[query]]
        answers.append(dict(zip(frame.items[query].tolist(), (score[query] - score[query].max()).tolist())))
    return answers


def _twin(answer: dict, other: dict) -> bool:
    """Whether `other` has all of `answer`'s items, scored the same up to one
    constant."""
    if not answer.keys() <= other.keys():
        return False
    apart = [other[item] - margin for item, margin in answer.items()]
    return max(apart) - min(apart) < 1e-6


def _with_a_twin(answers, frame, fit, judge) -> int:
    """How many queries in `judge` have a twin among those in `fit`."""
    fitted_on = {tuple(sorted(answers[q].items())): answers[q] for q in np.unique(frame.queries[fit])}
    by_items: dict = {}
    for answer in fitted_on.values():
        by_items.setdefault(frozenset(answer), []).append(answer)

    @lru_cache(maxsize=None)
    def has_a_twin(pairs) -> bool:
        answer = dict(pairs)
        return any(_twin(answer, other) for items, others in by_items.items()
                   if answer.keys() <= items for other in others)
    return sum(has_a_twin(tuple(sorted(answers[q].items()))) for q in np.unique(frame.queries[judge]))


@pytest.mark.parametrize("kind", ["food", "recipe", "exercise"])
def test_no_list_a_model_is_judged_on_has_a_twin_in_its_training_rows(train, real_frame, kind):
    frame = real_frame(kind)
    answers = _answers(frame)
    everything = np.arange(len(frame.label))
    outer = train.held_out_folds(frame, train.N_FOLDS)
    # the evaluation, the search for the shipped model, and the one inside every outer fold
    splits = [(everything, outer), (everything, train.held_out_folds(frame, train.TUNING_CV_FOLDS))]
    splits += [(fit, train.held_out_folds(frame, train.TUNING_CV_FOLDS, rows=fit)) for fit, _ in outer]

    for given, folds in splits:
        assert np.array_equal(np.sort(np.concatenate([judge for _, judge in folds])), np.sort(given))
        for fit, judge in folds:
            # whatever is not held out is fitted on: no patient is missing from it
            assert np.array_equal(np.sort(np.concatenate([fit, judge])), np.sort(given))
            assert not set(frame.groups[fit]) & set(frame.groups[judge])
            assert _with_a_twin(answers, frame, fit, judge) == 0

    # the check does find the leak it is there for: holding out archetypes one
    # by one, half of the food and recipe lists and nearly every exercise list
    one_by_one = list(GroupKFold(n_splits=train.N_FOLDS).split(frame.X, groups=frame.groups))
    leaked = sum(_with_a_twin(answers, frame, fit, judge) for fit, judge in one_by_one) / len(answers)
    assert leaked > 0.4
    assert train.share_known(frame, frame.twins, one_by_one) == pytest.approx(leaked)
    assert train.share_known(frame, frame.twins, outer) == 0
