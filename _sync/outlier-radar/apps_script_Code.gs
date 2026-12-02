/**
 * HOWBOXLAB — Outlier Radar & US Tech Shorts Radar Google Apps Script WebApp
 *
 * Compatible with existing `sheet_client.py` actions:
 *   - GET  /exec                      -> health check
 *   - POST { action: "test" }         -> connection check
 *   - POST { action: "appendOutliers", rows: [...] }        -> tab "Outlier_Log"
 *   - POST { action: "appendBlueprints", rows: [...] }      -> tab "Duplication_Blueprints"
 *   - POST { action: "appendUsTechRadar", rows: [...] }     -> tab "US_Tech_Radar" (NEW!)
 *   - POST { action: "writeUsTechRadarReport", summaryRows: [...], tableRows: [...] } -> full formatted tab refresh (NEW!)
 *
 * Redeploy steps (keeps the EXACT same webapp_url):
 *   1. Open Spreadsheet -> Extensions -> Apps Script
 *   2. Replace Code.gs with this file & Save
 *   3. Deploy -> Manage deployments -> Edit (pencil) -> Version: "New version" -> Deploy
 */

const TAB_CONFIG = {
  Outlier_Log: [
    "Run_Date", "Platform", "Niche", "Channel", "Title", "URL",
    "Views", "Channel_Median", "Multiplier", "Upload_Date", "Duration_Sec", "Status"
  ],
  Duplication_Blueprints: [
    "Run_Date", "Platform", "Niche", "Channel", "Title", "URL",
    "Multiplier", "Duplication_Score_1_10", "Visual_Style", "Pacing_Rhythm",
    "Hook_Formula", "Recommended_Motlab_Approach", "Notes"
  ],
  US_Tech_Radar: [
    "Run Date", "Context Gate", "Pillar", "Title", "Channel", "URL",
    "Views", "Views/Day", "Subscribers", "Sub Multiplier", "Duration (s)",
    "Published", "Lang", "Radar Score", "Gate Notes"
  ]
};

function jsonOut(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function getOrCreateSheet(ss, tabName, headers) {
  let sheet = ss.getSheetByName(tabName);
  if (!sheet) {
    sheet = ss.insertSheet(tabName);
    if (headers && headers.length) {
      sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
      sheet.getRange(1, 1, 1, headers.length)
        .setFontWeight("bold")
        .setBackground("#2C3E24")
        .setFontColor("#FFFFFF");
      sheet.setFrozenRows(1);
    }
  } else if (sheet.getLastRow() === 0 && headers && headers.length) {
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
    sheet.getRange(1, 1, 1, headers.length)
      .setFontWeight("bold")
      .setBackground("#2C3E24")
      .setFontColor("#FFFFFF");
  }
  return sheet;
}

function appendRowsToTab(ss, tabName, rows) {
  if (!Array.isArray(rows) || rows.length === 0) {
    return { status: "ok", tab: tabName, appended: 0 };
  }
  const headers = TAB_CONFIG[tabName] || [];
  const sheet = getOrCreateSheet(ss, tabName, headers);
  const startRow = sheet.getLastRow() + 1;
  const numCols = rows[0].length;
  sheet.getRange(startRow, 1, rows.length, numCols).setValues(rows);
  return { status: "ok", tab: tabName, appended: rows.length, startRow: startRow };
}

function writeUsTechRadarReport(ss, summaryRows, tableRows) {
  const tabName = "US_Tech_Radar";
  let sheet = ss.getSheetByName(tabName);
  if (!sheet) {
    sheet = ss.insertSheet(tabName);
  }
  sheet.clearContents();
  sheet.clearFormats();

  let written = 0;
  if (Array.isArray(summaryRows) && summaryRows.length > 0) {
    sheet.getRange(1, 1, summaryRows.length, summaryRows[0].length).setValues(summaryRows);
    sheet.getRange(1, 1, 1, Math.max(summaryRows[0].length, 15))
      .setFontWeight("bold")
      .setBackground("#2C3E24")
      .setFontColor("#FFFFFF");
    if (summaryRows.length > 1) {
      sheet.getRange(2, 1, 1, summaryRows[0].length)
        .setFontWeight("bold")
        .setBackground("#E5AA2B")
        .setFontColor("#1A1A1A");
    }
    written += summaryRows.length;
  }

  const tableStartRow = (Array.isArray(summaryRows) && summaryRows.length > 0) ? summaryRows.length + 2 : 1;
  if (Array.isArray(tableRows) && tableRows.length > 0) {
    const cols = tableRows[0].length;
    sheet.getRange(tableStartRow, 1, tableRows.length, cols).setValues(tableRows);
    sheet.getRange(tableStartRow, 1, 1, cols)
      .setFontWeight("bold")
      .setBackground("#2C3E24")
      .setFontColor("#FFFFFF")
      .setWrap(true);
    written += tableRows.length;
  }

  return { status: "ok", tab: tabName, rowsWritten: written };
}

function doGet(e) {
  return jsonOut({
    status: "ok",
    service: "Outlier Radar WebApp",
    actions: ["test", "appendOutliers", "appendBlueprints", "appendUsTechRadar", "writeUsTechRadarReport"]
  });
}

function doPost(e) {
  try {
    const payload = JSON.parse((e && e.postData && e.postData.contents) ? e.postData.contents : "{}");
    const action = payload.action || "";
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    if (action === "test") {
      return jsonOut({ status: "ok", message: "Outlier Radar connected!" });
    }
    if (action === "appendOutliers") {
      return jsonOut(appendRowsToTab(ss, "Outlier_Log", payload.rows || []));
    }
    if (action === "appendBlueprints") {
      return jsonOut(appendRowsToTab(ss, "Duplication_Blueprints", payload.rows || []));
    }
    if (action === "appendUsTechRadar") {
      return jsonOut(appendRowsToTab(ss, "US_Tech_Radar", payload.rows || []));
    }
    if (action === "writeUsTechRadarReport") {
      return jsonOut(writeUsTechRadarReport(ss, payload.summaryRows || [], payload.tableRows || []));
    }
    return jsonOut({ status: "error", error: "Unknown action: " + action });
  } catch (err) {
    return jsonOut({ status: "error", error: String(err) });
  }
}
