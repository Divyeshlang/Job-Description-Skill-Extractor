"""Publish the bundled synthetic cases to a configured Langfuse project."""

from evaluate import cases

from jdextractor.pipeline import telemetry

if __name__ == "__main__":
    client = telemetry()
    if not client:
        raise SystemExit("Configure Langfuse credentials first.")
    name = "jd-extractor-golden"
    client.create_dataset(name=name)
    for case in cases():
        client.create_dataset_item(
            dataset_name=name,
            input={"jd": case["jd"]},
            expected_output={"data": case["expected"], "route": case["route"]},
            metadata={"name": case["name"]},
        )
