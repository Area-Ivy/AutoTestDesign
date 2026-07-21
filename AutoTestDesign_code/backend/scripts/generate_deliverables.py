from __future__ import annotations

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

from autotestdesign.exporter import export_artifacts
from autotestdesign.pipeline import build_from_csv
from harness.run import run_harness


SAMPLE = BACKEND_ROOT / "sample_data" / "bootcamp_qa_requirements.csv"
GENERATED = PROJECT_ROOT / "output" / "generated_artifacts"
PDF_DIR = PROJECT_ROOT / "output" / "pdf"
PRESENTATION_DIR = PROJECT_ROOT / "output" / "presentation"
PACKAGE_DIR = PROJECT_ROOT / "output" / "package"


DOCS = [
    ("risk_analysis_report.md", "Risk_Analysis_Report.pdf"),
    ("test_plan.md", "Test_Plan.pdf"),
    ("detailed_test_design_execution.md", "Detailed_Test_Design_Execution.pdf"),
]


def main() -> None:
    GENERATED.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    PRESENTATION_DIR.mkdir(parents=True, exist_ok=True)
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)

    artifacts = build_from_csv(SAMPLE)
    export_artifacts(artifacts, GENERATED)
    run_harness(SAMPLE, GENERATED, run_pytest=True)

    for source_name, pdf_name in DOCS:
        render_markdown_pdf(PROJECT_ROOT / "docs" / source_name, PDF_DIR / pdf_name)

    pptx_path = PRESENTATION_DIR / "AutoTestDesign_Final_Presentation.pptx"
    build_presentation(pptx_path)
    export_presentation_pdf(pptx_path)
    build_submission_zip()
    print("Deliverables generated successfully.")


def render_markdown_pdf(source: Path, target: Path) -> None:
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=10))
    styles.add(ParagraphStyle(name="BulletText", parent=styles["BodyText"], leftIndent=14, bulletIndent=4, spaceAfter=4))
    styles["Title"].fontSize = 20
    styles["Heading1"].fontSize = 16
    styles["Heading2"].fontSize = 13
    styles["BodyText"].fontSize = 9.5
    styles["BodyText"].leading = 12

    flowables = []
    lines = source.read_text(encoding="utf-8").splitlines()
    table_buffer: list[str] = []

    def flush_table() -> None:
        nonlocal table_buffer
        if not table_buffer:
            return
        rows = []
        for line in table_buffer:
            if set(line.replace("|", "").replace(" ", "").strip()) <= {"-", ":"}:
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows.append([Paragraph(escape(cell), styles["Small"]) for cell in cells])
        if rows:
            table = Table(rows, repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8f1f0")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#172026")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b8c3cc")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            flowables.append(table)
            flowables.append(Spacer(1, 0.12 * inch))
        table_buffer = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            table_buffer.append(stripped)
            continue
        flush_table()
        if not stripped:
            flowables.append(Spacer(1, 0.06 * inch))
        elif stripped.startswith("# "):
            flowables.append(Paragraph(escape(stripped[2:]), styles["Title"]))
            flowables.append(Spacer(1, 0.1 * inch))
        elif stripped.startswith("## "):
            flowables.append(Paragraph(escape(stripped[3:]), styles["Heading1"]))
        elif stripped.startswith("### "):
            flowables.append(Paragraph(escape(stripped[4:]), styles["Heading2"]))
        elif stripped.startswith("- "):
            flowables.append(Paragraph(escape(stripped[2:]), styles["BulletText"], bulletText="-"))
        elif stripped.startswith("```"):
            continue
        else:
            flowables.append(Paragraph(escape(stripped), styles["BodyText"]))
    flush_table()

    doc = SimpleDocTemplate(
        str(target),
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    doc.build(flowables, onFirstPage=page_footer, onLaterPages=page_footer)


def page_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#61717d"))
    canvas.drawRightString(A4[0] - 0.55 * inch, 0.35 * inch, f"Page {doc.page}")
    canvas.restoreState()


def escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("**", "")
        .replace("`", "")
    )


