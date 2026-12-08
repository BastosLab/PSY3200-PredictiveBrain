# Test data, not real participants

Made by the instructor on 7 Dec 2026 to check that the app runs on Windows (Python 3.13, Chrome-based browser).

How: `python mh_task.py --autopilot --short --speed 10 --participant TEST01` (simulated participant), short demo.

The answers are random or simulated, so these files show what the data look like, not any result. Leave them out of the analysis.

- `MultiSensoryCH_Test01_20261207_162903.csv`
- `MultiSensoryCH_Test02_2026-12-08_15-36-16.csv`: made on 8 Dec 2026 to check the automatic upload
  (`python3 mh_task.py --autopilot --short --participant Test02`, then `python3 mh_task.py --upload`).
- `MultiSensoryCH_Test03_2026-12-08_15-39-34.csv`: made on 8 Dec 2026 to check the upload at the end of
  a session (`--short`, simulated answers); uploaded by the app itself.
