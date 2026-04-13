"""Regenerate the synthetic protocol DOCX fixtures under tests/fixtures/protocols/synthetic/.

Idempotent: running this script replaces the DOCX files but leaves
everything else alone. The script is committed so reviewers can inspect
the fixture content in diffable form.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "protocols" / "synthetic"


def _add_heading(doc: Document, text: str) -> None:
    doc.add_heading(text, level=1)


def _build_minimal_oncology() -> Document:
    doc = Document()
    doc.add_heading("DEMO-001: Phase 2 Study of Drug X in Relapsed Glioma", level=0)
    doc.add_paragraph("Protocol version 1.0 — synthetic fixture, NOT for clinical use.")

    _add_heading(doc, "Inclusion Criteria")
    doc.add_paragraph("Aged 18 to 75 years at the time of consent.")
    doc.add_paragraph("Histologically confirmed glioma.")
    doc.add_paragraph("ECOG performance status 0 or 1.")
    doc.add_paragraph("Adequate haematologic function.")

    _add_heading(doc, "Exclusion Criteria")
    doc.add_paragraph("Pregnant or breastfeeding.")
    doc.add_paragraph("Active second malignancy within the past 2 years.")

    _add_heading(doc, "Primary Endpoint")
    doc.add_paragraph("Overall response rate at 12 weeks measured by RECIST v1.1.")

    _add_heading(doc, "Secondary Endpoint")
    doc.add_paragraph("Progression-free survival in months.")
    doc.add_paragraph("Safety as measured by CTCAE v5 grade.")

    _add_heading(doc, "Schedule of Assessments")
    doc.add_paragraph("Visit 1 — Screening, Day -14 to Day 0.")
    doc.add_paragraph("Visit 2 — Baseline, Day 1.")
    doc.add_paragraph("Visit 3 — Week 4.")
    doc.add_paragraph("Visit 4 — Week 12 (primary endpoint).")

    _add_heading(doc, "Adverse Event Reporting")
    doc.add_paragraph("All SAEs must be reported within 24 hours of awareness.")
    doc.add_paragraph("Severity is graded 1 to 5 per CTCAE v5.")

    return doc


def _build_phase2_cardio() -> Document:
    doc = Document()
    doc.add_heading("DEMO-002: Phase 2 Heart Failure Study", level=0)

    _add_heading(doc, "Inclusion Criteria")
    doc.add_paragraph("Adults aged 18 to 85.")
    doc.add_paragraph("LVEF less than or equal to 40 percent.")
    doc.add_paragraph("NYHA class II or III.")

    _add_heading(doc, "Exclusion Criteria")
    doc.add_paragraph("Systolic blood pressure below 90 mmHg at screening.")

    _add_heading(doc, "Primary Outcome")
    doc.add_paragraph("Change in NT-proBNP from baseline to week 12, in pg/mL.")

    _add_heading(doc, "Schedule of Assessments")
    doc.add_paragraph("Screening, Baseline, Week 4, Week 12.")

    _add_heading(doc, "Safety Assessments")
    doc.add_paragraph("Blood pressure measured in mmHg at every visit.")
    doc.add_paragraph("Heart rate measured in bpm at every visit.")

    return doc


def _build_paediatric_rct() -> Document:
    doc = Document()
    doc.add_heading("DEMO-003: Paediatric Asthma RCT", level=0)

    _add_heading(doc, "Inclusion Criteria")
    doc.add_paragraph("Aged 6 to 17 at consent.")
    doc.add_paragraph("Physician-diagnosed asthma for at least 12 months.")
    doc.add_paragraph("Parental or guardian consent obtained.")

    _add_heading(doc, "Exclusion Criteria")
    doc.add_paragraph("Any other chronic pulmonary disease.")

    _add_heading(doc, "Primary Endpoint")
    doc.add_paragraph("Change in FEV1 percent predicted from baseline to week 8.")

    _add_heading(doc, "Schedule of Events")
    doc.add_paragraph("Screening, Week 0 baseline, Week 4, Week 8.")

    _add_heading(doc, "Adverse Event Reporting")
    doc.add_paragraph("All AEs to be recorded at every visit.")

    return doc


def main() -> None:
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    _build_minimal_oncology().save(str(FIXTURES_DIR / "minimal_oncology.docx"))
    _build_phase2_cardio().save(str(FIXTURES_DIR / "phase2_cardio.docx"))
    _build_paediatric_rct().save(str(FIXTURES_DIR / "paediatric_rct.docx"))
    print(f"Wrote 3 synthetic fixtures to {FIXTURES_DIR}")


if __name__ == "__main__":
    main()
