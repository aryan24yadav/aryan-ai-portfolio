
import json
from pathlib import Path

from schemas import CandidateProfile


# Locate candidate.json
file_path = Path(__file__).with_name("candidate.json")

# Read JSON
with open(file_path, "r", encoding="utf-8") as file:
    candidate_data = json.load(file)


# Validate using Pydantic
candidate = CandidateProfile.model_validate(candidate_data)

print("Candidate profile validated successfully!")

print(candidate.personal_info.name)
print(candidate.education[0].cgpa)
print(candidate.skills.programming_languages)
