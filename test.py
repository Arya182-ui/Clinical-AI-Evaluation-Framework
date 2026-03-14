import argparse
import json
from pathlib import Path
from typing import Iterable, List

from evaluator.rule_based import RuleBasedJudge
from evaluator.schema import Entity, FileReport


def model_dump(report: FileReport) -> str:
    if hasattr(report, "model_dump_json"):
        return report.model_dump_json(indent=2)
    return report.json(indent=2)


def load_entities(input_file: Path) -> List[Entity]:
    with input_file.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    if not isinstance(payload, list):
        raise ValueError(f"{input_file} must contain a JSON list of entities.")

    normalized = []
    for item in payload:
        item = dict(item)
        for key in ["entity", "entity_type", "assertion", "temporality", "subject", "text", "heading"]:
            if item.get(key) is None:
                item[key] = ""
        normalized.append(Entity(**item))
    return normalized


def evaluate_file(judge: RuleBasedJudge, input_file: Path, output_file: Path) -> FileReport:
    entities = load_entities(input_file)
    assessments = [judge.evaluate_entity(entity) for entity in entities]
    report = judge.build_report(input_file.name, entities, assessments)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(model_dump(report), encoding="utf-8")
    return report


def iter_input_files(path: Path) -> Iterable[Path]:
    if path.is_file():
        yield path
        return
    for input_file in sorted(path.glob("*/*.json")):
        yield input_file


def resolve_output_path(input_root: Path, output_root: Path, input_file: Path) -> Path:
    if input_root.is_file():
        return output_root
    return output_root / input_file.name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate per-chart reliability reports for the HiLabs workshop dataset."
    )
    parser.add_argument("input_path", help="Input JSON file or test_data directory")
    parser.add_argument("output_path", help="Output JSON file or output directory")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = Path(args.input_path)
    output_path = Path(args.output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input path not found: {input_path}")

    judge = RuleBasedJudge()
    processed = 0

    for input_file in iter_input_files(input_path):
        target_path = resolve_output_path(input_path, output_path, input_file)
        evaluate_file(judge, input_file, target_path)
        processed += 1
        print(f"processed {input_file} -> {target_path}")

    if processed == 0:
        raise FileNotFoundError(f"No JSON inputs found under: {input_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
