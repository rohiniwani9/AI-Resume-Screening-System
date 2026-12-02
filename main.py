import json
import asyncio
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, File, UploadFile, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.orm import Session
from typing import List

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

_executor = ThreadPoolExecutor(max_workers=10)

from database import get_db, init_db, ScreeningResult, SessionLocal
from resume_parser import extract_resume_text
from ai_analyzer import analyze_resume


app = FastAPI(title="Resume Screening System", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    init_db()


@app.get("/")
async def root():
    return {"message": "Resume Screening System API", "status": "running"}


# ── Shared: process one resume file ───────────────────────────────────────
async def process_single_resume(
    file: UploadFile,
    job_description: str,
    required_skills: str,
    job_title: str,
    db: Session,
) -> dict:
    filename = file.filename or ""

    if not (filename.endswith(".pdf") or filename.endswith(".docx")):
        return {"filename": filename, "error": "Unsupported format. Use PDF or DOCX."}

    file_bytes = await file.read()
    if not file_bytes:
        return {"filename": filename, "error": "File is empty."}
    if len(file_bytes) > 10 * 1024 * 1024:
        return {"filename": filename, "error": "File exceeds 10 MB limit."}

    loop = asyncio.get_event_loop()
    try:
        resume_text = await loop.run_in_executor(
            _executor, extract_resume_text, file_bytes, filename
        )
    except Exception as e:
        return {"filename": filename, "error": f"Parse error: {e}"}

    if not resume_text.strip():
        return {"filename": filename, "error": "No text extracted. File may be image-based."}

    try:
        analysis = await loop.run_in_executor(
            _executor, analyze_resume, job_description, required_skills, resume_text
        )
    except Exception as e:
        return {"filename": filename, "error": f"Analysis failed: {e}"}

    analysis["resume_filename"] = filename
    analysis["job_title"] = job_title

    try:
        record = ScreeningResult(
            candidate_name=analysis.get("candidate_name", "Unknown"),
            experience=analysis.get("experience", ""),
            matched_skills=json.dumps(analysis.get("skills_match", {}).get("matched", [])),
            missing_skills=json.dumps(analysis.get("skills_match", {}).get("missing", [])),
            score=float(analysis.get("score", 0)),
            strengths=json.dumps(analysis.get("strengths", [])),
            weaknesses=json.dumps(analysis.get("weaknesses", [])),
            final_decision=analysis.get("final_decision", ""),
            justification=analysis.get("justification", ""),
            job_description=job_description,
            required_skills=required_skills,
            resume_filename=filename,
            email=analysis.get("email", ""),
            job_title=job_title,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        analysis["id"] = record.id
        analysis["created_at"] = record.created_at.isoformat() if record.created_at else None

        # Save file for download
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
        (UPLOAD_DIR / f"{record.id}.{ext}").write_bytes(file_bytes)

    except Exception as e:
        db.rollback()
        analysis["db_error"] = str(e)

    return analysis


# ── Single resume ──────────────────────────────────────────────────────────
@app.post("/api/screen")
async def screen_resume(
    job_title: str = Form(...),
    job_description: str = Form(...),
    required_skills: str = Form(...),
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    result = await process_single_resume(resume, job_description, required_skills, job_title, db)
    if "error" in result and len(result) <= 3:
        raise HTTPException(status_code=400, detail=result["error"])
    return JSONResponse(content=result)


# ── Multiple resumes ───────────────────────────────────────────────────────
@app.post("/api/screen/bulk")
async def screen_multiple_resumes(
    job_title: str = Form(...),
    job_description: str = Form(...),
    required_skills: str = Form(...),
    resumes: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    if not resumes:
        raise HTTPException(status_code=400, detail="No files uploaded.")
    if len(resumes) > 50:
        raise HTTPException(status_code=400, detail="Max 50 files at once.")

    # Process all resumes in parallel — each gets its own DB session
    async def process_one(file: UploadFile) -> dict:
        db_local = SessionLocal()
        try:
            return await process_single_resume(file, job_description, required_skills, job_title, db_local)
        finally:
            db_local.close()

    results = await asyncio.gather(*[process_one(f) for f in resumes])

    successful = sorted(
        [r for r in results if "error" not in r],
        key=lambda x: x.get("score", 0),
        reverse=True,
    )
    failed = [r for r in results if "error" in r]
    for i, r in enumerate(successful):
        r["rank"] = i + 1

    return JSONResponse(content={
        "job_title": job_title,
        "total": len(resumes),
        "failed": len(failed),
        "results": successful + failed,
    })


# ── History ────────────────────────────────────────────────────────────────
@app.get("/api/results")
async def get_results(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    rows = (
        db.query(ScreeningResult)
        .order_by(ScreeningResult.created_at.desc())
        .offset(skip).limit(limit).all()
    )
    total = db.query(ScreeningResult).count()
    return {
        "total": total,
        "results": [_row_to_dict(r) for r in rows],
    }


@app.get("/api/results/{result_id}")
async def get_result(result_id: int, db: Session = Depends(get_db)):
    r = db.query(ScreeningResult).filter(ScreeningResult.id == result_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Not found")
    return _row_to_dict(r, full=True)


@app.get("/api/results/{result_id}/download")
async def download_resume(result_id: int, db: Session = Depends(get_db)):
    r = db.query(ScreeningResult).filter(ScreeningResult.id == result_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Not found")
    filename = r.resume_filename or "resume"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    path = UPLOAD_DIR / f"{result_id}.{ext}"
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not available — was uploaded before download support was added")
    media = "application/pdf" if ext == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(str(path), filename=filename, media_type=media)


@app.delete("/api/results/{result_id}")
async def delete_result(result_id: int, db: Session = Depends(get_db)):
    r = db.query(ScreeningResult).filter(ScreeningResult.id == result_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(r)
    db.commit()
    return {"message": "Deleted"}



def _row_to_dict(r: ScreeningResult, full: bool = False) -> dict:
    d = {
        "id": r.id,
        "candidate_name": r.candidate_name,
        "email": r.email or "",
        "job_title": r.job_title or "",
        "score": r.score,
        "final_decision": r.final_decision,
        "resume_filename": r.resume_filename,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "skills_match": {
            "matched": json.loads(r.matched_skills or "[]"),
            "missing": json.loads(r.missing_skills or "[]"),
        },
        "strengths": json.loads(r.strengths or "[]"),
        "weaknesses": json.loads(r.weaknesses or "[]"),
        "justification": r.justification,
        # new fields (stored in justification text; re-extracted on detail view)
        "location": "",
        "education": "",
        "certifications": [],
    }
    if full:
        d["job_description"] = r.job_description
        d["required_skills"] = r.required_skills
    return d
