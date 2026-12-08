/**
 * AUTOMATIC UPLOAD TO THE CLASS GITHUB BRANCH
 * This block sits at the end of the Google Apps Script project that holds collector.gs.
 * Every 5 minutes it checks the Google Sheet for finished sessions that are not on GitHub yet and uploads each one
 * as two files, named like the files the page itself offers to download:
 *   PSY3200_Final_<participant_id>_<YYYY-MM-DD-HH-MM>_trials.csv
 *   PSY3200_Final_<participant_id>_<YYYY-MM-DD-HH-MM>_questions.csv
 * Codes starting with TEST, AUTO_ or SIM are never uploaded. People who chose "remove my data" are never saved to the
 * sheet in the first place, so they are never uploaded either.
 *
 * The GitHub token is NOT in this code or in this repository. It lives in the Apps Script project under
 * Project Settings > Script properties, with the name GITHUB_TOKEN.
 */
const GH_OWNER = "BastosLab";
const GH_REPO = "PSY3200-PredictiveBrain";
const GH_BRANCH = "final-seeing-what-others-see";
const GH_DIR = "seeing-what-others-see/data";
const GH_SKIP = /^(AUTO_|SIM|TEST)/;

// Run this ONCE from the editor (select installTrigger, click Run). It sets the 5-minute timer.
function installTrigger() {
  ScriptApp.getProjectTriggers().forEach(t => { if (t.getHandlerFunction() === "syncToGitHub") ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger("syncToGitHub").timeBased().everyMinutes(5).create();
  Logger.log("Done. syncToGitHub will now run every 5 minutes.");
}

// Run this ONCE from the editor to check the token and the branch. It adds one small file, data/test/upload_check.txt.
function testGitHub() {
  const token = PropertiesService.getScriptProperties().getProperty("GITHUB_TOKEN");
  if (!token) { Logger.log("No GITHUB_TOKEN yet. Add it under Project Settings > Script properties, then run this again."); return; }
  const opts = {headers: ghHeaders_(token), muteHttpExceptions: true};
  const base = "https://api.github.com/repos/" + GH_OWNER + "/" + GH_REPO;
  const r = UrlFetchApp.fetch(base, opts);
  Logger.log("Repository check: HTTP " + r.getResponseCode() + " (200 is good)");
  if (r.getResponseCode() === 200) {
    const p = JSON.parse(r.getContentText()).permissions;
    Logger.log("Write access reported: " + (p ? p.push : "not reported"));
  }
  const b = UrlFetchApp.fetch(base + "/branches/" + encodeURIComponent(GH_BRANCH), opts);
  Logger.log("Branch check: HTTP " + b.getResponseCode() + " (200 is good)");
  Logger.log("Write check: " + putFile_(GH_DIR + "/test/upload_check.txt", "Upload check from the Google collector.\n", token, "Check automatic upload"));
}

// Runs every 5 minutes. Safe to run again at any time: a session that is already on GitHub is never sent twice.
function syncToGitHub() {
  const token = PropertiesService.getScriptProperties().getProperty("GITHUB_TOKEN");
  if (!token) { Logger.log("No GITHUB_TOKEN set."); return; }
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);                       // do not read the sheet while a session is being written
  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const subs = ss.getSheetByName("submissions"), tr = ss.getSheetByName("trials"), qs = ss.getSheetByName("questions");
    if (!subs || !tr || !qs || subs.getLastRow() < 2) return;
    const log = getSheet(ss, "github_log", ["time", "participant_id", "result"]);
    const done = {};
    if (log.getLastRow() > 1) {
      log.getRange(2, 2, log.getLastRow() - 1, 2).getValues().forEach(r => {
        if (/^(created|already there|skipped)/.test(String(r[1]))) done[String(r[0])] = true;
      });
    }
    const pids = subs.getRange(2, 2, subs.getLastRow() - 1, 1).getValues().map(r => String(r[0]));
    const todo = pids.filter((p, i) => !done[p] && pids.indexOf(p) === i).slice(0, 15);
    if (!todo.length) return;
    const trAll = tr.getDataRange().getValues(), qAll = qs.getDataRange().getValues();
    for (const pid of todo) {
      const trials = trAll.slice(1).filter(r => String(r[0]) === pid);
      const qrow = qAll.slice(1).find(r => String(r[0]) === pid);
      if (!trials.length || !qrow) continue;   // not fully written yet, try again next time
      let result;
      try { result = pushSession_(pid, trAll[0], trials, qAll[0], qrow, token); }
      catch (err) { result = "error: " + String(err).slice(0, 200); }
      log.appendRow([new Date().toISOString(), pid, result]);
      if (/error/.test(result)) break;        // stop at the first problem, the next run tries again
    }
  } finally {
    lock.releaseLock();
  }
}

function pushSession_(pid, trHeader, trials, qHeader, qrow, token) {
  if (GH_SKIP.test(pid)) return "skipped test code";
  const safe = pid.replace(/[^A-Za-z0-9_-]/g, "_").slice(0, 40);      // the code comes from the browser: keep it a plain file name
  const ti = trHeader.indexOf("timestamp");
  const first = trials.map(r => String(r[ti])).filter(Boolean).sort()[0] || "";
  const m = first.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
  const stamp = m ? m.slice(1).join("-") : "unknown-date";
  const base = GH_DIR + "/PSY3200_Final_" + safe + "_" + stamp;
  const t = putFile_(base + "_trials.csv", csvText_(trHeader, trials), token, "Add session " + safe + " trials");
  if (!/^(created|already there)/.test(t)) return "trials " + t;
  const q = putFile_(base + "_questions.csv", csvText_(qHeader, [qrow]), token, "Add session " + safe + " questions");
  if (!/^(created|already there)/.test(q)) return "questions " + q;
  return t === "created" || q === "created" ? "created" : "already there";
}

function ghHeaders_(token) {
  return {Authorization: "Bearer " + token, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"};
}

// Creates a new file on the branch. If the file is already there, GitHub refuses and we call that "already there".
function putFile_(path, text, token, message) {
  const url = "https://api.github.com/repos/" + GH_OWNER + "/" + GH_REPO + "/contents/" + path.split("/").map(encodeURIComponent).join("/");
  const opts = {
    method: "put", contentType: "application/json", muteHttpExceptions: true, headers: ghHeaders_(token),
    payload: JSON.stringify({message: message, branch: GH_BRANCH, content: Utilities.base64Encode(Utilities.newBlob(text, "text/csv").getBytes())}),
  };
  let res = UrlFetchApp.fetch(url, opts);
  if (res.getResponseCode() === 409) { Utilities.sleep(2000); res = UrlFetchApp.fetch(url, opts); }   // someone pushed at the same moment
  const code = res.getResponseCode();
  if (code === 201) return "created";
  if (code === 422 && /sha/.test(res.getContentText())) return "already there";
  return "error " + code + ": " + res.getContentText().slice(0, 150);
}

function csvText_(header, rows) {
  const cell = v => {
    let s = String(v === undefined || v === null ? "" : v);
    s = s.replace(/^'(?=[=+\-@])/, "");        // undo the guard the collector adds against spreadsheet formulas
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  };
  return [header].concat(rows).map(r => r.map(cell).join(",")).join("\n") + "\n";
}
