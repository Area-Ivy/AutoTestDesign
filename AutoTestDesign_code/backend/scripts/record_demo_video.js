const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const playwrightModuleDir = process.env.PLAYWRIGHT_MODULE_DIR || "/tmp/autotestdesign-playwright/node_modules/playwright";
const { chromium } = require(playwrightModuleDir);

const projectRoot = path.resolve(__dirname, "../..");
const videoDir = path.join(projectRoot, "output", "video");
const rawVideoDir = process.env.AUTOTESTDESIGN_RAW_VIDEO_DIR || "/tmp/autotestdesign_video_raw";
const evidenceDir = path.join(projectRoot, "output", "evidence", "video_demo_downloads");
const notesPath = path.join(videoDir, "AutoTestDesign_Tool_Demo_notes.md");
const logPath = path.join(videoDir, "AutoTestDesign_Tool_Demo_steps.json");
const debugPath = path.join(videoDir, "AutoTestDesign_Tool_Demo_debug.log");
const finalWebmPath = path.join(videoDir, "AutoTestDesign_Tool_Demo.webm");
const finalMp4Path = path.join(videoDir, "AutoTestDesign_Tool_Demo.mp4");

for (const dir of [videoDir, rawVideoDir, evidenceDir]) {
  fs.mkdirSync(dir, { recursive: true });
}

const bootcampQaInput = [
  "QA-FR-01 - Only authenticated users can access Bootcamp Q&A list, detail, ask-question, answer, vote, and accept-answer pages. If the session is absent or expired, protected Q&A content must not be shown and the user must be redirected to login or the request must be rejected.",
  "QA-FR-02 - An authenticated user can create a question with title, content, tags, and status. The title length must be from 1 to 255 characters and the content must not be empty. A valid form creates the question and redirects to the question detail page; an invalid form shows validation errors and no question is saved.",
  "QA-FR-03 - A non-owner can vote up or down on a question or answer. vote_value must be U or D. U increases total_votes by 1, D decreases total_votes by 1, and any invalid vote_value is rejected with no vote or score change.",
  "QA-FR-04 - One user has at most one effective vote per question or answer. If the same user votes on the same target again, the existing vote row must be updated instead of creating a duplicate vote record.",
  "QA-FR-05 - Only the owner of a question can accept or unaccept an answer. If a non-owner sends the accept-answer action, the system must reject the request and must not change has_answer or is_answer state.",
  "QA-FR-06 - Markdown content in questions and answers must render safely. Normal Markdown formatting should be displayed, but script-like payloads such as <script>alert(1)</script> must not execute in the browser."
].join("\n\n");

const steps = [];
fs.writeFileSync(debugPath, "");

function nowIso() {
  return new Date().toISOString();
}

function cleanText(text) {
  return (text || "").replace(/\s+/g, " ").trim();
}

function mark(message) {
  fs.appendFileSync(debugPath, `[${nowIso()}] ${message}\n`);
  console.log(`[demo-debug] ${message}`);
}

async function collectSummary(page) {
  const cards = await page.locator(".summary-card, .status-card").evaluateAll((nodes) =>
    nodes.slice(0, 10).map((node) => node.innerText.replace(/\s+/g, " ").trim())
  ).catch(() => []);
  const successLocator = page.locator(".feedback.success");
  const errorLocator = page.locator(".feedback.error");
  const success = await successLocator.count() ? await successLocator.last().innerText({ timeout: 1000 }).catch(() => "") : "";
  const error = await errorLocator.count() ? await errorLocator.last().innerText({ timeout: 1000 }).catch(() => "") : "";
  return {
    url: page.url(),
    success: cleanText(success),
    error: cleanText(error),
    cards
  };
}

async function logStep(page, name, extra = {}) {
  const summary = await collectSummary(page);
  const entry = {
    time: nowIso(),
    step: name,
    ...extra,
    summary
  };
  steps.push(entry);
  console.log(`[demo] ${name}`);
  if (summary.success) console.log(`  success: ${summary.success}`);
  if (summary.error) console.log(`  page-error: ${summary.error}`);
  fs.writeFileSync(logPath, JSON.stringify(steps, null, 2));
}

