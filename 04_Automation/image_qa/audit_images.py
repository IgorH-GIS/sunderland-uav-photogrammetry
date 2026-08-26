import argparse
import csv
import json
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(
        description="QA audit of UAV imagery using ExifTool metadata."
    )

    parser.add_argument(
        "--dataset",
        required=True,
        help="Path to dataset containing RAW_ALL, 2D and 3D folders.",
    )

    parser.add_argument(
        "--project",
        required=True,
        help="Path to the UAV project directory.",
    )

    parser.add_argument(
        "--raw-folder",
        default="RAW_ALL",
        help="Name of source imagery folder. Default: RAW_ALL",
    )

    parser.add_argument(
        "--nadir-folder",
        default="2D",
        help="Name of nadir imagery folder. Default: 2D",
    )

    parser.add_argument(
        "--oblique-folder",
        default="3D",
        help="Name of oblique imagery folder. Default: 3D",
    )

    return parser.parse_args()


def get_jpg_names(folder):
    if not folder.exists():
        return set()

    return {
        p.name.lower()
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg"}
    }


def to_float(value):
    if value in (None, ""):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_datetime(value):
    if not value:
        return None

    value = str(value).strip()

    formats = [
        "%Y:%m:%d %H:%M:%S",
        "%Y:%m:%d %H:%M:%S.%f",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass

    return None


def format_duration(seconds):
    seconds = int(seconds)

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        return f"{hours}h {minutes}m {seconds}s"

    return f"{minutes}m {seconds}s"


def mean_or_none(values):
    values = [v for v in values if v is not None]

    if not values:
        return None

    return statistics.mean(values)


def format_number(value, decimals=2):
    if value is None:
        return "N/A"

    return f"{value:.{decimals}f}"


def run_exiftool(raw_dir):
    command = [
        "exiftool",
        "-json",
        "-n",
        "-ext",
        "JPG",
        "-Make",
        "-Model",
        "-ImageWidth",
        "-ImageHeight",
        "-DateTimeOriginal",
        "-GPSLatitude",
        "-GPSLongitude",
        "-GPSAltitude",
        "-RelativeAltitude",
        "-AbsoluteAltitude",
        "-GimbalPitchDegree",
        "-GimbalYawDegree",
        "-GimbalRollDegree",
        "-FlightPitchDegree",
        "-FlightYawDegree",
        "-FlightRollDegree",
        "-FocalLength",
        "-FocalLengthIn35mmFormat",
        str(raw_dir),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            encoding="utf-8",
        )
    except FileNotFoundError:
        print("ERROR: ExifTool was not found in PATH.")
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        print("ERROR: ExifTool failed.")
        print(exc.stderr)
        sys.exit(1)

    return json.loads(result.stdout)


def main():
    args = parse_args()

    dataset = Path(args.dataset)
    project = Path(args.project)

    raw_dir = dataset / args.raw_folder
    nadir_dir = dataset / args.nadir_folder
    oblique_dir = dataset / args.oblique_folder

    input_dir = project / "01_Input"
    checks_dir = project / "05_QA" / "Checks"

    input_dir.mkdir(parents=True, exist_ok=True)
    checks_dir.mkdir(parents=True, exist_ok=True)

    if not raw_dir.exists():
        print(f"ERROR: RAW imagery folder not found: {raw_dir}")
        sys.exit(1)

    nadir_names = get_jpg_names(nadir_dir)
    oblique_names = get_jpg_names(oblique_dir)

    metadata = run_exiftool(raw_dir)

    rows = []

    for item in metadata:
        source_file = Path(item.get("SourceFile", ""))
        filename = source_file.name
        filename_lower = filename.lower()

        in_nadir = filename_lower in nadir_names
        in_oblique = filename_lower in oblique_names

        if in_nadir and in_oblique:
            image_type = "DUPLICATE"
        elif in_nadir:
            image_type = "NADIR"
        elif in_oblique:
            image_type = "OBLIQUE"
        else:
            image_type = "UNCLASSIFIED"

        latitude = to_float(item.get("GPSLatitude"))
        longitude = to_float(item.get("GPSLongitude"))
        gps_altitude = to_float(item.get("GPSAltitude"))
        relative_altitude = to_float(item.get("RelativeAltitude"))
        absolute_altitude = to_float(item.get("AbsoluteAltitude"))

        width = item.get("ImageWidth")
        height = item.get("ImageHeight")

        actual_file = raw_dir / filename

        if actual_file.exists():
            file_size_mb = round(actual_file.stat().st_size / (1024 * 1024), 2)
        else:
            file_size_mb = None

        rows.append(
            {
                "FileName": filename,
                "ImageType": image_type,
                "FileSize_MB": file_size_mb,
                "Make": item.get("Make"),
                "Model": item.get("Model"),
                "ImageWidth": width,
                "ImageHeight": height,
                "DateTimeOriginal": item.get("DateTimeOriginal"),
                "GPSLatitude": latitude,
                "GPSLongitude": longitude,
                "GPSAltitude_m": gps_altitude,
                "RelativeAltitude_m": relative_altitude,
                "AbsoluteAltitude_m": absolute_altitude,
                "GimbalPitch_deg": to_float(item.get("GimbalPitchDegree")),
                "GimbalYaw_deg": to_float(item.get("GimbalYawDegree")),
                "GimbalRoll_deg": to_float(item.get("GimbalRollDegree")),
                "FlightPitch_deg": to_float(item.get("FlightPitchDegree")),
                "FlightYaw_deg": to_float(item.get("FlightYawDegree")),
                "FlightRoll_deg": to_float(item.get("FlightRollDegree")),
                "FocalLength_mm": to_float(item.get("FocalLength")),
                "FocalLength35mm_mm": to_float(
                    item.get("FocalLengthIn35mmFormat")
                ),
                "GPSComplete": latitude is not None and longitude is not None,
            }
        )

    rows.sort(key=lambda row: row["FileName"])

    csv_path = input_dir / "image_metadata.csv"

    if rows:
        with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    raw_json_path = input_dir / "raw_exif_metadata.json"

    with raw_json_path.open("w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    total = len(rows)

    nadir_count = sum(row["ImageType"] == "NADIR" for row in rows)
    oblique_count = sum(row["ImageType"] == "OBLIQUE" for row in rows)
    duplicate_count = sum(row["ImageType"] == "DUPLICATE" for row in rows)
    unclassified_count = sum(row["ImageType"] == "UNCLASSIFIED" for row in rows)

    gps_count = sum(row["GPSComplete"] for row in rows)

    datetime_values = [
        parse_datetime(row["DateTimeOriginal"])
        for row in rows
    ]
    datetime_values = [dt for dt in datetime_values if dt is not None]

    camera_values = {
        (row["Make"], row["Model"])
        for row in rows
        if row["Make"] or row["Model"]
    }

    resolution_values = {
        (row["ImageWidth"], row["ImageHeight"])
        for row in rows
        if row["ImageWidth"] and row["ImageHeight"]
    }

    relative_altitudes = [
        row["RelativeAltitude_m"]
        for row in rows
        if row["RelativeAltitude_m"] is not None
    ]

    latitudes = [
        row["GPSLatitude"]
        for row in rows
        if row["GPSLatitude"] is not None
    ]

    longitudes = [
        row["GPSLongitude"]
        for row in rows
        if row["GPSLongitude"] is not None
    ]

    gimbal_pitch_values = sorted(
        {
            row["GimbalPitch_deg"]
            for row in rows
            if row["GimbalPitch_deg"] is not None
        }
    )

    partition_pass = (
        duplicate_count == 0
        and unclassified_count == 0
        and nadir_count + oblique_count == total
    )

    gps_pass = gps_count == total and total > 0
    camera_pass = len(camera_values) == 1
    resolution_pass = len(resolution_values) == 1
    datetime_pass = len(datetime_values) == total and total > 0

    overall_pass = all(
        [
            partition_pass,
            gps_pass,
            camera_pass,
            resolution_pass,
            datetime_pass,
        ]
    )

    def status(value):
        return "PASS" if value else "FAIL"

    lines = []

    lines.append("=" * 72)
    lines.append("UAV IMAGE QA SUMMARY")
    lines.append("=" * 72)
    lines.append("")
    lines.append(f"Dataset:               {dataset}")
    lines.append(f"Total RAW images:      {total}")
    lines.append(f"Nadir images:          {nadir_count}")
    lines.append(f"Oblique images:        {oblique_count}")
    lines.append("")

    lines.append("METADATA")
    lines.append("-" * 72)

    if camera_values:
        cameras_text = ", ".join(
            f"{make or 'N/A'} {model or 'N/A'}"
            for make, model in sorted(camera_values)
        )
    else:
        cameras_text = "N/A"

    lines.append(f"Camera:                {cameras_text}")

    if resolution_values:
        resolutions_text = ", ".join(
            f"{width} x {height}"
            for width, height in sorted(resolution_values)
        )
    else:
        resolutions_text = "N/A"

    lines.append(f"Resolution:            {resolutions_text}")

    if datetime_values:
        first_capture = min(datetime_values)
        last_capture = max(datetime_values)
        duration = (last_capture - first_capture).total_seconds()

        lines.append(
            f"First capture:         {first_capture.strftime('%Y-%m-%d %H:%M:%S')}"
        )
        lines.append(
            f"Last capture:          {last_capture.strftime('%Y-%m-%d %H:%M:%S')}"
        )
        lines.append(f"Capture span:          {format_duration(duration)}")
    else:
        lines.append("First capture:         N/A")
        lines.append("Last capture:          N/A")
        lines.append("Capture span:          N/A")

    if relative_altitudes:
        lines.append(
            "Relative altitude:     "
            f"{format_number(min(relative_altitudes))} / "
            f"{format_number(mean_or_none(relative_altitudes))} / "
            f"{format_number(max(relative_altitudes))} m "
            "(min / mean / max)"
        )
    else:
        lines.append("Relative altitude:     N/A")

    if latitudes and longitudes:
        lines.append(
            "GPS bounds:            "
            f"lat {min(latitudes):.6f} .. {max(latitudes):.6f}, "
            f"lon {min(longitudes):.6f} .. {max(longitudes):.6f}"
        )

    if gimbal_pitch_values:
        values_text = ", ".join(
            format_number(value) for value in gimbal_pitch_values
        )
        lines.append(f"Gimbal pitch values:   {values_text} deg")
        lines.append(
            "Gimbal classification: INFO - not used for NADIR/OBLIQUE classification"
        )

    lines.append("")
    lines.append("QA CHECKS")
    lines.append("-" * 72)
    lines.append(
        f"Dataset partition:     {status(partition_pass)} "
        f"(duplicates={duplicate_count}, unclassified={unclassified_count})"
    )
    lines.append(
        f"GPS completeness:      {status(gps_pass)} ({gps_count}/{total})"
    )
    lines.append(
        f"Camera consistency:    {status(camera_pass)} "
        f"({len(camera_values)} camera configuration(s))"
    )
    lines.append(
        f"Resolution consistency:{status(resolution_pass):>9} "
        f"({len(resolution_values)} resolution(s))"
    )
    lines.append(
        f"Timestamp completeness:{status(datetime_pass):>9} "
        f"({len(datetime_values)}/{total})"
    )

    lines.append("")
    lines.append("=" * 72)
    lines.append(
        f"OVERALL INPUT QA:      {'PASS' if overall_pass else 'FAIL'}"
    )
    lines.append("=" * 72)

    summary = "\n".join(lines)

    summary_path = checks_dir / "01_image_metadata_qa_summary.txt"

    summary_path.write_text(summary, encoding="utf-8")

    print()
    print(summary)
    print()
    print(f"CSV metadata:          {csv_path}")
    print(f"Raw EXIF JSON:         {raw_json_path}")
    print(f"QA summary:            {summary_path}")


if __name__ == "__main__":
    main()