
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from sqlalchemy.orm import Session
import httpx

from .database import get_db, settings
from .models import User
from .schemas import RegisterIn, LoginIn, TokenOut, UserOut, MatchIn, ChatIn
from .auth import hash_password, verify_password, create_token, current_user
from .analyzer import extract_text, analyze, match_job

router = APIRouter(prefix="/api")


# ==============================
# USER REGISTRATION
# ==============================

@router.post("/auth/register", response_model=TokenOut)
def     register(data: RegisterIn, db: Session = Depends(get_db)):

    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "access_token": create_token(user.id),
        "token_type": "bearer",
        "user": user
    }


# ==============================
# USER LOGIN
# Supports JSON + Swagger OAuth2
# ==============================

@router.post("/auth/login", response_model=TokenOut)
async def       login(request: Request, db: Session = Depends(get_db)):

    content_type = request.headers.get("content-type", "")

    # React frontend JSON login
    if "application/json" in content_type:

        try:
            payload = await request.json()
            data = LoginIn(**payload)

        except Exception:
            raise HTTPException(
                status_code=422,
                detail="Invalid login details."
            )

    # Swagger OAuth2 form login
    else:

        form = await request.form()

        email = form.get("username") or form.get("email")
        password = form.get("password")

        if not email or not password:
            raise HTTPException(
                status_code=422,
                detail="Email and password are required."
            )

        data = LoginIn(
            email=email,
            password=password
        )

    user = db.query(User).filter(
        User.email == data.email
    ).first()

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    return {
        "access_token": create_token(user.id),
        "token_type": "bearer",
        "user": user
    }


# ==============================
# CURRENT USER
# ==============================

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


# ==============================
# RESUME ANALYZER
# ==============================

@router.post("/analyze-resume")
async  def     analyze_resume(
    file: UploadFile = File(...),
    target_role: str = Form(""),
    user: User = Depends(current_user)
):

    if file.size and file.size > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File must be smaller than 5 MB."
        )

    content = await file.read()

    try:
        text = extract_text(content, file.filename or "")

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    if len(text.strip()) < 40:
        raise HTTPException(
            status_code=400,
            detail="Could not extract enough text. If this is a scanned PDF, run OCR first."
        )

    result = analyze(text, target_role)
    result["extracted_text"] = text[:12000]

    return result


# ==============================
# JOB MATCHER
# ==============================

@router.post("/match-job")
def    job_match(
    data: MatchIn,
    user: User = Depends(current_user)
):

    return match_job(
        data.resume_text,
        data.job_description
    )


# ==============================
# GITHUB PROFILE
# ==============================
@router.get("/github/{username}")
async def github_profile(
    username: str,
    user: User = Depends(current_user)
):

    async with httpx.AsyncClient(timeout=10) as client:

        response = await client.get(
            f"https://api.github.com/users/{username}",
            headers={
                "Accept": "application/vnd.github+json"
            }
        )

    if response.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail="GitHub user not found."
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="GitHub API is temporarily unavailable."
        )

    d = response.json()

    return {
        "username": d.get("login"),
        "name": d.get("name"),
        "bio": d.get("bio"),
        "public_repos": d.get("public_repos"),
        "followers": d.get("followers"),
        "profile_url": d.get("html_url"),
        "avatar_url": d.get("avatar_url")
    }


# ==============================
# AI CAREER ASSISTANT
# ==============================

@router.post("/chat")
async def chat(
    data: ChatIn,
    user: User = Depends(current_user)
):

    if settings.openai_api_key:

        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(
                api_key=settings.openai_api_key
            )

            response = await client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are CareerForge AI, a practical and "
                            "encouraging career coach for students. "
                            "Give realistic, actionable advice. "
                            "Do not claim certainty about hiring outcomes."
                        )
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Context:\n{data.context}\n\n"
                            f"Question: {data.message}"
                        )
                    }
                ],
                max_tokens=600
            )

            return {
                "reply": response.choices[0].message.content,
                "mode": "AI"
            }

        except Exception:
            pass

    return {
        "reply": (
            f"Let's turn this into an actionable plan. "
            f"For '{data.message}', start by defining the role "
            "you want, compare its requirements with your current "
            "skills, and build one small portfolio project that "
            "demonstrates the biggest missing skill. Share a target "
            "role and I can help break it into weekly milestones."
        ),
        "mode": "Demo"
    }