"""Shared helpers for building the Word deliverables (python-docx)."""
import ast
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
SCR = EV / "screens"
DIA = ROOT / "docs" / "diagrams"
OUT = Path("/home/claude/outputs")

NAVY = RGBColor(0x1F, 0x2F, 0x55)
GREY = RGBColor(0x55, 0x5B, 0x66)
HEAD_FILL = "1F2F55"
ALT_FILL = "F3F5FA"

MEMBERS = [("Masood Ahmed (Team Lead)", "053-24-0011"), ("Zunair Ali", "053-24-0027"), ("Deepa Kumari", "053-24-0032")]


def load(path):
    return json.loads(Path(path).read_text())


# ---------------------------------------------------------------- data
TC = {t["id"]: t for t in load(EV / "tc_final.json")}
RUN_DATE = (EV / "final_run_date.txt").read_text().strip()
BEFORE = load(ROOT / "reports/sample_before/results.json")
AFTER = load(ROOT / "reports/sample_after/results.json")
SELF_B = load(ROOT / "reports/self_before/results.json")
SELF_A = load(ROOT / "reports/self_after/results.json")
COV = load(EV / "tool_coverage.json")


def tc_details():
    """Pre / Input / Expected text for every test case, read from the test docstrings."""
    hdr = re.compile(r"^\s*(TC-[A-Z]\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*$", re.M)
    out = {}
    for f in sorted((ROOT / "tests").rglob("test_*.py")):
        for n in ast.walk(ast.parse(f.read_text())):
            if isinstance(n, ast.FunctionDef):
                d = ast.get_docstring(n) or ""
                m = hdr.search(d)
                if not m:
                    continue
                def field(name):
                    r = re.search(rf"^{name}:\s*(.+?)(?=^\w+:|\Z)", d, re.M | re.S)
                    return " ".join(r.group(1).split()) if r else ""
                out[m.group(1)] = {"id": m.group(1), "req": m.group(2), "technique": m.group(3), "title": m.group(4),
                                   "pre": field("Pre"), "input": field("Input"), "expected": field("Expected"),
                                   "file": str(f.relative_to(ROOT)), "func": n.name}
    return out


DET = tc_details()
LEVEL = {"U": "Unit", "I": "Integration", "S": "System", "A": "Acceptance (UAT)"}


def level(tc_id):
    return LEVEL[tc_id[3]]


# ---------------------------------------------------------------- docx helpers
def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); m.append(e)
    tblPr.append(m)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); trPr.append(e)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:cantSplit"); e.set(qn("w:val"), "true"); trPr.append(e)


def add_field(run, instr):
    for t, txt in (("begin", None), (None, instr), ("end", None)):
        if t:
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); run._r.append(f)
        else:
            i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = txt; run._r.append(i)


