import argparse
import csv
import statistics
import sys
from pathlib import Path

import cv2
import numpy as np


def parse_args():
    parser = argparse.ArgumentParser(
        description="Automated visual quality screening of UAV imagery."
    )

    parser.add_argument(
        "--dataset",
        required=True,
        help="Path to dataset containing RAW_ALL.",
    )

    parser.add_argument(
        "--project",
        required=True,
        help="Path to UAV project.",
    )

    return parser.parse_args()


def resize_for_analysis(image, max_width=1600):
    height, width = image.shape[:2]

    if width <= max_width:
        return image

    scale = max_width / width
    new_size = (max_width, int(height * scale))

    return cv2.resize(
        image,
        new_size,
        interpolation=cv2.INTER_AREA,
    )


def robust_low_outlier(values, value, z_limit=-2.5):
    if len(values) < 5:
        return False

    median = statistics.median(values)
    deviations = [abs(v - median) for v in values]
    mad = statistics.median(deviations)

    if mad == 0:
        return False

    robust_z = (value - median) / (1.4826 * mad)

    return robust_z < z_limit


def robust_outlier(values, value, z_limit=3.5):
    if len(values) < 5:
        return False

    median = statistics.median(values)
    deviations = [abs(v - median) for v in values]
    mad = statistics.median(deviations)

    if mad == 0:
        return False

    robust_z = abs(value - median) / (1.4826 * mad)

    return robust_z > z_limit


