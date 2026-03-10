def confidence_label(num_matches: int) -> str:
    if num_matches >= 3:
        return "High"
    if num_matches == 2:
        return "Medium"
    if num_matches == 1:
        return "Low"
    return "Very Low"