async function waitForIdle(page, timeout = 240000) {
  await page.waitForTimeout(500);
  const busy = page.locator(".busy-banner");
  try {
    if (await busy.count()) {
      await busy.waitFor({ state: "hidden", timeout });
    }
  } catch (error) {
    throw new Error(`Timed out waiting for model action to finish: ${error.message}`);
  }
  await page.waitForTimeout(1200);
}

async function clickButton(page, name, timeout = 45000) {
  const button = page.getByRole("button", { name }).first();
  await button.waitFor({ state: "visible", timeout });
  await button.click({ timeout });
}

async function clickButtonIfEnabled(page, name, timeout = 20000) {
  const button = page.getByRole("button", { name }).first();
  try {
    await button.waitFor({ state: "visible", timeout });
  } catch {
    return false;
  }
  if (await button.isEnabled()) {
    await button.click();
    await page.waitForTimeout(600);
    return true;
  }
  return false;
}

async function openNav(page, label) {
  mark(`open nav: ${label}`);
  const item = page.locator(".sidebar-nav-item").filter({ hasText: label }).first();
  await item.waitFor({ state: "visible", timeout: 30000 });
  await item.click();
  await page.waitForTimeout(900);
  mark(`nav opened: ${label}`);
}

async function downloadByText(page, text) {
  const target = page.getByRole("button", { name: new RegExp(text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")) }).first();
  await target.waitFor({ state: "visible", timeout: 20000 });
  const maybeDownload = page.waitForEvent("download", { timeout: 15000 }).catch(() => null);
  await target.click();
  const download = await maybeDownload;
  if (!download) return null;
  const filePath = path.join(evidenceDir, download.suggestedFilename());
  await download.saveAs(filePath);
  return filePath;
}

async function main() {
  mark("launch browser");
  const browser = await chromium.launch({ headless: true });
  mark("create browser context with video recording");
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    deviceScaleFactor: 1,
    recordVideo: { dir: rawVideoDir, size: { width: 1920, height: 1080 } },
    acceptDownloads: true
  });
  const page = await context.newPage();
  page.setDefaultTimeout(90000);
  page.on("console", (msg) => {
    if (["error", "warning"].includes(msg.type())) {
      console.log(`[browser:${msg.type()}] ${msg.text()}`);
    }
  });

  mark("open local AutoTestDesign page");
  await page.goto("http://127.0.0.1:5173/", { waitUntil: "domcontentloaded" });
  await page.waitForSelector(".workspace-app", { timeout: 30000 });
  await page.waitForTimeout(1500);
  mark("local page loaded");
  await logStep(page, "Open AutoTestDesign workspace");

  await openNav(page, "Requirement Input");
  mark("click Direct Input mode");
  await clickButton(page, /^Direct Input$/);
  await page.locator("#manualInput").waitFor({ state: "visible", timeout: 30000 });
  mark("Direct Input mode active");
  await page.locator("#manualInput").fill(bootcampQaInput);
  await page.waitForTimeout(1000);
  await logStep(page, "Enter Bootcamp Q&A requirements by direct input", { input_requirement_count: 6 });
  await clickButton(page, /Run Structured Parsing/);
  await waitForIdle(page, 260000);
  await page.getByText(/Completed:/).last().waitFor({ state: "visible", timeout: 30000 }).catch(() => {});
  await clickButtonIfEnabled(page, /Review Requirements/);
  await logStep(page, "FR1.1 and FR2.0 structured parsing and requirement risk completed");

  await openNav(page, "Coverage Item Identification");
  await clickButton(page, /Run Coverage Item Identification/);
  await waitForIdle(page, 260000);
  await clickButtonIfEnabled(page, /Review Coverage Items/);
  await clickButtonIfEnabled(page, /Review Coverage Risk/);
  await logStep(page, "Coverage item identification and coverage risk review completed");
  await clickButton(page, /Auto-Assign Techniques/);
  await waitForIdle(page, 220000);
  await clickButtonIfEnabled(page, /Review Strategies/);
  await logStep(page, "Coverage-level strategy selection completed");

  await openNav(page, "Black-Box Test Design");
  await clickButton(page, /Generate Test Cases/);
  await waitForIdle(page, 260000);
  await clickButtonIfEnabled(page, /Review Black-Box Cases/);
  await logStep(page, "FR3.0 black-box test case generation completed");
  await page.waitForTimeout(2500);

  await openNav(page, "White-Box State Modeling");
  await page.selectOption("#coverageCriterionSelect", "All-State Coverage").catch(() => {});
  await clickButton(page, /Generate State Model/);
  await waitForIdle(page, 120000);
  await logStep(page, "FR4.0 white-box state model, optimal sequences, and model cases completed");

  await openNav(page, "Test Oracle");
  await page.selectOption("#oracleReqSelect", { index: 1 }).catch(() => {});
  await clickButton(page, /Generate Test Oracles from Source Code/);
  await waitForIdle(page, 240000);
  await clickButtonIfEnabled(page, /Review Oracle/);
  await logStep(page, "FR5.0 test oracle generation and review completed");

  await openNav(page, "Coverage & Traceability");
  await clickButton(page, /Run Coverage Analysis/);
  await waitForIdle(page, 160000);
  await clickButtonIfEnabled(page, /Review\s*Traceability Matrix/);
  await clickButton(page, /Generate Improvement Suggestions/);
  await waitForIdle(page, 160000);
  await logStep(page, "Traceability, result analysis, and evidence-based improvement completed");

  await openNav(page, "Suite Optimization");
  await clickButton(page, /Run Test Suite Optimization/);
  await waitForIdle(page, 120000);
  await clickButtonIfEnabled(page, /Human Review Final Suite/);
  await clickButtonIfEnabled(page, /Record End-to-End Review/);
  await logStep(page, "FR7.0 suite optimization and interactive human review completed");

  await openNav(page, "Export Test Artifacts");
  await page.waitForTimeout(2500);
  const downloaded = [];
  for (const artifact of [
    "structured_requirements.csv",
    "coverage_items.csv",
    "black_box_test_cases.csv",
    "test_oracles.csv",
    "optimized_test_suite.csv",
    "autotestdesign_artifacts.xls",
    "autotestdesign_evidence_package.json"
  ]) {
    const file = await downloadByText(page, artifact);
    if (file) downloaded.push(file);
    await page.waitForTimeout(500);
  }
  await logStep(page, "FR6.0 artifact export completed", { downloaded_files: downloaded.map((item) => path.basename(item)) });

  await page.waitForTimeout(2500);
  const video = page.video();
  await context.close();
  await browser.close();

  const rawPath = await video.path();
  fs.copyFileSync(rawPath, finalWebmPath);
  const ffmpeg = process.env.FFMPEG_BIN || "/opt/homebrew/bin/ffmpeg";
  if (fs.existsSync(ffmpeg)) {
    execFileSync(ffmpeg, [
      "-y",
      "-i", finalWebmPath,
      "-vf", "fps=30,format=yuv420p",
      "-c:v", "libx264",
      "-preset", "medium",
      "-crf", "22",
      "-movflags", "+faststart",
      finalMp4Path
    ], { stdio: "inherit" });
  }

  const finalSummary = steps.map((step, index) => {
    const downloaded = step.downloaded_files ? `\n  - Downloads: ${step.downloaded_files.join(", ")}` : "";
    return `${index + 1}. ${step.step}${step.summary.success ? `\n  - Result: ${step.summary.success}` : ""}${downloaded}`;
  }).join("\n");

  fs.writeFileSync(notesPath, `# AutoTestDesign Tool Demo Video Notes

Recorded at: ${nowIso()}

Video:
- MP4: ${finalMp4Path}
- WebM: ${finalWebmPath}

Target application in the demo: vitorfs/bootcamp, Q&A module.

The video demonstrates the complete assignment workflow with real UI execution:

The visible UI tables and exported artifacts use the field contract from the detailed Bootcamp Q&A design document, including \`steps\`, \`data\`, \`method\`, \`priority\`, and traceability IDs.

${finalSummary}

The browser downloads were saved under:

\`${evidenceDir}\`
`);

  console.log(`[demo] video webm: ${finalWebmPath}`);
  if (fs.existsSync(finalMp4Path)) console.log(`[demo] video mp4: ${finalMp4Path}`);
  console.log(`[demo] notes: ${notesPath}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