def make_contact_sheet(rows, raw_dir, output_path):
    review_rows = [row for row in rows if row["ReviewRequired"] == "YES"]

    if not review_rows:
        return False

    thumb_width = 420
    thumb_height = 315
    label_height = 65
    columns = 3

    cells = []

    for row in review_rows:
        image_path = raw_dir / row["FileName"]
        image = cv2.imread(str(image_path))

        if image is None:
            continue

        image = cv2.resize(
            image,
            (thumb_width, thumb_height),
            interpolation=cv2.INTER_AREA,
        )

        canvas = np.full(
            (thumb_height + label_height, thumb_width, 3),
            255,
            dtype=np.uint8,
        )

        canvas[:thumb_height] = image

        line1 = f'{row["FileName"]} | {row["ImageType"]}'
        line2 = (
            f'Sharpness {float(row["SharpnessScore"]):.1f} | '
            f'Brightness {float(row["MeanBrightness"]):.1f}'
        )

        cv2.putText(
            canvas,
            line1,
            (10, thumb_height + 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 0, 0),
            1,
            cv2.LINE_AA,
        )

        cv2.putText(
            canvas,
            line2,
            (10, thumb_height + 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (0, 0, 0),
            1,
            cv2.LINE_AA,
        )

        cells.append(canvas)

    if not cells:
        return False

    rows_count = int(np.ceil(len(cells) / columns))

    sheet = np.full(
        (
            rows_count * (thumb_height + label_height),
            columns * thumb_width,
            3,
        ),
        245,
        dtype=np.uint8,
    )

    for index, cell in enumerate(cells):
        row_index = index // columns
        column_index = index % columns

        y1 = row_index * (thumb_height + label_height)
        y2 = y1 + thumb_height + label_height

        x1 = column_index * thumb_width
        x2 = x1 + thumb_width

        sheet[y1:y2, x1:x2] = cell

    cv2.imwrite(str(output_path), sheet)

    return True


def main():
    args = parse_args()

    dataset = Path(args.dataset)
    project = Path(args.project)

    raw_dir = dataset / "RAW_ALL"
    metadata_csv = project / "01_Input" / "image_metadata.csv"

    checks_dir = project / "05_QA" / "Checks"
    review_dir = project / "05_QA" / "Review"

    checks_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)

    if not raw_dir.exists():
        print(f"ERROR: RAW_ALL not found: {raw_dir}")
        sys.exit(1)

    if not metadata_csv.exists():
        print(f"ERROR: Metadata CSV not found: {metadata_csv}")
        sys.exit(1)

    image_types = {}

    with metadata_csv.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            image_types[row["FileName"].lower()] = row["ImageType"]

    image_files = sorted(
        [
            path
            for path in raw_dir.iterdir()
            if path.is_file()
            and path.suffix.lower() in {".jpg", ".jpeg"}
        ],
        key=lambda path: path.name,
    )

    measurements = []

    print()
    print("Analysing UAV imagery...")
    print()

    for index, image_path in enumerate(image_files, start=1):
        image = cv2.imread(str(image_path))

        if image is None:
            measurements.append(
                {
                    "FileName": image_path.name,
                    "ImageType": image_types.get(
                        image_path.name.lower(),
                        "UNKNOWN",
                    ),
                    "ReadStatus": "FAIL",
                }
            )

            continue

        image = resize_for_analysis(image)

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        sharpness = float(
            cv2.Laplacian(gray, cv2.CV_64F).var()
        )

        mean_brightness = float(np.mean(gray))
        brightness_std = float(np.std(gray))

        dark_percent = float(
            np.mean(gray <= 15) * 100
        )

        bright_percent = float(
            np.mean(gray >= 240) * 100
        )

        height, width = gray.shape

        measurements.append(
            {
                "FileName": image_path.name,
                "ImageType": image_types.get(
                    image_path.name.lower(),
                    "UNKNOWN",
                ),
                "ReadStatus": "PASS",
                "AnalysisWidth": width,
                "AnalysisHeight": height,
                "SharpnessScore": sharpness,
                "MeanBrightness": mean_brightness,
                "BrightnessStd": brightness_std,
                "DarkPixels_pct": dark_percent,
                "BrightPixels_pct": bright_percent,
            }
        )

        print(
            f"[{index:02d}/{len(image_files)}] "
            f"{image_path.name}"
        )

    valid_rows = [
        row
        for row in measurements
        if row["ReadStatus"] == "PASS"
    ]

    groups = {}

    for row in valid_rows:
        groups.setdefault(
            row["ImageType"],
            [],
        ).append(row)

    for image_type, group_rows in groups.items():
        sharpness_values = [
            row["SharpnessScore"]
            for row in group_rows
        ]

        brightness_values = [
            row["MeanBrightness"]
            for row in group_rows
        ]

        for row in group_rows:
            flags = []

            if robust_low_outlier(
                sharpness_values,
                row["SharpnessScore"],
            ):
                flags.append("SHARPNESS_OUTLIER")

            if robust_outlier(
                brightness_values,
                row["MeanBrightness"],
            ):
                flags.append("BRIGHTNESS_OUTLIER")

            if row["MeanBrightness"] < 50:
                flags.append("LOW_EXPOSURE")

            if row["MeanBrightness"] > 205:
                flags.append("HIGH_EXPOSURE")

            if row["DarkPixels_pct"] > 35:
                flags.append("HIGH_DARK_PIXEL_RATIO")

            if row["BrightPixels_pct"] > 35:
                flags.append("HIGH_BRIGHT_PIXEL_RATIO")

            if row["BrightnessStd"] < 25:
                flags.append("LOW_CONTRAST")

            row["Flags"] = ";".join(flags)
            row["ReviewRequired"] = (
                "YES" if flags else "NO"
            )

    for row in measurements:
        if row["ReadStatus"] == "FAIL":
            row["Flags"] = "IMAGE_READ_FAILURE"
            row["ReviewRequired"] = "YES"

    output_csv = checks_dir / "02_visual_image_qa_metrics.csv"

    fieldnames = [
        "FileName",
        "ImageType",
        "ReadStatus",
        "AnalysisWidth",
        "AnalysisHeight",
        "SharpnessScore",
        "MeanBrightness",
        "BrightnessStd",
        "DarkPixels_pct",
        "BrightPixels_pct",
        "Flags",
        "ReviewRequired",
    ]

    with output_csv.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(measurements)

    review_rows = [
        row
        for row in measurements
        if row.get("ReviewRequired") == "YES"
    ]

    review_csv = review_dir / "images_to_review.csv"

    with review_csv.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(review_rows)

    contact_sheet_path = (
        review_dir / "images_to_review_contact_sheet.jpg"
    )

    contact_sheet_created = make_contact_sheet(
        measurements,
        raw_dir,
        contact_sheet_path,
    )

    total = len(measurements)

    read_failures = sum(
        row["ReadStatus"] == "FAIL"
        for row in measurements
    )

    sharpness_flags = sum(
        "SHARPNESS_OUTLIER" in row.get("Flags", "")
        for row in measurements
    )

    exposure_flags = sum(
        any(
            flag in row.get("Flags", "")
            for flag in [
                "BRIGHTNESS_OUTLIER",
                "LOW_EXPOSURE",
                "HIGH_EXPOSURE",
                "HIGH_DARK_PIXEL_RATIO",
                "HIGH_BRIGHT_PIXEL_RATIO",
            ]
        )
        for row in measurements
    )

    low_contrast_flags = sum(
        "LOW_CONTRAST" in row.get("Flags", "")
        for row in measurements
    )

    review_count = len(review_rows)

    automated_status = (
        "PASS"
        if read_failures == 0
        else "FAIL"
    )

    lines = [
        "=" * 72,
        "UAV VISUAL IMAGE QA SUMMARY",
        "=" * 72,
        "",
        f"Dataset:                    {dataset}",
        f"Images analysed:            {total}",
        f"Images successfully read:   {total - read_failures}/{total}",
        "",
        "AUTOMATED SCREENING",
        "-" * 72,
        f"Sharpness outliers:         {sharpness_flags}",
        f"Exposure-related flags:     {exposure_flags}",
        f"Low-contrast flags:         {low_contrast_flags}",
        f"Images requiring review:    {review_count}",
        "",
        f"Automated screening:        {automated_status}",
        "",
        "IMPORTANT",
        "-" * 72,
        "Automated metrics identify potential outliers only.",
        "Flagged images must be visually inspected before rejection.",
        "",
        "Manual visual review:       PENDING",
        "READY FOR PHOTOGRAMMETRY:   PENDING",
        "=" * 72,
    ]

    summary = "\n".join(lines)

    summary_path = (
        checks_dir / "02_visual_image_qa_summary.txt"
    )

    summary_path.write_text(
        summary,
        encoding="utf-8",
    )

    print()
    print(summary)
    print()

    print(f"Metrics CSV:                {output_csv}")
    print(f"Review CSV:                 {review_csv}")

    if contact_sheet_created:
        print(
            f"Review contact sheet:       "
            f"{contact_sheet_path}"
        )
    else:
        print(
            "Review contact sheet:       "
            "not created - no automated flags"
        )

    print(f"QA summary:                 {summary_path}")


if __name__ == "__main__":
    main()