def build_presentation(target: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slides = [
        ("AutoTestDesign", "AI-assisted risk-based test design for Bootcamp Q&A testing", ["Team: Hu Haojie, Chen Yiming, Wei Yiqian, Pan Yue, Hu Zhenghua", "Software Testing Final Project"]),
        ("Assignment Interpretation", "Build the tool, then use it on a separate target application.", ["Tool: Vue + Flask AutoTestDesign", "Formal target: vitorfs/bootcamp Q&A", "Evidence: exports, pytest scripts, reports"]),
        ("Target Application", "Bootcamp is a realistic open-source Django social network.", ["Users", "News", "Articles", "Q&A", "Messenger", "Search", "Notifications"]),
        ("Tool Workflow", "Import, structure, score risk, generate coverage, select strategy, design, review, optimize, export.", ["CSV / plain text / manual input", "Editable risk, coverage, strategy, case, oracle and suite tables", "Human review log and optimized suite evidence"]),
        ("Requirement Structuring", "The parser identifies the raw material of test design.", ["Input fields", "Data ranges", "Conditions", "Expected actions", "States and transitions"]),
        ("Risk Model", "Risk score drives priority and optimized execution order.", ["Impact 30%", "Likelihood 25%", "Security 20%", "Complexity 15%", "Usage 10%"]),
        ("Black-Box Design", "Generated cases use three required ISO 29119-4 techniques.", ["Equivalence Partitioning", "Boundary Value Analysis", "Decision Table Testing", "Traceability to coverage item IDs"]),
        ("White-Box Modeling", "State transition tests cover critical Bootcamp Q&A states.", ["no vote", "vote recorded", "vote updated", "answered", "accepted answer"]),
        ("Skill-Based Architecture", "Each testing capability is packaged as a project skill.", ["Requirement analysis", "Risk prioritization", "Black-box and white-box design", "Oracle, optimization, export, harness"]),
        ("Interactive Review", "The designer improves generated items before acceptance.", ["Strengthened repeated-vote integrity coverage", "Added invalid vote value and permission expectation evidence", "Review log exported as evidence"]),
        ("Harness Evidence", "The harness runs the full evidence chain.", ["FR 1.0-7.0 checks all pass", "10 target-app pytest tests passed", "Skill coverage report generated", "JSON and Markdown harness reports"]),
        ("Execution Results", "The tool pipeline is verified and Bootcamp Q&A scripts are prepared.", ["67 backend tests passed", "30 Bootcamp Q&A coverage items", "45 detailed test cases", "15 pytest scenarios"]),
        ("Cost And Usefulness", "The tool reduces design and reporting effort while preserving human judgment.", ["Manual estimate: 24 hours", "Tool-assisted estimate: 9.5 hours", "Estimated saving: 60%"]),
        ("Conclusion", "AutoTestDesign satisfies mandatory FRs and implements optional extra-credit FRs.", ["FR 1.0-7.0 covered", "Clear traceability", "Generalizable workflow for other modules"]),
    ]

    for index, (title, claim, bullets) in enumerate(slides):
        add_slide(prs, index + 1, title, claim, bullets)

    prs.save(target)


def add_slide(prs: Presentation, number: int, title: str, claim: str, bullets: list[str]) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(247, 249, 249)

    accent = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.16), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = RGBColor(15, 118, 110)
    accent.line.fill.background()

    number_box = slide.shapes.add_textbox(Inches(12.1), Inches(0.35), Inches(0.8), Inches(0.3))
    number_box.text_frame.text = f"{number:02d}"
    number_box.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    number_box.text_frame.paragraphs[0].runs[0].font.size = Pt(10)
    number_box.text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(97, 113, 125)

    title_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.7), Inches(5.8), Inches(0.7))
    title_box.text_frame.text = title
    title_run = title_box.text_frame.paragraphs[0].runs[0]
    title_run.font.size = Pt(32)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(23, 32, 38)

    claim_box = slide.shapes.add_textbox(Inches(0.78), Inches(1.65), Inches(10.8), Inches(0.75))
    claim_box.text_frame.text = claim
    claim_run = claim_box.text_frame.paragraphs[0].runs[0]
    claim_run.font.size = Pt(18)
    claim_run.font.color.rgb = RGBColor(61, 75, 84)

    y = 2.65
    for bullet in bullets:
        line = slide.shapes.add_shape(1, Inches(0.85), Inches(y + 0.08), Inches(0.13), Inches(0.13))
        line.fill.solid()
        line.fill.fore_color.rgb = RGBColor(15, 118, 110)
        line.line.fill.background()
        box = slide.shapes.add_textbox(Inches(1.15), Inches(y), Inches(10.5), Inches(0.42))
        box.text_frame.text = bullet
        run = box.text_frame.paragraphs[0].runs[0]
        run.font.size = Pt(17)
        run.font.color.rgb = RGBColor(23, 32, 38)
        y += 0.58

    footer = slide.shapes.add_textbox(Inches(0.75), Inches(6.95), Inches(8), Inches(0.25))
    footer.text_frame.text = "AutoTestDesign Final Project | Bootcamp Q&A Testing"
    footer.text_frame.paragraphs[0].runs[0].font.size = Pt(8)
    footer.text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(97, 113, 125)


def export_presentation_pdf(pptx_path: Path) -> None:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pptx_path.parent), str(pptx_path)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def build_submission_zip() -> None:
    zip_path = PACKAGE_DIR / "AutoTestDesign_Tool_Submission.zip"
    include = [
        "backend/autotestdesign",
        "backend/tests",
        "backend/sample_data",
        "backend/prompts",
        "docs",
        "backend/scripts",
        "backend/harness",
        "backend/project_skills",
        "output/generated_artifacts",
        "output/evidence",
        "output/pdf",
        "output/video",
        "frontend",
        "assignment.md",
        "backend/requirements.txt",
        "README.md",
        "backend/pyproject.toml",
        ".gitignore",
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for item in include:
            path = PROJECT_ROOT / item
            if path.is_dir():
                for file in path.rglob("*"):
                    ignored_parts = {"__pycache__", "node_modules", ".vite", "dist", ".venv", ".git"}
                    ignored_names = {".DS_Store", ".env.local"}
                    relative_parts = file.relative_to(PROJECT_ROOT).parts
                    is_raw_video = relative_parts[:3] == ("output", "video", "raw")
                    is_debug_log = file.name.endswith(".log")
                    if file.is_file() and not ignored_parts.intersection(file.parts) and file.name not in ignored_names and not file.name.endswith(".pyc") and not is_raw_video and not is_debug_log:
                        archive.write(file, file.relative_to(PROJECT_ROOT))
            elif path.exists():
                archive.write(path, path.relative_to(PROJECT_ROOT))


if __name__ == "__main__":
    main()
