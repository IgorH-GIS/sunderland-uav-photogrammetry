import csv
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[2]

METRICS_CSV = (
    PROJECT
    / "05_QA"
    / "Checks"
    / "02_visual_image_qa_metrics.csv"
)

MANUAL_REVIEW_CSV = (
    PROJECT
    / "05_QA"
    / "Review"
    / "manual_review.csv"
)

SUMMARY_PATH = (
    PROJECT
    / "05_QA"
    / "Checks"
    / "03_final_visual_image_qa_summary.txt"
)

APPROVED_LIST = (
    PROJECT
    / "05_QA"
    / "Review"
    / "approved_images.txt"
)

REJECTED_LIST = (
    PROJECT
    / "05_QA"
    / "Review"
    / "rejected_images.txt"
)


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def main():
    if not METRICS_CSV.exists():
        print(f"ERROR: Missing metrics file: {METRICS_CSV}")
        sys.exit(1)

    if not MANUAL_REVIEW_CSV.exists():
        print(
            f"ERROR: Missing manual review file: "
            f"{MANUAL_REVIEW_CSV}"
        )
        sys.exit(1)

    metrics = read_csv(METRICS_CSV)
    manual_reviews = read_csv(MANUAL_REVIEW_CSV)

    flagged = {
        row["FileName"]: row
        for row in metrics
        if row.get("ReviewRequired", "").upper() == "YES"
    }

    decisions = {}

    for row in manual_reviews:
        filename = row.get("FileName", "").strip()
        decision = row.get("Decision", "").strip().upper()
        reason = row.get("Reason", "").strip()

        if not filename:
            continue

        if decision not in {"KEEP", "REJECT"}:
            print(
                f"ERROR: Invalid decision for {filename}: "
                f"{decision}"
            )
            sys.exit(1)

        decisions[filename] = {
            "Decision": decision,
            "Reason": reason,
        }

    missing_reviews = sorted(
        set(flagged) - set(decisions)
    )

    unexpected_reviews = sorted(
        set(decisions) - set(flagged)
    )

    if missing_reviews:
        print("ERROR: Some flagged images were not reviewed:")
        for filename in missing_reviews:
            print(f"  - {filename}")
        sys.exit(1)

    read_failures = [
        row["FileName"]
        for row in metrics
        if row.get("ReadStatus", "").upper() != "PASS"
    ]

    all_images = [
        row["FileName"]
        for row in metrics
    ]

    rejected = sorted(
        filename
        for filename, review in decisions.items()
        if review["Decision"] == "REJECT"
    )

    approved = sorted(
        filename
        for filename in all_images
        if filename not in rejected
        and filename not in read_failures
    )

    manual_review_pass = (
        len(missing_reviews) == 0
    )

    ready_for_photogrammetry = (
        manual_review_pass
        and len(read_failures) == 0
    )

    APPROVED_LIST.write_text(
        "\n".join(approved) + "\n",
        encoding="utf-8",
    )

    REJECTED_LIST.write_text(
        (
            "\n".join(rejected) + "\n"
            if rejected
            else ""
        ),
        encoding="utf-8",
    )

    lines = [
        "=" * 72,
        "FINAL UAV VISUAL IMAGE QA",
        "=" * 72,
        "",
        f"Total images:                 {len(metrics)}",
        f"Automated review candidates: {len(flagged)}",
        f"Manually reviewed:            {len(decisions)}",
        f"Accepted after review:        "
        f"{sum(d['Decision'] == 'KEEP' for d in decisions.values())}",
        f"Rejected after review:        {len(rejected)}",
        f"Unreadable images:            {len(read_failures)}",
        "",
        "MANUAL REVIEW DECISIONS",
        "-" * 72,
    ]

    for filename in sorted(decisions):
        decision = decisions[filename]["Decision"]
        reason = decisions[filename]["Reason"]

        lines.append(
            f"{filename:<18} {decision:<7} {reason}"
        )

    lines.extend(
        [
            "",
            "FINAL STATUS",
            "-" * 72,
            f"Manual visual review:         "
            f"{'PASS' if manual_review_pass else 'FAIL'}",
            f"Approved images:              "
            f"{len(approved)}/{len(metrics)}",
            f"Rejected images:              "
            f"{len(rejected)}",
            f"READY FOR PHOTOGRAMMETRY:     "
            f"{'YES' if ready_for_photogrammetry else 'NO'}",
            "=" * 72,
        ]
    )

    if unexpected_reviews:
        lines.extend(
            [
                "",
                "NOTE:",
                "Manual review contains entries that were not "
                "automatically flagged:",
            ]
        )

        for filename in unexpected_reviews:
            lines.append(f"- {filename}")

    summary = "\n".join(lines)

    SUMMARY_PATH.write_text(
        summary,
        encoding="utf-8",
    )

    print()
    print(summary)
    print()
    print(f"Final QA summary: {SUMMARY_PATH}")
    print(f"Approved list:    {APPROVED_LIST}")
    print(f"Rejected list:    {REJECTED_LIST}")


if __name__ == "__main__":
    main()