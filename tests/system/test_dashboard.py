import json
import pytest


def open_report(page, out):
    page.goto((out / "report.html").as_uri())
    page.wait_for_selector("#rows tr.row")


def test_dashboard_loads_offline_without_errors(page, before, ev):
    """TC-S01 | FR-12 | Positive | Dashboard opens from disk with no script errors and no network calls
    Pre: report generated for the sample project
    Input: open report.html in Chromium
    Expected: no page errors, no requests except the file itself
    """
    open_report(page, before["out"])
    external = [u for u in page.requests if not u.startswith("file:")]
    ev(f"errors={page.errors}, external requests={external}")
    assert page.errors == [] and external == []


def test_dashboard_cards_match_json(page, before, ev):
    """TC-S02 | FR-12 | Positive | Summary cards show the same numbers as results.json
    Pre: report and JSON from the same run
    Input: read cards on the page and the JSON file
    Expected: mutation score, total, killed and survived are identical
    """
    open_report(page, before["out"])
    data = json.loads((before["out"] / "results.json").read_text())["summary"]["overall"]
    cards = {c.query_selector(".l").text_content(): c.query_selector(".n").text_content()
             for c in page.query_selector_all("#cards .card")}
    ev(f"cards on page: {cards}")
    assert cards["Mutation score"] == f"{data['score']}%"
    assert cards["Total mutants"] == str(data["total"])
    assert cards["Killed"] == str(data["killed"]) and cards["Survived"] == str(data["survived"])


def test_dashboard_charts_drawn(page, before, ev):
    """TC-S03 | FR-12 | Positive | Charts and tables are rendered
    Pre: report opened
    Input: inspect page
    Expected: donut svg, one bar per source file, one bar per operator, weak function table
    """
    open_report(page, before["out"])
    files = len(json.loads((before["out"] / "results.json").read_text())["summary"]["by_file"])
    ev(f"svg paths={len(page.query_selector_all('#donut path'))}, file bars={len(page.query_selector_all('#byfile .bar'))}, "
       f"operator bars={len(page.query_selector_all('#byop .bar'))}")
    assert page.query_selector("#donut svg")
    assert len(page.query_selector_all("#byfile .bar")) == files
    assert len(page.query_selector_all("#byop .bar")) == 6
    assert page.query_selector("#weakfn table")


@pytest.mark.parametrize("status", ["killed", "survived"])
def test_dashboard_status_filter(page, before, status, ev):
    """TC-S04 | FR-13 | EP | Status filter shows only the selected status
    Pre: report opened
    Input: choose killed, then survived in the status dropdown
    Expected: row count equals the count in results.json and every visible pill has that status
    """
    open_report(page, before["out"])
    data = json.loads((before["out"] / "results.json").read_text())["summary"]["overall"]
    page.select_option("#fstatus", status)
    pills = page.eval_on_selector_all("#rows tr.row .pill", "els => els.map(e => e.textContent)")
    ev(f"{status}: {len(pills)} rows shown (JSON says {data[status]})")
    assert len(pills) == data[status] and set(pills) == {status}


def test_dashboard_search_and_operator_filter(page, before, ev):
    """TC-S05 | FR-13 | Positive | Operator filter and text search combine
    Pre: report opened
    Input: operator ROR and search text "discount_rate"
    Expected: only ROR rows for discount_rate remain; a nonsense search shows zero rows
    """
    open_report(page, before["out"])
    page.select_option("#fop", "ROR")
    page.fill("#fq", "discount_rate")
    rows = page.eval_on_selector_all("#rows tr.row", "els => els.map(e => e.innerText)")
    ev(f"{len(rows)} rows after filters")
    assert rows and all("ROR" in r and "discount_rate" in r for r in rows)
    page.fill("#fq", "zzzzzz-no-match")
    assert page.query_selector_all("#rows tr.row") == []


def test_dashboard_row_expands_with_diff(page, before, ev):
    """TC-S06 | FR-13 | Positive | Clicking a mutant row shows the code change and a suggestion
    Pre: report opened, survived filter on
    Input: click the first surviving mutant
    Expected: detail row becomes visible with a removed line, an added line and a suggestion
    """
    open_report(page, before["out"])
    page.select_option("#fstatus", "survived")
    page.click("#rows tr.row")
    det = page.query_selector("#rows tr.det:not([style*='none'])")
    ev(det.inner_text().replace("\n", " | ")[:160])
    assert det and page.query_selector("#rows tr.det .del") and page.query_selector("#rows tr.det .add")
    assert "Suggestion" in det.inner_text()


def test_dashboard_escapes_hostile_code(page, make_project, tmp_path, ev):
    """TC-S07 | NFR-04 | Negative | Code containing HTML or script text is shown as text, never executed
    Pre: source with an img tag that would set window.__pwned
    Input: build report and open it
    Expected: window.__pwned stays undefined, no img element is created in the table, the text is visible
    """
    from mutation_analyzer.runner import analyze
    from mutation_analyzer.report import write_reports
    root = make_project({
        "m.py": "def f():\n    return '<img src=x onerror=\"window.__pwned=1\">'\n",
        "tests/test_m.py": "from m import f\n\ndef test_f():\n    assert f()\n",
    })
    write_reports(analyze(root, ["m.py"], ["tests"], with_coverage=False), tmp_path / "x")
    page.goto((tmp_path / "x" / "report.html").as_uri())
    page.wait_for_selector("#rows tr.row")
    page.wait_for_timeout(300)
    pwned = page.evaluate("window.__pwned")
    imgs = page.query_selector_all("#rows img")
    ev(f"__pwned={pwned}, img elements in table={len(imgs)}")
    assert pwned is None and imgs == []


def test_dashboard_empty_states(page, make_project, tmp_path, ev):
    """TC-S08 | FR-12 | BVA | A perfect suite shows friendly empty states instead of blank tables
    Pre: project whose tests kill every mutant
    Input: open report
    Expected: weak-function box says every function has 100%, score card says 100%
    """
    from helpers import TINY_SRC, STRONG_TESTS
    from mutation_analyzer.runner import analyze
    from mutation_analyzer.report import write_reports
    root = make_project({"calc.py": TINY_SRC, "tests/test_calc.py": STRONG_TESTS})
    write_reports(analyze(root, ["calc.py"], ["tests"], with_coverage=False), tmp_path / "y")
    page.goto((tmp_path / "y" / "report.html").as_uri())
    page.wait_for_selector("#rows tr.row")
    txt = page.inner_text("#weakfn")
    ev(txt)
    assert "100%" in txt and "100%" in page.inner_text("#cards") and page.errors == []


def test_dashboard_mobile_width(page, before, ev):
    """TC-S09 | NFR-01 | BVA | Dashboard is usable on a narrow screen
    Pre: report opened at 375 px width
    Input: resize viewport
    Expected: no horizontal page scroll caused by the layout
    """
    page.set_viewport_size({"width": 375, "height": 800})
    open_report(page, before["out"])
    sw = page.evaluate("document.documentElement.scrollWidth")
    ev(f"scrollWidth={sw} at viewport 375")
    assert sw <= 400