def new_doc(header_text):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2.2); s.top_margin = Cm(2.2); s.bottom_margin = Cm(2.0)
    st = d.styles
    st["Normal"].font.name = "Calibri"; st["Normal"].font.size = Pt(11)
    st["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st["Normal"].paragraph_format.space_after = Pt(6); st["Normal"].paragraph_format.line_spacing = 1.12
    for name, size, before, after in (("Heading 1", 17, 18, 6), ("Heading 2", 13.5, 12, 4), ("Heading 3", 11.5, 8, 3)):
        h = st[name]; h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True; h.font.color.rgb = NAVY
        h._element.rPr.rFonts.set(qn("w:ascii"), "Calibri"); h._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        h.paragraph_format.space_before = Pt(before); h.paragraph_format.space_after = Pt(after)
        h.paragraph_format.keep_with_next = True
    for n in ("List Bullet", "List Number"):
        st[n].font.name = "Calibri"; st[n].font.size = Pt(11); st[n].paragraph_format.space_after = Pt(3)
    # header / footer
    s.different_first_page_header_footer = True
    hp = s.header.paragraphs[0]; hp.text = header_text
    for r in hp.runs:
        r.font.size = Pt(9); r.font.color.rgb = GREY
    fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Page "); r.font.size = Pt(9); r.font.color.rgb = GREY
    r2 = fp.add_run(); r2.font.size = Pt(9); r2.font.color.rgb = GREY; add_field(r2, "PAGE")
    return d


def cover(d, doc_title, deliverable):
    def line(text, size, bold=False, color=None, after=4, align=WD_ALIGN_PARAGRAPH.CENTER):
        p = d.add_paragraph(); p.alignment = align
        r = p.add_run(text); r.font.size = Pt(size); r.bold = bold
        if color: r.font.color.rgb = color
        p.paragraph_format.space_after = Pt(after)
        return p
    line("Sukkur Institute of Business Administration University", 15, True, NAVY, 2)
    line("Department of Computer Science", 12, False, GREY, 2)
    line("Software Quality Engineering", 12, False, GREY, 2)
    line("BS-V (Software Engineering) Fall 2026", 12, False, GREY, 2)
    line("Instructor: Sir Khursheed Ali", 12, False, GREY, 60)
    line(deliverable, 12, True, GREY, 6)
    line(doc_title, 26, True, NAVY, 6)
    line("Project: Mutation Testing Quality Analyzer", 14, False, None, 70)
    line("Group Members", 12, True, NAVY, 4)
    t = d.add_table(rows=1, cols=3); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = "Table Grid"
    for i, h in enumerate(("Name", "CMS ID", "Role")):
        c = t.rows[0].cells[i]; c.text = ""; shade(c, HEAD_FILL)
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.color.rgb = RGBColor(255, 255, 255); r.font.size = Pt(10.5)
    roles = ["Team Lead, test execution module", "Mutation generation module", "Reporting dashboard"]
    for (n, cid), role in zip(MEMBERS, roles):
        cells = t.add_row().cells
        for c, v in zip(cells, (n, cid, role)):
            c.text = ""; c.paragraphs[0].add_run(v).font.size = Pt(10.5)
    for row in t.rows:
        for c, w in zip(row.cells, (6.0, 3.4, 6.4)):
            c.width = Cm(w)
    fix_widths(t, (6.0, 3.4, 6.4))
    set_cell_margins(t, 60, 60, 90, 90)
    line("", 10, after=30)
    line("Date: 22 November 2026", 11, False, GREY, 2)
    d.add_page_break()


def h1(d, t): return d.add_heading(t, 1)
def h2(d, t): return d.add_heading(t, 2)
def h3(d, t): return d.add_heading(t, 3)


def p(d, text, bold=False, italic=False, size=None, after=None, align=None):
    para = d.add_paragraph()
    _runs(para, text, bold, italic, size)
    if after is not None: para.paragraph_format.space_after = Pt(after)
    if align: para.alignment = align
    return para


def _runs(para, text, bold=False, italic=False, size=None):
    """Supports **bold** inside text."""
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if not part: continue
        r = para.add_run(part); r.bold = bold or (i % 2 == 1); r.italic = italic
        if size: r.font.size = Pt(size)


def bullets(d, items, style="List Bullet"):
    for it in items:
        para = d.add_paragraph(style=style); _runs(para, it)


def numbered(d, items):
    # restart numbering by using manual numbers (avoids list-continuation problems)
    for i, it in enumerate(items, 1):
        para = d.add_paragraph(); para.paragraph_format.left_indent = Cm(0.9); para.paragraph_format.first_line_indent = Cm(-0.6)
        para.paragraph_format.space_after = Pt(3)
        _runs(para, f"{i}.  {it}")


def code(d, text, size=9):
    for ln in text.strip("\n").split("\n"):
        para = d.add_paragraph(); para.paragraph_format.space_after = Pt(0); para.paragraph_format.left_indent = Cm(0.4)
        r = para.add_run(ln if ln else " "); r.font.name = "Consolas"; r.font.size = Pt(size)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        pPr = para._p.get_or_add_pPr(); shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "F1F3F6"); pPr.append(shd)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def fix_widths(t, widths):
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)


def table(d, headers, rows, widths, size=9.5, status_col=None, bold_first=False, zebra=True):
    t = d.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0]; repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]; c.text = ""; shade(c, HEAD_FILL); c.width = Cm(widths[i])
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
    for ri, row in enumerate(rows):
        r = t.add_row(); no_split(r)
        for i, v in enumerate(row):
            c = r.cells[i]; c.width = Cm(widths[i]); c.text = ""
            para = c.paragraphs[0]; para.paragraph_format.space_after = Pt(0); para.paragraph_format.line_spacing = 1.0
            lines = str(v).split("\n")
            for li, ln in enumerate(lines):
                if li: para = c.add_paragraph(); para.paragraph_format.space_after = Pt(0); para.paragraph_format.line_spacing = 1.0
                _runs(para, ln, bold=(bold_first and i == 0), size=size)
            if zebra and ri % 2 == 1: shade(c, ALT_FILL)
            if status_col is not None and i == status_col:
                col = {"Passed": "1A7F4B", "Failed": "C23B3B", "Fixed": "1A7F4B", "Open": "C23B3B"}.get(str(v).split()[0] if str(v) else "")
                if col:
                    for rr in para.runs: rr.font.color.rgb = RGBColor.from_string(col); rr.bold = True
    fix_widths(t, widths)
    set_cell_margins(t)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(d, path, width_cm, caption):
    para = d.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.keep_with_next = True
    para.paragraph_format.space_after = Pt(2)
    para.add_run().add_picture(str(path), width=Cm(width_cm))
    cp = d.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run(caption); r.italic = True; r.font.size = Pt(9.5); r.font.color.rgb = GREY
    cp.paragraph_format.space_after = Pt(10)


