# Data

Real sessions are collected through the live page (https://barockct.github.io/shapes-in-noise/) into a private Google Sheet. After collection ends, the exported files go here:

- `all_trials.csv`: one row per trial (25 rows per round, 200 per full session).
- `all_questions.csv`: one row per participant (belief rating, what they thought the study was about, whether they are in PSY 3200, data-use choice).

No names or emails are collected, only a random code. People who chose "remove my data" are not in these files.

If you run `app/index.html` on your own computer, there is no online collector, so at the end the page offers two download links (trials and questions CSVs). Put those files in this folder. Codes starting with `TEST` or `AUTO_` are ignored by the analysis.
