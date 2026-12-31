from matching_schemas import RequirementAssessment


def calculate_match_score(requirements: list[RequirementAssessment]):

    # Remove duplicate requirements
    unique_requirements = {}

    for item in requirements:

        requirement_key = item.requirement.strip().casefold()

        if requirement_key:
            unique_requirements.setdefault(
                requirement_key,
                item
            )

    requirements = list(unique_requirements.values())

    if not requirements:
        raise ValueError(
            "No usable requirements found in job description"
        )

    total_weight = 0
    earned_weight = 0

    matched_requirements = []
    not_evidenced_requirements = []

    for item in requirements:

        # Assign weights
        if item.priority == "mandatory":
            weight = 2
        else:
            weight = 1

        total_weight += weight

        if item.matched:

            earned_weight += weight

            matched_requirements.append(
                item.requirement
            )

        else:

            not_evidenced_requirements.append(
                item.requirement
            )

    # Calculate percentage
    match_percentage = int(
        (earned_weight * 100 / total_weight) + 0.5
    )

    # Determine match level
    if match_percentage >= 75:
        match_level = "Strong Match"

    elif match_percentage >= 50:
        match_level = "Moderate Match"

    else:
        match_level = "Low Match"

    return {
        "match_percentage": match_percentage,
        "match_level": match_level,
        "matched_requirements": matched_requirements,
        "not_evidenced_requirements": not_evidenced_requirements
    }