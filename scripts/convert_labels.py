"""Convert a reviewed CSV to JSONL on stdout."""

import csv
import json
import sys

from jdextractor.config import MISSING
from jdextractor.guard import exact_span_in_source
from jdextractor.ticket import JDOutput, RunRecord


def convert(row):
    skills = [s.strip() for s in row["skills"].split("|") if s.strip()]
    data = JDOutput(
        skills=skills,
        experience=row["experience"] or MISSING,
        education=row["education"] or MISSING,
    )
    record = RunRecord(data=data, route=row["route"])
    for span in skills + [
        s
        for v in (data.experience, data.education)
        if v != MISSING
        for s in v.split("; ")
    ]:
        if not exact_span_in_source(span, row["jd"]):
            raise ValueError(f"Unmatched label in {row['name']}")
    return {
        "name": row["name"],
        "jd": row["jd"],
        "route": record.route,
        "expected": data.model_dump(),
    }


if __name__ == "__main__":
    with open(sys.argv[1], newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            print(json.dumps(convert(row)))
