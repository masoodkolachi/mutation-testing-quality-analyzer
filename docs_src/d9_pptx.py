from common import *
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from d9_script import SCRIPT

bo, ao = BEFORE["summary"]["overall"], AFTER["summary"]["overall"]
so, sa = SELF_B["summary"]["overall"], SELF_A["summary"]["overall"]
total_exec = sum(t["runs"] for t in TC.values())
NAV = RGBColor(0x18, 0x23, 0x3B); BLU = RGBColor(0x2F, 0x5B, 0xD8); INK = RGBColor(0x1C, 0x24, 0x30)
MUT = RGBColor(0x66, 0x70, 0x85); RED = RGBColor(0xC2, 0x3B, 0x3B); GRN = RGBColor(0x1A, 0x7F, 0x4B); LIGHT = RGBColor(0xF3, 0xF5, 0xFA)
WHITE = RGBColor(255, 255, 255)

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]
notes = {n: (who, txt) for n, who, txt in SCRIPT}


def tb(sl, x, y, w, h, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    s = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = s.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, ln in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        r = para.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Calibri"
        para.space_after = Pt(6)
    return s


def rect(sl, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line: s.line.color.rgb = line
    else: s.line.fill.background()
    s.shadow.inherit = False
    return s


def slide(n, title):
    sl = prs.slides.add_slide(blank)
    rect(sl, 0, 0, 13.333, 1.1, NAV)
    tb(sl, 0.6, 0.18, 11.5, 0.8, title, 30, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
    tb(sl, 12.2, 7.05, 1.0, 0.3, str(n), 11, False, MUT, PP_ALIGN.RIGHT)
    who, txt = notes[n]
    sl.notes_slide.notes_text_frame.text = f"[{who}] {txt}"
    return sl


def card(sl, x, y, w, h, big, small, color=BLU):
    rect(sl, x, y, w, h, LIGHT, RGBColor(0xE3, 0xE6, 0xEB), MSO_SHAPE.ROUNDED_RECTANGLE)
    tb(sl, x + 0.1, y + 0.15, w - 0.2, h * 0.55, big, 34 if len(big) <= 8 else 24, True, color, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    tb(sl, x + 0.1, y + h * 0.58, w - 0.2, h * 0.4, small, 13, False, MUT, PP_ALIGN.CENTER)


def bullets_box(sl, x, y, w, items, size=18, gap=0.62):
    for i, it in enumerate(items):
        rect(sl, x, y + i * gap + 0.12, 0.12, 0.12, BLU)
        tb(sl, x + 0.3, y + i * gap, w - 0.3, gap, it, size)


# 1 title
sl = prs.slides.add_slide(blank); rect(sl, 0, 0, 13.333, 7.5, NAV)
sl.notes_slide.notes_text_frame.text = f"[{notes[1][0]}] {notes[1][1]}"
tb(sl, 0.9, 1.2, 11.5, 0.5, "Software Quality Engineering | BS-V Fall 2026 | Sukkur IBA University", 16, False, RGBColor(0xB8, 0xC2, 0xD9))
tb(sl, 0.9, 2.0, 11.5, 1.6, "Mutation Testing Quality Analyzer", 54, True, WHITE)
tb(sl, 0.9, 3.6, 11.5, 0.9, "How good are your tests, really?", 26, False, RGBColor(0xB8, 0xC2, 0xD9))
tb(sl, 0.9, 5.0, 11.5, 1.2, ["Masood Ahmed (Team Lead) 053-24-0011", "Zunair Ali 053-24-0027    |    Deepa Kumari 053-24-0032", "Instructor: Sir Khursheed Ali"], 17, False, WHITE)

# 2 problem
sl = slide(2, "Coverage can look great while the tests are weak")
card(sl, 1.2, 1.7, 5.0, 2.6, f"{BEFORE['summary']['coverage_percent']}%", "line + branch coverage", MUT)
card(sl, 7.1, 1.7, 5.0, 2.6, f"{bo['score']}%", "mutation score (faults the tests really catch)", RED)
tb(sl, 1.2, 4.7, 11.0, 1.8, ["Same code, same 20 tests, from our own sample project.",
                              "Coverage only says a line ran. It does not say a test checked the result.",
                              "Our tool measures the second thing."], 20)

# 3 idea
sl = slide(3, "The idea: plant a bug, see if the tests notice")
rect(sl, 0.8, 1.6, 5.6, 1.5, LIGHT, RGBColor(0xE3, 0xE6, 0xEB)); tb(sl, 1.0, 1.7, 5.2, 0.4, "Original", 13, True, MUT)
tb(sl, 1.0, 2.1, 5.2, 0.8, "return age >= 18", 26, True, INK)
rect(sl, 6.9, 1.6, 5.6, 1.5, RGBColor(0xFD, 0xE8, 0xE8), RGBColor(0xE3, 0xE6, 0xEB)); tb(sl, 7.1, 1.7, 5.2, 0.4, "Mutant (one small change)", 13, True, RED)
tb(sl, 7.1, 2.1, 5.2, 0.8, "return age > 18", 26, True, INK)
card(sl, 0.8, 3.6, 3.7, 1.7, "Killed", "a test fails: the change was caught", GRN)
card(sl, 4.8, 3.6, 3.7, 1.7, "Survived", "all tests pass: a gap in the tests", RED)
card(sl, 8.8, 3.6, 3.7, 1.7, "Timeout / Error", "endless loop / broken mutant", MUT)
rect(sl, 0.8, 5.7, 11.7, 1.0, NAV); tb(sl, 1.0, 5.8, 11.3, 0.8, "Mutation score (%) = Killed / (Killed + Survived + Timeout) x 100", 24, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

# 4 pipeline
sl = slide(4, "How one analysis run works")
steps = [("1", "Baseline", "run the original tests. Must be green"), ("2", "Generate", "AST mutants, one change each"), ("3", "Execute", "pytest on each mutant in a private copy"),
         ("4", "Classify", "killed, survived, timeout, error"), ("5", "Report", "score + HTML dashboard")]
for i, (a, b, c) in enumerate(steps):
    x = 0.55 + i * 2.5
    rect(sl, x, 1.9, 2.3, 3.4, LIGHT, RGBColor(0xE3, 0xE6, 0xEB), MSO_SHAPE.ROUNDED_RECTANGLE)
    tb(sl, x, 2.0, 2.3, 0.8, a, 34, True, BLU, PP_ALIGN.CENTER)
    tb(sl, x, 2.9, 2.3, 0.5, b, 20, True, INK, PP_ALIGN.CENTER)
    tb(sl, x + 0.15, 3.5, 2.0, 1.6, c, 14, False, MUT, PP_ALIGN.CENTER)
tb(sl, 0.8, 5.7, 11.8, 1.2, ["Original files are never touched. A hung mutant is killed at the timeout (5 x baseline time).",
                              "A failing baseline stops the run, because every mutant would look killed."], 17)

# 5 architecture
sl = slide(5, "Architecture and who built what")
sl.shapes.add_picture(str(DIA / "arch.png"), Inches(0.5), Inches(1.4), width=Inches(12.3))
tb(sl, 0.6, 4.7, 12.0, 2.2, ["mutators.py: AST parsing and six operators (Zunair Ali)", "runner.py, scoring.py, cli.py: execution, classification, score (Masood Ahmed)",
                              "report.py: HTML/CSS/JavaScript dashboard (Deepa Kumari)",
                              "Mutant generation for a 1,874-line file: 552 s before a fix, 1.8 s after"], 17)

# 6 operators
sl = slide(6, "Six mutation operators")
rows = [("AOR", "Arithmetic", "a + b  ->  a - b"), ("ROR", "Relational", "x >= 10  ->  x > 10"), ("LOR", "Logical", "a and b  ->  a or b"),
        ("CNO", "Condition negation", "if c:  ->  if not c:"), ("RVR", "Return value", "return x  ->  return None"), ("CRP", "Constant", "100  ->  101")]
for i, (a, b, c) in enumerate(rows):
    y = 1.5 + i * 0.9
    rect(sl, 1.0, y, 11.3, 0.78, LIGHT if i % 2 == 0 else WHITE, RGBColor(0xE3, 0xE6, 0xEB))
    tb(sl, 1.2, y + 0.08, 1.4, 0.6, a, 22, True, BLU); tb(sl, 2.8, y + 0.1, 3.6, 0.6, b, 20)
    tb(sl, 6.6, y + 0.1, 5.5, 0.6, c, 20, True)
tb(sl, 1.0, 6.95, 11.3, 0.4, "Each mutant has exactly one change and always compiles. Docstrings, f-string text and '# pragma: no mutate' lines are skipped.", 13, False, MUT)

# 7 dashboard
sl = slide(7, "The dashboard")
sl.shapes.add_picture(str(SCR / "dash_before_top.png"), Inches(0.5), Inches(1.3), height=Inches(5.7))
tb(sl, 9.5, 1.6, 3.5, 5.0, ["Cards, outcome chart, score by file and operator", "Weakest functions and tests that killed nothing", "Filter by status, operator, file, text", "Click a mutant: see the change and a suggestion", "One offline HTML file; works at phone width"], 15)

# 8 before/after
sl = slide(8, "Following the report raised the score")
sl.shapes.add_picture(str(SCR / "chart_cov_vs_score.png"), Inches(0.5), Inches(1.4), width=Inches(8.2))
card(sl, 9.2, 1.5, 3.6, 1.7, f"{bo['score']}% to {ao['score']}%", "sample project, 20 to 56 tests", BLU)
card(sl, 9.2, 3.5, 3.6, 1.7, f"{so['score']}% to {sa['score']}%", "tool's own scoring.py", BLU)
tb(sl, 9.2, 5.5, 3.7, 1.5, "Left over in the sample: 3 error-message strings (pytest.raises match= is a substring search).", 13, False, MUT)

# 9 QA process
sl = slide(9, "Quality engineering process")
for i, (a, b) in enumerate([("22", "requirements\n17 functional, 5 non-functional"), (str(len(TC)), "test cases\nunit, integration, system, UAT"), ("100%", "requirements\nwith a passing test"), ("4", "review checklists\nrequirements, design, code, tests")]):
    card(sl, 0.7 + i * 3.1, 1.6, 2.9, 2.3, a, b)
bullets_box(sl, 0.9, 4.3, 11.5, ["SRS with acceptance criteria, traceability matrix to test cases", "SQA plan: objectives, coding conventions, 10 risks with mitigation", "Techniques: positive, negative, boundary value, equivalence partitioning"], 18, 0.7)

# 10 testing
sl = slide(10, "Test execution results")
card(sl, 0.7, 1.5, 3.0, 1.9, f"{total_exec}/{total_exec}", "executions passed (final run)", GRN)
card(sl, 3.9, 1.5, 3.0, 1.9, "80/85", "passed in the first run", RED)
card(sl, 7.1, 1.5, 3.0, 1.9, "92.6%", "coverage of the tool's own code")
card(sl, 10.3, 1.5, 2.5, 1.9, "100%", "acceptance scenarios (5/5)", GRN)
sl.shapes.add_picture(str(SCR / "pytest_final.png"), Inches(0.7), Inches(3.8), width=Inches(8.4))
tb(sl, 9.4, 3.9, 3.6, 3.0, ["The 5 first-run failures exposed 4 product defects and 1 test-script error.", "Fixes were retested with the whole suite."], 15)

# 11 defects
sl = slide(11, "8 defects found, 7 verified fixed")
short = {"DEF-01": "No files found under a folder named 'tests'", "DEF-02": "No coverage for single-file source", "DEF-03": "Windows-only crash in timeout kill (code review)", "DEF-04": "Generation 552 s on 1,874 lines (quadratic)",
         "DEF-05": "Dashboard scrolls sideways at 375 px", "DEF-06": "Crash on module docstring (regression from DEF-04 fix)", "DEF-07": "Test script read CSS-uppercased text", "DEF-08": "Long statement diff unreadable (found by self-analysis)"}
for i, x in enumerate(DEFECTS):
    y = 1.4 + i * 0.68
    rect(sl, 0.7, y, 11.9, 0.6, LIGHT if i % 2 == 0 else WHITE, RGBColor(0xE3, 0xE6, 0xEB))
    tb(sl, 0.8, y + 0.07, 1.2, 0.5, x["id"], 15, True, BLU); tb(sl, 2.0, y + 0.07, 6.8, 0.5, short[x["id"]], 15)
    tb(sl, 8.9, y + 0.07, 1.2, 0.5, x["sev"], 15, True, RED if x["sev"] in ("Critical", "High") else MUT)
    tb(sl, 10.1, y + 0.07, 2.5, 0.5, "Needs Windows retest" if x["id"] == "DEF-03" else "Fixed, retested", 14, False, RED if x["id"] == "DEF-03" else GRN)

# 12 metrics
sl = slide(12, "Quality metrics (all from real runs)")
mets = [("94.1% to 100%", "test pass rate, first vs final"), ("100%", "requirements test coverage"), ("8.2", "product defects per KLOC (7 in 850 lines)"), ("85.7%", "defects verified fixed by retest (6 of 7)"),
        (f"{BEFORE['meta']['elapsed_seconds']} s", "analysis of 94 mutants"), ("1 of 7", "fixes that caused a new defect")]
for i, (a, b) in enumerate(mets):
    card(sl, 0.7 + (i % 3) * 4.1, 1.5 + (i // 3) * 2.6, 3.8, 2.3, a, b)
tb(sl, 0.7, 6.7, 12, 0.5, "Not reported: defect removal efficiency, usability scores, dashboard response time (no real data).", 13, False, MUT)

# 13 limits
sl = slide(13, "Limitations and future work")
tb(sl, 0.8, 1.4, 5.6, 0.5, "Limitations", 22, True, RED)
bullets_box(sl, 0.8, 2.0, 5.6, ["Equivalent mutants are not detected", "Whole suite runs for every mutant", "Python + pytest only", "Windows retest of DEF-03 pending", "No usability study with real users"], 16, 0.7)
tb(sl, 7.0, 1.4, 5.6, 0.5, "Next steps", 22, True, GRN)
bullets_box(sl, 7.0, 2.0, 5.6, ["Run only tests that cover the mutated line", "Cache results between runs", "Skip string and logging mutants", "Compare two reports", "PR comment with the score in GitHub Actions"], 16, 0.7)

# 14 team
sl = slide(14, "Team contributions and questions")
for i, (n, t) in enumerate([("Masood Ahmed", "runner, scoring, cli\ndefect log, metrics"), ("Zunair Ali", "mutation engine\n(AST, six operators)"), ("Deepa Kumari", "dashboard and report\nSQA plan, presentation")]):
    rect(sl, 0.9 + i * 4.0, 1.7, 3.7, 2.6, LIGHT, RGBColor(0xE3, 0xE6, 0xEB), MSO_SHAPE.ROUNDED_RECTANGLE)
    tb(sl, 0.9 + i * 4.0, 1.9, 3.7, 0.6, n, 22, True, NAV, PP_ALIGN.CENTER)
    tb(sl, 0.9 + i * 4.0, 2.7, 3.7, 1.4, t.split("\n"), 16, False, MUT, PP_ALIGN.CENTER)
tb(sl, 0.9, 4.9, 11.5, 0.8, "All three: SRS, design, test plan and cases, acceptance scenarios, retesting, final report", 17, False, INK, PP_ALIGN.CENTER)
tb(sl, 0.9, 5.8, 11.5, 0.9, "Thank you. Questions?", 34, True, BLU, PP_ALIGN.CENTER)

prs.save(str(OUT / "D9_Presentation.pptx"))
print("saved")