def landscape(d):
    s = d.add_section(WD_SECTION.NEW_PAGE)
    s.orientation = WD_ORIENT.LANDSCAPE; s.page_width, s.page_height = Cm(29.7), Cm(21.0)
    s.left_margin = s.right_margin = Cm(1.6); s.top_margin = Cm(2.0); s.bottom_margin = Cm(1.8)
    s.different_first_page_header_footer = False
    return s


def portrait(d):
    s = d.add_section(WD_SECTION.NEW_PAGE)
    s.orientation = WD_ORIENT.PORTRAIT; s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2.2); s.top_margin = Cm(2.2); s.bottom_margin = Cm(2.0)
    s.different_first_page_header_footer = False
    return s


def page_break(d):
    d.add_page_break()


def save(d, name):
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    d.save(path)
    return path


# ---------------------------------------------------------------- requirements (single source)
FR = [
    ("FR-01", "The user shall start an analysis from the command line by giving a project folder, one or more source paths and one or more test paths. A second command shall list the mutants without running any tests.", "High",
     "run --project P --source S --tests T finishes and writes the report; list prints one line per mutant and a total."),
    ("FR-02", "The system shall parse Python source with the ast module and generate mutants. A file that cannot be parsed shall be skipped and reported, and the run shall continue with the other files.", "High",
     "A folder with one valid and one broken file gives mutants for the valid file and lists the broken file as skipped."),
    ("FR-03", "The system shall support six mutation operators (AOR, ROR, LOR, CNO, RVR, CRP) and let the user choose a subset.", "High",
     "Each operator produces exactly its defined replacements. An unknown operator name is rejected with a message."),
    ("FR-04", "Each mutant shall contain exactly one change, be unique, compile, and record file, line, enclosing function, operator and a description.", "High",
     "Every generated mutant compiles, differs from the original in one line, and has all fields filled."),
    ("FR-05", "The system shall not mutate docstrings or the text parts of f-strings, and shall skip lines marked '# pragma: no mutate'.", "Medium",
     "No mutant is created for a docstring, an f-string text part or a marked line."),
    ("FR-06", "The system shall run the original test suite first and stop with a clear message if it fails, times out or collects no tests.", "High",
     "A failing or empty suite raises an input error and no mutants are executed."),
    ("FR-07", "The system shall run the tests against each mutant inside a private copy of the project so that the user's files are never changed.", "High",
     "File hashes of the project are identical before and after a run and no temporary folders remain."),
    ("FR-08", "The system shall classify every mutant as killed, survived, timeout or error.", "High",
     "pytest exit code 1 gives killed, 0 gives survived, a timeout gives timeout, anything else gives error."),
    ("FR-09", "The system shall stop a mutant run that takes longer than a limit derived from the baseline run time.", "High",
     "A mutant that creates an infinite loop is classified as timeout and the run still finishes."),
    ("FR-10", "The system shall calculate the mutation score = killed / (killed + survived + timeout) x 100, overall and per file, operator and function. Errors are not valid mutants.", "High",
     "Scores match hand calculation, including the cases of zero valid mutants (0.0) and all mutants killed (100.0)."),
    ("FR-11", "The system shall identify surviving mutants with an improvement hint, the weakest functions, and the tests that killed no mutant.", "High",
     "A weak suite shows named survivors with hints; a test that kills nothing is listed."),
    ("FR-12", "The system shall produce a self-contained HTML dashboard with summary cards, charts and a table of all mutants.", "High",
     "The page opens from disk with no network access and no script errors; cards match results.json."),
    ("FR-13", "The dashboard shall let the user filter by status, operator, file and text, and show the code change for each mutant.", "Medium",
     "Filters change the visible rows to the expected count; clicking a row shows the removed and added line."),
    ("FR-14", "The system shall also write results.json (all data) and summary.txt (readable summary).", "Medium",
     "Both files exist and contain the agreed fields."),
    ("FR-15", "When the coverage package is installed, the system shall report line and branch coverage next to the mutation score.", "Medium",
     "Coverage percent is shown in the summary and on the dashboard."),
    ("FR-16", "The system shall provide options for number of workers, a reproducible random sample of mutants, a fast mode, and a --fail-under threshold.", "Medium",
     "Same seed gives the same sample; --fail-under returns exit code 3 when the score is below the threshold."),
    ("FR-17", "The system shall report invalid input with a readable message and a non-zero exit code (2 for input errors, 3 for a missed threshold).", "High",
     "A wrong path gives exit code 2 and an 'error:' message without a Python traceback."),
]
NFR = [
    ("NFR-01", "Usability", "One command produces the full report. The dashboard works offline and stays usable at phone width (375 px) without sideways scrolling.", "Dashboard opens from disk without network requests; page width at 375 px viewport is 400 px or less."),
    ("NFR-02", "Reliability", "The same input gives the same mutants in the same order. The user's files are never changed and temporary folders are removed after every run.", "Two generations give identical (id, line, description) lists; file hashes unchanged; no mtqa_ folders left."),
    ("NFR-03", "Performance", "The bundled sample project (94 mutants, 20 tests) is analysed in under 60 seconds with 2 workers. Generating mutants for a file of about 1,800 lines takes under 30 seconds.", "Measured wall time of the CLI run and of generate_mutants."),
    ("NFR-04", "Security", "Code, mutant text and test names shown in the dashboard are displayed as plain text. Text inside the analysed code cannot run scripts in the report or break the embedded data block.", "A source string containing an img tag with onerror and a closing script tag does not execute and does not add elements."),
    ("NFR-05", "Portability", "The tool needs only the Python standard library and pytest. Coverage is optional.", "All imports in the package are standard library, except the optional coverage package."),
]
USER_STORIES = [
    ("US-1", "Developer", "I want to run one command on my project and see my mutation score", "so I know whether my tests really catch bugs.", "FR-01, FR-10, FR-12"),
    ("US-2", "Developer", "I want a list of surviving mutants with the exact changed line and a hint", "so I know which test to write next.", "FR-11, FR-13"),
    ("US-3", "QA / Test Engineer", "I want to see which tests never kill a mutant and which functions are weakest", "so I can find gaps that coverage hides.", "FR-11, FR-15"),
    ("US-4", "Student / Educator", "I want to see what each mutant changed and which operator made it", "so I can learn and teach mutation testing.", "FR-03, FR-04, FR-13"),
    ("US-5", "Project Manager / Team Lead", "I want a pass/fail threshold on the mutation score", "so a weak test suite blocks a release.", "FR-16, FR-17"),
    ("US-6", "Developer", "I want the tool to refuse to run when my normal tests already fail", "so I do not trust a meaningless score.", "FR-06"),
]


