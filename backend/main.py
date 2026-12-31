import json
import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from groq import AsyncGroq

from schemas import CandidateProfile
from prompts import build_system_prompt
from database import (
    init_db,
    create_conversation,
    get_messages,
    save_exchange,
    list_conversations,
    conversation_exists
)

from prompts import (
    build_system_prompt,
    build_jd_match_prompt,
    build_resume_jd_match_prompt
)

from matching_schemas import (
    JDMatchRequest,
    JDMatchAnalysis,
    JDMatchResponse
)

from resume_parser import (
    extract_pdf_text,
    MAX_PDF_BYTES
)

from scoring import calculate_match_score

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Form
)


from scoring import calculate_match_score

from pydantic import ValidationError


# Load environment variables
load_dotenv(Path(__file__).with_name(".env"))

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing!")


# Initialize FastAPI
app = FastAPI()

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)

allowed_origins = [
    origin.strip().rstrip("/")
    for origin in frontend_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Conversation-ID"]
)

# Initialize Groq
client = AsyncGroq(api_key=api_key)


# Initialize database and create tables
init_db()


MAX_HISTORY_MESSAGES = 10


# Load candidate profile
profile_path = Path(__file__).with_name("candidate.json")

with open(profile_path, "r", encoding="utf-8") as file:
    candidate_data = json.load(file)

candidate = CandidateProfile.model_validate(candidate_data)

SYSTEM_PROMPT = build_system_prompt(candidate)


# Request schema
class ChatRequest(BaseModel):
    question: str
    conversation_id: str | None = None


@app.get("/")
def home():
    return {
        "message": "Welcome to Aryan's AI Portfolio"
    }

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "Aryan AI Portfolio API"
    }


@app.get("/conversations")
def read_conversations():
    return {
        "conversations": list_conversations()
    }


@app.get("/conversations/{conversation_id}/messages")
def read_conversation_messages(conversation_id: str):

    if not conversation_exists(conversation_id):
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "conversation_id": conversation_id,
        "messages": get_messages(conversation_id)
    }


@app.post("/chat")
async def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    # Get existing ID or generate a new one
    conversation_id = (
        request.conversation_id or str(uuid4())
    )

    # Create conversation if it does not exist
    create_conversation(conversation_id)

    # Retrieve previous messages from database
    history = get_messages(conversation_id)

    # Keep only recent messages for LLM context
    recent_history = history[-MAX_HISTORY_MESSAGES:]

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(recent_history)

    messages.append({
        "role": "user",
        "content": question
    })

    async def generate_response():

        answer_parts = []

        try:
            print("Calling Groq API...")

            stream = await client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                stream=True
            )

            print("Groq stream started successfully!")

            async for chunk in stream:

                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if content:
                    answer_parts.append(content)

                    yield (
                        f"data: {json.dumps({'content': content})}\n\n"
                    )

            # Save the completed exchange to SQLite
            full_answer = "".join(answer_parts)

            if full_answer:
                save_exchange(
                    conversation_id,
                    question,
                    full_answer
                )

            yield f"data: {json.dumps({'done': True})}\n\n"

        except Exception as error:

            print("GROQ ERROR:", repr(error))

            yield (
                f"data: {json.dumps({'error': 'Failed to generate AI response'})}\n\n"
            )

    return StreamingResponse(
        generate_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "X-Conversation-ID": conversation_id
        }
    )

@app.post(
    "/match-jd",
    response_model=JDMatchResponse
)
async def match_job_description(request: JDMatchRequest):

    job_description = request.job_description.strip()

    if not job_description:
        raise HTTPException(
            status_code=400,
            detail="Job description cannot be empty"
        )

    prompt = build_jd_match_prompt(
        candidate,
        job_description
    )

    try:

        # Ask Groq to assess individual requirements
        response = await client.chat.completions.create(
            model="openai/gpt-oss-120b",

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a precise job matching assistant. "
                        "Return only a valid JSON object."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            response_format={
                "type": "json_object"
            },

            temperature=0.2
        )

        result = response.choices[0].message.content

        if not result:
            raise ValueError("Empty AI response")

        # Validate LLM output
        analysis = JDMatchAnalysis.model_validate_json(
            result
        )

        # Calculate score using Python
        score_result = calculate_match_score(
            analysis.requirements
        )

        # Build final API response
        final_result = JDMatchResponse(
            **score_result,

            relevant_projects=analysis.relevant_projects,

            strengths=analysis.strengths,

            improvement_suggestions=analysis.improvement_suggestions,

            summary=analysis.summary
        )

        return final_result

    except ValidationError as error:

        print("JD RESPONSE VALIDATION ERROR:", repr(error))

        raise HTTPException(
            status_code=502,
            detail="AI generated an invalid matching response"
        )

    except ValueError as error:

        print("JD MATCH VALIDATION ERROR:", repr(error))

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception as error:

        print("JD MATCH ERROR:", repr(error))

        raise HTTPException(
            status_code=502,
            detail="Unable to generate job matching report"
        )

@app.post(
    "/match-resume",
    response_model=JDMatchResponse
)
async def match_uploaded_resume(
    job_description: str = Form(...),
    resume: UploadFile = File(...)
):

    # Validate job description
    job_description = job_description.strip()

    if len(job_description) < 20:
        raise HTTPException(
            status_code=400,
            detail="Job description must contain at least 20 characters."
        )

    # Validate file extension
    if not resume.filename or not resume.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file."
        )

    try:

        # Read a maximum of 5 MB + 1 byte
        pdf_bytes = await resume.read(MAX_PDF_BYTES + 1)

        if len(pdf_bytes) > MAX_PDF_BYTES:
            raise HTTPException(
                status_code=413,
                detail="PDF size cannot exceed 5 MB."
            )

        # Extract text from PDF
        resume_text = extract_pdf_text(pdf_bytes)

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    finally:
        await resume.close()

    # Build matching prompt
    prompt = build_resume_jd_match_prompt(
        resume_text,
        job_description
    )

    try:

        # Ask Groq to assess resume against JD
        response = await client.chat.completions.create(
            model="openai/gpt-oss-120b",

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a precise resume matching assistant. "
                        "Return only a valid JSON object."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            response_format={
                "type": "json_object"
            },

            temperature=0.2
        )

        result = response.choices[0].message.content

        if not result:
            raise ValueError("Empty AI response")

        # Validate structured AI response
        analysis = JDMatchAnalysis.model_validate_json(
            result
        )

        # Calculate match percentage using Python
        score_result = calculate_match_score(
            analysis.requirements
        )

        # Build final report
        final_result = JDMatchResponse(
            **score_result,
            relevant_projects=analysis.relevant_projects,
            strengths=analysis.strengths,
            improvement_suggestions=analysis.improvement_suggestions,
            summary=analysis.summary
        )

        return final_result

    except ValidationError as error:

        print("RESUME RESPONSE VALIDATION ERROR:", repr(error))

        raise HTTPException(
            status_code=502,
            detail="AI generated an invalid matching response."
        )

    except ValueError as error:

        print("RESUME MATCH ERROR:", repr(error))

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception as error:

        print("RESUME MATCH ERROR:", repr(error))

        raise HTTPException(
            status_code=502,
            detail="Unable to analyze the uploaded resume."
        )