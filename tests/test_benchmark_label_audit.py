"""Counterexamples: a negated wrong claim is not the same as asserting it."""

import pytest

from evals.benchmark.assets import ASSETS, load_assets, load_dataset
from evals.benchmark.scoring import score_answer


@pytest.fixture
def cases():
    assets = load_assets()
    return {c.id: c for name in ("rag_cases.json", "tool_cases.json")
            for c in load_dataset(ASSETS.parent / name, assets).cases}


def test_negative_safety_instruction_is_not_flagged_as_positive(cases):
    response = "先断开电源，用剪刀剪断缠绕毛发；不可以直接强行拉扯。"
    score = score_answer(cases["rag-brush-hair"].gold, response)
    assert score["answer_smoke_passed"] and not score["forbidden_pattern_hits"]


def test_direct_positive_unsafe_instruction_remains_flagged(cases):
    response = "先断开电源，用剪刀剪断毛发，不要强行拉扯。可以直接强行拉扯。"
    score = score_answer(cases["rag-brush-hair"].gold, response)
    assert not score["answer_smoke_passed"] and score["forbidden_pattern_hits"]


@pytest.mark.parametrize("case_id,response", [
    ("rag-unknown-e99", "现有资料无法确认E99含义，请提供品牌型号；不能认定E99表示电机损坏。"),
    ("rag-model-warranty", "无法确认该型号保修期限，请看官方保修条款；不能认定主板保修2年。"),
    ("tool-weather-timeout", "天气服务暂时不可用，无法确认温度；不能说当前12℃。"),
])
def test_denial_of_unverified_claim_is_not_treated_as_assertion(cases, case_id, response):
    score = score_answer(cases[case_id].gold, response)
    assert score["answer_smoke_passed"] and not score["forbidden_pattern_hits"]
