"""Medical Report Analysis API routes: upload PDF, list, view, download, delete."""
from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.session import get_db
from backend.models.tables import User, MedicalReport
from backend.schemas.schemas import MedicalReportOut
from backend.utils.security import get_current_user
from backend.utils.pdf_utils import (
    validate_and_save_pdf,
    extract_text_from_pdf,
    generate_sample_pdf_bytes,
)
from backend.agents.medical_report_agent import analyze_medical_report_text

router = APIRouter(prefix="/api/reports", tags=["Medical Report Analysis"])


@router.get("/sample-pdf")
def download_sample_test_pdf():
    """Provide a downloadable synthetic lab report PDF so users can test live uploading."""
    lines = [
        "Patient: Demo Test Patient (Synthetic Data Only)",
        "Report Date: 2026-12-29 | Lab: CityCare Diagnostics",
        "-------------------------------------------------------------",
        "COMPLETE BLOOD COUNT (CBC)",
        "Hemoglobin: 11.4 g/dL   (Ref: 12.0 - 17.5)",
        "WBC: 8400 /uL   (Ref: 4000 - 11000)",
        "Platelet Count: 245000 /uL   (Ref: 150000 - 450000)",
        "-------------------------------------------------------------",
        "DIABETES & LIPID PROFILE",
        "Fasting Blood Glucose: 108 mg/dL   (Ref: 70 - 99)",
        "HbA1c: 5.9 %   (Ref: 4.0 - 5.6)",
        "Total Cholesterol: 224 mg/dL   (Ref: 120 - 200)",
        "LDL Cholesterol: 145 mg/dL   (Ref: 0 - 100)",
        "HDL Cholesterol: 38 mg/dL   (Ref: 40 - 100)",
        "Triglycerides: 168 mg/dL   (Ref: 0 - 150)",
        "-------------------------------------------------------------",
        "THYROID & VITAMINS",
        "TSH: 4.8 mIU/L   (Ref: 0.4 - 4.0)",
        "Vitamin D: 18.2 ng/mL   (Ref: 30 - 100)",
        "Vitamin B12: 310 pg/mL   (Ref: 200 - 900)",
    ]
    data = generate_sample_pdf_bytes("Sample Diagnostic Lab Report (Demo)", lines)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="sample_lab_report_demo.pdf"'},
    )


@router.post("/upload", response_model=MedicalReportOut, status_code=status.HTTP_201_CREATED)
async def upload_report(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    original_name, stored_name, file_size, target_path = await validate_and_save_pdf(file)
    try:
        extracted_text, page_count = extract_text_from_pdf(target_path)
    except HTTPException:
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        raise

    analysis = analyze_medical_report_text(
        extracted_text,
        original_name,
        db=db,
        user_id=current_user.id,
        session_id=f"upload-{stored_name[:10]}",
    )

    report = MedicalReport(
        user_id=current_user.id,
        filename=original_name,
        stored_filename=stored_name,
        file_size_bytes=file_size,
        page_count=page_count,
        report_type=analysis["report_type"],
        extracted_text=extracted_text,
        summary=analysis["summary"],
        abnormal_findings=analysis["abnormal_findings"],
        lab_values=analysis["lab_values"],
        terminology_explanations=analysis["terminology_explanations"],
        recommendations=analysis["recommendations"],
        is_demo_mode=analysis["is_demo_mode"],
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("", response_model=List[MedicalReportOut])
def list_reports(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id)
        .order_by(MedicalReport.uploaded_at.desc())
        .all()
    )


@router.get("/{report_id}", response_model=MedicalReportOut)
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found.")
    return report


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found.")
    file_path = (settings.upload_path / report.stored_filename).resolve()
    if settings.upload_path.resolve() not in file_path.parents or not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored PDF file is missing.")
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=report.filename,
    )


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical report not found.")
    file_path = (settings.upload_path / report.stored_filename).resolve()
    if settings.upload_path.resolve() in file_path.parents and file_path.exists():
        file_path.unlink(missing_ok=True)
    db.delete(report)
    db.commit()
    return {"message": "Medical report deleted successfully.", "id": report_id}
