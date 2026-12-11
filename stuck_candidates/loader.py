"""Load CSV records without changing candidate values."""
import codecs
import csv
import io
from dataclasses import dataclass, field
from pathlib import Path

from .config import match_key


class ExportError(ValueError):
    """A problem that prevents reliable reading of the export."""


@dataclass
class RawRecord:
    line: int
    values: dict[str, str]
    extras: dict[str, str]
    cell_count: int | None = None


@dataclass
class Export:
    encoding: str
    records: list[RawRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def decode_file(path):
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise ExportError(f'Couldn’t open "{path}". Check its location and try again.') from exc
    encodings = ("utf-8-sig",) if data.startswith(codecs.BOM_UTF8) else ("utf-8", "cp1252")
    for encoding in encodings:
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise ExportError("Couldn’t read the text in this export. Save it as CSV UTF-8 and try again.")


def match_columns(headers, config, result):
    aliases = config["column_aliases"]
    lookup = {match_key(alias): field for field, options in aliases.items() for alias in options}
    fields = []
    seen = set()
    for header in headers:
        key = match_key(header)
        field = lookup.get(key)
        if not key or key in seen or (field is not None and field in fields):
            raise ExportError(f'Check the column headings. Each needs a distinct name. '
                              f'The heading "{header}" is empty or repeats another column.')
        seen.add(key)
        fields.append(field)
        if field is None:
            result.notes.append(f'Ignored column: "{header}". Its values were kept for reference.')
        elif header != aliases[field][0]:
            result.notes.append(f'Used "{header}" as the "{aliases[field][0]}" column.')
    missing = [aliases[name][0] for name in config["required_columns"] if name not in fields]
    if missing:
        raise ExportError(f'Couldn’t find required columns: {", ".join(sorted(missing))}. '
                          f'Columns found: {", ".join(headers)}. Check the report you exported.')
    if "hiring_manager" not in fields:
        result.warnings.append("The Hiring Manager column is missing. All follow-ups will go "
                               "to the office manager’s Unassigned list.")
    return fields


def load_csv(path, config):
    text, encoding = decode_file(path)
    result = Export(encoding)
    if encoding == "cp1252":
        result.notes.append("This export was read using Windows-1252 text encoding.")
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        headers = next(reader, None)
        if headers is not None:
            fields = match_columns(headers, config, result)
            while True:
                line = reader.line_num + 1
                cells = next(reader, None)
                if cells is None:
                    break
                cell_count = len(cells)
                if cell_count > len(headers):
                    raise ExportError(f'Line {line} has more entries than column headings. '
                                      'Check the commas on this line and export again.')
                if len(cells) < len(headers):
                    result.warnings.append(f'Line {line} ends early. Missing entries were left blank.')
                    cells.extend([""] * (len(headers) - len(cells)))
                values = dict.fromkeys(config["column_aliases"], "")
                extras = {}
                for heading, field_name, value in zip(headers, fields, cells):
                    if field_name is None:
                        extras[heading] = value
                    else:
                        values[field_name] = value
                result.records.append(RawRecord(line, values, extras, cell_count))
    except csv.Error as exc:
        raise ExportError(f'Couldn’t read the entry near line {reader.line_num}. '
                          'Check the quotation marks and export the report again.') from exc
    if not result.records:
        result.notes.append("No candidates found.")
    return result
