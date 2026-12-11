from pathlib import Path

import pytest

from stuck_candidates.config import load_config
from stuck_candidates.loader import ExportError, RawRecord, load_csv


HEADER = "Candidate Name,Email,Job Title,Status,Status Date,Hiring Manager"


@pytest.fixture
def read_export(tmp_path):
    def read(contents):
        path = tmp_path / "export.csv"
        path.write_bytes(contents)
        return load_csv(path, load_config())
    return read


def test_reference_sample_is_complete():
    data = load_csv("data/sample_export.csv", load_config())
    assert [row.line for row in data.records] == list(range(2, 49))
    assert data.records[0].values["candidate_name"] == "Kai Lopez"
    assert not data.warnings


def test_aliases_extra_fields_optional_fields_and_multiline_source():
    data = load_csv(Path("tests/fixtures/reordered.csv"), load_config())
    assert [record.line for record in data.records] == [2, 4]
    first = data.records[0]
    assert first.values == dict(candidate_name="Lee\nSmith", status=" Unknown ",
                                email="lee@example.com", job_title="Plumber", status_date="yesterday",
                                hiring_manager="", assessment_score="")
    assert first.extras == {"Source": "Referral"}
    assert any("Unassigned" in warning for warning in data.warnings)
    assert any("Source" in note for note in data.notes)


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-8", "cp1252"])
def test_encoding(read_export, encoding):
    data = read_export((HEADER + "\nRenée,,,,,").encode(encoding))
    fallback_notes = [note for note in data.notes if "Windows-1252" in note]
    assert len(fallback_notes) == (1 if encoding == "cp1252" else 0)
    assert data.encoding == encoding
    assert data.records[0].values["candidate_name"] == "Renée"


@pytest.mark.parametrize("contents", [b"", HEADER.encode(), b"\xef\xbb\xbf"])
def test_empty(read_export, contents):
    data = read_export(contents)
    assert not data.records
    assert "No candidates found." in data.notes


def test_missing_required_column(read_export):
    with pytest.raises(ExportError) as error:
        read_export(b"Candidate Name,Email,Job Title,Status\n")
    assert "Status Date" in str(error.value)
    assert "Columns found: Candidate Name, Email" in str(error.value)


@pytest.mark.parametrize(("contents", "message"), [
    (HEADER + ",Applicant Name", "repeats"),
    (HEADER + ",Extra,Extra", "repeats"),
    (HEADER + '\n"unfinished', "quotation marks"),
    (HEADER + "\na,b,c,d,e,f,g", "Line 2"),
])
def test_invalid_structure(read_export, contents, message):
    with pytest.raises(ExportError, match=message):
        read_export(contents.encode())


def test_short_and_blank_rows_counted(read_export):
    data = read_export((HEADER + "\nLee\n\n").encode())
    assert [r.line for r in data.records] == [2, 3]
    assert data.records[0].values["hiring_manager"] == ""
    assert len(data.warnings) == 2


def test_unreadable_text(read_export):
    with pytest.raises(ExportError, match="Save it as CSV UTF-8"):
        read_export(b"\x81")


def test_missing_file(tmp_path):
    with pytest.raises(ExportError, match="Check its location"):
        load_csv(tmp_path / "absent.csv", load_config())


def test_source_owns_its_original_cells():
    values = {"candidate_name": "Lee"}
    extras = {"Source": "Referral"}
    record = RawRecord(2, values, extras)
    values.clear()
    extras.clear()
    assert record.values == {"candidate_name": "Lee"}
    assert record.extras == {"Source": "Referral"}
