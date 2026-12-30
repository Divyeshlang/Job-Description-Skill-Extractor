import argparse
import json
from pathlib import Path
from statistics import mean

from jdextractor.pipeline import configured


def cases():
    return [
        json.loads(row)
        for row in (Path(__file__).resolve().parents[1] / "data/golden_data.jsonl")
        .read_text(encoding="utf8")
        .splitlines()
    ]


def evaluate(repeats=2):
    app = configured()
    scores = []
    stable = []
    for case in cases():
        outputs = []
        for _ in range(repeats):
            result = app.run(case["jd"], use_cache=False)
            actual = result.json_output()
            actual["skills"] = sorted(actual["skills"])
            expected = dict(case["expected"], skills=sorted(case["expected"]["skills"]))
            checks = [actual[k] == expected[k] for k in expected] + [
                result.route == case["route"]
            ]
            scores.append(checks + [all(checks)])
            outputs.append((actual, result.route))
            print(
                case["name"],
                actual,
                result.route,
                checks,
                result.elapsed_ms,
                result.tokens,
                flush=True,
            )
        stable.append(all(item == outputs[0] for item in outputs))
    print(
        app.model,
        dict(
            zip(
                ["skills", "experience", "education", "route", "exact"],
                map(mean, zip(*scores)),
            )
        ),
        "consistency",
        mean(stable) if repeats > 1 else "unmeasured",
    )
    if app.client:
        app.client.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=2)
    evaluate(parser.parse_args().repeats)
