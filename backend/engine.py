from .domain import CATEGORIES, MIN_REVIEWERS, MODES, PRIOR_WEIGHT


def score(count, similar_mean, historical_mean):
    return (count * similar_mean + PRIOR_WEIGHT * historical_mean) / (count + PRIOR_WEIGHT)


def merged_group(place, mode, extra):
    """Gabungkan ringkasan Mendeley dengan rating Tourguider (satu feedback = satu pengulas)."""
    group = place["groups"].get(mode) or {"count": 0, "mean": 0, "examples": []}
    added = (extra or {}).get((place["id"], mode), [])
    count = group["count"] + len(added)
    feedback_sum = sum(item["rating"] if isinstance(item, dict) else item for item in added)
    mean = (group["count"] * group["mean"] + feedback_sum) / count if count else 0
    return group, count, mean, len(added)


def recommend(places, answers, extra=None):
    region, mode, category = (answers[key] for key in ("region", "mode", "category"))
    candidates = [
        place for place in places
        if region in ("all", place["region"]) and (category == "all" or place["category"] == category
            or (category == "nature" and place["category"] == "waterfall"))
    ]
    eligible = []
    for place in candidates:
        group, count, mean, added = merged_group(place, mode, extra)
        if count >= MIN_REVIEWERS:
            rating = score(count, mean, place["historical_mean"])
            eligible.append((rating, count, -place["id"], place, group, mean, added))

    trace = {
        "matching_places": len(candidates),
        "eligible_places": len(eligible),
        "min_reviewers": MIN_REVIEWERS,
        "prior_weight": PRIOR_WEIGHT,
    }
    if not eligible:
        return None, trace

    rating, count, _, place, group, mean, added = max(eligible, key=lambda row: row[:3])
    trace.update(
        reviewer_count=count,
        similar_mean=mean,
        historical_mean=place["historical_mean"],
        score=rating,
        feedback_count=added,
        examples=[{"mode": MODES[mode], **visit} for visit in group["examples"]],
        ranking=[{"id": candidate["id"], "name": candidate["name"], "score": value, "count": support,
                  "feedback_count": fb}
                 for value, support, _, candidate, _, _, fb in sorted(eligible, key=lambda row: row[:3], reverse=True)],
    )
    return {
        "id": place["id"],
        "name": place["name"],
        "region": place["region"],
        "category": CATEGORIES[place["category"]],
        "reviewer_count": count,
    }, trace
