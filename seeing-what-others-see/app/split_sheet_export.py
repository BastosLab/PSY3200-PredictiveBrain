"""Split the two files exported from the Google Sheet into one pair of CSV files per participant.

The Sheet export is two big files: all_trials.csv and all_questions.csv. The class repository wants one file per
session, with the participant code and the date in the file name, like the files the page itself offers to download:

    PSY3200_Final_<participant_id>_<YYYY-MM-DD-HH-MM>_trials.csv
    PSY3200_Final_<participant_id>_<YYYY-MM-DD-HH-MM>_questions.csv

Usage (Windows):
    py -3.12 split_sheet_export.py INPUT_FOLDER OUTPUT_FOLDER

INPUT_FOLDER holds all_trials.csv and all_questions.csv. OUTPUT_FOLDER is the project's data/ folder.
Files that already exist are skipped, so it is safe to run again after more people finish.
Codes starting with TEST, AUTO_ or SIM are skipped unless you add --include-test.
Nothing is deleted or changed in INPUT_FOLDER.
"""
import argparse, csv, os, re, sys

SKIP = re.compile(r"^(AUTO_|SIM|TEST)")


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        header = next(rd, None)
        if header is None:
            sys.exit(f"{path} is empty")
        rows = [r for r in rd if any(c.strip() for c in r)]
    return header, rows


def unguard(v):
    """The collector adds a leading ' to text that starts with = + - @ (so a spreadsheet will not run it as a formula). Undo that."""
    return v[1:] if len(v) > 1 and v[0] == "'" and v[1] in "=+-@" else v


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input_folder")
    ap.add_argument("output_folder")
    ap.add_argument("--include-test", action="store_true", help="also write TEST, AUTO_ and SIM codes")
    a = ap.parse_args()

    tpath = os.path.join(a.input_folder, "all_trials.csv")
    qpath = os.path.join(a.input_folder, "all_questions.csv")
    if not os.path.exists(tpath):
        sys.exit(f"Could not find {tpath}")
    th, trows = read_rows(tpath)
    trows = [[unguard(c) for c in r] for r in trows]
    if "participant_id" not in th or "timestamp" not in th:
        sys.exit("all_trials.csv needs participant_id and timestamp columns")
    ip, it = th.index("participant_id"), th.index("timestamp")

    qh, qrows = (None, [])
    if os.path.exists(qpath):
        qh, qrows = read_rows(qpath)
        qrows = [[unguard(c) for c in r] for r in qrows]
    qmap = {}
    if qh:
        iq = qh.index("participant_id")
        for r in qrows:
            qmap.setdefault(r[iq], []).append(r)

    by = {}
    for r in trows:
        by.setdefault(r[ip], []).append(r)

    os.makedirs(a.output_folder, exist_ok=True)
    made = skipped_existing = skipped_test = 0
    for pid, rows in by.items():
        if SKIP.match(pid) and not a.include_test:
            skipped_test += 1
            continue
        first = min(r[it] for r in rows if r[it]) if any(r[it] for r in rows) else ""
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", first)
        stamp = "-".join(m.groups()) if m else "unknown-date"
        base = os.path.join(a.output_folder, f"PSY3200_Final_{pid}_{stamp}")
        tfile, qfile = base + "_trials.csv", base + "_questions.csv"
        if os.path.exists(tfile):
            skipped_existing += 1
            continue
        write(tfile, th, rows)
        if qh and pid in qmap:
            write(qfile, qh, qmap[pid])
        elif qh:
            print(f"Note: no questions row for {pid}")
        made += 1
    print(f"Participants found: {len(by)}. Wrote {made} new session(s) to {a.output_folder}. "
          f"Already there: {skipped_existing}. Skipped test/simulated codes: {skipped_test}.")


if __name__ == "__main__":
    main()
