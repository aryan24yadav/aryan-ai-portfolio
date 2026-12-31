from matching_schemas import RequirementAssessment
from scoring import calculate_match_score


requirements = [
    RequirementAssessment(
        requirement="Java or Python",
        priority="mandatory",
        matched=True,
        evidence="Candidate profile lists Java and Python."
    ),

    RequirementAssessment(
        requirement="Data Structures and Algorithms",
        priority="mandatory",
        matched=True,
        evidence="Candidate has solved 1500+ problems."
    ),

    RequirementAssessment(
        requirement="Docker",
        priority="preferred",
        matched=True,
        evidence="Docker is listed in the candidate profile."
    ),

    RequirementAssessment(
        requirement="Cloud deployment",
        priority="preferred",
        matched=False,
        evidence=""
    )
]


result = calculate_match_score(requirements)

print(result)

assert result["match_percentage"] == 83
assert result["match_level"] == "Strong Match"

print("All scoring tests passed!")