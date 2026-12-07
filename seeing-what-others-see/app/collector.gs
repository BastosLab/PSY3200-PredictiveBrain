/**
 * Collector for the "Seeing Shapes in Noise" experiment (PSY 3200 final project).
 * Paste this whole file into a Google Apps Script project that is attached to a Google Sheet
 * (see README, "Automatic logging"). It receives each finished session from index.html and
 * adds it to three tabs of the sheet: trials, questions, submissions.
 *
 * Only the random participant code and the answers are stored. No name, no IP address.
 */
const KEY = "CHANGE-ME-TO-YOUR-OWN-KEY";   // must match endpointKey in index.html

const TRIAL_FIELDS = ["participant_id", "modality", "seed", "version", "n_blocks", "block", "trial_number", "session_trial",
  "trial_type", "condition", "image_id", "claimed_object", "claimed_percent", "probe", "asked_object", "response", "yes",
  "reaction_time_ms", "click_x", "click_y", "stat_shown", "timestamp"];
const Q_FIELDS = ["participant_id", "believed", "study_guess", "in_psy3200", "data_use"];

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);                       // several people can finish at the same time
  try {
    const data = JSON.parse(e.postData.contents);
    if (data.key !== KEY) return out({ok: false, error: "bad key"});
    if (!data.trials || !data.trials.length) return out({ok: false, error: "no trials"});
    if (data.questions && data.questions.data_use === "remove") return out({ok: true, skipped: "participant asked to remove data"});

    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const subs = getSheet(ss, "submissions", ["submission_id", "participant_id", "received", "n_trials"]);
    const last = subs.getLastRow();
    const seen = last > 1 ? subs.getRange(2, 1, last - 1, 1).getValues().flat() : [];
    if (seen.indexOf(data.submission_id) >= 0) return out({ok: true, duplicate: true});   // same session sent twice

    const tr = getSheet(ss, "trials", TRIAL_FIELDS);
    const rows = data.trials.map(t => TRIAL_FIELDS.map(f => clean(t[f])));
    tr.getRange(tr.getLastRow() + 1, 1, rows.length, TRIAL_FIELDS.length).setValues(rows);

    const q = getSheet(ss, "questions", Q_FIELDS);
    q.appendRow(Q_FIELDS.map(f => clean((data.questions || {})[f])));

    subs.appendRow([clean(data.submission_id), clean(data.participant_id), new Date().toISOString(), rows.length]);
    SpreadsheetApp.flush();
    return out({ok: true, n: rows.length});
  } catch (err) {
    return out({ok: false, error: String(err)});
  } finally {
    lock.releaseLock();
  }
}

function doGet() {                            // open the web app address in a browser to check it is alive
  return out({ok: true, status: "collector is running"});
}

function getSheet(ss, name, header) {
  let s = ss.getSheetByName(name);
  if (!s) {
    s = ss.insertSheet(name);
    s.getRange(1, 1, s.getMaxRows(), Math.max(header.length, 1)).setNumberFormat("@");   // keep everything as plain text
    s.appendRow(header);
    s.setFrozenRows(1);
  }
  return s;
}

// Stop text such as "=1+1" from being run as a formula in the sheet.
function clean(v) {
  if (v === undefined || v === null) return "";
  const s = String(v);
  return /^[=+\-@]/.test(s) ? "'" + s : s;
}

function out(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
