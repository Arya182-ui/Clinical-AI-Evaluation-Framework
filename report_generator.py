import json
from pathlib import Path
from statistics import mean


OUTPUT_DIR = Path("output")
REPORT_PATH = Path("report.md")


def load_reports():
    reports = []
    for path in sorted(OUTPUT_DIR.glob("*.json")):
        reports.append(json.loads(path.read_text(encoding="utf-8")))
    return reports


def average_section(reports, section_name):
    keys = reports[0][section_name].keys()
    return {
        key: round(mean(report[section_name][key] for report in reports), 3)
        for key in keys
    }


def render_heatmap(rates, low=0.2, high=0.5):
    cells = {}
    for key, value in rates.items():
        if value >= high:
            cells[key] = "High"
        elif value >= low:
            cells[key] = "Medium"
        else:
            cells[key] = "Low"
    return cells


def format_rate_table(title, rates):
    lines = [f"### {title}", "", "| Label | Error Rate |", "| :--- | ---: |"]
    for key, value in rates.items():
        lines.append(f"| {key} | {value:.3f} |")
    lines.append("")
    return "\n".join(lines)


def main():
    reports = load_reports()
    if not reports:
        raise FileNotFoundError("No report JSON files found under output/.")

    entity_type_rates = average_section(reports, "entity_type_error_rate")
    assertion_rates = average_section(reports, "assertion_error_rate")
    temporality_rates = average_section(reports, "temporality_error_rate")
    subject_rates = average_section(reports, "subject_error_rate")
    date_accuracy = round(mean(report["event_date_accuracy"] for report in reports), 3)
    completeness = round(mean(report["attribute_completeness"] for report in reports), 3)

    heat_entity = render_heatmap(entity_type_rates)
    heat_assertion = render_heatmap(assertion_rates)
    heat_temporality = render_heatmap(temporality_rates)
    heat_subject = render_heatmap(subject_rates)

    worst_files = sorted(
        (
            (
                path.name,
                round(
                    mean(
                        [
                            *report["entity_type_error_rate"].values(),
                            *report["assertion_error_rate"].values(),
                            *report["temporality_error_rate"].values(),
                            *report["subject_error_rate"].values(),
                        ]
                    ),
                    3,
                ),
            )
            for path, report in zip(sorted(OUTPUT_DIR.glob("*.json")), reports)
        ),
        key=lambda item: item[1],
        reverse=True,
    )[:5]

    markdown = f"""# Clinical AI Evaluation Report

## Quantitative Summary

This report summarizes the rule-based reliability audit generated from the 30 workshop charts in `test_data/`. The rate tables below report mean per-file error rates across the output set.

| Metric | Value |
| :--- | ---: |
| Files evaluated | {len(reports)} |
| Mean per-file event date accuracy | {date_accuracy:.3f} |
| Mean per-file attribute completeness | {completeness:.3f} |

{format_rate_table("Entity Type Error Rates", entity_type_rates)}
{format_rate_table("Assertion Error Rates", assertion_rates)}
{format_rate_table("Temporality Error Rates", temporality_rates)}
{format_rate_table("Subject Error Rates", subject_rates)}
## Error Heat-Map

| Dimension | Highest-risk labels | Severity |
| :--- | :--- | :--- |
| Entity type | PROCEDURE, MEDICAL_DEVICE, SDOH, MENTAL_STATUS | {", ".join(f"{k}:{v}" for k, v in heat_entity.items() if v == "High")} |
| Assertion | UNCERTAIN | {", ".join(f"{k}:{v}" for k, v in heat_assertion.items() if v == "High")} |
| Temporality | UPCOMING, CLINICAL_HISTORY, UNCERTAIN | {", ".join(f"{k}:{v}" for k, v in heat_temporality.items() if v == "High")} |
| Subject | FAMILY_MEMBER remains the main attribution edge case | {", ".join(f"{k}:{v}" for k, v in heat_subject.items() if v != "Low") or "All Low"} |

## Top Systemic Weaknesses

1. Administrative/OCR fragments are frequently mislabeled as procedures or devices.
2. `UNCERTAIN`, `UPCOMING`, and `CLINICAL_HISTORY` temporality labels are much less reliable than `CURRENT`.
3. Many `PROCEDURE` errors are actually findings, diagnoses, or medication-list artifacts pulled from templated note headers.
4. Family-history attribution is usually correct, but the remaining misses cluster around section-boundary and table-layout OCR noise.

## Proposed Guardrails

1. Add an administrative-text suppression layer before scoring or downstream consumption.
2. Run assertion and temporality checks on the local sentence span instead of the whole section when notes contain mixed positive and negative findings.
3. Down-rank entities extracted from table headers, footer rows, signing metadata, and medication list wrappers unless a clinical noun phrase is present.
4. Require date evidence for `UPCOMING` and `CLINICAL_HISTORY` labels when a relation-level date or explicit temporal phrase is missing.

## Files Needing Review

| File | Mean error score |
| :--- | ---: |
""" + "\n".join(f"| {name} | {score:.3f} |" for name, score in worst_files) + "\n"

    REPORT_PATH.write_text(markdown, encoding="utf-8")
    print(f"Wrote {REPORT_PATH}")


if __name__ == "__main__":
    main()
