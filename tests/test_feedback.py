from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.engine import recommend, score
from backend.domain import MIN_REVIEWERS
from backend.cases import CaseIndex

client = TestClient(app)
ANSWERS = {"region": "malang", "mode": "friends", "category": "waterfall"}


def create_consultation():
    response = client.post("/api/consultations/answer", json={
        "answers": {key: [value] for key, value in ANSWERS.items()},
    })
    assert response.status_code == 200
    assert response.json()["status"] == "recommended"
    return response.json()


def feedback_payload(consultation_id, **overrides):
    return {
        "consultation_id": consultation_id,
        "rating": 1,
        "access": 1,
        "group_fit": 4,
        "expectation": 3,
        "note": "Akses kurang baik",
        **overrides,
    }


def test_consultation_is_persisted_and_feedback_changes_ranked_result():
    consultation = create_consultation()
    consultation_id = consultation["consultation_id"]
    history = client.get("/api/history").json()
    assert history["retained_cases"] == 0
    assert history["items"][0]["id"] == consultation_id
    assert history["items"][0]["feedback"] is None

    before = consultation["trace"]
    response = client.post("/api/feedback", json=feedback_payload(consultation_id))
    assert response.status_code == 200
    impact = response.json()
    assert impact["reviewers_after"] == impact["reviewers_before"] + 1
    expected_mean = (before["reviewer_count"] * before["similar_mean"] + 1) / (before["reviewer_count"] + 1)
    assert impact["score_before"] == pytest.approx(before["score"])
    assert impact["score_after"] == pytest.approx(
        score(before["reviewer_count"] + 1, expected_mean, before["historical_mean"])
    )
    assert impact["rank_before"] is not None and impact["rank_after"] is not None
    assert impact["revise_flags"] == [{"id": "access", "label": "Akses"}]

    history = client.get("/api/history").json()
    assert history["retained_cases"] == 1
    assert history["items"][0]["feedback"]["rating"] == 1
    next_consultation = create_consultation()
    assert next_consultation["revise"]["low_aspects"][0]["id"] == "access"
    assert next_consultation["trace"]["reviewer_count"] == before["reviewer_count"] + 1


def test_feedback_validation_and_one_submission_per_consultation():
    consultation_id = create_consultation()["consultation_id"]
    payload = feedback_payload(consultation_id)
    assert client.post("/api/feedback", json=payload).status_code == 200
    assert client.post("/api/feedback", json=payload).status_code == 409
    assert client.post("/api/feedback", json=feedback_payload("unknown")).status_code == 404
    assert client.post("/api/feedback", json=feedback_payload(consultation_id="x", rating=0)).status_code == 422
    assert client.post("/api/feedback", json=feedback_payload(consultation_id="x", access=6)).status_code == 422
    assert client.post("/api/feedback", json=feedback_payload(consultation_id="x", note="x" * 281)).status_code == 422


def test_simultaneous_feedback_submissions_allow_only_one_write():
    consultation_id = create_consultation()["consultation_id"]
    payload = feedback_payload(consultation_id)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: client.post("/api/feedback", json=payload), range(2)))
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert client.get("/api/history").json()["retained_cases"] == 1


def test_reset_clears_history_and_restores_original_score():
    before = create_consultation()
    client.post("/api/feedback", json=feedback_payload(before["consultation_id"]))
    reset = client.delete("/api/feedback")
    assert reset.status_code == 200
    assert reset.json() == {"status": "reset", "retained_cases": 0}
    assert client.get("/api/history").json()["items"] == []
    after = create_consultation()
    assert after["trace"]["score"] == pytest.approx(before["trace"]["score"])


def test_feedback_can_open_the_aggregate_reviewer_threshold():
    def place(place_id, count):
        return {
            "id": place_id, "name": str(place_id), "region": "bali", "category": "nature",
            "historical_mean": 4, "groups": {"family": {"count": count, "mean": 4, "examples": []}},
        }

    answers = {"region": "bali", "mode": "family", "category": "nature"}
    place = place(1, MIN_REVIEWERS - 1)
    assert recommend([place], answers)[0] is None
    result, trace = recommend([place], answers, {(1, "family"): [{"consultation_id": "c1", "rating": 1}]})
    assert result["id"] == 1
    assert trace["reviewer_count"] == MIN_REVIEWERS


def test_individual_engine_retains_distinct_consultation_ids():
    place = {"id": 1, "name": "Air terjun", "region": "malang", "category": "waterfall"}
    records = [
        dict(case_id="m1", transaction_id=1, reviewer=1, destination_id=1, region="malang",
             category="waterfall", mode="friends", year=2018, month=1, rating=4),
        dict(case_id="m2", transaction_id=2, reviewer=2, destination_id=1, region="malang",
             category="waterfall", mode="friends", year=2018, month=2, rating=2),
    ]
    index = CaseIndex(records, [place], minimum=2, prior_weight=10)
    extra = {(1, "friends"): [
        {"consultation_id": "visit-a", "rating": 1},
        {"consultation_id": "visit-b", "rating": 5},
    ]}
    result, trace = index.recommend({"region": "malang", "mode": "friends", "category": "waterfall"}, extra=extra)
    assert result["id"] == 1
    assert trace["reviewer_count"] == 4
    assert trace["similar_mean"] == pytest.approx(3)
    assert trace["matched_unique_reviewers"] == 4
    assert trace["matched_visit_count"] == 4
    assert "visit-a" not in str(trace) and "visit-b" not in str(trace)
