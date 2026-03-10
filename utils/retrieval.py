import json
import re
from typing import Any


def load_json(file_path: str) -> list[dict[str, Any]]:
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(text: str) -> list[str]:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower())
    return [token for token in cleaned.split() if token.strip()]


def keyword_score(query: str, keywords: list[str], service_area: str | None = None, item_service_area: str | None = None) -> int:
    query_words = set(normalize_text(query))
    keyword_words = set(normalize_text(" ".join(keywords)))

    score = len(query_words.intersection(keyword_words))

    if service_area and item_service_area and service_area.strip().lower() == item_service_area.strip().lower():
        score += 2

    return score


def get_top_matches(
    query: str,
    items: list[dict[str, Any]],
    top_n: int = 3,
    service_area: str | None = None,
) -> list[dict[str, Any]]:
    scored_items: list[tuple[int, dict[str, Any]]] = []

    for item in items:
        score = keyword_score(
            query=query,
            keywords=item.get("keywords", []),
            service_area=service_area,
            item_service_area=item.get("service_area"),
        )
        scored_items.append((score, item))

    scored_items.sort(key=lambda x: x[0], reverse=True)

    return [item for score, item in scored_items if score > 0][:top_n]


def format_capability_source(item: dict[str, Any]) -> str:
    approved_claims = item.get("approved_claims", [])
    approved_claims_text = "; ".join(approved_claims) if approved_claims else "No approved claims listed."

    return (
        f"Capability: {item.get('title', 'Untitled')}\n"
        f"Service Area: {item.get('service_area', 'N/A')}\n"
        f"Description: {item.get('description', 'No description provided.')}\n"
        f"Approved Claims: {approved_claims_text}"
    )


def format_case_study_source(item: dict[str, Any]) -> str:
    return (
        f"Case Study: {item.get('title', 'Untitled')}\n"
        f"Service Area: {item.get('service_area', 'N/A')}\n"
        f"Client Type: {item.get('client_type', 'N/A')}\n"
        f"Challenge: {item.get('challenge', 'No challenge provided.')}\n"
        f"Work Performed: {item.get('work_performed', 'No work performed provided.')}\n"
        f"Outcome: {item.get('outcome', 'No outcome provided.')}"
    )


def build_sources_text(
    capability_matches: list[dict[str, Any]],
    case_study_matches: list[dict[str, Any]],
) -> str:
    sections: list[str] = []

    for item in capability_matches:
        sections.append(format_capability_source(item))

    for item in case_study_matches:
        sections.append(format_case_study_source(item))

    return "\n\n---\n\n".join(sections)