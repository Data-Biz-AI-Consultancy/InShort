"""Document queue sort precedence without Postgres."""


def _sort_key(*, priority_high: bool, ai_score: float | None, source_quality: float) -> tuple:
    priority = 0 if priority_high else 1
    rank = ai_score if ai_score is not None else source_quality
    return (priority, -rank)


def test_high_priority_beats_high_quality_normal():
    high_avg = _sort_key(priority_high=True, ai_score=None, source_quality=0.5)
    normal_gold = _sort_key(priority_high=False, ai_score=None, source_quality=2.0)
    assert high_avg < normal_gold


def test_ai_score_beats_source_quality_at_same_priority():
    with_score = _sort_key(priority_high=False, ai_score=0.95, source_quality=0.5)
    without = _sort_key(priority_high=False, ai_score=None, source_quality=0.5)
    assert with_score < without