def req_to_tcs():
    m = {r[0]: [] for r in FR}
    m.update({r[0]: [] for r in NFR})
    for tid, t in sorted(TC.items()):
        for rq in re.split(r"[,\s]+", t["req"]):
            if rq in m:
                m[rq].append(tid)
    return m


# ---------------------------------------------------------------- defects (single source)
DEFECTS = [
    dict(id="DEF-01", title="No source files found when the project sits under a folder named 'tests'",
         found="TC-U21 (unit run 1)", sev="Medium", pri="Medium", status="Fixed and retested",
         steps="1. Create <tmp>/tests/myproj/lib/a.py.\n2. Call find_source_files([<tmp>/tests/myproj/lib]).\n3. Result is an empty list, so the analysis stops with 'No Python source files found'.",
         cause="The filter looked for the word 'tests' in every part of the absolute path, not only below the folder the user gave.",
         fix="mutators.find_source_files now checks only the path parts below the given folder.",
         retest="TC-U21 passed in the next run (unit and integration: 66 passed, 0 failed)."),
    dict(id="DEF-02", title="Coverage not reported when the source is a single .py file",
         found="TC-I12 (integration run 1)", sev="Low", pri="Medium", status="Fixed and retested",
         steps="1. Run analyze(root, ['calc.py'], ['tests'], with_coverage=True).\n2. summary['coverage_percent'] is None.\n(Reproduced by hand: coverage run --source=calc.py prints 'Module calc.py was never imported' and collects no data.)",
         cause="coverage's --source option accepts folders and packages, not file paths.",
         fix="runner._try_coverage uses --source for folders and --include for single files.",
         retest="TC-I12 passed in the next run (66 passed, 0 failed)."),
    dict(id="DEF-03", title="Timeout handling uses POSIX-only calls (os.killpg, signal.SIGKILL) and would fail on Windows",
         found="Code review of runner.py against the code checklist (not found by a test)", sev="High", pri="High", status="Fixed, Windows retest pending",
         steps="Found by reading the code, not by running it on Windows (no Windows machine was used for the test run).\nExpected failure on Windows: a mutant that hangs reaches the timeout branch and raises AttributeError because os.killpg does not exist there.",
         cause="The first version of run_pytest killed the process group with os.killpg(proc.pid, signal.SIGKILL) and always passed start_new_session=True.",
         fix="Added runner._kill_tree: taskkill /F /T on Windows, killpg on Linux and macOS; start_new_session is only used on POSIX.",
         retest="TC-U27 and TC-I07 (hanging test and hanging mutant) pass on Linux after the change. A run on a Windows machine is still needed to close this defect."),
    dict(id="DEF-04", title="Mutant generation is far too slow on large files (quadratic)",
         found="TC-S11 (system run 1)", sev="High", pri="High", status="Fixed and retested",
         steps="1. Build a source file of 1,874 lines (375 small functions).\n2. Call generate_mutants on it.\n3. It took 552.2 s; the requirement NFR-03 allows 30 s.",
         cause="For every mutant the code re-parsed the whole file, rebuilt the parent map and unparsed the whole tree again. Profiling a smaller file showed most time in ast.walk, iter_child_nodes and _parent_map.",
         fix="The tree is parsed once. Each change is applied in place, only the affected top-level statement is unparsed, and the change is undone afterwards. Mutants store a small patch instead of a full copy of the source.",
         retest="TC-S11 passed: " + TC["TC-S11"]["notes"][0] + "."),
    dict(id="DEF-05", title="Dashboard scrolls sideways on a phone-sized screen",
         found="TC-S09 (system run 1)", sev="Low", pri="Medium", status="Fixed and retested",
         steps="1. Open report.html in a 375 px wide viewport.\n2. document.scrollWidth is 553 px, so the page scrolls sideways.",
         cause="Wide tables and a fixed minimum grid column width pushed the page wider than the screen.",
         fix="Tables are wrapped in a horizontally scrollable container, grid columns use min(340px, 100%), long code wraps.",
         retest="TC-S09 passed in the next run."),
    dict(id="DEF-06", title="Crash on any file that starts with a module docstring (regression caused by the DEF-04 fix)",
         found="System suite fixture, when the CLI was run on sample_project (no unit test covered it)", sev="Critical", pri="High", status="Fixed and retested",
         steps="1. Run: python -m mutation_analyzer run --project sample_project --source shop --tests tests.\n2. RuntimeError: internal error: cannot locate statement in unparsed source.",
         cause="ast.unparse writes a module docstring with triple quotes when it is part of the module, but with single quotes when the statement is unparsed alone, so the text could not be located.",
         fix="The module docstring statement is skipped when locating statements (it is never mutated). Two regression tests were added: TC-U29 (module docstring) and TC-U30 (identical statements are patched at the right place).",
         retest="Full suite passed after the fix (85 passed), and again at the final run (94 passed)."),
    dict(id="DEF-07", title="Dashboard test read the card label in upper case and failed with KeyError",
         found="TC-S02 (system run 1)", sev="Low", pri="Low", status="Fixed and retested",
         steps="1. Run TC-S02.\n2. KeyError: 'Mutation score'. The page itself was correct.",
         cause="The test used inner_text(), which returns the text after CSS text-transform (MUTATION SCORE). Defect in the test script, not in the product.",
         fix="The test now uses text_content().",
         retest="TC-S02 passed in the next run."),
    dict(id="DEF-08", title="Changed line unreadable for long statements (a whole 400+ character dictionary shown as the diff)",
         found="Exploratory: the tool was run on its own scoring.py (self-analysis), no test case existed", sev="Medium", pri="Medium", status="Fixed and retested",
         steps="1. Run the analyzer on mutation_analyzer/scoring.py.\n2. For mutants inside the HINTS dictionary the report shows the full dictionary as both the original and the mutated line.",
         cause="The mutant description used the complete unparsed statement, and ast.unparse writes a dictionary on one line.",
         fix="mutators._shorten keeps only the changed part with about 30 characters of context on each side, marked with '...'. Test TC-U31 added.",
         retest="TC-U31 passed; the second self-analysis report shows short diffs."),
]
