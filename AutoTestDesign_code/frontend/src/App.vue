<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import {
 buildHeaderIndex,
 getCsvCell,
 joinTextArray,
 parseCsvText,
 parseCsvToObjects,
 splitDelimitedIds,
 splitPipeText,
 stringifyField,
} from "./utils/csv.js";
import { createApiClient } from "./api/client.js";

const page = ref("workflow");
const sidebarCollapsed = ref(false);
const loadingStatus = ref(true);
const loadingProjects = ref(true);
const busyActions = ref([]);

function setBusy(action) {
 if (!busyActions.value.includes(action)) {
 busyActions.value = [...busyActions.value, action];
 }
 startBusyTimer();
}
function clearBusy(action) {
 busyActions.value = busyActions.value.filter((a) => a !== action);
 if (!busyActions.value.length) stopBusyTimer();
}

// --- state ---

const statusError = ref("");
const actionError = ref("");
const actionSuccess = ref("");
const probeOutput = ref("");
const directoryInput = ref(null);
const requirementFileInput = ref(null);
const structuredCsvInput = ref(null);
const riskCsvInput = ref(null);
const coverageCsvInput = ref(null);
const strategyCsvInput = ref(null);
const stateModelsCsvInput = ref(null);
const stateStatesCsvInput = ref(null);
const stateTransitionsCsvInput = ref(null);
const stateSequencesCsvInput = ref(null);
const blackBoxCsvInput = ref(null);
const whiteBoxCoverageCsvInput = ref(null);
const whiteBoxArtifactsCsvInput = ref(null);
const oracleCsvInput = ref(null);
const coverageReportCsvInput = ref(null);
const traceabilityCsvInput = ref(null);
const optimizedSuiteCsvInput = ref(null);
const selectedFiles = ref([]);
const selectedFolderName = ref("");
const githubRepoUrl = ref("https://github.com/octocat/Hello-World.git");
const workspaceImportMode = ref("local");
const workspacePickerOpen = ref(false);
const deployment = ref(null);
const remoteProjects = ref([]);
const requirementSourceType = ref("csv");
const requirementModule = ref("General");
const requirementCsvText = ref("");
const requirementPlainText = ref("");
const requirementManualText = ref("");
const selectedRequirementFileName = ref("");
const selectedStructuredCsvFileName = ref("");
const selectedCoverageCsvFileName = ref("");
const selectedRiskCsvFileName = ref("");
const selectedStrategyCsvFileName = ref("");
const importedRequirements = ref([]);
const structuredTableRows = ref([]);
const riskTableRows = ref([]);
const coverageTableRows = ref([]);
const coverageMappingRows = ref([]);
const coverageStrategyTableRows = ref([]);
const blackBoxTableRows = ref([]);
const detailedTestCaseRows = ref([]);
const detailedSolutionMode = ref("solution4");
const allDetailedSolutions = ref({});
const detailedSolutionSummaryRows = ref([]);
const whiteBoxCoverageTableRows = ref([]);
const stateModelTableRows = ref([]);
const stateStatesTableRows = ref([]);
const stateTransitionTableRows = ref([]);
const stateSequenceTableRows = ref([]);
const stateGeneratedTestCaseRows = ref([]);
const stateCoverageReportRows = ref([]);
const stateTraceabilityTableRows = ref([]);
const expandedExportTableIds = ref(["structured_requirements"]);
const codeDerivedCoverageItems = ref([]);
const whiteBoxTableRows = ref([]);
const oracleTableRows = ref([]);
const oracleSelectedReqId = ref("");
const oracleReqDescription = ref("");
const oracleTestDataInput = ref("");
const oracleTestStepsInput = ref("");
const optimizedSuiteRows = ref([]);
const reviewLogRows = ref([]);
const selectedStateCoverageCriterion = ref("All-State Coverage");
const transitionFilterModelId = ref("");
const sequenceFilterModelId = ref("");
const aiCoverageSummary = ref(null);
const aiCoverageGaps = ref([]);
const aiTraceabilityRows = ref([]);
const providerInfo = ref(null);
const testPlan = ref(null);
const testDesignSpecification = ref(null);
const integratedIeee829Document = ref(null);
const regenerationAdvice = ref({
 requirements: "",
 risk: "",
 coverage: "",
 strategy: "",
 blackbox: "",
 detailed: "",
 testPlan: "",
 testDesign: "",
 ieee829Document: "",
});
const busyStartedAt = ref(0);
const busyElapsedSeconds = ref(0);
const serverStatus = ref({
 configured: false,
 env_path: null,
 server: {
 host: "",
 user: "",
 model: "",
 remote_workdir: "",
 remote_projects_dir: "",
 },
 deepseek: {
 configured: false,
 base_url: "",
 model: "",
 timeout_seconds: 45,
 },
});

const apiBase = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const requestJson = createApiClient(apiBase);
const REMOTE_GENERATION_TIMEOUT_MS = 180000;
const REMOTE_DOCUMENT_TIMEOUT_MS = 300000;

async function requestJsonWithTimeout(path, options = {}, timeoutMs = 30000, label = "request") {
 const controller = new AbortController();
 const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);
 try {
 return await requestJson(path, { ...options, signal: controller.signal });
 } catch (error) {
 if (error?.name === "AbortError") {
 throw new Error(`${label} timed out after ${Math.round(timeoutMs / 1000)} seconds.`);
 }
 throw error;
 } finally {
 window.clearTimeout(timeoutId);
 }
}

function formatDocumentValue(value, fallback = "Not provided") {
 if (value == null || value === "") return fallback;
 if (Array.isArray(value)) {
 const rendered = value
 .map((item) => {
 if (item == null || item === "") return "";
 if (typeof item === "object") {
 return item.artifact || item.stage || item.phase || item.role || item.checkpoint || item.technique || item.requirement_id || Object.values(item).filter(Boolean).join(": ");
 }
 return String(item);
 })
 .filter(Boolean);
 return rendered.length ? rendered.join(" | ") : fallback;
 }
 if (typeof value === "object") {
 const rendered = Object.entries(value)
 .filter(([, item]) => item != null && item !== "")
 .map(([key, item]) => `${key}: ${Array.isArray(item) ? item.join(" | ") : item}`);
 return rendered.length ? rendered.join(" | ") : fallback;
 }
 return String(value);
}

function markdownValue(value, fallback = "") {
 if (value == null || value === "") return fallback;
 if (Array.isArray(value)) {
 const rendered = value.map((item) => markdownValue(item, "")).filter(Boolean);
 return rendered.join(" | ");
 }
 if (typeof value === "object") {
 return Object.entries(value)
 .filter(([, item]) => item != null && item !== "")
 .map(([key, item]) => `${key}: ${markdownValue(item, "")}`)
 .join(" | ");
 }
 return String(value);
}

function markdownTable(headers, rows) {
 const normalizedRows = (rows || []).filter((row) => row.some((cell) => markdownValue(cell, "").trim()));
 if (!normalizedRows.length) return "";
 const escapeCell = (value) => markdownValue(value, "").replace(/\|/g, "\\|").replace(/\n/g, " ");
 return [
 `| ${headers.join(" | ")} |`,
 `| ${headers.map(() => "---").join(" | ")} |`,
 ...normalizedRows.map((row) => `| ${row.map(escapeCell).join(" | ")} |`),
 ].join("\n");
}

function markdownList(items) {
 const rows = Array.isArray(items) ? items : splitDelimitedIds(items);
 const rendered = rows.map((item) => markdownValue(item, "")).filter(Boolean);
 return rendered.length ? rendered.map((item) => `- ${item}`).join("\n") : "- Not provided";
}

function renderTestPlanMarkdown(plan) {
 if (!plan || !Object.keys(plan).length) return "";
 if (typeof plan.markdown === "string" && plan.markdown.trim()) return plan.markdown;
 const context = plan.plan_context || {};
 const scope = plan.scope || {};
 const basis = plan.test_basis || {};
 const strategy = plan.test_strategy || {};
 const workflow = Array.isArray(plan.workflow_plan) ? plan.workflow_plan : [];
 const deliverables = Array.isArray(plan.deliverables) ? plan.deliverables : [];
 const roles = Array.isArray(plan.roles_and_responsibilities) ? plan.roles_and_responsibilities : [];
 const schedule = Array.isArray(plan.schedule_model) ? plan.schedule_model : [];
 const risks = Array.isArray(plan.risk_controls) ? plan.risk_controls : [];
 const approvals = Array.isArray(plan.review_and_approval) ? plan.review_and_approval : [];
 return [
 "# Test Plan",
 "",
 "## Context",
 "",
 markdownTable(["Field", "Value"], [
 ["Designer Intent", context.designer_intent],
 ["Source Basis", context.source_basis],
 ["Evidence Level", context.evidence_level],
 ]),
 "",
 "## Scope",
 "",
 "### In Scope",
 markdownList(scope.in_scope || plan.features_to_be_tested || plan.test_items),
 "",
 "### Out of Scope",
 markdownList(scope.out_of_scope || plan.features_not_to_be_tested),
 "",
 "### Assumptions",
 markdownList(scope.assumptions),
 "",
 "## Test Basis",
 "",
 markdownTable(["Field", "Value"], [
 ["Requirements Source", basis.requirements_source],
 ["Risk Source", basis.risk_source],
 ["Selected Techniques", basis.selected_techniques],
 ["Detailed Case Strategy", basis.detailed_case_strategy],
 ]),
 "",
 "## Test Strategy",
 "",
 markdownTable(["Field", "Value"], [
 ["Approach", strategy.approach || plan.approach],
 ["Prioritization Rule", strategy.prioritization_rule],
 ["Technique Use", strategy.technique_use],
 ]),
 "",
 "## Workflow Plan",
 "",
 markdownTable(["Order", "Stage", "Purpose", "Entry Inputs", "Exit Outputs", "Review Gate"], workflow.map((row) => [
 row.stage_order,
 row.stage,
 row.purpose,
 row.entry_inputs,
 row.exit_outputs,
 row.review_gate,
 ])),
 "",
 "## Criteria",
 "",
 "### Entry Criteria",
 markdownList(plan.entry_criteria),
 "",
 "### Exit Criteria",
 markdownList(plan.exit_criteria),
 "",
 "### Suspension and Resumption Criteria",
 markdownList(plan.suspension_resumption_criteria),
 "",
 "## Deliverables",
 "",
 markdownTable(["Artifact", "Produced By Stage", "Acceptance Rule"], deliverables.map((row) => [
 row.artifact,
 row.produced_by_stage,
 row.acceptance_rule,
 ])),
 "",
 "## Environment and Data Needs",
 "",
 markdownList(plan.environment_and_data_needs),
 "",
 "## Roles and Responsibilities",
 "",
 markdownTable(["Role", "Responsibilities"], roles.map((row) => [row.role, row.responsibilities])),
 "",
 "## Schedule Model",
 "",
 markdownTable(["Phase", "Sequence Rule", "Dependency"], schedule.map((row) => [
 row.phase,
 row.sequence_rule,
 row.dependency,
 ])),
 "",
 "## Risk Controls",
 "",
 markdownTable(["Risk ID", "Concern", "Contingency"], risks.map((row) => [
 row.risk_id,
 row.concern,
 row.contingency,
 ])),
 "",
 "## Review and Approval",
 "",
 markdownTable(["Checkpoint", "Approver", "Evidence Required"], approvals.map((row) => [
 row.checkpoint,
 row.approver,
 row.evidence_required,
 ])),
 ].filter((part) => part !== "").join("\n");
}

function renderOverviewDesignMarkdown(design) {
 if (!design || !Object.keys(design).length) return "";
 if (typeof design.markdown === "string" && design.markdown.trim()) return design.markdown;
 const context = design.design_context || {};
 const scope = design.design_scope || {};
 const inputs = design.design_inputs || {};
 const workflow = Array.isArray(design.workflow_design) ? design.workflow_design : [];
 const trace = Array.isArray(design.requirement_risk_trace) ? design.requirement_risk_trace : [];
 const techniques = Array.isArray(design.technique_design) ? design.technique_design : [];
 const coverage = design.coverage_model || {};
 const detailed = design.detailed_case_model || {};
 const result = design.result_analysis_model || {};
 return [
 "# Overview Design",
 "",
 "## Context",
 "",
 markdownTable(["Field", "Value"], [
 ["Objective", context.objective],
 ["Designer Intent", context.designer_intent],
 ["Workflow Rule", context.workflow_rule],
 ["Design Level", context.design_level],
 ]),
 "",
 "## Design Scope",
 "",
 markdownTable(["Field", "Value"], [
 ["Features Covered", scope.features_covered],
 ["Requirement IDs", scope.requirement_ids],
 ["Risk IDs", scope.risk_ids],
 ]),
 "",
 "## Design Inputs",
 "",
 markdownTable(["Input", "Value"], Object.entries(inputs).map(([key, value]) => [key, value])),
 "",
 "## Workflow Design",
 "",
 markdownTable(["Order", "Stage", "Input Artifacts", "Design Rule", "Output Artifacts"], workflow.map((row) => [
 row.stage_order,
 row.stage,
 row.input_artifacts,
 row.design_rule,
 row.output_artifacts,
 ])),
 "",
 "## Requirement-Risk Trace",
 "",
 markdownTable(["Requirement ID", "Risk ID", "Priority", "Feature", "Design Response"], trace.map((row) => [
 row.requirement_id,
 row.risk_id,
 row.priority,
 row.feature,
 row.design_response,
 ])),
 "",
 "## Technique Design",
 "",
 markdownTable(["Technique", "Suitability", "Coverage Dimension", "Label Prefix"], techniques.map((row) => [
 row.technique,
 row.suitability,
 row.coverage_dimension,
 row.output_label_prefix,
 ])),
 "",
 "## Coverage Model",
 "",
 markdownTable(["Field", "Value"], [
 ["ID Policy", coverage.id_policy],
 ["Mapping Policy", coverage.mapping_policy],
 ["Coverage Item Count", coverage.coverage_item_count],
 ["Coverage Mapping Count", coverage.coverage_mapping_count],
 ["Required Fields", coverage.required_fields],
 ]),
 "",
 "## Detailed Case Model",
 "",
 markdownTable(["Field", "Value"], [
 ["Mode", detailed.mode],
 ["Name", detailed.name],
 ["Detailed Test Case Count", detailed.detailed_test_case_count],
 ["Generation Rule", detailed.generation_rule],
 ["Required Fields", detailed.required_fields],
 ]),
 "",
 "## Pass/Fail and Oracle Model",
 "",
 markdownList(design.pass_fail_oracle_model),
 "",
 "## Review Controls",
 "",
 markdownList(design.review_controls),
 "",
 "## Traceability Matrix Model",
 "",
 markdownTable(["Field", "Value"], [
 ["Basis", result.basis],
 ["Input Artifacts", result.input_artifacts],
 ["Must Not Invent", result.must_not_invent],
 ]),
 "",
 "## Assumptions and Constraints",
 "",
 markdownList(design.assumptions_and_constraints),
 ].filter((part) => part !== "").join("\n");
}

function escapeHtml(value) {
 return String(value ?? "")
 .replace(/&/g, "&amp;")
 .replace(/</g, "&lt;")
 .replace(/>/g, "&gt;")
 .replace(/"/g, "&quot;")
 .replace(/'/g, "&#39;");
}

function renderInlineMarkdown(value) {
 return escapeHtml(value)
 .replace(/`([^`]+)`/g, "<code>$1</code>")
 .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
}

function splitMarkdownTableRow(line) {
 const cells = [];
 let current = "";
 let escaping = false;
 const trimmed = String(line || "").trim();
 const content = trimmed.startsWith("|") && trimmed.endsWith("|") ? trimmed.slice(1, -1) : trimmed;
 for (const char of content) {
 if (escaping) {
 current += char;
 escaping = false;
 continue;
 }
 if (char === "\\") {
 escaping = true;
 continue;
 }
 if (char === "|") {
 cells.push(current.trim());
 current = "";
 continue;
 }
 current += char;
 }
 cells.push(current.trim());
 return cells;
}

function isMarkdownTableSeparator(line) {
 const cells = splitMarkdownTableRow(line);
 return cells.length > 1 && cells.every((cell) => /^:?-{3,}:?$/.test(cell.trim()));
}

function renderMarkdownTable(lines, startIndex) {
 const headers = splitMarkdownTableRow(lines[startIndex]);
 const rows = [];
 let index = startIndex + 2;
 while (index < lines.length && /^\s*\|/.test(lines[index])) {
 rows.push(splitMarkdownTableRow(lines[index]));
 index += 1;
 }
 const headerHtml = headers.map((cell) => `<th>${renderInlineMarkdown(cell)}</th>`).join("");
 const bodyHtml = rows.map((row) => `<tr>${headers.map((_, cellIndex) => `<td>${renderInlineMarkdown(row[cellIndex] || "")}</td>`).join("")}</tr>`).join("");
 return {
 html: `<div class="markdown-table-wrap"><table><thead><tr>${headerHtml}</tr></thead><tbody>${bodyHtml}</tbody></table></div>`,
 nextIndex: index,
 };
}

function renderMarkdownToHtml(markdown) {
 const lines = String(markdown || "").replace(/\r\n/g, "\n").split("\n");
 const html = [];
 let index = 0;
 while (index < lines.length) {
 const line = lines[index];
 if (!line.trim()) {
 index += 1;
 continue;
 }
 const heading = /^(#{1,6})\s+(.+)$/.exec(line);
 if (heading) {
 const level = Math.min(heading[1].length, 4);
 html.push(`<h${level}>${renderInlineMarkdown(heading[2])}</h${level}>`);
 index += 1;
 continue;
 }
 if (/^\s*\|/.test(line) && index + 1 < lines.length && isMarkdownTableSeparator(lines[index + 1])) {
 const rendered = renderMarkdownTable(lines, index);
 html.push(rendered.html);
 index = rendered.nextIndex;
 continue;
 }
 if (/^\s*-\s+/.test(line)) {
 const items = [];
 while (index < lines.length && /^\s*-\s+/.test(lines[index])) {
 items.push(lines[index].replace(/^\s*-\s+/, ""));
 index += 1;
 }
 html.push(`<ul>${items.map((item) => `<li>${renderInlineMarkdown(item)}</li>`).join("")}</ul>`);
 continue;
 }
 if (/^\s*\d+\.\s+/.test(line)) {
 const items = [];
 while (index < lines.length && /^\s*\d+\.\s+/.test(lines[index])) {
 items.push(lines[index].replace(/^\s*\d+\.\s+/, ""));
 index += 1;
 }
 html.push(`<ol>${items.map((item) => `<li>${renderInlineMarkdown(item)}</li>`).join("")}</ol>`);
 continue;
 }
 const paragraph = [line.trim()];
 index += 1;
 while (
 index < lines.length
 && lines[index].trim()
 && !/^(#{1,6})\s+/.test(lines[index])
 && !/^\s*\|/.test(lines[index])
 && !/^\s*-\s+/.test(lines[index])
 && !/^\s*\d+\.\s+/.test(lines[index])
 ) {
 paragraph.push(lines[index].trim());
 index += 1;
 }
 html.push(`<p>${renderInlineMarkdown(paragraph.join(" "))}</p>`);
 }
 return html.join("");
}

const navIconDefs = {
 workflow: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>`,
 concepts: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
 docs: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h9l5 5v13a1 1 0 0 1-1 1H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M14 3v6h6"/><path d="M8 13h8"/><path d="M8 17h8"/></svg>`,
 testplan: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h9l5 5v13a1 1 0 0 1-1 1H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M14 3v6h6"/><path d="M8 13h7"/><path d="M8 17h5"/></svg>`,
 overview: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16"/><path d="M4 12h16"/><path d="M4 19h16"/><circle cx="7" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="17" cy="19" r="1"/></svg>`,
 requirements: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,
 risk: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 4v5c0 5-3.3 8.5-8 9-4.7-.5-8-4-8-9V7l8-4z"/><path d="M12 8v5"/><path d="M12 17h.01"/></svg>`,
 coverage: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
 strategy: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V4"/><path d="M4 6h13l-2 4 2 4H4"/><path d="M8 20h8"/></svg>`,
 blackbox: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>`,
 detailed: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 6h13"/><path d="M8 12h13"/><path d="M8 18h13"/><path d="M3 6h.01"/><path d="M3 12h.01"/><path d="M3 18h.01"/></svg>`,
 whitecoverage: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 12l2 2 4-5"/><path d="M21 12a9 9 0 1 1-4.5-7.8"/><path d="M21 3v6h-6"/></svg>`,
 statemodel: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
 oracle: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>`,
 analysis: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>`,
 suite: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`,
 export: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
};

const brandIcon = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><path d="M8 15h8"/><path d="M8 19h8"/><path d="M12 11v8"/></svg>`;

function navIcon(key) {
 return navIconDefs[key] || "";
}

const navItems = [
 { key: "workflow", shortLabel: "Flow", eyebrow: "Step 0", title: "Workflow Overview", hint: "Connect every module into one workflow" },
 { key: "requirements", shortLabel: "Requirements", eyebrow: "Core 1", title: "Requirement Import", hint: "Import raw requirements and output the structured requirement table" },
 { key: "risk", shortLabel: "Risk", eyebrow: "Core 2", title: "Risk Analysis", hint: "Analyze structured requirements and output requirement-level risk rows" },
 { key: "testplan", shortLabel: "Test Plan", eyebrow: "Core 3", title: "Test Plan", hint: "Generate the English Test Plan from requirements and risk" },
 { key: "overview", shortLabel: "Overview", eyebrow: "Core 4", title: "Overview Design", hint: "Generate the front-loaded overview design before downstream test artifacts" },
 { key: "blackbox", shortLabel: "Black Box", eyebrow: "Core 5", title: "Black-Box Testing", hint: "Generate EP/BV/DT black-box cases from requirements and risk" },
 { key: "coverage", shortLabel: "Coverage", eyebrow: "Core 6", title: "Coverage Identification", hint: "Identify CI and EP/BV/DT coverage labels from black-box cases" },
 { key: "detailed", shortLabel: "Detailed", eyebrow: "Core 7", title: "Detailed Tests", hint: "Generate and compare four detailed-test solutions" },
 { key: "analysis", shortLabel: "Traceability", eyebrow: "Core 8", title: "Traceability Matrix", hint: "Inspect requirement, coverage item, and test-case traceability" },
 { key: "statemodel", shortLabel: "White Box", eyebrow: "Optional", title: "White-Box Modeling", hint: "Generate state, transition, sequence, and white-box test case tables" },
 { key: "oracle", shortLabel: "Oracle", eyebrow: "Optional", title: "Test Oracle Generation", hint: "Generate reviewable expected results and oracle rationale" },
 { key: "export", shortLabel: "Export", eyebrow: "Export", title: "Export Test Artifacts", hint: "Export the populated workflow artifacts" },
];

const testingConcepts = [
 { name: "Test Plan", category: "Test Documentation", stage: "DOC 1.0", output: "test_plan", purpose: "Define plan context, scope, test basis, strategy, workflow gates, entry/exit criteria, deliverables, environment/data needs, roles, schedule model, risk controls, and review checkpoints." },
 { name: "Overview Design", category: "Test Documentation", stage: "DOC 2.0", output: "test_design_specification", purpose: "Describe the front-loaded overview design through context, inputs, workflow design, requirement-risk traceability, fixed technique design, planned coverage model, detailed-case model, and traceability basis." },
 { name: "Requirement Structuring", category: "Input Modeling", stage: "FR 1.0", output: "Structured Requirements Table", purpose: "Organize CSV, text, or manual input into a compact table: requirement ID, description, input fields, ranges/conditions, and expected actions." },
 { name: "Risk Analysis", category: "Risk-Based Testing", stage: "FR 2.0", output: "Risk Register", purpose: "Assign risk ID, score, priority, category, and rationale so high-risk requirements drive coverage and suite ordering." },
 { name: "Equivalence Partitioning", category: "Black-Box Technique", stage: "FR 3.0", output: "Coverage Items / Test Cases", purpose: "Use for valid/invalid inputs, user states, permission classes, and other discrete categories so we do not end up with only one happy path." },
 { name: "Boundary Value Analysis", category: "Black-Box Technique", stage: "FR 3.0", output: "Boundary Test Cases", purpose: "Use for boundary-sensitive cases such as lengths, attempt counts, numeric ranges, and thresholds like password length, failure count, or captcha expiration." },
 { name: "Decision Table Testing", category: "Black-Box Technique", stage: "FR 3.0", output: "Condition Combination Cases", purpose: "Use for business rules where multiple conditions determine the outcome, such as Ajax/non-Ajax, not logged in/session timeout, or captcha enabled/disabled." },
 { name: "Coverage Mapping", category: "Evidence Chain", stage: "FR 4.0", output: "CI ID / EP-BV-DT Label Mapping", purpose: "Identify coverage items after black-box generation, keep CI IDs for compatibility, and expose EP/BV/DT labels for the traceability matrix." },
 { name: "Detailed Test Design", category: "Test Design", stage: "FR 5.0", output: "detailed_test_cases", purpose: "Generate executable detailed test cases with source black-box IDs, covered coverage items, steps, data, expected results, and isolation strategy." },
 { name: "Traceability Matrix", category: "Outcome Evaluation", stage: "FR 6.0", output: "Traceability Matrix", purpose: "Calculate coverage rate, technique statistics, coverage gaps, and traceability from coverage items and detailed tests." },
];

const promptTemplates = [
 { id: "ieee829-test-plan", layer: "Remote skill required", use: "Test Plan", contract: "test_plan", prompt: "Generate an English Test Plan with plan_context, scope, test_basis, test_strategy, workflow_plan, criteria, deliverables, roles, risk controls, and review gates." },
 { id: "ieee829-test-design", layer: "Remote skill required", use: "Overview Design", contract: "test_design_specification", prompt: "Generate the front-loaded overview design with design_context, design_inputs, workflow_design, requirement_risk_trace, technique_design, coverage_model, detailed_case_model, and result_analysis_model." },
 { id: "ieee829-document-assembly", layer: "Remote skill required", use: "Integrated Document", contract: "integrated_ieee829_document", prompt: "Assemble Test Plan, Overview Design, workflow evidence, and traceability matrix results into one English Markdown document." },
 { id: "requirement-structuring", layer: "Remote skill driven", use: "Requirement Structuring", contract: "structured_requirements[]", prompt: "Output Requirement ID, Requirement, Input Fields, Conditions, and Expected Action." },
 { id: "risk-prioritization", layer: "Remote skill driven", use: "Risk Analysis", contract: "risk_analysis[]", prompt: "Output Risk ID, Requirement, Area, Requirement-Derived Risk Statement, L, I, Score, Priority, and Design Response." },
 { id: "black-box-test-design", layer: "Remote skill driven", use: "Black-Box Test Cases", contract: "black_box_test_cases[]", prompt: "Use structured requirements and risk analysis to generate EP/BV/DT cases before coverage identification." },
 { id: "coverage-identification", layer: "Remote skill required", use: "Coverage Identification", contract: "coverage_items[] / coverage_mappings[]", prompt: "Read black-box cases, assign CI IDs plus EP/BV/DT labels, and map labels to test case IDs." },
 { id: "detailed-test-generation", layer: "Remote skill required", use: "Detailed Tests", contract: "detailed_test_cases[]", prompt: "Generate the selected detailed-test solution with source black-box IDs, coverage items, steps, data, expected results, and isolation strategy." },
 { id: "result-analysis", layer: "Deterministic local analysis", use: "Traceability Matrix", contract: "coverage_summary / mapping_matrix / traceability_rows", prompt: "Calculate coverage rate, gaps, technique statistics, and traceability rows from detailed tests and coverage mappings." },
];

const priorityOptions = ["High", "Medium", "Low"];
const detailedSolutionOptions = [
 { value: "solution1", label: "Atomic Coverage Isolation", shortLabel: "ACI", hint: "One case per coverage item", isolationLevel: "Highest" },
 { value: "solution2", label: "Optimized Coverage Suite", shortLabel: "OCS", hint: "Optimized grouping", isolationLevel: "Medium" },
 { value: "solution3", label: "Maximum Isolation Suite", shortLabel: "MIS", hint: "Highest isolation", isolationLevel: "Highest" },
 { value: "solution4", label: "Balanced Coverage Suite", shortLabel: "BCS", hint: "Recommended balance", isolationLevel: "High" },
];
const coverageStatusOptions = ["Uncovered", "Partially Covered", "Covered", "Expected xfail"];
const testLevelOptions = ["Unit", "Integration", "System", "Acceptance"];
const testTypeOptions = ["Functional", "Security", "Performance", "Usability", "Reliability"];
const executionStatusOptions = ["Not Run", "Pass", "Fail", "Blocked", "Skipped"];
const isoBlackBoxTechniques = [
 "Equivalence Partitioning",
 "Boundary Value Analysis",
 "Decision Table Testing",
 "State Transition Testing",
 "Classification Tree Method",
 "Cause-Effect Graphing",
 "Combinatorial Test Design",
 "Scenario Testing",
 "Random Testing",
 "Syntax Testing",
 "Requirements-Based Testing",
];

const blackBoxMethodOptions = isoBlackBoxTechniques;
const oracleReviewOptions = ["No", "Yes"];

const workflowStages = [
 {
 id: "requirements",
 lane: "common",
 step: "Step 1",
 title: "Requirement Structuring",
 copy: "Import CSV, plain text, or manual input, normalize IDs and generate a compact structured requirements table.",
 outputs: "Structured Requirements Table",
 },
 {
 id: "requirement-risk",
 lane: "common",
 step: "Step 2",
 title: "Risk Analysis",
 copy: "Analyze structured requirements into requirement-derived risks with likelihood, impact, priority, and design response.",
 outputs: "Risk Analysis Table",
 },
 {
 id: "test-plan",
 lane: "common",
 step: "Step 3",
 title: "Test Plan",
 copy: "Generate the English Test Plan from structured requirements, risk analysis, and fixed system design rules.",
 outputs: "Test Plan",
 },
 {
 id: "overview-design",
 lane: "common",
 step: "Step 4",
 title: "Overview Design",
 copy: "Generate the front-loaded overview design before coverage and executable test cases are produced.",
 outputs: "Overview Design",
 },
 {
 id: "blackbox",
 lane: "common",
 step: "Step 5",
 title: "Black-Box Test Case Generation",
 copy: "Generate initial ISO 29119-4 black-box cases from structured requirements and risk analysis, covering EP, BV, and DT.",
 outputs: "Black-Box Test Case Table",
 },
 {
 id: "coverage",
 lane: "common",
 step: "Step 6",
 title: "Coverage Item Identification",
 copy: "Identify CI coverage items from black-box cases and assign EP/BV/DT labels; traceability evidence is reviewed in Traceability Matrix.",
 outputs: "Coverage Items",
 },
 {
 id: "detailed",
 lane: "common",
 step: "Step 7",
 title: "Detailed Test Case Generation",
 copy: "Generate executable detailed cases for the selected solution.",
 outputs: "Detailed Test Case Table / Solution Summary",
 },
 {
 id: "analysis",
 lane: "common",
 step: "Step 8",
 title: "Traceability Matrix",
 copy: "Analyze coverage rate, technique coverage statistics, gaps, traceability, and result summary from detailed tests.",
 outputs: "Traceability Matrix",
 },
 {
 id: "whitebox-tests",
 lane: "whitebox",
 step: "Optional",
 title: "White-Box State Modeling",
 copy: "Generate document-aligned states, transitions, optimal sequences, and white-box model cases as supplementary evidence.",
 outputs: "State / Transition / Sequence / White-Box Case Tables",
 },
 {
 id: "oracle",
 lane: "whitebox",
 step: "Optional",
 title: "Test Oracle Generation",
 copy: "Generate evidence-backed expected results and oracle rationale for test execution review.",
 outputs: "Test Oracle Table",
 },
 {
 id: "export",
 lane: "common",
 step: "Export",
 title: "Export Test Artifacts",
 copy: "Export the populated workflow evidence package and optional artifacts.",
 outputs: "CSV / JSON Evidence Package",
 },
];

const workflowStatusById = computed(() => ({
 requirements: structuredTableRows.value.length ? "Completed" : currentRequirementContent.value.trim() ? "In Progress" : "Not Started",
 "requirement-risk": riskTableRows.value.length ? "Completed" : structuredTableRows.value.length ? "In Progress" : "Not Started",
 "test-plan": testPlan.value ? "Completed" : riskTableRows.value.length ? "In Progress" : "Not Started",
 "overview-design": testDesignSpecification.value ? "Completed" : riskTableRows.value.length ? "In Progress" : "Not Started",
 blackbox: blackBoxTableRows.value.length ? "Completed" : (structuredTableRows.value.length && riskTableRows.value.length) ? "In Progress" : "Not Started",
 coverage: coverageTableRows.value.length ? "Completed" : blackBoxTableRows.value.length ? "In Progress" : "Not Started",
 detailed: detailedTestCaseRows.value.length ? "Completed" : coverageTableRows.value.length ? "In Progress" : "Not Started",
 analysis: effectiveTraceabilityRows.value.length || aiCoverageSummary.value ? "Completed" : detailedTestCaseRows.value.length ? "In Progress" : "Not Started",
 "coverage-risk": coverageRiskRows.value.length ? "Completed" : coverageTableRows.value.length ? "In Progress" : "Not Started",
 strategy: coverageStrategyRows.value.length ? "Completed" : coverageTableRows.value.length ? "In Progress" : "Not Started",
 "whitebox-tests": (stateGeneratedTestCaseRows.value.length || stateSequenceTableRows.value.length) ? "Completed" : structuredTableRows.value.length ? "In Progress" : "Not Started",
 oracle: oracleTableRows.value.length ? "Completed" : blackBoxTableRows.value.length ? "In Progress" : "Not Started",
 suite: optimizedSuiteRows.value.length && reviewLogRows.value.length ? "Completed" : (blackBoxTableRows.value.length || stateGeneratedTestCaseRows.value.length || stateSequenceTableRows.value.length) ? "In Progress" : "Not Started",
 export: (testPlan.value || testDesignSpecification.value || structuredTableRows.value.length || riskTableRows.value.length || blackBoxTableRows.value.length || coverageTableRows.value.length || detailedTestCaseRows.value.length) ? "Ready to Export" : "Not Started",
}));

const workflowTimelineItems = computed(() => {
 const stageById = Object.fromEntries(workflowStages.map((stage) => [stage.id, stage]));
 return [
 { type: "stage", id: "requirements", step: "Step 1", stage: stageById.requirements },
 { type: "stage", id: "requirement-risk", step: "Step 2", stage: stageById["requirement-risk"] },
 { type: "stage", id: "test-plan", step: "Step 3", stage: stageById["test-plan"] },
 { type: "stage", id: "overview-design", step: "Step 4", stage: stageById["overview-design"] },
 { type: "stage", id: "blackbox", step: "Step 5", stage: stageById.blackbox },
 { type: "stage", id: "coverage", step: "Step 6", stage: stageById.coverage },
 { type: "stage", id: "detailed", step: "Step 7", stage: stageById.detailed },
 { type: "stage", id: "whitebox-tests", step: "Optional", stage: stageById["whitebox-tests"] },
 { type: "stage", id: "oracle", step: "Optional", stage: stageById.oracle },
 { type: "stage", id: "analysis", step: "Step 8", stage: stageById.analysis },
 { type: "stage", id: "export", step: "Export", stage: stageById.export },
 ].filter((item) => item.type === "branch" || item.stage);
});

const workflowMap = computed(() => {
 const stageById = Object.fromEntries(workflowStages.map((stage) => [stage.id, stage]));
 return {
 entry: [stageById.requirements].filter(Boolean),
 preparation: [stageById["requirement-risk"], stageById["test-plan"], stageById["overview-design"]].filter(Boolean),
 branches: [
  {
  id: "blackbox",
  label: "Main",
  title: "Black-Box Evidence",
  summary: "Generate the main evidence chain used by the export package.",
  stages: [stageById.blackbox, stageById.coverage, stageById.detailed].filter(Boolean),
  },
  {
  id: "whitebox",
  label: "Supplement",
  title: "White-Box Evidence",
  summary: "Generate optional state-model evidence for FR 4.0 and the detailed-design document.",
  stages: [stageById["whitebox-tests"], stageById.oracle].filter(Boolean),
  },
 ],
 merge: [stageById.analysis, stageById.export].filter(Boolean),
 };
});

function workflowTargetPage(stageId) {
 if (stageId === "whitebox-tests") return "statemodel";
 if (stageId === "requirement-risk") return "risk";
 if (stageId === "test-plan") return "testplan";
 if (stageId === "overview-design") return "overview";
 if (stageId === "detailed") return "detailed";
 if (stageId === "strategy") return "strategy";
 if (["coverage", "coverage-risk"].includes(stageId)) return "coverage";
 return stageId;
}

function workflowStatusClass(stageId) {
 const status = workflowStatusById.value[stageId];
 if (status === "Completed" || status === "Ready to Export") return "done";
 if (status === "In Progress") return "progress";
 return "todo";
}

function workflowTimelineStatus(item) {
 if (item.type === "stage") return workflowStatusById.value[item.stage.id];
 const statuses = item.stages.map((stage) => workflowStatusById.value[stage.id]);
 if (statuses.length && statuses.every((status) => status === "Completed" || status === "Ready to Export")) return "Completed";
 if (statuses.some((status) => status === "Completed" || status === "In Progress" || status === "Ready to Export")) return "In Progress";
 return "Not Started";
}

function workflowTimelineStatusClass(item) {
 const status = workflowTimelineStatus(item);
 if (status === "Completed" || status === "Ready to Export") return "done";
 if (status === "In Progress") return "progress";
 return "todo";
}

const pageMeta = computed(() => {
 if (page.value === "workflow") {
 return {
 eyebrow: "Workflow Map",
 title: "AutoTestDesign Workflow Workspace",
 copy: "Requirement structuring -> risk analysis -> test plan -> overview design -> black-box test cases -> coverage identification -> detailed test cases -> traceability matrix -> export.",
 };
 }
 if (page.value === "testplan") {
 return {
 eyebrow: "Test Plan",
 title: "Generate the English Test Plan.",
 copy: "This page plans scope, test basis, fixed techniques, workflow gates, deliverables, roles, and risk controls after requirement and risk analysis.",
 };
 }
 if (page.value === "overview") {
 return {
 eyebrow: "Overview Design",
 title: "Generate the front-loaded test overview design.",
 copy: "This page defines the design flow, fixed primary techniques, requirement-risk trace, planned coverage model, detailed-case model, and traceability basis before downstream test artifacts are generated.",
 };
 }
 if (page.value === "requirements") {
 return {
 eyebrow: "Requirement Import",
 title: "Import requirements and output the structured requirement table.",
 copy: "This core page outputs the document columns: Requirement ID, Requirement, Input Fields, Conditions, and Expected Action.",
 };
 }
 if (page.value === "risk") {
 return {
 eyebrow: "Risk Analysis",
 title: "Analyze requirement-derived risk from structured requirements.",
 copy: "This page outputs Risk ID, Requirement, Area, L, I, Score, Priority, and Design Response before coverage generation.",
 };
 }
 if (page.value === "coverage") {
 return {
 eyebrow: "Coverage Identification",
 title: "Identify coverage items from black-box test cases.",
 copy: "This page outputs Coverage ID, EP/BV/DT Label, Technique, Requirement, Risk, and Test Case mappings.",
 };
 }
 if (page.value === "strategy") {
 return {
 eyebrow: "Strategy Selection",
 title: "Select the best test strategy for each coverage item.",
 copy: "This page outputs Coverage ID, Requirement, Risk, Coverage Point, Selected Method, Criterion, and Target Coverage Level.",
 };
 }
 if (page.value === "blackbox") {
 return {
 eyebrow: "Black-Box Testing",
 title: "Generate EP/BV/DT black-box cases from requirements and risk.",
 copy: "This page outputs initial black-box cases before coverage identification; coverage relationships are recorded only in the next step's mapping table.",
 };
 }
 if (page.value === "detailed") {
 return {
 eyebrow: "Detailed Tests",
 title: "Generate executable detailed test cases.",
 copy: "Generate the selected detailed-test solution before traceability review.",
 };
 }
 if (page.value === "statemodel") {
 return {
 eyebrow: "White-Box Modeling",
 title: "Generate four white-box model tables with selectable coverage strategy.",
 copy: "All-State Coverage is selected by default; the selected criterion drives the sequence table while all four document tables remain visible.",
 };
 }
 if (page.value === "oracle") {
 return {
 eyebrow: "Test Oracle Generation",
 title: "Generate evidence-backed, reviewable expected results for test cases.",
 copy: "Generated expected results can be written back into the test case table directly.",
 };
 }
 if (page.value === "analysis") {
 return {
 eyebrow: "Traceability Matrix",
 title: "Review requirements, coverage items, and test-case links.",
 copy: "This page uses coverage items and detailed test cases as the main evidence for traceability.",
 };
 }
 if (page.value === "suite") {
 return {
 eyebrow: "Optimization & Human Review",
 title: "Tighten the test suite while keeping reviewer confirmation records.",
 copy: "This page covers test suite optimization and human review, making the interactive review evidence required for assessment explicitly exportable.",
 };
 }
 if (page.value === "export") {
 return {
 eyebrow: "Artifact Export",
 title: "Export test artifacts and traceability results.",
 copy: "All exportable files are collected here.",
 };
 }
 return {
 eyebrow: "Workspace",
 title: "AutoTestDesign Workspace",
 copy: "The top workspace area handles project onboarding, workspace switching, and runtime status confirmation.",
 };
});

const currentWorkspace = computed(() => deployment.value?.remote_project_dir || "No project has entered the workspace yet");
const environmentReadyLabel = computed(() => (serverStatus.value.configured ? "Server Ready" : "Waiting for Configuration"));
const activeSourceLabel = computed(() => ({ local: "Local Upload", github: "GitHub Clone", existing: "Existing Projects" }[deployment.value?.source] || "Not Selected"));
const activeProjectName = computed(() => deployment.value?.project_name || selectedFolderName.value || "No Project Selected");
const selectedFileSummary = computed(() => (!selectedFolderName.value ? "Use the browser directory picker to connect the whole project" : `${selectedFolderName.value} · ${selectedFiles.value.length} files`));
const currentRequirementContent = computed(() => {
 if (requirementSourceType.value === "csv") return requirementCsvText.value;
 if (requirementSourceType.value === "plain_text") return requirementPlainText.value;
 return requirementManualText.value;
});
const requirementSourceLabel = computed(() => ({ csv: "CSV", plain_text: "Plain Text", manual: "Direct Input" }[requirementSourceType.value] || "Not Selected"));
const conceptsSummary = computed(() => "This page places the testing theory, AI prompts, and exportable artifacts on one technical map: requirements are structured first, then flow through risk analysis, ISO 29119-4 black-box cases, coverage mapping, detailed test design, traceability matrix, and export.");
const conceptCategoryCount = computed(() => new Set(testingConcepts.map((item) => item.category)).size);
const promptContractCount = computed(() => new Set(promptTemplates.map((item) => item.contract)).size);
const documentSummary = computed(() => ({
 testPlanReady: Boolean(testPlan.value),
 testDesignReady: Boolean(testDesignSpecification.value),
 integratedReady: Boolean(integratedIeee829Document.value?.markdown),
 markdownLength: integratedIeee829Document.value?.markdown?.length || 0,
 language: integratedIeee829Document.value?.language || testPlan.value?.language || "en-US",
 format: integratedIeee829Document.value?.format || "Test Documentation",
}));
const renderedTestPlanMarkdown = computed(() => renderTestPlanMarkdown(testPlan.value));
const renderedOverviewDesignMarkdown = computed(() => renderOverviewDesignMarkdown(testDesignSpecification.value));
const renderedTestPlanHtml = computed(() => renderMarkdownToHtml(renderedTestPlanMarkdown.value));
const renderedOverviewDesignHtml = computed(() => renderMarkdownToHtml(renderedOverviewDesignMarkdown.value));
const testPlanDependencySummary = computed(() => ({
 requirementsReady: structuredTableRows.value.length > 0,
 riskReady: riskTableRows.value.length > 0,
 canGenerate: structuredTableRows.value.length > 0 && riskTableRows.value.length > 0,
}));
const overviewDependencySummary = computed(() => ({
 requirementsReady: structuredTableRows.value.length > 0,
 riskReady: riskTableRows.value.length > 0,
 canGenerate: structuredTableRows.value.length > 0 && riskTableRows.value.length > 0,
}));
const stateSequenceCount = computed(() => stateSequenceTableRows.value.length);
const filteredStateTransitions = computed(() => {
 if (!transitionFilterModelId.value) return stateTransitionTableRows.value;
 return stateTransitionTableRows.value.filter((row) => row.model_id === transitionFilterModelId.value);
});
const filteredStateSequences = computed(() => {
 if (!sequenceFilterModelId.value) return stateSequenceTableRows.value;
 return stateSequenceTableRows.value.filter((row) => row.model_id === sequenceFilterModelId.value);
});
const whiteBoxCount = computed(() => stateGeneratedTestCaseRows.value.length + stateSequenceTableRows.value.length);
const requirementSummary = computed(() => {
 const highPriority = structuredTableRows.value.filter((row) => row.test_priority === "High").length;
 const averageRisk = structuredTableRows.value.length
 ? Math.round(structuredTableRows.value.reduce((sum, row) => sum + (Number(row.risk_score) || 0), 0) / structuredTableRows.value.length)
 : 0;
 return {
 source: requirementSourceLabel.value,
 importedCount: importedRequirements.value.length,
 structuredCount: structuredTableRows.value.length,
 highPriority,
 averageRisk,
 contentLength: currentRequirementContent.value.length,
 };
});
const riskSummary = computed(() => {
 const rows = riskTableRows.value;
 const high = rows.filter((row) => row.priority === "High").length;
 const medium = rows.filter((row) => row.priority === "Medium").length;
 const low = rows.filter((row) => row.priority === "Low").length;
 const averageRisk = rows.length
 ? Math.round(rows.reduce((sum, row) => sum + (Number(row.score) || 0), 0) / rows.length)
 : 0;
 return {
 total: rows.length,
 high,
 medium,
 low,
 averageRisk,
 categories: new Set(rows.map((row) => row.area).filter(Boolean)).size,
 };
});
const coverageSummary = computed(() => {
 const methods = new Set(coverageTableRows.value.map((row) => row.method || row.suggested_test_method).filter(Boolean));
 const labels = new Set(coverageTableRows.value.map((row) => row.coverage_label).filter(Boolean));
 return {
 requirements: blackBoxTableRows.value.length,
 risks: coverageMappingRows.value.length,
 coverageItems: coverageTableRows.value.length,
 highPriority: coverageTableRows.value.filter((row) => row.test_priority === "High").length,
 methodCount: methods.size,
 labelCount: labels.size,
 linkedItems: coverageTableRows.value.filter((row) => splitDelimitedIds(row.linked_test_cases).length).length,
 uncovered: coverageTableRows.value.filter((row) => row.coverage_status !== "Covered").length,
 };
});
const strategySummary = computed(() => {
 const methods = new Set(coverageStrategyRows.value.map((row) => row.selected_method || row.suggested_test_method).filter(Boolean));
 return {
 coverageItems: coverageTableRows.value.length,
 strategies: coverageStrategyRows.value.length,
 methodCount: methods.size,
 };
});
const blackBoxSummary = computed(() => {
 const methods = new Set(blackBoxTableRows.value.map((row) => row.technique || row.test_method).filter(Boolean));
 const mappingIds = new Set(coverageMappingRows.value.flatMap((row) => splitDelimitedIds(row.coverage_id)));
 return {
 coverageItems: structuredTableRows.value.length,
 testCases: blackBoxTableRows.value.length,
 highPriority: blackBoxTableRows.value.filter((row) => (row.priority || row.test_priority) === "High").length,
 methodCount: methods.size,
 mappedItems: mappingIds.size,
 expectedReady: blackBoxTableRows.value.filter((row) => String(row.expected_result || "").trim()).length,
 };
});
const detailedTestSummary = computed(() => {
 const coveredIds = new Set(detailedTestCaseRows.value.flatMap((row) => splitDelimitedIds(row.covered_coverage_items)));
 const averageCoverage = detailedTestCaseRows.value.length ? (coveredIds.size / detailedTestCaseRows.value.length).toFixed(1) : "0.0";
 return {
 coverageItems: coverageTableRows.value.length,
 detailedCases: detailedTestCaseRows.value.length,
 averageCoverage,
  uncovered: Math.max(0, coverageTableRows.value.length - coveredIds.size),
 };
});
const selectedDetailedSolutionLabel = computed(() => {
 const option = detailedSolutionOptions.find((item) => item.value === detailedSolutionMode.value);
 return option ? option.label : "Atomic Coverage Isolation";
});
const selectedDetailedSolutionSummary = computed(() => (
 detailedSolutionSummaryRows.value.find((row) => row.mode === detailedSolutionMode.value) || null
));
const allDetailedSolutionsExport = computed(() => {
 const entries = {};
 Object.entries(allDetailedSolutions.value || {}).forEach(([mode, payload]) => {
  const rows = Array.isArray(payload?.test_cases) ? payload.test_cases : [];
  entries[mode] = {
   mode: payload?.mode || mode,
   name: payload?.name || mode,
   summary: payload?.summary || detailedSolutionSummaryRows.value.find((row) => row.mode === mode) || null,
   test_cases: mode === detailedSolutionMode.value ? serializeDetailedTestRows(detailedTestCaseRows.value) : serializeDetailedTestRows(rows),
  };
 });
 return entries;
});
const whiteCoverageSummary = computed(() => {
 const sourceFiles = new Set(whiteBoxCoverageTableRows.value.map((row) => row.source_file).filter(Boolean));
 return {
 requirements: structuredTableRows.value.length,
 items: whiteBoxCoverageTableRows.value.length,
 sourceFiles: sourceFiles.size,
 highPriority: whiteBoxCoverageTableRows.value.filter((row) => row.test_priority === "High").length,
 branches: whiteBoxCoverageTableRows.value.filter((row) => String(row.branch_or_path || "").trim()).length,
 linkedTests: whiteBoxCoverageTableRows.value.filter((row) => splitDelimitedIds(row.linked_white_box_tests).length).length,
 };
});
const stateModelSummary = computed(() => {
 const tracedTransitions = stateTransitionTableRows.value.filter((row) => row.trace_status === "traced").length;
 const exceptionTransitions = stateTransitionTableRows.value.filter((row) => row.transition_type === "exception").length;
 const codeOnlyTransitions = stateTransitionTableRows.value.filter((row) => row.trace_status === "code_only" || row.trace_status === "conflict").length;
 const sequenceTypes = new Set(stateSequenceTableRows.value.map((row) => row.coverage_criterion || row.sequence_type).filter(Boolean));
 return {
 modelCount: stateStatesTableRows.value.length + stateTransitionTableRows.value.length + stateSequenceTableRows.value.length + stateGeneratedTestCaseRows.value.length,
 stateCount: stateStatesTableRows.value.length,
 transitionCount: stateTransitionTableRows.value.length,
 sequenceCount: stateSequenceTableRows.value.length,
 generatedCaseCount: stateGeneratedTestCaseRows.value.length,
 tracedTransitions,
 exceptionTransitions,
 codeOnlyTransitions,
 sequenceTypeCount: sequenceTypes.size,
 };
});
const oracleReviewCount = computed(() => oracleTableRows.value.filter((item) => item.review_required === "Yes").length);
const oracleSummary = computed(() => ({
 blackBoxCases: blackBoxTableRows.value.length,
 whiteBoxArtifacts: stateGeneratedTestCaseRows.value.length,
 oracles: oracleTableRows.value.length,
 reviewRequired: oracleReviewCount.value,
 syncedExpected: blackBoxTableRows.value.filter((row) => String(row.expected_result || "").trim()).length,
 selectedInput: oracleSelectedReqId.value || (oracleReqDescription.value.trim() ? "Manual Input" : "Not Selected"),
}));
const allCoverageRows = computed(() => coverageTableRows.value);
const coverageRiskRows = computed(() => coverageTableRows.value.map((row) => {
 const score = Number(row.risk_score) || 50;
 const likelihood = Math.max(1, Math.min(5, Math.round(score / 20) || 1));
 const impact = /owner|vote|accept|ajax|post|permission|auth|script|xss/i.test(`${row.test_point} ${row.coverage_dimension}`)
 ? 5
 : /boundary|condition|method/i.test(`${row.test_point} ${row.coverage_dimension}`)
 ? 4
 : 3;
 return {
 coverage_item_id: row.id,
 requirement_id: row.requirement_id,
 risk_id: row.risk_id,
 likelihood,
 impact,
 score,
 matrix_score: likelihood * impact,
 priority: row.test_priority || (score >= 75 ? "High" : score >= 45 ? "Medium" : "Low"),
 rationale: `Coverage item risk inherits ${row.risk_id || "requirement risk"} and is adjusted by coverage dimension and business sensitivity.`,
 };
}));
const coverageStrategyRows = computed(() => coverageStrategyTableRows.value);
const stageSummaryRows = computed(() => [
 { stage_order: 1, stage: "Requirement Structuring", input_counts: importedRequirements.value.length || currentRequirementContent.value.length, output_counts: structuredTableRows.value.length, duration_seconds: "", designer_review_record: "Designer can edit structured requirement rows before coverage generation." },
 { stage_order: 2, stage: "Risk Analysis", input_counts: structuredTableRows.value.length, output_counts: riskTableRows.value.length, duration_seconds: "", designer_review_record: "Requirement-derived risk rows are editable before black-box generation." },
 { stage_order: 3, stage: "Black-Box Test Case Generation", input_counts: structuredTableRows.value.length + riskTableRows.value.length, output_counts: blackBoxTableRows.value.length, duration_seconds: "", designer_review_record: "Initial EP/BV/DT cases remain editable before coverage identification." },
 { stage_order: 4, stage: "Coverage Item Identification", input_counts: blackBoxTableRows.value.length, output_counts: coverageTableRows.value.length, duration_seconds: "", designer_review_record: "Coverage IDs, labels, and mappings can be reviewed before detailed test generation." },
 { stage_order: 5, stage: "Detailed Test Case Generation", input_counts: coverageTableRows.value.length + blackBoxTableRows.value.length, output_counts: detailedTestCaseRows.value.length, duration_seconds: "", designer_review_record: `Detailed tests use ${selectedDetailedSolutionLabel.value}; generation runs only for the selected solution.` },
 { stage_order: 6, stage: "Traceability Matrix", input_counts: coverageTableRows.value.length + detailedTestCaseRows.value.length, output_counts: effectiveTraceabilityRows.value.length, duration_seconds: "", designer_review_record: "Coverage gaps, technique statistics, and traceability rows drive final analysis." },
]);
const optimizedCoverageIds = computed(() => new Set(optimizedSuiteRows.value.flatMap((item) => splitDelimitedIds(item.coverage_item_id || item.related_coverage_items))));
const optimizedSummary = computed(() => {
 const allRows = [...blackBoxTableRows.value, ...stateGeneratedTestCaseRows.value, ...stateSequenceTableRows.value];
 const originalCoverage = new Set(allRows.flatMap((item) => splitDelimitedIds(item.coverage_item_id || item.related_coverage_items)));
 const highPriority = optimizedSuiteRows.value.filter((item) => (item.priority || item.test_priority) === "High").length;
 return {
 originalCount: allRows.length,
 optimizedCount: optimizedSuiteRows.value.length,
 removedCount: Math.max(0, allRows.length - optimizedSuiteRows.value.length),
 coverageKept: originalCoverage.size ? `${((optimizedCoverageIds.value.size / originalCoverage.size) * 100).toFixed(1)}%` : "0%",
 highPriority,
 };
});
const traceabilityRows = computed(() => {
 const detailedCases = detailedTestCaseRows.value || [];
 return allCoverageRows.value.map((coverageRow) => {
 const coverageId = coverageRow.coverage_id || coverageRow.id;
 const mapping = coverageMappingRows.value.find((row) => row.coverage_id === coverageId);
 const mappedIds = splitDelimitedIds(mapping?.test_case_ids);
 const linkedIds = [...new Set(mappedIds.filter(Boolean))];
 const detailedIds = detailedCases
 .filter((testCase) => splitDelimitedIds(testCase.covered_coverage_items).includes(coverageId))
 .map((item) => item.test_case_id || item.id)
 .filter(Boolean);
 const resolvedStatus = linkedIds.length
 ? (coverageRow.coverage_status === "Partially Covered" ? "Partially Covered" : "Covered")
 : "Uncovered";
 return {
 requirement_id: coverageRow.requirement_id || coverageRow.requirement,
 risk_id: coverageRow.risk_id || riskIdForRequirement(coverageRow.requirement_id),
 coverage_item_id: coverageId,
 coverage_label: coverageRow.coverage_label || mapping?.coverage_label || "",
 test_method: coverageRow.suggested_test_method || coverageRow.coverage_dimension || "Not Selected",
 test_case_ids: linkedIds.join(" | ") || "None",
 detailed_test_case_ids: detailedIds.join(" | ") || "None",
 coverage_status: resolvedStatus,
 test_point: coverageRow.test_point || coverageRow.branch_or_path || coverageRow.code_evidence,
 };
 });
});
const analysisSummary = computed(() => {
 const rows = traceabilityRows.value;
 const total = rows.length;
 const covered = rows.filter((item) => item.coverage_status === "Covered").length;
 const partiallyCovered = rows.filter((item) => item.coverage_status === "Partially Covered").length;
 const uncovered = rows.filter((item) => item.coverage_status === "Uncovered").length;
 const highRiskRequirements = new Set(structuredTableRows.value.filter((item) => item.test_priority === "High").map((item) => item.id));
 const coveredHighRiskRequirements = new Set(
 rows.filter((item) => item.coverage_status !== "Uncovered" && highRiskRequirements.has(item.requirement_id)).map((item) => item.requirement_id),
 );
 const blackBoxMethodCounts = blackBoxTableRows.value.reduce((accumulator, row) => {
 const key = row.test_method || "Unspecified";
 accumulator[key] = (accumulator[key] || 0) + 1;
 return accumulator;
 }, {});
 if (stateSequenceTableRows.value.length) {
 blackBoxMethodCounts["State Transition Testing"] = stateSequenceTableRows.value.length;
 }
 return {
 totalCoverageItems: total,
 covered,
 partiallyCovered,
 uncovered,
 coverageRate: total ? `${((covered / total) * 100).toFixed(1)}%` : "0%",
 testCaseCount: blackBoxTableRows.value.length + detailedTestCaseRows.value.length,
 highRiskCoverageRate: highRiskRequirements.size ? `${((coveredHighRiskRequirements.size / highRiskRequirements.size) * 100).toFixed(1)}%` : "0%",
 methodCounts: blackBoxMethodCounts,
 };
});
function normalizeAnalysisSummary(summary) {
 const total = summary.totalCoverageItems ?? summary.total_coverage_items ?? 0;
 const covered = summary.covered ?? summary.covered_coverage_items ?? 0;
 const uncovered = summary.uncovered ?? summary.uncovered_coverage_items ?? 0;
 const coverageRate = summary.coverageRate || (summary.coverage_rate != null ? `${Number(summary.coverage_rate).toFixed(1)}%` : "0%");
 return {
 ...summary,
 totalCoverageItems: total,
 covered,
 partiallyCovered: summary.partiallyCovered ?? summary.partially_covered ?? 0,
 uncovered,
 coverageRate,
 testCaseCount: summary.testCaseCount ?? ((summary.black_box_test_cases || 0) + (summary.detailed_test_cases || 0)),
 highRiskCoverageRate: summary.highRiskCoverageRate || "Calculated from current mappings",
 methodCounts: summary.methodCounts || {},
 };
}
const effectiveTraceabilityRows = computed(() => aiTraceabilityRows.value.length ? aiTraceabilityRows.value : traceabilityRows.value);
const effectiveCoverageGaps = computed(() => aiCoverageGaps.value);
const effectiveAnalysisSummary = computed(() => aiCoverageSummary.value || analysisSummary.value);
const improvementTableRows = computed(() => {
 const gapRows = effectiveCoverageGaps.value.length
 ? effectiveCoverageGaps.value
 : effectiveTraceabilityRows.value.filter((row) => row.coverage_status && row.coverage_status !== "Covered");
 return gapRows.map((row, index) => {
 const coverageId = row.coverage_id || row.coverage_item_id || `CI-${index + 1}`;
 const status = row.coverage_status || "Uncovered";
 const method = row.method || row.test_method || row.technique || "Selected technique";
 const label = row.coverage_label ? ` (${row.coverage_label})` : "";
 const evidenceText = row.coverage_item || row.test_point || row.evidence || "Coverage item needs additional validation evidence.";
 return {
  coverage_item_id: coverageId,
  status,
  evidence: `${coverageId}${label}: ${evidenceText}`,
  suggested_action: status === "Uncovered"
  ? `Add a mapped detailed test case for ${coverageId} using ${method}.`
  : `Review mapped tests for ${coverageId} and add missing assertions or test data where needed.`,
 };
 });
});
const officialStructuredRows = computed(() => structuredTableRows.value.map((row) => ({
 requirement_id: row.requirement_id || row.id,
 requirement: row.requirement || row.requirement_description,
 input_fields: row.input_fields,
 conditions: row.conditions,
 expected_action: row.expected_action || row.expected_actions,
})));
const officialRequirementRiskRows = computed(() => riskTableRows.value.map((row) => ({
 risk_id: row.risk_id,
 requirement: row.requirement,
 area: row.area,
 risk_statement: row.risk_statement,
 likelihood: row.likelihood,
 impact: row.impact,
 score: row.score,
 priority: row.priority,
 design_response: row.design_response,
})));
const officialCoverageRows = computed(() => coverageTableRows.value.map((row) => ({
 coverage_id: row.coverage_id || row.id,
 coverage_label: row.coverage_label,
 coverage_item: row.coverage_item || row.test_point,
 method: row.method || row.suggested_test_method,
 requirement: row.requirement || row.requirement_id,
 risk: row.risk || row.risk_id,
 source_test_case_ids: splitDelimitedIds(row.source_test_case_ids || row.linked_test_cases),
 test_case_ids: joinTextArray(row.source_test_case_ids || row.linked_test_cases),
 coverage_dimension: row.coverage_dimension,
 coverage_status: row.coverage_status,
})));
const officialCoverageMappingRows = computed(() => coverageMappingRows.value.map((row) => ({
 coverage_id: row.coverage_id,
 coverage_label: row.coverage_label,
 test_case_ids: splitDelimitedIds(row.test_case_ids),
 technique: row.technique,
 coverage_status: row.coverage_status,
})));
const officialCoverageRiskRows = computed(() => coverageRiskRows.value.map((row) => ({
 coverage_item_id: row.coverage_item_id,
 requirement_id: row.requirement_id,
 risk_id: row.risk_id,
 likelihood: row.likelihood,
 impact: row.impact,
 score: row.score,
 priority: row.priority,
 rationale: row.rationale,
})));
const officialCoverageStrategyRows = computed(() => coverageStrategyRows.value.map((row) => ({
 coverage_id: row.coverage_id || row.coverage_item_id,
 requirement: row.requirement || row.requirement_id,
 risk: row.risk || row.risk_id,
 coverage_point: row.coverage_point || row.test_point,
 selected_method: row.selected_method || row.suggested_test_method,
 criterion: row.criterion || row.coverage_criterion,
 target_coverage_level: row.target_coverage_level,
})));
const officialBlackBoxRows = computed(() => blackBoxTableRows.value.map((row) => ({
 case_id: row.case_id || row.id,
 case_name: row.case_name || row.title,
 req: row.req || row.requirement_id,
 risk: row.risk || row.risk_id,
 technique: row.technique || row.test_method,
 priority: row.priority || row.test_priority,
 input: row.input || row.test_data,
 expected_result: row.expected_result,
})));
function serializeDetailedTestRows(rows) {
 return (rows || []).map((row) => ({
 test_case_id: row.test_case_id || row.id,
 title: row.title,
 source_black_box_case_ids: splitDelimitedIds(row.source_black_box_case_ids),
 covered_coverage_items: splitDelimitedIds(row.covered_coverage_items),
 preconditions: splitDelimitedIds(row.preconditions),
 steps: splitDelimitedIds(row.steps),
 test_data: row.test_data,
 expected_result: row.expected_result,
 isolation_strategy: row.isolation_strategy,
 priority: row.priority || row.test_priority,
 }));
}
const officialDetailedTestRows = computed(() => serializeDetailedTestRows(detailedTestCaseRows.value));
const officialOracleRows = computed(() => oracleTableRows.value.map((row) => ({
 requirement_id: row.requirement_id,
 test_data: row.test_data,
 expected_result: row.expected_result,
 oracle_basis: row.oracle_basis,
 confidence: row.confidence,
 review_required: row.review_required,
})));
const officialTraceabilityRows = computed(() => effectiveTraceabilityRows.value.map((row) => ({
 requirement_id: row.requirement_id,
 risk_id: row.risk_id || riskIdForRequirement(row.requirement_id),
 coverage_item_id: row.coverage_item_id,
 coverage_label: row.coverage_label,
 test_case_ids: joinTextArray(row.test_case_ids),
 detailed_test_case_ids: joinTextArray(row.detailed_test_case_ids),
 coverage_status: row.coverage_status,
})));
const officialOptimizedSuiteRows = computed(() => optimizedSuiteRows.value.map((row) => ({
 id: row.id,
 coverage_item_id: row.coverage_item_id || row.related_coverage_items,
 method: row.method || row.test_method || row.sequence_type || "",
 priority: row.priority || row.test_priority || "Medium",
 retained_reason: row.retained_reason || row.retention_reason || "",
})));
const officialTestPlan = computed(() => testPlan.value || {});
const officialTestDesignSpecification = computed(() => testDesignSpecification.value || {});
const officialIntegratedIeee829Document = computed(() => integratedIeee829Document.value || {});

function documentArtifactRows(documentObject, prefix = "document") {
 if (!documentObject || typeof documentObject !== "object" || !Object.keys(documentObject).length) return [];
 return Object.entries(documentObject).map(([field, value]) => ({
 section: prefix,
 field,
 value: exportCellValue(value),
 }));
}

const exportTableSections = computed(() => {
 const stateStateRows = stateStatesTableRows.value.map((row) => ({
 state_id: row.state_id,
 state_name: row.state_name,
 meaning: row.meaning || row.description,
 observable_evidence: row.observable_evidence || row.evidence,
 }));
 const stateTransitionRows = stateTransitionTableRows.value.map((row) => ({
 transition_id: row.transition_id || row.id,
 from_state: row.from_state,
 event_guard: row.event_guard || row.event || row.condition,
 to_state: row.to_state,
 expected_action: row.expected_action,
 }));
 const stateSequenceRows = stateSequenceTableRows.value.map((row) => ({
 sequence_id: row.sequence_id || row.id,
 coverage_criterion: row.coverage_criterion || selectedStateCoverageCriterion.value,
 ordered_test_case_sequence: row.ordered_test_case_sequence || row.sequence_steps,
 corresponding_state_path: row.corresponding_state_path || row.expected_result,
 covered_states: row.covered_states,
 why_optimal: row.why_optimal || row.optimization_rationale,
 }));
 const stateGeneratedRows = stateGeneratedTestCaseRows.value.map((row) => ({
 test_case_id: row.test_case_id || row.id,
 purpose: row.purpose || row.title,
 precondition: row.precondition || row.preconditions,
 operation_input: row.operation_input || row.test_steps || row.test_data,
 expected_state_assertion: row.expected_state_assertion || row.expected_result,
 }));
	 const sections = [
 {
 id: "test_plan_document",
 title: "Test Plan Document",
 csvFile: "test_plan_document.csv",
 jsonFile: "test_plan_document.json",
 headers: ["section", "field", "value"],
 rows: documentArtifactRows(officialTestPlan.value, "test_plan"),
 },
 {
 id: "overview_design_document",
 title: "Overview Design Document",
 csvFile: "overview_design_document.csv",
 jsonFile: "overview_design_document.json",
 headers: ["section", "field", "value"],
 rows: documentArtifactRows(officialTestDesignSpecification.value, "overview_design"),
 },
 {
 id: "integrated_ieee829_document",
 title: "Integrated Markdown Document",
 csvFile: "integrated_ieee829_document.csv",
 jsonFile: "integrated_ieee829_document.json",
 headers: ["section", "field", "value"],
 rows: documentArtifactRows(officialIntegratedIeee829Document.value, "integrated_ieee829_document"),
 },
	 {
	 id: "structured_requirements",
	 title: "Structured Requirements Table",
 csvFile: "structured_requirements.csv",
 jsonFile: "structured_requirements.json",
 headers: ["requirement_id", "requirement", "input_fields", "conditions", "expected_action"],
 rows: officialStructuredRows.value,
 },
 {
 id: "risk_register",
 title: "Risk Analysis Table",
 csvFile: "risk_register.csv",
 jsonFile: "risk_register.json",
 headers: ["risk_id", "requirement", "area", "risk_statement", "likelihood", "impact", "score", "priority", "design_response"],
 rows: officialRequirementRiskRows.value,
 },
	 {
	 id: "coverage_items",
	 title: "Coverage Item Table",
	 csvFile: "coverage_items.csv",
	 jsonFile: "coverage_items.json",
	 headers: ["coverage_id", "coverage_label", "coverage_item", "method", "requirement", "risk", "coverage_dimension", "coverage_status", "test_case_ids"],
	 rows: officialCoverageRows.value,
	 },
 {
 id: "black_box_test_cases",
 title: "Black-Box Test Case Table",
 csvFile: "black_box_test_cases.csv",
 jsonFile: "black_box_test_cases.json",
 headers: ["case_id", "case_name", "req", "risk", "technique", "priority", "input", "expected_result"],
 rows: officialBlackBoxRows.value,
 },
 {
 id: "detailed_test_cases",
 title: "Detailed Test Case Table",
 csvFile: "detailed_test_cases.csv",
 jsonFile: "detailed_test_cases.json",
 headers: ["test_case_id", "title", "source_black_box_case_ids", "covered_coverage_items", "preconditions", "steps", "test_data", "expected_result", "isolation_strategy", "priority"],
	 rows: officialDetailedTestRows.value,
	 },
	 {
	 id: "test_oracles",
	 title: "Test Oracle Table",
	 csvFile: "test_oracles.csv",
 jsonFile: "test_oracles.json",
 headers: ["requirement_id", "test_data", "expected_result", "oracle_basis", "confidence", "review_required"],
	 rows: officialOracleRows.value,
	 },
	 {
	 id: "state_states",
	 title: "State List Table",
 csvFile: "state_states.csv",
 jsonFile: "state_states.json",
 headers: ["state_id", "state_name", "meaning", "observable_evidence"],
 rows: stateStateRows,
 },
 {
 id: "state_transitions",
 title: "State Transition Table",
 csvFile: "state_transitions.csv",
 jsonFile: "state_transitions.json",
 headers: ["transition_id", "from_state", "event_guard", "to_state", "expected_action"],
 rows: stateTransitionRows,
 },
 {
 id: "state_test_sequences",
 title: "State Test Sequences Table",
 csvFile: "state_test_sequences.csv",
 jsonFile: "state_test_sequences.json",
 headers: ["sequence_id", "coverage_criterion", "ordered_test_case_sequence", "corresponding_state_path", "covered_states", "why_optimal"],
 rows: stateSequenceRows,
 },
 {
 id: "state_generated_test_cases",
 title: "Model-Driven Test Cases Table",
 csvFile: "state_generated_test_cases.csv",
 jsonFile: "state_generated_test_cases.json",
 headers: ["test_case_id", "purpose", "precondition", "operation_input", "expected_state_assertion"],
	 rows: stateGeneratedRows,
	 },
	 {
	 id: "coverage_gap_review",
	 title: "Coverage Gap Review Table",
	 csvFile: "coverage_gap_review.csv",
	 jsonFile: "coverage_gap_review.json",
	 headers: ["coverage_item_id", "status", "evidence", "suggested_action"],
	 rows: improvementTableRows.value,
	 },
	 {
	 id: "optimized_test_suite",
	 title: "Optimized Test Suite Table",
 csvFile: "optimized_test_suite.csv",
 jsonFile: "optimized_test_suite.json",
	 headers: ["id", "coverage_item_id", "method", "priority", "retained_reason"],
	 rows: officialOptimizedSuiteRows.value,
	 },
	 ];
	 return sections.filter((section) => section.rows.length > 0);
	});
const exportSummary = computed(() => {
 const sections = exportTableSections.value;
 const csvCount = sections.length;
 const jsonCount = sections.length;
 return {
 csvCount,
 jsonCount,
	 tableCount: sections.length,
	 exportableRows: sections.reduce((total, section) => total + section.rows.length, 0),
	 optimizedSuite: detailedTestCaseRows.value.length,
	 };
	});

function hasRegenerationAdvice(stage) {
 return Boolean(String(regenerationAdvice.value[stage] || "").trim());
}

function stageHasGeneratedResult(stage) {
 const checks = {
 requirements: () => structuredTableRows.value.length > 0,
 risk: () => riskTableRows.value.length > 0,
 coverage: () => coverageTableRows.value.length > 0 || coverageMappingRows.value.length > 0,
 strategy: () => coverageStrategyTableRows.value.length > 0,
 blackbox: () => blackBoxTableRows.value.length > 0,
 detailed: () => detailedTestCaseRows.value.length > 0,
 testPlan: () => Boolean(testPlan.value),
 testDesign: () => Boolean(testDesignSpecification.value),
 ieee829Document: () => Boolean(integratedIeee829Document.value?.markdown),
 };
 return Boolean(checks[stage]?.());
}

function canRegenerate(stage, busyKey) {
 return stageHasGeneratedResult(stage) && hasRegenerationAdvice(stage) && !busyActions.value.includes(busyKey);
}

function previousRegenerationResult(stage) {
 const results = {
 requirements: () => ({ structured_requirements: officialStructuredRows.value }),
 risk: () => ({ risk_analysis: officialRequirementRiskRows.value }),
 coverage: () => ({ coverage_items: officialCoverageRows.value, coverage_mappings: officialCoverageMappingRows.value }),
 strategy: () => ({ coverage_strategies: officialCoverageStrategyRows.value }),
 blackbox: () => ({ black_box_test_cases: officialBlackBoxRows.value }),
 detailed: () => ({
 selected_solution: detailedSolutionMode.value,
 detailed_test_cases: officialDetailedTestRows.value,
 solution_summary: detailedSolutionSummaryRows.value,
 }),
 testPlan: () => ({ test_plan: officialTestPlan.value }),
 testDesign: () => ({ test_design_specification: officialTestDesignSpecification.value }),
 ieee829Document: () => ({
  test_plan: officialTestPlan.value,
  test_design_specification: officialTestDesignSpecification.value,
  integrated_ieee829_document: officialIntegratedIeee829Document.value,
 }),
 };
 return results[stage]?.() || {};
}

function validateRegenerationRequest(stage, regenerate) {
 if (regenerate !== true) return true;
 if (!hasRegenerationAdvice(stage)) {
  actionError.value = "Please enter improvement advice before regenerating.";
  return false;
 }
 return true;
}

function buildRegenerationPayload(stage, regenerate) {
 if (regenerate !== true) return {};
 return {
  regeneration_context: {
   feedback: String(regenerationAdvice.value[stage] || "").trim(),
   previous_result: previousRegenerationResult(stage),
  },
 };
}

function clearRegenerationAdvice(stage, regenerate) {
 if (regenerate === true) {
  regenerationAdvice.value[stage] = "";
 }
}

const isModelBusy = computed(() => busyActions.value.length> 0);

const BUSY_LABELS = {
 structureRequirements: { title: "Claude Code is structuring requirements", desc: "Please wait while the model generates the structured results table." },
 generateTestPlan: { title: "Claude Code is generating the Test Plan", desc: "Please wait while the tool creates the structured plan fields for context, scope, strategy, workflow gates, deliverables, and review." },
 generateTestDesign: { title: "Claude Code is generating the Overview Design", desc: "Please wait while the tool creates the front-loaded design fields for inputs, workflow, fixed techniques, planned coverage, detailed cases, and traceability." },
 generateIeee829Document: { title: "Claude Code is assembling the integrated document", desc: "Please wait while the tool merges planning, overview design, workflow evidence, and traceability matrix results." },
 generateCoverage: { title: "Claude Code is identifying coverage items", desc: "Please wait while coverage IDs, EP/BV/DT labels, and case mappings are generated from black-box cases." },
 generateBlackBox: { title: "Claude Code is generating black-box test cases", desc: "Please wait while EP/BV/DT black-box cases are generated from structured requirements and risk." },
 generateDetailedTests: { title: "Claude Code is generating detailed tests", desc: "Please wait while the selected solution and all detailed-test variants are generated from black-box cases and coverage items." },
 generateStateModel: { title: "Claude Code is generating state models and test sequences", desc: "Please wait while the model extracts states and transitions and generates test sequences." },
 generateOracle: { title: "Claude Code is generating test oracles", desc: "Please wait while the model fills in expected_result and supporting rationale for the test cases." },
 analyzeCoverage: { title: "Building traceability matrix", desc: "Please wait while the workspace calculates mappings between coverage items and test cases." },
 probe: { title: "Claude Code is checking the workspace", desc: "Waiting for remote Claude Code to return the current workspace path." },
 upload: { title: "Uploading project", desc: "Please wait while project files are being transferred to the remote server." },
 clone: { title: "Cloning project", desc: "Please wait while the project is being cloned from GitHub to the remote server." },
};

const busyTitle = computed(() => BUSY_LABELS[busyActions.value[0]]?.title || "Claude Code is processing");
const busyDescription = computed(() => BUSY_LABELS[busyActions.value[0]]?.desc || "Please wait.");

let busyTimer = null;

function startBusyTimer() {
 if (busyTimer) return;
 busyStartedAt.value = Date.now();
 busyElapsedSeconds.value = 0;
 busyTimer = window.setInterval(() => {
 busyElapsedSeconds.value = Math.floor((Date.now() - busyStartedAt.value) / 1000);
 }, 1000);
}

function stopBusyTimer() {
 if (busyTimer) {
 window.clearInterval(busyTimer);
 busyTimer = null;
 }
 busyStartedAt.value = 0;
 busyElapsedSeconds.value = 0;
}

function clearStructuredResult() {
 importedRequirements.value = [];
 structuredTableRows.value = [];
 riskTableRows.value = [];
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 whiteBoxCoverageTableRows.value = [];
 stateModelTableRows.value = [];
 stateStatesTableRows.value = [];
 stateTransitionTableRows.value = [];
 stateSequenceTableRows.value = [];
 stateGeneratedTestCaseRows.value = [];
 stateCoverageReportRows.value = [];
 stateTraceabilityTableRows.value = [];
 codeDerivedCoverageItems.value = [];
 whiteBoxTableRows.value = [];
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 reviewLogRows.value = [];
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 testPlan.value = null;
 testDesignSpecification.value = null;
 integratedIeee829Document.value = null;
 oracleSelectedReqId.value = "";
 oracleReqDescription.value = "";
 oracleTestDataInput.value = "";
 oracleTestStepsInput.value = "";
 transitionFilterModelId.value = "";
 sequenceFilterModelId.value = "";
 providerInfo.value = null;
}

function riskIdForIndex(index) {
 return `R-${String(index + 1).padStart(3, "0")}`;
}

function riskIdForRequirement(requirementId) {
 const index = structuredTableRows.value.findIndex((row) => row.id === requirementId);
 return index >= 0 ? (structuredTableRows.value[index].risk_id || riskIdForIndex(index)) : "";
}

function deriveRiskCategory(row) {
 const text = [
 row.requirement_description,
 row.conditions,
 row.expected_actions,
 row.input_fields,
 ].join(" ").toLowerCase();
 if (/password|credential|token|session|auth|permission|role|access|security/.test(text)) return "Security";
 if (/timeout|latency|throughput|performance|load|concurrent/.test(text)) return "Performance";
 return "Functional";
}

function deriveResidualRisk(priority) {
 if (priority === "High") return "Medium - High-priority tests reduce but may not eliminate risk.";
 if (priority === "Low") return "Minimal - Low-priority scenarios leave limited residual risk.";
 return "Low - Main scenarios are covered; residual risk is acceptable after testing.";
}

function normalizeStructuredRows(items) {
 return (items || []).map((item, index) => ({
 local_id: `${item.requirement_id || item.id || "REQ"}-${index + 1}`,
 requirement_id: item.requirement_id || item.id || "",
 requirement: item.requirement || item.requirement_description || item.raw_text || item.description || "",
 expected_action: item.expected_action || joinTextArray(item.expected_actions),
 id: item.requirement_id || item.id || "",
 requirement_description: item.requirement || item.requirement_description || item.raw_text || item.description || "",
 input_fields: joinTextArray(item.input_fields),
 data_ranges: joinTextArray(item.data_ranges),
 conditions: joinTextArray(item.conditions),
 expected_actions: item.expected_action || joinTextArray(item.expected_actions),
 risk_id: item.risk_id || riskIdForIndex(index),
 risk_score: String(item.risk_score ?? ""),
 test_priority: item.test_priority || item.priority || "",
 risk_category: item.risk_category || deriveRiskCategory(item),
 risk_rationale: item.risk_rationale || item.rationale || "Risk is estimated from impact, likelihood, security sensitivity, complexity, and usage frequency.",
 residual_risk: item.residual_risk || deriveResidualRisk(item.test_priority || item.priority || "Medium"),
 version: item.version || "1.0",
 business_priority: item.business_priority || "Medium",
 }));
}

function parseStructuredRowsFromCsv(text) {
 const rows = parseCsvText(text);
 if (!rows.length) return [];
 const header = rows[0].map((item) => String(item || "").trim());
const indexes = buildHeaderIndex(header, {
 id: ["id", "requirement_id", "Requirement ID", "RequirementsID", "Requirementsid"],
 requirement_description: ["requirement", "Requirement", "requirement_description", "Requirement Description"],
 input_fields: ["input_fields", "Input Fields"],
 data_ranges: ["data_ranges", "Data Ranges"],
 conditions: ["conditions", "Conditions"],
 expected_actions: ["expected_action", "Expected Action", "expected_actions", "Expected Actions"],
 risk_id: ["risk_id", "Risk ID"],
 risk_score: ["risk_score", "Risk Score"],
 test_priority: ["test_priority", "Test Priority"],
 risk_category: ["risk_category", "Risk Category"],
 risk_rationale: ["risk_rationale", "Risk Rationale", "Rationale"],
 residual_risk: ["residual_risk", "Residual Risk"],
 version: ["version", "Version"],
 business_priority: ["business_priority", "Business Priority"],
 });
return rows.slice(1).map((row) => ({
 requirement_id: getCsvCell(row, indexes.id),
 requirement: getCsvCell(row, indexes.requirement_description),
 expected_action: getCsvCell(row, indexes.expected_actions),
 id: getCsvCell(row, indexes.id),
 requirement_description: getCsvCell(row, indexes.requirement_description),
 input_fields: splitPipeText(getCsvCell(row, indexes.input_fields)),
 data_ranges: splitPipeText(getCsvCell(row, indexes.data_ranges)),
 conditions: splitPipeText(getCsvCell(row, indexes.conditions)),
 expected_actions: splitPipeText(getCsvCell(row, indexes.expected_actions)),
 risk_id: getCsvCell(row, indexes.risk_id),
 risk_score: getCsvCell(row, indexes.risk_score),
 test_priority: getCsvCell(row, indexes.test_priority),
 risk_category: getCsvCell(row, indexes.risk_category),
 risk_rationale: getCsvCell(row, indexes.risk_rationale),
 residual_risk: getCsvCell(row, indexes.residual_risk),
 version: getCsvCell(row, indexes.version),
 business_priority: getCsvCell(row, indexes.business_priority),
})).filter((row) => row.id || row.requirement_description);
}

function parseRiskRowsFromCsv(text) {
 const rows = parseCsvText(text);
 if (!rows.length) return [];
 const header = rows[0].map((item) => String(item || "").trim());
 const indexes = buildHeaderIndex(header, {
 risk_id: ["risk_id", "Risk ID"],
 requirement: ["requirement", "Requirement", "requirement_id", "Requirement ID"],
 area: ["area", "Area", "risk_category", "Risk Category"],
 risk_statement: ["risk_statement", "Requirement-Derived Risk Statement", "Risk Statement", "rationale"],
 likelihood: ["likelihood", "L", "l"],
 impact: ["impact", "I", "i"],
 score: ["score", "Score", "risk_score"],
 priority: ["priority", "Priority", "test_priority"],
 design_response: ["design_response", "Design Response", "Test/Mitigation Strategy"],
 });
 return rows.slice(1).map((row) => ({
 risk_id: getCsvCell(row, indexes.risk_id),
 requirement: getCsvCell(row, indexes.requirement),
 area: getCsvCell(row, indexes.area),
 risk_statement: getCsvCell(row, indexes.risk_statement),
 likelihood: getCsvCell(row, indexes.likelihood),
 impact: getCsvCell(row, indexes.impact),
 score: getCsvCell(row, indexes.score),
 priority: getCsvCell(row, indexes.priority),
 design_response: getCsvCell(row, indexes.design_response),
 })).filter((row) => row.risk_id || row.requirement || row.risk_statement);
}

function normalizeRiskRows(items) {
 return (items || []).map((item, index) => {
 const requirement = item.requirement || item.requirement_id || item.req || "";
 const likelihood = String(item.likelihood ?? item.l ?? "");
 const impact = String(item.impact ?? item.i ?? "");
 const score = String(item.score ?? item.risk_score ?? "");
 return {
 local_id: `${item.risk_id || "RISK"}-${index + 1}`,
 risk_id: item.risk_id || riskIdForRequirement(requirement) || riskIdForIndex(index),
 requirement,
 area: item.area || item.risk_category || "Functional",
 risk_statement: item.risk_statement || item.requirement_derived_risk_statement || item.rationale || "",
 likelihood,
 impact,
 score,
 priority: item.priority || item.test_priority || "",
 design_response: item.design_response || item.test_mitigation_strategy || "",
 requirement_id: requirement,
 risk_score: score,
 test_priority: item.priority || item.test_priority || "",
 risk_category: item.area || item.risk_category || "Functional",
 rationale: item.risk_statement || item.rationale || "",
 };
 });
}

function normalizeCoverageRows(items) {
 return (items || []).map((item, index) => {
 const coverageId = item.coverage_id || item.id || item.item_id || item.coverage_item_id || `CI-${String(index + 1).padStart(3, "0")}`;
 const coverageItem = item.coverage_item || item.test_point || item.description || item.requirement_description || "";
 const method = item.method || item.suggested_test_method || item.test_method || item.technique || item.coverage_criterion || "Equivalence Partitioning";
 const requirement = item.requirement || item.requirement_id || item.req_id || "";
 const risk = item.risk || item.risk_id || `R-${String(index + 1).padStart(3, "0")}`;
 return {
 local_id: `${coverageId}-${index + 1}`,
 coverage_id: coverageId,
 coverage_label: item.coverage_label || "",
 coverage_item: coverageItem,
 method,
 requirement,
 risk,
 id: coverageId,
 requirement_id: requirement,
 risk_id: risk,
 test_point: coverageItem,
 coverage_dimension: item.coverage_dimension || item.item_type || item.coverage_type || "",
 risk_score: String(item.risk_score ?? "50"),
 suggested_test_method: method,
 test_priority: item.test_priority || item.priority || "Medium",
 coverage_status: item.coverage_status || "Uncovered",
 linked_test_cases: joinTextArray(item.linked_test_cases || item.source_test_case_ids),
 source_test_case_ids: joinTextArray(item.source_test_case_ids || item.linked_test_cases),
 coverage_criterion: item.coverage_criterion || method,
 target_coverage_level: item.target_coverage_level || "",
 parent_item_id: item.parent_item_id || "",
 techniques: Array.isArray(item.techniques) ? item.techniques : splitPipeText(item.techniques),
 };
 });
}

function normalizeStrategyRows(items) {
 return (items || []).map((item, index) => {
 const coverageId = item.coverage_id || item.coverage_item_id || item.id || `CI-${String(index + 1).padStart(3, "0")}`;
 const selectedMethod = item.selected_method || item.suggested_test_method || item.test_method || item.technique || (Array.isArray(item.selected_methods) ? item.selected_methods[0] : "") || "Requirements-Based Testing";
 return {
 local_id: `${coverageId}-STR-${index + 1}`,
 coverage_id: coverageId,
 requirement: item.requirement || item.requirement_id || "",
 risk: item.risk || item.risk_id || "",
 coverage_point: item.coverage_point || item.coverage_item || item.test_point || "",
 selected_method: selectedMethod,
 criterion: item.criterion || item.coverage_criterion || selectedMethod,
 target_coverage_level: item.target_coverage_level || "At least one generated and reviewed test case covers this coverage item.",
 strategy_id: item.strategy_id || `STR-${coverageId}`,
 coverage_item_id: coverageId,
 requirement_id: item.requirement || item.requirement_id || "",
 risk_id: item.risk || item.risk_id || "",
 selected_methods: Array.isArray(item.selected_methods) ? item.selected_methods : [selectedMethod],
 suggested_test_method: selectedMethod,
 coverage_criterion: item.criterion || item.coverage_criterion || selectedMethod,
 };
 });
}

function buildStructuredRowsFromCoverage(items) {
 const rowsByRequirement = new Map();
 const priorityRank = { High: 0, Medium: 1, Low: 2 };
 (items || []).forEach((item, index) => {
 const requirementId = item.requirement_id || item.req_id || item.id || `REQ-${String(index + 1).padStart(3, "0")}`;
 if (!rowsByRequirement.has(requirementId)) {
 rowsByRequirement.set(requirementId, {
 id: requirementId,
 requirement_description: item.requirement_description || item.test_point || "",
 input_fields: [],
 data_ranges: [],
 conditions: [],
 expected_actions: [],
 risk_id: item.risk_id || riskIdForIndex(index),
 risk_score: item.risk_score ?? "50",
 test_priority: item.test_priority || item.priority || "Medium",
 risk_category: deriveRiskCategory({ requirement_description: item.test_point || "" }),
 risk_rationale: "Derived from coverage item analysis.",
 residual_risk: deriveResidualRisk(item.test_priority || item.priority || "Medium"),
 version: "1.0",
 business_priority: "Medium",
 });
 }
 const row = rowsByRequirement.get(requirementId);
 if (item.coverage_dimension) row.conditions.push(item.coverage_dimension);
 if (item.test_point) row.expected_actions.push(item.test_point);
 row.risk_score = Math.max(Number(row.risk_score) || 50, Number(item.risk_score) || 50);
 const nextPriority = item.test_priority || item.priority || row.test_priority;
 if ((priorityRank[nextPriority] ?? 1) < (priorityRank[row.test_priority] ?? 1)) row.test_priority = nextPriority;
 });
 return normalizeStructuredRows([...rowsByRequirement.values()]);
}

function normalizeWhiteBoxCoverageRows(items) {
 return (items || []).map((item, index) => ({
 local_id: `${item.id || "WBC"}-${index + 1}`,
 id: item.id || "",
 requirement_id: item.requirement_id || "",
 source_file: item.source_file || "",
 source_symbol: item.source_symbol || "",
 branch_or_path: item.branch_or_path || "",
 coverage_dimension: item.coverage_dimension || "",
 code_evidence: item.code_evidence || "",
 line_number: item.line_number || "",
 complexity: item.complexity != null ? String(item.complexity) : "",
 test_priority: item.test_priority || "",
 coverage_status: item.coverage_status || "",
 linked_white_box_tests: (item.linked_white_box_tests || []).join(" | "),
 input_conditions: item.input_conditions || "",
 expected_path_outcome: item.expected_path_outcome || "",
 risk_level: item.risk_level || "",
 }));
}

function parseCoverageRowsFromCsv(text) {
 const rows = parseCsvText(text);
 if (!rows.length) return [];
 const header = rows[0].map((item) => String(item || "").trim());
const indexes = buildHeaderIndex(header, {
 id: ["coverage_id", "Coverage ID", "id", "Coverage Item ID"],
 coverage_label: ["coverage_label", "Coverage Label", "Label", "BV Label"],
 requirement_id: ["requirement", "Requirement", "requirement_id", "Requirement ID", "RequirementsID", "Requirementsid"],
 risk_id: ["risk", "Risk", "risk_id", "Risk ID"],
 test_point: ["coverage_item", "Coverage Item", "test_point", "Test Point to Cover", "Test Point"],
 method: ["method", "Method", "suggested_test_method", "Suggested Test Method"],
 coverage_dimension: ["coverage_dimension", "Coverage Dimension"],
 suggested_test_method: ["method", "Method", "suggested_test_method", "Suggested Test Method"],
 risk_score: ["risk_score", "Risk Score"],
 test_priority: ["test_priority", "Test Priority"],
 coverage_status: ["coverage_status", "CoverageStatus"],
 linked_test_cases: ["linked_test_cases", "Linked Test Cases"],
 coverage_criterion: ["coverage_criterion", "Coverage Criterion"],
 target_coverage_level: ["target_coverage_level", "Target Coverage Level"],
 parent_item_id: ["parent_item_id", "Parent Item ID"],
 });
 return rows.slice(1).map((row) => ({
 coverage_id: getCsvCell(row, indexes.id),
 coverage_label: getCsvCell(row, indexes.coverage_label),
 coverage_item: getCsvCell(row, indexes.test_point),
 method: getCsvCell(row, indexes.method) || getCsvCell(row, indexes.suggested_test_method),
 requirement: getCsvCell(row, indexes.requirement_id),
 risk: getCsvCell(row, indexes.risk_id),
 id: getCsvCell(row, indexes.id),
 requirement_id: getCsvCell(row, indexes.requirement_id),
 risk_id: getCsvCell(row, indexes.risk_id),
 test_point: getCsvCell(row, indexes.test_point),
 coverage_dimension: getCsvCell(row, indexes.coverage_dimension),
 suggested_test_method: getCsvCell(row, indexes.suggested_test_method),
 risk_score: getCsvCell(row, indexes.risk_score),
 test_priority: getCsvCell(row, indexes.test_priority),
 coverage_status: getCsvCell(row, indexes.coverage_status),
 linked_test_cases: splitPipeText(getCsvCell(row, indexes.linked_test_cases)),
 coverage_criterion: getCsvCell(row, indexes.coverage_criterion),
 target_coverage_level: getCsvCell(row, indexes.target_coverage_level),
 parent_item_id: getCsvCell(row, indexes.parent_item_id),
})).filter((row) => row.id || row.requirement_id || row.test_point);
}

function parseStrategyRowsFromCsv(text) {
 const rows = parseCsvText(text);
 if (!rows.length) return [];
 const header = rows[0].map((item) => String(item || "").trim());
 const indexes = buildHeaderIndex(header, {
 coverage_id: ["coverage_id", "Coverage ID", "coverage_item_id"],
 requirement: ["requirement", "Requirement", "requirement_id"],
 risk: ["risk", "Risk", "risk_id"],
 coverage_point: ["coverage_point", "Coverage Point", "test_point"],
 selected_method: ["selected_method", "Selected Method", "suggested_test_method"],
 criterion: ["criterion", "Criterion", "coverage_criterion"],
 target_coverage_level: ["target_coverage_level", "Target Coverage Level"],
 });
 return rows.slice(1).map((row) => ({
 coverage_id: getCsvCell(row, indexes.coverage_id),
 requirement: getCsvCell(row, indexes.requirement),
 risk: getCsvCell(row, indexes.risk),
 coverage_point: getCsvCell(row, indexes.coverage_point),
 selected_method: getCsvCell(row, indexes.selected_method),
 criterion: getCsvCell(row, indexes.criterion),
 target_coverage_level: getCsvCell(row, indexes.target_coverage_level),
 })).filter((row) => row.coverage_id || row.coverage_point);
}

function normalizeBlackBoxRows(items) {
 return (items || []).map((item, index) => {
 const caseId = item.case_id || item.id || item.test_id || item.test_case_id || "";
 const req = item.req || item.requirement_id || item.req_id || "";
 const risk = item.risk || item.risk_id || riskIdForRequirement(req);
 const technique = item.technique || item.test_method || item.method || "";
 const caseName = item.case_name || item.title || item.name || "";
 return {
 local_id: `${caseId || "TC"}-${index + 1}`,
 case_id: caseId,
 case_name: caseName,
 req,
 risk,
 technique,
 priority: item.priority || item.test_priority || "",
 input: item.input || joinTextArray(item.test_data),
 id: caseId,
 requirement_id: req,
 risk_id: risk,
 test_method: technique,
 title: caseName,
 preconditions: joinTextArray(item.preconditions),
 test_steps: joinTextArray(item.test_steps || item.steps),
 test_data: item.input || joinTextArray(item.test_data),
 expected_result: item.expected_result || item.expected || "",
 test_priority: item.priority || item.test_priority || "",
 post_conditions: joinTextArray(item.post_conditions),
 test_level: item.test_level || "System",
 test_type: item.test_type || "Functional",
 execution_status: item.execution_status || "Not Run",
 };
 });
}

function normalizeCoverageMappingRows(items) {
 return (items || []).map((item, index) => {
 const coverageId = item.coverage_id || item.id || item.coverage_item_id || `CI-${String(index + 1).padStart(3, "0")}`;
 return {
 local_id: `${coverageId}-MAP-${index + 1}`,
 coverage_id: coverageId,
 coverage_label: item.coverage_label || "",
 test_case_ids: joinTextArray(item.test_case_ids || item.source_test_case_ids),
 technique: item.technique || item.method || item.test_method || "",
 coverage_status: item.coverage_status || "Covered",
 };
 });
}

function normalizeDetailedTestRows(items) {
 return (items || []).map((item, index) => {
 const testCaseId = item.test_case_id || item.id || `DTC-${String(index + 1).padStart(3, "0")}`;
 return {
 local_id: `${testCaseId}-${index + 1}`,
 test_case_id: testCaseId,
 id: testCaseId,
 title: item.title || "",
 source_black_box_case_ids: joinTextArray(item.source_black_box_case_ids),
 covered_coverage_items: joinTextArray(item.covered_coverage_items),
 preconditions: joinTextArray(item.preconditions),
 steps: joinTextArray(item.steps || item.test_steps),
 test_data: typeof item.test_data === "string" ? item.test_data : JSON.stringify(item.test_data || {}, null, 0),
 expected_result: item.expected_result || item.expected || "",
 isolation_strategy: item.isolation_strategy || "Detailed solution isolation strategy",
 priority: item.priority || item.test_priority || "Medium",
 test_priority: item.priority || item.test_priority || "Medium",
 requirement_id: item.requirement_id || "",
 coverage_item_id: item.coverage_item_id || joinTextArray(item.covered_coverage_items),
 test_method: item.test_method || "",
 execution_status: item.execution_status || "Not Run",
 };
 });
}

function normalizeDetailedSolutions(value) {
 const result = {};
 const source = value && typeof value === "object" ? value : {};
 detailedSolutionOptions.forEach((option) => {
  const payload = source[option.value] || {};
  const rows = Array.isArray(payload.test_cases)
   ? payload.test_cases
   : Array.isArray(payload.detailed_test_cases)
    ? payload.detailed_test_cases
    : [];
  if (rows.length || payload.summary) {
   result[option.value] = {
    mode: payload.mode || option.value,
    name: option.label,
    summary: payload.summary || null,
    test_cases: normalizeDetailedTestRows(rows),
   };
  }
 });
 return result;
}

function detailedSolutionOption(mode) {
 return detailedSolutionOptions.find((item) => item.value === mode) || detailedSolutionOptions[0];
}

function buildDetailedSolutionSummary(mode, rows) {
 const normalizedRows = rows || [];
 const coveredIds = new Set(normalizedRows.flatMap((row) => splitDelimitedIds(row.covered_coverage_items)));
 const total = coverageTableRows.value.length;
 const option = detailedSolutionOption(mode);
 return {
  mode,
  name: option.label,
  test_case_count: normalizedRows.length,
  coverage_item_count: coveredIds.size,
  total_coverage_items: total,
  coverage_rate: total ? Number(((coveredIds.size / total) * 100).toFixed(2)) : 0,
  average_coverage_density: normalizedRows.length ? Number((coveredIds.size / normalizedRows.length).toFixed(2)) : 0,
  isolation_level: option.isolationLevel,
 };
}

function normalizeSolutionSummaryRows(items) {
 return (items || []).map((item) => ({
  mode: item.mode || "",
  name: detailedSolutionOption(item.mode || "").label || item.name || "",
  test_case_count: Number(item.test_case_count || 0),
  coverage_item_count: Number(item.coverage_item_count || 0),
  total_coverage_items: Number(item.total_coverage_items || item.coverage_item_count || 0),
  coverage_rate: Number(item.coverage_rate || 0),
  average_coverage_density: Number(item.average_coverage_density || 0),
  isolation_level: item.isolation_level || "",
 }));
}

function applyDetailedSolutionMode(mode) {
 const nextMode = mode || detailedSolutionMode.value || "solution1";
 detailedSolutionMode.value = nextMode;
 const payload = allDetailedSolutions.value?.[nextMode];
 if (payload && Array.isArray(payload.test_cases)) {
  detailedTestCaseRows.value = payload.test_cases.map((row) => ({ ...row }));
  aiCoverageSummary.value = null;
  aiCoverageGaps.value = [];
  aiTraceabilityRows.value = [];
 } else {
  detailedTestCaseRows.value = [];
  aiCoverageSummary.value = null;
  aiCoverageGaps.value = [];
  aiTraceabilityRows.value = [];
 }
}

function clearDetailedSolutionState() {
 detailedTestCaseRows.value = [];
 allDetailedSolutions.value = {};
 detailedSolutionSummaryRows.value = [];
}

function normalizeStateArtifacts(items) {
 const models = [];
 const states = [];
 const transitions = [];
 const sequences = [];
 const generatedTestCases = [];
 const coverageReports = [];
 const traceability = [];
 const cdciList = [];
 (items || []).forEach((item, index) => {
 const modelId = item.id || `SM-${index + 1}`;
 const coverageGoal = item.coverage_goal || {};
 const coverageReport = item.coverage_report || {};
 const stateDescriptions = item.state_descriptions || {};
 const stateDefinitions = item.state_definitions || [];
 const itemStates = item.states || [];
 const itemInitial = item.initial_state || "";
 const itemFinals = item.final_states || [];

 // Build state_name → state_id lookup for this model
 const stateNameToId = {};
 itemStates.forEach((stateName, stateIndex) => {
 stateNameToId[stateName] = `S${stateIndex}`;
 });

 // Expand states into individual rows
 itemStates.forEach((stateName, stateIndex) => {
 const isInitial = stateName === itemInitial;
 const isFinal = itemFinals.includes(stateName);
 const definition = stateDefinitions.find((state) => (state.name || state.state_name) === stateName) || {};
 const desc = stateDescriptions[stateName] || "";
 const entryExit = (item.entry_exit_actions || {})[stateName] || {};
 const stateType = definition.state_type || (isInitial ? "initial" : isFinal ? "final" : "normal");
 states.push({
 local_id: `${modelId}-STATE-${stateIndex + 1}`,
 state_id: definition.id || definition.state_id || `S${stateIndex}`,
 state_name: stateName,
 meaning: definition.meaning || definition.description || desc,
 observable_evidence: definition.observable_evidence || definition.evidence || "",
 model_id: modelId,
 description: definition.description || desc,
 state_type: stateType,
 entry_action: entryExit.entry || "",
 exit_action: entryExit.exit || "",
 invariant: definition.invariant || "",
 evidence: definition.evidence || "",
 });
 });

 models.push({
 local_id: `${modelId}-${index + 1}`,
 id: modelId,
 requirement_id: item.requirement_id || "",
 coverage_targets: (item.coverage_targets || item.related_coverage_items || []).join(" | "),
 model_kind: item.model_kind || "state_transition_model",
 model_scope: item.model_scope || "",
 modeling_layer: item.modeling_layer || "",
 model_boundary: item.model_boundary || "",
 state_count: itemStates.length,
 initial_state: itemInitial,
 final_states: itemFinals.join(" | "),
 assumptions: (item.assumptions || []).join(" | "),
 model_type: item.model_type || "Mealy",
 derived_from_code: item.derived_from_code ? "Yes" : "No",
 source_inputs_requirements: (item.source_inputs || {}).requirements ? (item.source_inputs.requirements || []).join(" | ") : "",
 source_inputs_code_files: (item.source_inputs || {}).code_files ? (item.source_inputs.code_files || []).join(" | ") : "",
 coverage_criterion_type: item.coverage_criterion || coverageGoal.type || "All-State Coverage",
 coverage_criterion_description: coverageGoal.description || "",
 coverage_target_states: (coverageGoal.target_states || []).join(" | "),
 coverage_target_transitions: (coverageGoal.target_transitions || []).join(" | "),
 });
 (item.transitions || []).forEach((transition, transitionIndex) => {
 const source = transition.source || {};
 const fromStateId = stateNameToId[transition.from_state] || transition.from_state || "";
 const toStateId = stateNameToId[transition.to_state] || transition.to_state || "";
 transitions.push({
 local_id: `${modelId}-TR-${transitionIndex + 1}`,
 transition_id: transition.transition_id || transition.id || `TR-${String(transitionIndex + 1).padStart(2, "0")}`,
 from_state: transition.from_state || "",
 event_guard: transition.event_guard || transition.guard_expression || transition.condition || transition.event || "",
 to_state: transition.to_state || "",
 expected_action: transition.expected_action || "",
 model_id: modelId,
 id: transition.transition_id || transition.id || "",
 from_state_id: fromStateId,
 to_state_id: toStateId,
 event: transition.event || "",
 condition: transition.condition || "",
 guard_expression: transition.guard_expression || transition.condition || "",
 outcome: transition.outcome || "",
 transition_type: transition.transition_type || "",
 priority: transition.priority || "",
 source_type: source.type || "",
 source_file: source.file || "",
 source_method: source.method || "",
 source_line_range: source.line_range || "",
 trace_status: transition.trace_status || "traced",
 linked_requirement_ids: (transition.linked_requirement_ids || []).join(" | "),
 linked_coverage_item_ids: joinTextArray(transition.linked_coverage_item_ids || transition.linked_coverage_target_ids),
 });
 });
 (item.code_derived_coverage_items || []).forEach((cdItem, cdIndex) => {
 const evidence = cdItem.evidence || {};
 cdciList.push({
 local_id: `${modelId}-CDCI-${cdIndex + 1}`,
 model_id: modelId,
 id: cdItem.id || "",
 source: cdItem.source || "source_code",
 trace_status: cdItem.trace_status || "code_only",
 title: cdItem.title || "",
 coverage_dimension: cdItem.coverage_dimension || "",
 test_priority: cdItem.test_priority || "High",
 evidence_file: evidence.file || "",
 evidence_method: evidence.method || "",
 evidence_condition: evidence.condition || "",
 evidence_line_range: evidence.line_range || "",
 suggested_action: cdItem.suggested_action || "",
 });
 });
 (item.generated_sequences || []).forEach((sequence, sequenceIndex) => {
 sequences.push({
 local_id: `${modelId}-SEQ-${sequenceIndex + 1}`,
 sequence_id: sequence.sequence_id || sequence.id || `SEQ-${String(sequenceIndex + 1).padStart(2, "0")}`,
 coverage_criterion: sequence.coverage_criterion || item.coverage_criterion || selectedStateCoverageCriterion.value,
 ordered_test_case_sequence: joinTextArray(sequence.ordered_test_case_sequence || sequence.sequence_steps),
 corresponding_state_path: sequence.corresponding_state_path || sequence.expected_result || "",
 covered_states: joinTextArray(sequence.covered_states),
 why_optimal: sequence.why_optimal || sequence.optimization_rationale || "",
 model_id: modelId,
 requirement_id: item.requirement_id || "",
 related_coverage_items: (item.coverage_targets || item.related_coverage_items || []).join(" | "),
 id: sequence.sequence_id || sequence.id || "",
 covered_transitions: (sequence.covered_transitions || []).join(" | "),
 sequence_steps: (sequence.sequence_steps || []).join(" | "),
 expected_result: sequence.expected_result || "",
 test_data: (sequence.test_data || []).join(" | "),
 sequence_type: sequence.sequence_type || "",
 test_priority: sequence.test_priority || "",
 optimization_rationale: sequence.optimization_rationale || "",
 });
 });
 (item.generated_test_cases || []).forEach((testCase, testCaseIndex) => {
 generatedTestCases.push({
 local_id: `${modelId}-TC-${testCaseIndex + 1}`,
 test_case_id: testCase.test_case_id || testCase.id || `TC-WB-${String(testCaseIndex + 1).padStart(2, "0")}`,
 purpose: testCase.purpose || testCase.title || "",
 precondition: testCase.precondition || joinTextArray(testCase.preconditions),
 operation_input: testCase.operation_input || joinTextArray(testCase.test_steps || testCase.test_data),
 expected_state_assertion: testCase.expected_state_assertion || testCase.expected_result || "",
 model_id: modelId,
 id: testCase.test_case_id || testCase.id || "",
 source_sequence_id: testCase.source_sequence_id || "",
 requirement_id: testCase.requirement_id || item.requirement_id || "",
 related_coverage_items: (item.coverage_targets || item.related_coverage_items || []).join(" | "),
 title: testCase.title || "",
 preconditions: (testCase.preconditions || []).join(" | "),
 test_steps: (testCase.test_steps || []).join(" | "),
 test_data: (testCase.test_data || []).join(" | "),
 expected_result: testCase.expected_result || "",
 test_priority: testCase.test_priority || "",
 });
 });
 coverageReports.push({
 local_id: `${modelId}-COV-${index + 1}`,
 model_id: modelId,
 requirement_id: item.requirement_id || "",
 coverage_criterion: item.coverage_criterion || "All-State Coverage",
 state_coverage: coverageReport.state_coverage || "",
 transition_coverage: coverageReport.transition_coverage || "",
 covered_states: (coverageReport.covered_states || []).join(" | "),
 covered_transitions: (coverageReport.covered_transitions || []).join(" | "),
 uncovered_states: (coverageReport.uncovered_states || []).join(" | "),
 uncovered_transitions: (coverageReport.uncovered_transitions || []).join(" | "),
 uncovered_reasons: (coverageReport.uncovered_reasons || []).join(" | "),
 });
 (item.traceability || []).forEach((row, rowIndex) => {
 traceability.push({
 local_id: `${modelId}-TRACE-${rowIndex + 1}`,
 model_id: modelId,
 test_case_id: row.test_case_id || "",
 sequence_id: row.sequence_id || "",
 states: (row.states || []).join(" | "),
 transitions: (row.transitions || []).join(" | "),
 requirement_ids: (row.requirement_ids || []).join(" | "),
 coverage_item_ids: (row.coverage_target_ids || row.coverage_item_ids || []).join(" | "),
 });
 });
 });
 return { models, states, transitions, sequences, generatedTestCases, coverageReports, traceability, codeDerivedCoverageItems: cdciList };
}

function normalizeWhiteBoxDocumentArtifacts(payload) {
 const states = (payload.state_table || []).map((item, index) => ({
 local_id: `${item.state_id || "S"}-${index + 1}`,
 state_id: item.state_id || item.id || `S${index}`,
 state_name: item.state_name || item.name || "",
 meaning: item.meaning || item.description || "",
 observable_evidence: item.observable_evidence || item.evidence || "",
 // Legacy aliases for old export helpers.
 model_id: "WB-DOC",
 description: item.meaning || item.description || "",
 state_type: index === 0 ? "initial" : "normal",
 invariant: "",
 evidence: item.observable_evidence || item.evidence || "",
 entry_action: "",
 exit_action: "",
 }));
 const transitions = (payload.state_transition_table || []).map((item, index) => ({
 local_id: `${item.transition_id || "TR"}-${index + 1}`,
 transition_id: item.transition_id || item.id || `TR-${String(index + 1).padStart(2, "0")}`,
 from_state: item.from_state || "",
 event_guard: item.event_guard || item.event || item.condition || "",
 to_state: item.to_state || "",
 expected_action: item.expected_action || "",
 // Legacy aliases.
 model_id: "WB-DOC",
 id: item.transition_id || item.id || `TR-${String(index + 1).padStart(2, "0")}`,
 from_state_id: "",
 to_state_id: "",
 event: item.event_guard || item.event || "",
 condition: item.event_guard || item.condition || "",
 guard_expression: item.event_guard || item.condition || "",
 outcome: "",
 transition_type: "normal",
 priority: "Medium",
 source_type: "",
 source_file: "",
 source_method: "",
 source_line_range: "",
 trace_status: "traced",
 linked_requirement_ids: "",
 linked_coverage_item_ids: "",
 }));
 const sequences = (payload.all_state_optimal_sequence_table || []).map((item, index) => ({
 local_id: `${item.sequence_id || "SEQ"}-${index + 1}`,
 sequence_id: item.sequence_id || item.id || `WB-SEQ-${index + 1}`,
 coverage_criterion: item.coverage_criterion || selectedStateCoverageCriterion.value,
 ordered_test_case_sequence: item.ordered_test_case_sequence || item.sequence_steps || "",
 corresponding_state_path: item.corresponding_state_path || "",
 covered_states: item.covered_states || "",
 why_optimal: item.why_optimal || item.optimization_rationale || "",
 // Legacy aliases.
 model_id: "WB-DOC",
 requirement_id: "",
 related_coverage_items: "",
 id: item.sequence_id || item.id || `WB-SEQ-${index + 1}`,
 covered_transitions: "",
 sequence_steps: item.ordered_test_case_sequence || item.sequence_steps || "",
 expected_result: item.corresponding_state_path || "",
 test_data: "",
 sequence_type: "path",
 test_priority: "High",
 optimization_rationale: item.why_optimal || item.optimization_rationale || "",
 }));
 const generatedTestCases = (payload.white_box_test_case_table || []).map((item, index) => ({
 local_id: `${item.test_case_id || "TC-WB"}-${index + 1}`,
 test_case_id: item.test_case_id || item.id || `TC-WB-${index + 1}`,
 purpose: item.purpose || item.title || "",
 precondition: item.precondition || joinTextArray(item.preconditions),
 operation_input: item.operation_input || joinTextArray(item.test_steps || item.test_data),
 expected_state_assertion: item.expected_state_assertion || item.expected_result || "",
 // Legacy aliases.
 model_id: "WB-DOC",
 id: item.test_case_id || item.id || `TC-WB-${index + 1}`,
 source_sequence_id: "",
 requirement_id: "",
 related_coverage_items: "",
 title: item.purpose || item.title || "",
 preconditions: item.precondition || joinTextArray(item.preconditions),
 test_steps: item.operation_input || joinTextArray(item.test_steps),
 test_data: item.operation_input || joinTextArray(item.test_data),
 expected_result: item.expected_state_assertion || item.expected_result || "",
 test_priority: "High",
 }));
 return { states, transitions, sequences, generatedTestCases };
}

function normalizeOracleRows(items) {
 return (items || []).map((item, index) => ({
 local_id: `${item.id || "ORACLE"}-${index + 1}`,
 id: item.id || "",
 test_case_id: item.test_case_id || "",
 requirement_id: item.requirement_id || item.req_id || "",
 coverage_item_id: item.coverage_item_id || "",
 test_data: Array.isArray(item.test_data) ? item.test_data.join(" | ") : String(item.test_data || ""),
 expected_result: item.expected_result || "",
 oracle_basis: item.oracle_basis || "",
 confidence: item.confidence || "Medium",
 review_required: normalizeReviewRequired(item.review_required),
 }));
}

function normalizeReviewRequired(value) {
 if (typeof value === "boolean") return value ? "Yes" : "No";
 const text = String(value ?? "").trim().toLowerCase();
 if (["yes", "true", "1", "y"].includes(text)) return "Yes";
 return "No";
}

function normalizeWhiteBoxRows(items) {
 return (items || []).map((item, index) => ({
 local_id: `${item.id || "WB"}-${index + 1}`,
 id: item.id || "",
 requirement_id: item.requirement_id || "",
 related_coverage_items: (item.related_coverage_items || []).join(" | "),
 source_file: item.source_file || "",
 source_symbol: item.source_symbol || "",
 branch_or_path: item.branch_or_path || "",
 code_evidence: item.code_evidence || "",
 test_steps: (item.test_steps || []).join(" | "),
 expected_result: item.expected_result || "",
 test_priority: item.test_priority || "",
 }));
}


function syncCoverageAnalysis() {
 coverageTableRows.value = coverageTableRows.value.map((coverageRow) => {
 const coverageId = coverageRow.coverage_id || coverageRow.id;
 const mapping = coverageMappingRows.value.find((row) => row.coverage_id === coverageId);
 const mappedIds = splitDelimitedIds(mapping?.test_case_ids);
 const linkedIds = [...new Set(mappedIds.filter(Boolean))];
 return {
 ...coverageRow,
 linked_test_cases: linkedIds.join(" | "),
 source_test_case_ids: linkedIds.join(" | "),
 coverage_status: linkedIds.length ? "Covered" : "Uncovered",
 };
 });
}

async function executeCoverageAnalysis() {
 if (!allCoverageRows.value.length) {
 actionError.value = "Please prepare coverage item results first.";
 return;
 }
 if (!detailedTestCaseRows.value.length) {
 actionError.value = "Please generate detailed test cases first.";
 return;
 }
 setBusy("analyzeCoverage");
 actionError.value = "";
 actionSuccess.value = "";
 try {
 const payload = await requestJsonWithTimeout("/api/result/analyze", {
 method: "POST",
 body: JSON.stringify({
 coverage_items: coverageTableRows.value,
	 coverage_mappings: coverageMappingRows.value,
	 black_box_test_cases: blackBoxTableRows.value,
	 detailed_test_cases: detailedTestCaseRows.value,
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Coverage analysis");
 providerInfo.value = payload.provider || providerInfo.value;
 const summary = payload.coverage_summary || payload.result_analysis?.coverage_summary || null;
 aiCoverageSummary.value = summary ? normalizeAnalysisSummary(summary) : null;
 aiCoverageGaps.value = payload.coverage_gaps || payload.result_analysis?.coverage_gaps || [];
 aiTraceabilityRows.value = payload.traceability_rows || payload.result_analysis?.traceability_rows || [];
 actionSuccess.value = "Coverage analysis completed.";
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("analyzeCoverage");
 }
}

function buildIeee829RequestPayload() {
 const summary = effectiveAnalysisSummary.value || {};
 const techniqueCounts = summary.methodCounts || {};
 return {
 language: "en-US",
	 target_module: requirementModule.value || "General",
 designer_intent: "Generate English test planning and overview design documentation for the selected target module.",
 system_design_contract: {
  canonical_workflow: "Requirements -> Risk Analysis -> Test Plan -> Overview Design -> Coverage / Black-box / Detailed Test Cases -> Traceability Matrix -> Export",
  primary_test_techniques: [
   "Equivalence Partitioning",
   "Boundary Value Analysis",
   "Decision Table Testing",
  ],
 },
 raw_requirements: currentRequirementContent.value,
 selected_techniques: [
 "Equivalence Partitioning",
 "Boundary Value Analysis",
 "Decision Table Testing",
 ],
 detailed_case_strategy: detailedSolutionMode.value,
 structured_requirements: officialStructuredRows.value,
 risk_analysis: officialRequirementRiskRows.value,
 risk_register: officialRequirementRiskRows.value,
 black_box_test_cases: officialBlackBoxRows.value,
 coverage_items: officialCoverageRows.value,
 coverage_mappings: officialCoverageMappingRows.value,
 selected_solution: detailedSolutionMode.value,
 detailed_test_cases: officialDetailedTestRows.value,
 all_detailed_solutions: allDetailedSolutionsExport.value,
 solution_summary: detailedSolutionSummaryRows.value,
 result_analysis: {
  coverage_summary: {
   total_coverage_items: summary.totalCoverageItems ?? summary.total_coverage_items ?? coverageTableRows.value.length,
   covered_coverage_items: summary.covered ?? summary.covered_coverage_items ?? 0,
   uncovered_coverage_items: summary.uncovered ?? summary.uncovered_coverage_items ?? 0,
   coverage_rate: Number.parseFloat(String(summary.coverageRate || summary.coverage_rate || "0").replace("%", "")) || 0,
   black_box_test_cases: blackBoxTableRows.value.length,
   detailed_test_cases: detailedTestCaseRows.value.length,
  },
  technique_summary: Object.entries(techniqueCounts).map(([technique, count]) => ({
   technique,
   total_items: count,
   covered_items: count,
   uncovered_items: 0,
   coverage_rate: 100,
  })),
  traceability_rows: officialTraceabilityRows.value,
  coverage_gaps: effectiveCoverageGaps.value,
  mapping_matrix: officialCoverageMappingRows.value,
  result_summary: `${summary.covered ?? 0}/${summary.totalCoverageItems ?? coverageTableRows.value.length} coverage items are covered by detailed test cases.`,
 },
	 test_plan: officialTestPlan.value,
	 test_design_specification: officialTestDesignSpecification.value,
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 };
}

async function executeTestPlanGeneration(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!structuredTableRows.value.length) {
 actionError.value = "Please complete requirement structuring before generating the Test Plan.";
 return;
 }
 if (!riskTableRows.value.length) {
 actionError.value = "Please complete risk analysis before generating the Test Plan.";
 return;
 }
 if (!validateRegenerationRequest("testPlan", isRegenerate)) return;
 setBusy("generateTestPlan");
 actionError.value = "";
 actionSuccess.value = "";
 try {
 const requestPayload = {
 ...buildIeee829RequestPayload(),
 ...buildRegenerationPayload("testPlan", isRegenerate),
 };
 const payload = await requestJsonWithTimeout("/api/test-plan/generate", {
 method: "POST",
 body: JSON.stringify(requestPayload),
 }, REMOTE_GENERATION_TIMEOUT_MS, "test plan generation");
 providerInfo.value = payload.provider || providerInfo.value;
 testPlan.value = payload.test_plan || null;
 integratedIeee829Document.value = null;
 clearRegenerationAdvice("testPlan", isRegenerate);
 actionSuccess.value = "Test Plan generated.";
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateTestPlan");
 }
}

async function executeTestDesignGeneration(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!structuredTableRows.value.length) {
 actionError.value = "Please complete requirement structuring before generating the Overview Design.";
 return;
 }
 if (!riskTableRows.value.length) {
 actionError.value = "Please complete risk analysis before generating the Overview Design.";
 return;
 }
 if (!validateRegenerationRequest("testDesign", isRegenerate)) return;
 setBusy("generateTestDesign");
 actionError.value = "";
 actionSuccess.value = "";
 try {
 const requestPayload = {
 ...buildIeee829RequestPayload(),
 ...buildRegenerationPayload("testDesign", isRegenerate),
 };
 const payload = await requestJsonWithTimeout("/api/test-design/generate", {
 method: "POST",
 body: JSON.stringify(requestPayload),
 }, REMOTE_GENERATION_TIMEOUT_MS, "overview design generation");
 providerInfo.value = payload.provider || providerInfo.value;
 testDesignSpecification.value = payload.test_design_specification || null;
 integratedIeee829Document.value = null;
 clearRegenerationAdvice("testDesign", isRegenerate);
 actionSuccess.value = "Overview Design generated.";
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateTestDesign");
 }
}

async function executeIeee829DocumentGeneration(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!structuredTableRows.value.length) {
 actionError.value = "Please prepare structured requirements before assembling the integrated document.";
 return;
 }
 if (!riskTableRows.value.length) {
 actionError.value = "Please complete risk analysis before assembling the integrated document.";
 return;
 }
 if (!validateRegenerationRequest("ieee829Document", isRegenerate)) return;
 setBusy("generateIeee829Document");
 actionError.value = "";
 actionSuccess.value = "";
 try {
 const requestPayload = {
 ...buildIeee829RequestPayload(),
 ...buildRegenerationPayload("ieee829Document", isRegenerate),
 };
 const payload = await requestJsonWithTimeout("/api/document/ieee829/generate", {
 method: "POST",
 body: JSON.stringify(requestPayload),
 }, REMOTE_DOCUMENT_TIMEOUT_MS, "integrated document assembly");
 providerInfo.value = payload.provider || providerInfo.value;
 testPlan.value = payload.test_plan || testPlan.value;
 testDesignSpecification.value = payload.test_design_specification || testDesignSpecification.value;
 integratedIeee829Document.value = payload.integrated_ieee829_document || null;
 clearRegenerationAdvice("ieee829Document", isRegenerate);
 actionSuccess.value = "Integrated document generated.";
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateIeee829Document");
 }
}

function downloadTraceabilityCsv() {
 if (!officialTraceabilityRows.value.length) {
 actionError.value = "No traceability matrix is currently available to download.";
 return;
 }
 const headers = ["requirement_id", "risk_id", "coverage_item_id", "coverage_label", "test_case_ids", "detailed_test_case_ids", "coverage_status"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialTraceabilityRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "traceability_matrix.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadGenericCsv(fileName, headers, rows) {
 if (!rows.length) {
 actionError.value = `No ${fileName} rows are currently available to download.`;
 return;
 }
 const escapeCsv = (value) => `"${String(Array.isArray(value) ? value.join(" | ") : value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...rows.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = fileName;
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadCoverageStrategyCsv() {
 downloadGenericCsv(
 "coverage_strategies.csv",
 ["coverage_id", "requirement", "risk", "coverage_point", "selected_method", "criterion", "target_coverage_level"],
 officialCoverageStrategyRows.value,
 );
}

function downloadStructuredCsv() {
 if (!officialStructuredRows.value.length) {
 actionError.value = "No structured results are currently available to download.";
 return;
 }
 const headers = [
 "requirement_id",
 "requirement",
 "input_fields",
 "conditions",
 "expected_action",
 ];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialStructuredRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "structured_requirements.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadRiskCsv() {
 if (!officialRequirementRiskRows.value.length) {
 actionError.value = "No risk analysis results are currently available to download.";
 return;
 }
 const headers = ["risk_id", "requirement", "area", "risk_statement", "likelihood", "impact", "score", "priority", "design_response"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialRequirementRiskRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "risk_register.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadCoverageCsv() {
 if (!officialCoverageRows.value.length) {
 actionError.value = "No coverage item results are currently available to download.";
 return;
 }
 const headers = ["coverage_id", "coverage_label", "coverage_item", "method", "requirement", "risk", "source_test_case_ids", "coverage_dimension", "coverage_status"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialCoverageRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "coverage_items.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadCoverageMappingsCsv() {
 downloadGenericCsv(
 "coverage_mappings.csv",
 ["coverage_id", "coverage_label", "technique", "test_case_ids", "coverage_status"],
 officialCoverageMappingRows.value,
 );
}

function downloadBlackBoxCsv() {
 if (!officialBlackBoxRows.value.length) {
 actionError.value = "No black-box test results are currently available to download.";
 return;
 }
 const headers = ["case_id", "case_name", "req", "risk", "technique", "priority", "input", "expected_result"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialBlackBoxRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "black_box_test_cases.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadDetailedTestCasesCsv() {
 downloadGenericCsv(
 "detailed_test_cases.csv",
 ["test_case_id", "title", "source_black_box_case_ids", "covered_coverage_items", "preconditions", "steps", "test_data", "expected_result", "isolation_strategy", "priority"],
 officialDetailedTestRows.value,
 );
}

function downloadStateStatesCsv() {
 if (!stateStatesTableRows.value.length) {
 actionError.value = "No state list is currently available to download.";
 return;
 }
 const headers = ["state_id", "state_name", "meaning", "observable_evidence"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const rows = stateStatesTableRows.value.map((row) => ({
 state_id: row.state_id,
 state_name: row.state_name,
 meaning: row.meaning || row.description,
 observable_evidence: row.observable_evidence || row.evidence,
 }));
 const lines = [
 headers.join(","),
 ...rows.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "state_states.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadStateTransitionsCsv() {
 if (!stateTransitionTableRows.value.length) {
 actionError.value = "No state transition data is currently available to download.";
 return;
 }
 const headers = ["transition_id", "from_state", "event_guard", "to_state", "expected_action"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const rows = stateTransitionTableRows.value.map((row) => ({
 transition_id: row.transition_id || row.id,
 from_state: row.from_state,
 event_guard: row.event_guard || row.event || row.condition,
 to_state: row.to_state,
 expected_action: row.expected_action,
 }));
 const lines = [
 headers.join(","),
 ...rows.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "state_transitions.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadStateSequenceCsv() {
 if (!stateSequenceTableRows.value.length) {
 actionError.value = "No state test sequence is currently available to download.";
 return;
 }
 const headers = ["sequence_id", "coverage_criterion", "ordered_test_case_sequence", "corresponding_state_path", "covered_states", "why_optimal"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const rows = stateSequenceTableRows.value.map((row) => ({
 sequence_id: row.sequence_id || row.id,
 coverage_criterion: row.coverage_criterion || selectedStateCoverageCriterion.value,
 ordered_test_case_sequence: row.ordered_test_case_sequence || row.sequence_steps,
 corresponding_state_path: row.corresponding_state_path || row.expected_result,
 covered_states: row.covered_states,
 why_optimal: row.why_optimal || row.optimization_rationale,
 }));
 const lines = [
 headers.join(","),
 ...rows.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "state_test_sequences.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadStateGeneratedTestCasesCsv() {
 if (!stateGeneratedTestCaseRows.value.length) {
 actionError.value = "No model-driven test cases are currently available to download.";
 return;
 }
 const headers = ["test_case_id", "purpose", "precondition", "operation_input", "expected_state_assertion"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const rows = stateGeneratedTestCaseRows.value.map((row) => ({
 test_case_id: row.test_case_id || row.id,
 purpose: row.purpose || row.title,
 precondition: row.precondition || row.preconditions,
 operation_input: row.operation_input || row.test_steps || row.test_data,
 expected_state_assertion: row.expected_state_assertion || row.expected_result,
 }));
 const lines = [
 headers.join(","),
 ...rows.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "state_generated_test_cases.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadStateTraceabilityCsv() {
 if (!stateTraceabilityTableRows.value.length) {
 actionError.value = "No state model traceability mapping is currently available to download.";
 return;
 }
 const headers = ["model_id", "test_case_id", "sequence_id", "states", "transitions", "requirement_ids", "coverage_item_ids"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...stateTraceabilityTableRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "state_traceability.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadOracleCsv() {
 if (!officialOracleRows.value.length) {
 actionError.value = "No test oracle results are currently available to download.";
 return;
 }
 const headers = ["requirement_id", "test_data", "expected_result", "oracle_basis", "confidence", "review_required"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialOracleRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "test_oracles.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadOptimizedSuiteCsv() {
 if (!officialOptimizedSuiteRows.value.length) {
 actionError.value = "No optimized test suite is currently available to download.";
 return;
 }
 const headers = ["id", "coverage_item_id", "method", "priority", "retained_reason"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...officialOptimizedSuiteRows.value.map((row) => headers.map((key) => escapeCsv(Array.isArray(row[key]) ? row[key].join(" | ") : row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "optimized_test_suite.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadReviewLogCsv() {
 if (!reviewLogRows.value.length) {
 actionError.value = "No review log is currently available to download.";
 return;
 }
 const headers = ["entry_id", "artifact_type", "artifact_id", "designer_action", "before", "after", "rationale"];
 const escapeCsv = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
 const lines = [
 headers.join(","),
 ...reviewLogRows.value.map((row) => headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "human_review_log.csv";
 link.click();
 URL.revokeObjectURL(link.href);
}

async function loadStatus() {
 loadingStatus.value = true;
 try {
 const payload = await requestJson("/api/status");
 serverStatus.value = {
 configured: payload.configured || false,
 env_path: payload.env_path || null,
 server: {
 host: payload.server?.host || "",
 user: payload.server?.user || "",
	 model: payload.server?.model || "",
	 remote_workdir: payload.server?.remote_workdir || "",
	 remote_projects_dir: payload.server?.remote_projects_dir || "",
	 },
	 };
 } catch (error) {
 statusError.value = error.message;
 } finally {
 loadingStatus.value = false;
 }
}

async function loadRemoteProjects() {
 loadingProjects.value = true;
 try {
 const payload = await requestJson("/api/projects");
 remoteProjects.value = payload.projects || [];
 } catch (error) {
 statusError.value = error.message;
 } finally {
 loadingProjects.value = false;
 }
}

function openFolderPicker() {
 directoryInput.value?.click();
}

function openRequirementFilePicker() {
 requirementFileInput.value?.click();
}

function openStructuredCsvPicker() {
 structuredCsvInput.value?.click();
}

function openRiskCsvPicker() {
 riskCsvInput.value?.click();
}

function openCoverageCsvPicker() {
 coverageCsvInput.value?.click();
}

function openStrategyCsvPicker() {
 strategyCsvInput.value?.click();
}

function handleDirectoryChange(event) {
 const files = Array.from(event.target.files || []);
 selectedFiles.value = files;
 selectedFolderName.value = files[0]?.webkitRelativePath?.split("/")[0] || "";
 actionSuccess.value = "";
 actionError.value = "";
}

async function handleRequirementFileChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 requirementCsvText.value = await file.text();
 selectedRequirementFileName.value = file.name;
 requirementSourceType.value = "csv";
 clearStructuredResult();
 actionError.value = "";
 actionSuccess.value = `Loaded CSV file ${file.name}.`;
}

async function handleStructuredCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const text = await file.text();
 structuredTableRows.value = normalizeStructuredRows(parseStructuredRowsFromCsv(text));
 riskTableRows.value = [];
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 whiteBoxCoverageTableRows.value = [];
 stateModelTableRows.value = [];
 stateStatesTableRows.value = [];
 stateTransitionTableRows.value = [];
 stateSequenceTableRows.value = [];
 stateGeneratedTestCaseRows.value = [];
 stateCoverageReportRows.value = [];
 stateTraceabilityTableRows.value = [];
 codeDerivedCoverageItems.value = [];
 whiteBoxTableRows.value = [];
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 selectedStructuredCsvFileName.value = file.name;
 actionError.value = "";
 actionSuccess.value = `Imported structured requirements CSV ${file.name}.`;
}

async function handleRiskCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const text = await file.text();
 riskTableRows.value = normalizeRiskRows(parseRiskRowsFromCsv(text));
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 selectedRiskCsvFileName.value = file.name;
 actionError.value = "";
 actionSuccess.value = `Imported risk analysis CSV ${file.name}.`;
}

async function handleCoverageCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const text = await file.text();
 coverageTableRows.value = normalizeCoverageRows(parseCoverageRowsFromCsv(text));
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 selectedCoverageCsvFileName.value = file.name;
 actionError.value = "";
 actionSuccess.value = `Imported coverage items CSV ${file.name}.`;
}

async function handleStrategyCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const text = await file.text();
 coverageStrategyTableRows.value = normalizeStrategyRows(parseStrategyRowsFromCsv(text));
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 selectedStrategyCsvFileName.value = file.name;
 actionError.value = "";
 actionSuccess.value = `Imported strategy CSV ${file.name}.`;
}

// --- State model CSV imports ---

function openStateModelsCsvPicker() { stateModelsCsvInput.value?.click(); }
function openStateStatesCsvPicker() { stateStatesCsvInput.value?.click(); }
function openStateTransitionsCsvPicker() { stateTransitionsCsvInput.value?.click(); }
function openStateSequencesCsvPicker() { stateSequencesCsvInput.value?.click(); }

async function handleStateModelsCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 stateModelTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || row.id || `SM-IMPORT-${i + 1}`,
 id: row.id || `SM-IMPORT-${i + 1}`,
 requirement_id: row.requirement_id || "",
 related_coverage_items: row.related_coverage_items || "",
 model_kind: row.model_kind || "state_transition_model",
 model_scope: row.model_scope || "",
 modeling_layer: row.modeling_layer || "",
 model_boundary: row.model_boundary || "",
 state_count: parseInt(row.state_count) || 0,
 initial_state: row.initial_state || "",
 final_states: row.final_states || "",
 assumptions: row.assumptions || "",
 model_type: row.model_type || "Mealy",
 derived_from_code: row.derived_from_code || "No",
 source_inputs_requirements: row.source_inputs_requirements || "",
 source_inputs_code_files: row.source_inputs_code_files || "",
 coverage_criterion_type: row.coverage_criterion_type || "All-State Coverage",
 coverage_criterion_description: row.coverage_criterion_description || "",
 coverage_target_states: row.coverage_target_states || "",
 coverage_target_transitions: row.coverage_target_transitions || "",
 }));
 actionSuccess.value = `Imported state models CSV: ${file.name} (${rows.length} models)`;
 actionError.value = "";
}

async function handleStateStatesCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 stateStatesTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.model_id || "SM"}-STATE-${i + 1}`,
 state_id: row.state_id || `S${i}`,
 state_name: row.state_name || "",
 meaning: row.meaning || row.description || "",
 observable_evidence: row.observable_evidence || row.evidence || "",
 model_id: row.model_id || "",
 description: row.description || row.meaning || "",
 state_type: row.state_type || "",
 invariant: row.invariant || "",
 evidence: row.evidence || row.observable_evidence || "",
 entry_action: row.entry_action || "",
 exit_action: row.exit_action || "",
 }));
 actionSuccess.value = `Imported state list CSV: ${file.name} (${rows.length} states)`;
 actionError.value = "";
}

async function handleStateTransitionsCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 stateTransitionTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.model_id || "SM"}-TR-${i + 1}`,
 transition_id: row.transition_id || row.id || `TR-IMPORT-${i + 1}`,
 from_state: row.from_state || "",
 event_guard: row.event_guard || row.event || row.condition || row.guard_expression || "",
 to_state: row.to_state || "",
 expected_action: row.expected_action || "",
 model_id: row.model_id || "",
 id: row.transition_id || row.id || `TR-IMPORT-${i + 1}`,
 from_state_id: row.from_state_id || "",
 to_state_id: row.to_state_id || "",
 event: row.event || "",
 condition: row.condition || "",
 guard_expression: row.guard_expression || row.condition || "",
 outcome: row.outcome || "",
 transition_type: row.transition_type || "normal",
 priority: row.priority || "Medium",
 source_type: row.source_type || "",
 source_file: row.source_file || "",
 source_method: row.source_method || "",
 source_line_range: row.source_line_range || "",
 trace_status: row.trace_status || "traced",
 linked_requirement_ids: row.linked_requirement_ids || "",
 linked_coverage_item_ids: row.linked_coverage_item_ids || "",
 }));
 actionSuccess.value = `Imported state transitions CSV: ${file.name} (${rows.length} transitions)`;
 actionError.value = "";
}

async function handleStateSequencesCsvChange(event) {
 const file = event.target.files?.[0];
 if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 stateSequenceTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.model_id || "SM"}-SEQ-${i + 1}`,
 sequence_id: row.sequence_id || row.id || `SEQ-IMPORT-${i + 1}`,
 coverage_criterion: row.coverage_criterion || selectedStateCoverageCriterion.value,
 ordered_test_case_sequence: row.ordered_test_case_sequence || row.sequence_steps || "",
 corresponding_state_path: row.corresponding_state_path || row.expected_result || "",
 covered_states: row.covered_states || "",
 why_optimal: row.why_optimal || row.optimization_rationale || "",
 model_id: row.model_id || "",
 requirement_id: row.requirement_id || "",
 related_coverage_items: row.related_coverage_items || "",
 id: row.sequence_id || row.id || `SEQ-IMPORT-${i + 1}`,
 covered_transitions: row.covered_transitions || "",
 sequence_steps: row.sequence_steps || "",
 expected_result: row.expected_result || "",
 test_data: row.test_data || "",
 sequence_type: row.sequence_type || "happy-path",
 test_priority: row.test_priority || "Medium",
 optimization_rationale: row.optimization_rationale || "",
 }));
 actionSuccess.value = `Imported test sequences CSV: ${file.name} (${rows.length} sequences)`;
 actionError.value = "";
}

// --- Remaining table CSV imports ---

function openBlackBoxCsvPicker() { blackBoxCsvInput.value?.click(); }
function openWhiteBoxCoverageCsvPicker() { whiteBoxCoverageCsvInput.value?.click(); }
function openWhiteBoxArtifactsCsvPicker() { whiteBoxArtifactsCsvInput.value?.click(); }
function openOracleCsvPicker() { oracleCsvInput.value?.click(); }
function openCoverageReportCsvPicker() { coverageReportCsvInput.value?.click(); }
function openTraceabilityCsvPicker() { traceabilityCsvInput.value?.click(); }
function openOptimizedSuiteCsvPicker() { optimizedSuiteCsvInput.value?.click(); }

async function handleBlackBoxCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 blackBoxTableRows.value = normalizeBlackBoxRows(rows);
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 clearDetailedSolutionState();
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 actionSuccess.value = `Imported black-box cases CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function handleWhiteBoxCoverageCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 whiteBoxCoverageTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.id || "WBC"}-${i + 1}`,
 id: row.id || `WBC-${i + 1}`, requirement_id: row.requirement_id || "",
 source_file: row.source_file || "", source_symbol: row.source_symbol || "",
 branch_or_path: row.branch_or_path || "", coverage_dimension: row.coverage_dimension || "",
 code_evidence: row.code_evidence || "", test_priority: row.test_priority || "Medium",
 designer_reviewed: row.designer_reviewed || "No",
 }));
 actionSuccess.value = `Imported white-box coverage items CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function handleWhiteBoxArtifactsCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 whiteBoxTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.id || "WBA"}-${i + 1}`,
 id: row.id || `WBA-${i + 1}`, requirement_id: row.requirement_id || "",
 source_file: row.source_file || "", source_method: row.source_method || "",
 coverage_type: row.coverage_type || "", priority: row.priority || "Medium",
 branch_condition: row.branch_condition || "", line_range: row.line_range || "",
 trace_status: row.trace_status || "code_only", expected_behavior: row.expected_behavior || "",
 test_guide: row.test_guide || "", test_data: row.test_data || "",
 suggested_action: row.suggested_action || "",
 }));
 actionSuccess.value = `Imported white-box artifacts CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function handleOracleCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 oracleTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.id || "ORACLE"}-${i + 1}`,
 id: row.id || `ORACLE-${i + 1}`, test_case_id: row.test_case_id || "",
 requirement_id: row.requirement_id || "", coverage_item_id: row.coverage_item_id || "",
 test_data: row.test_data || "", expected_result: row.expected_result || "",
 oracle_basis: row.oracle_basis || row.rationale || row.basis || "",
 confidence: row.confidence || "Medium",
 review_required: normalizeReviewRequired(row.review_required),
 }));
 actionSuccess.value = `Imported test oracle CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function handleCoverageReportCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 stateCoverageReportRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.model_id || "SM"}-COV-${i + 1}`,
 model_id: row.model_id || "", requirement_id: row.requirement_id || "",
 coverage_criterion: row.coverage_criterion || "", state_coverage: row.state_coverage || "",
 transition_coverage: row.transition_coverage || "", covered_states: row.covered_states || "",
 covered_transitions: row.covered_transitions || "", uncovered_states: row.uncovered_states || "",
 uncovered_transitions: row.uncovered_transitions || "", uncovered_reasons: row.uncovered_reasons || "",
 }));
 actionSuccess.value = `Imported coverage report CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function handleTraceabilityCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 stateTraceabilityTableRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `${row.model_id || "SM"}-TRACE-${i + 1}`,
 model_id: row.model_id || "", test_case_id: row.test_case_id || "",
 sequence_id: row.sequence_id || "", states: row.states || "",
 transitions: row.transitions || "", requirement_ids: row.requirement_ids || "",
 coverage_item_ids: row.coverage_item_ids || "",
 }));
 actionSuccess.value = `Imported traceability matrix CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function handleOptimizedSuiteCsvChange(event) {
 const file = event.target.files?.[0]; if (!file) return;
 const rows = parseCsvToObjects(await file.text());
 optimizedSuiteRows.value = rows.map((row, i) => ({
 local_id: row.local_id || `OPT-${i + 1}`, id: row.id || "",
 suite_type: row.suite_type || "Optimized", requirement_id: row.requirement_id || "",
 coverage_item_id: row.coverage_item_id || "", test_method: row.test_method || "",
 title: row.title || "",
 preconditions: row.preconditions || "", test_steps: row.test_steps || "",
 test_data: row.test_data || "", expected_result: row.expected_result || "",
 test_priority: row.test_priority || "Medium", retained_reason: row.retained_reason || row.retention_reason || "",
 }));
 actionSuccess.value = `Imported optimized suite CSV: ${file.name} (${rows.length} items)`;
 actionError.value = "";
}

async function uploadLocalProject() {
 if (!selectedFiles.value.length) {
 actionError.value = "Please choose a local project folder first.";
 return;
 }
 setBusy("upload");
 actionError.value = "";
 actionSuccess.value = "";
 probeOutput.value = "";
 try {
 const formData = new FormData();
 selectedFiles.value.forEach((file) => {
 formData.append("files", file, file.webkitRelativePath || file.name);
 });
 const payload = await requestJson("/api/projects/upload", { method: "POST", body: formData });
 deployment.value = { source: "local", ...payload.deployment };
 actionSuccess.value = `Local project uploaded successfully. Remote workspace switched to ${payload.deployment.remote_project_dir}`;
 await loadRemoteProjects();
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("upload");
 }
}

async function cloneGithubProject() {
 if (!githubRepoUrl.value.trim()) {
 actionError.value = "Please enter a GitHub repository URL.";
 return;
 }
 setBusy("clone");
 actionError.value = "";
 actionSuccess.value = "";
 probeOutput.value = "";
 try {
 const payload = await requestJson("/api/projects/clone", {
 method: "POST",
 body: JSON.stringify({ repo_url: githubRepoUrl.value.trim() }),
 });
 deployment.value = { source: "github", ...payload.deployment };
 actionSuccess.value = `GitHub repository cloned successfully. Remote workspace switched to ${payload.deployment.remote_project_dir}`;
 await loadRemoteProjects();
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("clone");
 }
}

function selectExistingProject(project) {
 deployment.value = { source: "existing", ...project };
 probeOutput.value = "";
 actionError.value = "";
 actionSuccess.value = `Switched the working directory to ${project.remote_project_dir}`;
}

async function probeWorkspace() {
 if (!deployment.value?.remote_project_dir) {
 actionError.value = "Please choose a remote project workspace first.";
 return;
 }
 setBusy("probe");
 actionError.value = "";
 actionSuccess.value = "";
 probeOutput.value = "";
 try {
 const payload = await requestJson("/api/workspace/probe", {
 method: "POST",
 body: JSON.stringify({ remote_project_dir: deployment.value.remote_project_dir }),
 });
 probeOutput.value = payload.output;
 actionSuccess.value = "Received a reply from Claude Code on the server.";
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("probe");
 }
}

async function executeRequirementParse(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!currentRequirementContent.value.trim()) {
 actionError.value = "Please provide requirement content first.";
 return;
 }
 if (!validateRegenerationRequest("requirements", isRegenerate)) return;
 setBusy("structureRequirements");
 actionError.value = "";
 actionSuccess.value = "";
 if (!isRegenerate) {
 clearStructuredResult();
 }
 try {
 const structurePayload = await requestJsonWithTimeout("/api/requirements/structure", {
 method: "POST",
 body: JSON.stringify({
	 source_type: requirementSourceType.value,
	 content: currentRequirementContent.value,
	 module: requirementModule.value.trim() || "General",
	 ...buildRegenerationPayload("requirements", isRegenerate),
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Requirement structuring");
 const structuredItems = structurePayload.structured_requirements || [];
 structuredTableRows.value = normalizeStructuredRows(structuredItems);
 providerInfo.value = structurePayload.provider || null;

 riskTableRows.value = [];
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 whiteBoxCoverageTableRows.value = [];
 stateModelTableRows.value = [];
 stateTransitionTableRows.value = [];
 stateSequenceTableRows.value = [];
 stateGeneratedTestCaseRows.value = [];
 stateCoverageReportRows.value = [];
 stateTraceabilityTableRows.value = [];
 whiteBoxTableRows.value = [];
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 clearRegenerationAdvice("requirements", isRegenerate);
 actionSuccess.value = `Requirement structuring completed with ${structuredTableRows.value.length} structured rows.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("structureRequirements");
 }
}

async function executeRiskAnalysis(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!structuredTableRows.value.length) {
 actionError.value = "Please complete requirement structuring first.";
 return;
 }
 if (!validateRegenerationRequest("risk", isRegenerate)) return;
 setBusy("analyzeRisk");
 actionError.value = "";
 actionSuccess.value = "";
 if (!isRegenerate) {
 riskTableRows.value = [];
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 }
 try {
 const payload = await requestJsonWithTimeout("/api/risk/analyze", {
 method: "POST",
 body: JSON.stringify({
 structured_requirements: structuredTableRows.value.map((row) => ({
 requirement_id: row.requirement_id || row.id,
 requirement: row.requirement || row.requirement_description,
 input_fields: row.input_fields,
 conditions: row.conditions,
 expected_action: row.expected_action || row.expected_actions,
	 })),
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 ...buildRegenerationPayload("risk", isRegenerate),
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Risk analysis");
 providerInfo.value = payload.provider || providerInfo.value;
 riskTableRows.value = normalizeRiskRows(payload.risk_analysis || payload.requirement_risk_scores || []);
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 clearRegenerationAdvice("risk", isRegenerate);
 actionSuccess.value = `Risk analysis completed with ${riskTableRows.value.length} rows.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("analyzeRisk");
 }
}

async function executeCoverageGeneration(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!blackBoxTableRows.value.length) {
 actionError.value = "Please complete black-box test case generation first.";
 return;
 }
 if (!validateRegenerationRequest("coverage", isRegenerate)) return;
 setBusy("generateCoverage");
 actionError.value = "";
 actionSuccess.value = "";
 if (!isRegenerate) {
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 coverageStrategyTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 }
 try {
 const payload = await requestJsonWithTimeout("/api/coverage/identify", {
 method: "POST",
 body: JSON.stringify({
	 black_box_test_cases: blackBoxTableRows.value,
	 structured_requirements: structuredTableRows.value,
	 risk_analysis: riskTableRows.value,
	 ...buildRegenerationPayload("coverage", isRegenerate),
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Coverage item identification");
 providerInfo.value = payload.provider || providerInfo.value;
 coverageTableRows.value = normalizeCoverageRows(payload.coverage_items || []);
 coverageMappingRows.value = normalizeCoverageMappingRows(payload.coverage_mappings || []);
 blackBoxTableRows.value = normalizeBlackBoxRows(payload.black_box_test_cases || blackBoxTableRows.value);
 syncCoverageAnalysis();
 coverageStrategyTableRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 clearRegenerationAdvice("coverage", isRegenerate);
 actionSuccess.value = `Coverage identification completed with ${coverageTableRows.value.length} items and ${coverageMappingRows.value.length} mappings.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateCoverage");
 }
}

async function executeTechniqueAssignment(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!coverageTableRows.value.length) {
 actionError.value = "Please complete coverage item generation first.";
 return;
 }
 if (!validateRegenerationRequest("strategy", isRegenerate)) return;
 setBusy("assignTechniques");
 actionError.value = "";
 actionSuccess.value = "";
 if (!isRegenerate) {
 coverageStrategyTableRows.value = [];
 blackBoxTableRows.value = [];
 coverageMappingRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 }
 try {
 const result = await requestJsonWithTimeout("/api/technique/assign", {
 method: "POST",
 body: JSON.stringify({
 coverage_items: coverageTableRows.value.map((row) => ({
 coverage_id: row.coverage_id || row.id,
 coverage_item: row.coverage_item || row.test_point,
 method: row.method || row.suggested_test_method,
 requirement: row.requirement || row.requirement_id,
 risk: row.risk || row.risk_id,
 risk_score: Number(row.risk_score) || 50,
 test_priority: row.test_priority,
 })),
 remote_workdir: deployment.value?.remote_project_dir || "",
 ...buildRegenerationPayload("strategy", isRegenerate),
 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Technique assignment");
 coverageStrategyTableRows.value = normalizeStrategyRows(result.coverage_strategies || result.technique_assignments || []);
 blackBoxTableRows.value = [];
 coverageMappingRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 clearRegenerationAdvice("strategy", isRegenerate);
 actionSuccess.value = `Strategies assigned to ${coverageStrategyTableRows.value.length} coverage items.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("assignTechniques");
 }
}

async function executeBlackBoxGeneration(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!structuredTableRows.value.length) {
 actionError.value = "Please complete requirement structuring first.";
 return;
 }
 if (!riskTableRows.value.length) {
 actionError.value = "Please complete risk analysis first.";
 return;
 }
 if (!validateRegenerationRequest("blackbox", isRegenerate)) return;
 setBusy("generateBlackBox");
 actionError.value = "";
 actionSuccess.value = "";
 if (!isRegenerate) {
 blackBoxTableRows.value = [];
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 }
 try {
 const payload = await requestJsonWithTimeout("/api/black-box/generate", {
 method: "POST",
 body: JSON.stringify({
 structured_requirements: structuredTableRows.value.map((row) => ({
 requirement_id: row.requirement_id || row.id,
 requirement: row.requirement || row.requirement_description,
 input_fields: row.input_fields,
 data_ranges: row.data_ranges,
 conditions: row.conditions,
 expected_action: row.expected_action || row.expected_actions,
	 })),
	 risk_analysis: riskTableRows.value,
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 ...buildRegenerationPayload("blackbox", isRegenerate),
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Black-box generation");
 providerInfo.value = payload.provider || providerInfo.value;
 blackBoxTableRows.value = normalizeBlackBoxRows(payload.black_box_test_cases || payload.test_cases || []);
 coverageTableRows.value = [];
 coverageMappingRows.value = [];
 clearDetailedSolutionState();
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 clearRegenerationAdvice("blackbox", isRegenerate);
 actionSuccess.value = `Black-box test design completed with ${blackBoxTableRows.value.length} items.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateBlackBox");
 }
}

async function executeDetailedTestGeneration(regenerate = false) {
 const isRegenerate = regenerate === true;
 if (!blackBoxTableRows.value.length) {
 actionError.value = "Please complete black-box test case generation first.";
 return;
 }
 if (!coverageTableRows.value.length) {
 actionError.value = "Please complete coverage identification first.";
 return;
 }
 if (!validateRegenerationRequest("detailed", isRegenerate)) return;
 setBusy("generateDetailedTests");
 actionError.value = "";
 actionSuccess.value = "";
 if (!isRegenerate) {
 clearDetailedSolutionState();
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 }
 try {
 const payload = await requestJsonWithTimeout("/api/detailed-tests/generate", {
 method: "POST",
 body: JSON.stringify({
 black_box_test_cases: blackBoxTableRows.value,
 coverage_items: coverageTableRows.value,
	 coverage_mappings: coverageMappingRows.value,
	 mode: detailedSolutionMode.value,
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 ...buildRegenerationPayload("detailed", isRegenerate),
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Detailed test generation");
 providerInfo.value = payload.provider || providerInfo.value;
 const selectedMode = payload.selected_solution || detailedSolutionMode.value || "solution1";
 detailedSolutionMode.value = selectedMode;
 const selectedRows = normalizeDetailedTestRows(payload.detailed_test_cases || []);
 const selectedSummary = normalizeSolutionSummaryRows(payload.solution_summary || []).find((row) => row.mode === selectedMode)
  || buildDetailedSolutionSummary(selectedMode, selectedRows);
 allDetailedSolutions.value = {
  ...allDetailedSolutions.value,
  [selectedMode]: {
   mode: selectedMode,
   name: selectedSummary.name || selectedDetailedSolutionLabel.value,
   summary: selectedSummary,
   test_cases: selectedRows.map((row) => ({ ...row })),
  },
 };
 detailedSolutionSummaryRows.value = [
  ...detailedSolutionSummaryRows.value.filter((row) => row.mode !== selectedMode),
  selectedSummary,
 ].sort((left, right) => detailedSolutionOptions.findIndex((item) => item.value === left.mode) - detailedSolutionOptions.findIndex((item) => item.value === right.mode));
 detailedTestCaseRows.value = selectedRows;
 aiCoverageSummary.value = null;
 aiCoverageGaps.value = [];
 aiTraceabilityRows.value = [];
 clearRegenerationAdvice("detailed", isRegenerate);
 actionSuccess.value = `${selectedDetailedSolutionLabel.value} generation completed with ${detailedTestCaseRows.value.length} cases.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateDetailedTests");
 }
}

async function executeStateModelGen() {
 if (!structuredTableRows.value.length) {
 actionError.value = "Please complete structured parsing first.";
 return;
 }
 if (!deployment.value?.remote_project_dir) {
 actionError.value = "Please choose a remote project workspace first.";
 return;
 }
 setBusy("generateStateModel");
 actionError.value = "";
 actionSuccess.value = "";
 stateModelTableRows.value = [];
 stateStatesTableRows.value = [];
 stateTransitionTableRows.value = [];
 stateSequenceTableRows.value = [];
 stateGeneratedTestCaseRows.value = [];
 stateCoverageReportRows.value = [];
 stateTraceabilityTableRows.value = [];
 try {
 const payload = await requestJsonWithTimeout("/api/state-model/generate", {
 method: "POST",
 body: JSON.stringify({
 structured_requirements: structuredTableRows.value.map((row) => ({
 id: row.id,
 requirement_description: row.requirement_description,
 input_fields: row.input_fields,
 data_ranges: row.data_ranges,
 conditions: row.conditions,
 expected_actions: row.expected_actions,
 risk_score: row.risk_score,
 test_priority: row.test_priority,
	 })),
	 coverage_criterion: selectedStateCoverageCriterion.value,
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "State model generation");
 providerInfo.value = payload.provider || providerInfo.value;
 const models = payload.state_test_models || [];
 if (payload.state_table || payload.state_transition_table || payload.all_state_optimal_sequence_table || payload.white_box_test_case_table) {
 const normalized = normalizeWhiteBoxDocumentArtifacts(payload);
 stateModelTableRows.value = [{
 local_id: "WB-DOC-MODEL",
 id: "WB-DOC",
 requirement_id: structuredTableRows.value.map((row) => row.id).join(" | "),
 related_coverage_items: "",
 model_kind: "state_transition_model",
 model_scope: "Document-aligned white-box state model",
 modeling_layer: "Implementation behavior",
 model_boundary: "Structured requirements and implementation evidence",
 state_count: normalized.states.length,
 initial_state: normalized.states[0]?.state_name || "",
 final_states: "",
 assumptions: "",
 model_type: "State Model",
	 derived_from_code: deployment.value?.remote_project_dir ? "Yes" : "No",
 source_inputs_requirements: structuredTableRows.value.map((row) => row.id).join(" | "),
 source_inputs_code_files: "",
 coverage_criterion_type: selectedStateCoverageCriterion.value,
 coverage_criterion_description: "",
 coverage_target_states: normalized.states.map((row) => row.state_id).join(" | "),
 coverage_target_transitions: normalized.transitions.map((row) => row.transition_id).join(" | "),
 }];
 stateStatesTableRows.value = normalized.states;
 stateTransitionTableRows.value = normalized.transitions;
 stateSequenceTableRows.value = normalized.sequences;
 stateGeneratedTestCaseRows.value = normalized.generatedTestCases;
 stateCoverageReportRows.value = [];
 stateTraceabilityTableRows.value = [];
 codeDerivedCoverageItems.value = [];
 actionSuccess.value = `White-box model generation completed: ${normalized.states.length} states, ${normalized.transitions.length} transitions, ${normalized.sequences.length} sequences, ${normalized.generatedTestCases.length} cases.`;
 } else {
 const normalized = normalizeStateArtifacts(models);
 stateModelTableRows.value = normalized.models;
 stateStatesTableRows.value = normalized.states;
 stateTransitionTableRows.value = normalized.transitions;
 stateSequenceTableRows.value = normalized.sequences;
 stateGeneratedTestCaseRows.value = normalized.generatedTestCases;
 stateCoverageReportRows.value = normalized.coverageReports;
 stateTraceabilityTableRows.value = normalized.traceability;
 codeDerivedCoverageItems.value = normalized.codeDerivedCoverageItems;
 actionSuccess.value = `State model generation completed: ${normalized.states.length} states, ${normalized.transitions.length} transitions, ${normalized.sequences.length} test sequences.`;
 }
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateStateModel");
 }
}

function removeTableRow(tableRef, localId) {
 if (!localId) return;
 if (tableRef && Array.isArray(tableRef.value)) {
 tableRef.value = tableRef.value.filter((row) => row.local_id !== localId);
 return;
 }
 if (Array.isArray(tableRef)) {
 for (let index = tableRef.length - 1; index >= 0; index -= 1) {
 if (tableRef[index]?.local_id === localId) tableRef.splice(index, 1);
 }
 }
}

function cleanAndRenumberRequirements() {
 structuredTableRows.value = structuredTableRows.value.map((row, index) => ({
 ...row,
 local_id: row.local_id || `REQ-${index + 1}`,
 id: row.id || `REQ-${String(index + 1).padStart(3, "0")}`,
 risk_id: row.risk_id || riskIdForIndex(index),
 risk_category: row.risk_category || deriveRiskCategory(row),
 residual_risk: row.residual_risk || deriveResidualRisk(row.test_priority || "Medium"),
 }));
 actionSuccess.value = "Requirement IDs and Risk IDs were normalized.";
}

function addStructuredRow() {
 const index = structuredTableRows.value.length;
 const requirementId = `REQ-${String(index + 1).padStart(3, "0")}`;
 structuredTableRows.value.push({
 local_id: `REQ-MANUAL-${index + 1}`,
 requirement_id: requirementId,
 requirement: "",
 expected_action: "",
 id: requirementId,
 requirement_description: "",
 input_fields: "",
 data_ranges: "",
 conditions: "",
 expected_actions: "",
 risk_id: riskIdForIndex(index),
 risk_score: "50",
 test_priority: "Medium",
 risk_category: "Functional",
 risk_rationale: "Designer-added requirement; please review impact, likelihood, and complexity.",
 residual_risk: deriveResidualRisk("Medium"),
 states: "",
 transitions: "",
 version: "1.0",
 business_priority: "Medium",
 });
}

function addRiskRow() {
 const index = riskTableRows.value.length;
 const requirement = structuredTableRows.value[index]?.id || structuredTableRows.value[0]?.id || "";
 riskTableRows.value.push({
 local_id: `RISK-MANUAL-${index + 1}`,
 risk_id: riskIdForRequirement(requirement) || riskIdForIndex(index),
 requirement,
 area: "Functional",
 risk_statement: "",
 likelihood: "3",
 impact: "3",
 score: "9",
 priority: "Medium",
 design_response: "",
 });
}

function toggleTechnique(row, technique) {
 if (!row.techniques) row.techniques = [];
 const idx = row.techniques.indexOf(technique);
 if (idx >= 0) row.techniques.splice(idx, 1);
 else row.techniques.push(technique);
}

function addCoverageRow() {
 const index = coverageTableRows.value.length + 1;
 const coverageId = `CI-MANUAL-${String(index).padStart(3, "0")}`;
 coverageTableRows.value.push({
 local_id: `CI-MANUAL-${index}`,
 coverage_id: coverageId,
 coverage_label: `EP-MANUAL-${String(index).padStart(3, "0")}`,
 coverage_item: "",
 method: "Equivalence Partitioning",
 requirement: structuredTableRows.value[0]?.id || "",
 risk: riskTableRows.value[0]?.risk_id || `R-MANUAL-${String(index).padStart(3, "0")}`,
 id: coverageId,
 requirement_id: structuredTableRows.value[0]?.id || "",
 risk_id: riskTableRows.value[0]?.risk_id || `R-MANUAL-${String(index).padStart(3, "0")}`,
 test_point: "",
 coverage_dimension: "",
 risk_score: "50",
 suggested_test_method: "Equivalence Partitioning",
 test_priority: "Medium",
 coverage_status: "Uncovered",
 linked_test_cases: "",
 source_test_case_ids: "",
 coverage_criterion: "Equivalence Partitioning",
 target_coverage_level: "",
 parent_item_id: "",
 techniques: [],
 });
}

function addStrategyRow() {
 const index = coverageStrategyTableRows.value.length + 1;
 const coverage = coverageTableRows.value[0] || {};
 coverageStrategyTableRows.value.push({
 local_id: `STR-MANUAL-${index}`,
 coverage_id: coverage.id || `CI-MANUAL-${String(index).padStart(3, "0")}`,
 requirement: coverage.requirement_id || coverage.requirement || "",
 risk: coverage.risk_id || coverage.risk || "",
 coverage_point: coverage.test_point || coverage.coverage_item || "",
 selected_method: coverage.suggested_test_method || coverage.method || "Equivalence Partitioning",
 criterion: coverage.coverage_criterion || coverage.suggested_test_method || "Equivalence Partitioning",
 target_coverage_level: "At least one generated and reviewed test case covers this coverage item.",
 strategy_id: `STR-MANUAL-${index}`,
 coverage_item_id: coverage.id || "",
 requirement_id: coverage.requirement_id || "",
 risk_id: coverage.risk_id || "",
 selected_methods: [coverage.suggested_test_method || "Equivalence Partitioning"],
 suggested_test_method: coverage.suggested_test_method || "Equivalence Partitioning",
 coverage_criterion: coverage.coverage_criterion || coverage.suggested_test_method || "Equivalence Partitioning",
 });
}

function addBlackBoxRow() {
 const index = blackBoxTableRows.value.length + 1;
 const requirement = structuredTableRows.value[0] || {};
 const risk = riskTableRows.value[0] || {};
 const caseId = `TC-MANUAL-${String(index).padStart(3, "0")}`;
 const requirementId = requirement.requirement_id || requirement.id || "";
 const riskId = risk.risk_id || riskIdForRequirement(requirementId);
 blackBoxTableRows.value.push({
 local_id: `TC-MANUAL-${index}`,
 case_id: caseId,
 case_name: "",
 req: requirementId,
 risk: riskId,
 technique: "Equivalence Partitioning",
 priority: "Medium",
 input: "",
 id: caseId,
 requirement_id: requirementId,
 risk_id: riskId,
 test_method: "Equivalence Partitioning",
 title: "",
 preconditions: "",
 test_steps: "",
 test_data: "",
 expected_result: "",
 test_priority: "Medium",
 post_conditions: "",
 test_level: "System",
 test_type: "Functional",
 execution_status: "Not Run",
 });
}

function addOracleRow() {
 const index = oracleTableRows.value.length + 1;
 const selectedReq = oracleSelectedReqId.value
 ? structuredTableRows.value.find((row) => row.id === oracleSelectedReqId.value)
 : structuredTableRows.value[0];
 oracleTableRows.value.push({
 local_id: `ORACLE-MANUAL-${index}`,
 id: `ORACLE-MANUAL-${String(index).padStart(3, "0")}`,
 test_case_id: "",
 requirement_id: selectedReq?.id || "",
 coverage_item_id: "",
 test_data: oracleTestDataInput.value.trim(),
 expected_result: "",
 oracle_basis: "",
 confidence: "Medium",
 review_required: "Yes",
 });
}

function addStateModelRow() {
 const index = stateModelTableRows.value.length + 1;
 stateModelTableRows.value.push({
 local_id: `SM-MANUAL-${index}`,
 id: `SM-MANUAL-${index}`,
 requirement_id: "",
 related_coverage_items: "",
 coverage_targets: "",
 model_kind: "state_transition_model",
 model_scope: "",
 modeling_layer: "Backend Authentication Decision Flow",
 model_boundary: "",
 state_count: 0,
 initial_state: "",
 final_states: "",
 assumptions: "",
 model_type: "Mealy",
 derived_from_code: "No",
 source_inputs_requirements: "",
 source_inputs_code_files: "",
 coverage_criterion_type: selectedStateCoverageCriterion.value,
 coverage_criterion_description: "",
 coverage_target_states: "",
 coverage_target_transitions: "",
 });
}

function addStateStateRow() {
 const index = stateStatesTableRows.value.length + 1;
 stateStatesTableRows.value.push({
 local_id: `WB-S-MANUAL-${index}`,
 state_id: `S${index}`,
 state_name: "",
 meaning: "",
 observable_evidence: "",
 model_id: "WB-DOC",
 description: "",
 state_type: index === 1 ? "initial" : "normal",
 invariant: "",
 evidence: "",
 entry_action: "",
 exit_action: "",
 });
}

function addStateTransitionRow(modelId = "") {
 const index = stateTransitionTableRows.value.length + 1;
 const transitionId = `TR-MANUAL-${index}`;
 stateTransitionTableRows.value.push({
 local_id: `${modelId || "SM"}-TR-MANUAL-${index}`,
 model_id: modelId || stateModelTableRows.value[0]?.id || "",
 transition_id: transitionId,
 event_guard: "",
 id: transitionId,
 from_state_id: "",
 from_state: "",
 to_state_id: "",
 to_state: "",
 event: "",
 condition: "",
 guard_expression: "",
 outcome: "",
 expected_action: "",
 transition_type: "normal",
 priority: "Medium",
 source_type: "",
 source_file: "",
 source_method: "",
 source_line_range: "",
 trace_status: "traced",
 linked_requirement_ids: "",
 linked_coverage_item_ids: "",
 });
}

function addStateSequenceRow(modelId = "") {
 const model = stateModelTableRows.value.find((row) => row.id === modelId) || stateModelTableRows.value[0] || {};
 const index = stateSequenceTableRows.value.length + 1;
 const sequenceId = `SEQ-MANUAL-${index}`;
 stateSequenceTableRows.value.push({
 local_id: `${model.id || "SM"}-SEQ-MANUAL-${index}`,
 sequence_id: sequenceId,
 coverage_criterion: selectedStateCoverageCriterion.value,
 ordered_test_case_sequence: "",
 corresponding_state_path: "",
 covered_states: "",
 why_optimal: "",
 model_id: model.id || "",
 requirement_id: model.requirement_id || "",
 related_coverage_items: model.coverage_targets || "",
 id: sequenceId,
 covered_transitions: "",
 sequence_steps: "",
 expected_result: "",
 test_data: "",
 sequence_type: "happy-path",
 test_priority: "Medium",
 optimization_rationale: "",
 });
}

function addWhiteBoxTestCaseRow() {
 const index = stateGeneratedTestCaseRows.value.length + 1;
 const testCaseId = `TC-WB-MANUAL-${index}`;
 stateGeneratedTestCaseRows.value.push({
 local_id: `WB-TC-MANUAL-${index}`,
 test_case_id: testCaseId,
 purpose: "",
 precondition: "",
 operation_input: "",
 expected_state_assertion: "",
 model_id: "WB-DOC",
 id: testCaseId,
 source_sequence_id: "",
 requirement_id: "",
 related_coverage_items: "",
 title: "",
 preconditions: "",
 test_steps: "",
 test_data: "",
 expected_result: "",
 test_priority: "High",
 });
}

function buildStateModelsPayload() {
 return stateModelTableRows.value.map((model) => ({
 id: model.id,
 requirement_id: model.requirement_id,
 related_coverage_items: [],
 model_kind: model.model_kind || "state_transition_model",
 model_scope: model.model_scope || "",
 modeling_layer: model.modeling_layer || "",
 model_boundary: model.model_boundary || "",
 states: stateStatesTableRows.value
 .filter((s) => s.model_id === model.id)
 .map((s) => s.state_name),
 state_definitions: stateStatesTableRows.value
 .filter((s) => s.model_id === model.id)
 .map((s) => ({
 id: s.state_id,
 name: s.state_name,
 description: s.description,
 state_type: s.state_type,
 invariant: s.invariant,
 evidence: s.evidence,
 })),
 initial_state: model.initial_state,
 final_states: splitPipeText(model.final_states),
 state_descriptions: model.state_descriptions || "",
 entry_exit_actions: model.entry_exit_actions || "",
 assumptions: splitPipeText(model.assumptions),
 model_type: model.model_type,
 derived_from_code: model.derived_from_code === "Yes",
 source_inputs: {
 requirements: splitPipeText(model.source_inputs_requirements),
 code_files: splitPipeText(model.source_inputs_code_files),
 },
 coverage_targets: splitPipeText(model.coverage_targets),
 coverage_criterion: model.coverage_criterion_type || "All-State Coverage",
 coverage_goal: {
 type: model.coverage_criterion_type || "All-State Coverage",
 description: model.coverage_criterion_description || "",
 target_states: splitPipeText(model.coverage_target_states),
 target_transitions: splitPipeText(model.coverage_target_transitions),
 },
 transitions: stateTransitionTableRows.value
 .filter((transition) => transition.model_id === model.id)
 .map((transition) => ({
 id: transition.id,
 from_state: transition.from_state,
 event: transition.event,
 condition: transition.condition,
 guard_expression: transition.guard_expression,
 to_state: transition.to_state,
 outcome: transition.outcome,
 expected_action: transition.expected_action,
 transition_type: transition.transition_type,
 priority: transition.priority,
 source: {
 type: transition.source_type,
 file: transition.source_file,
 method: transition.source_method,
 line_range: transition.source_line_range,
 },
 trace_status: transition.trace_status,
 linked_requirement_ids: splitPipeText(transition.linked_requirement_ids),
 linked_coverage_target_ids: splitPipeText(transition.linked_coverage_item_ids),
 })),
 generated_sequences: stateSequenceTableRows.value
 .filter((sequence) => sequence.model_id === model.id)
 .map((sequence) => ({
 id: sequence.id,
 covered_states: splitPipeText(sequence.covered_states),
 covered_transitions: splitPipeText(sequence.covered_transitions),
 sequence_steps: splitPipeText(sequence.sequence_steps),
 expected_result: sequence.expected_result,
 test_priority: sequence.test_priority,
 test_data: splitPipeText(sequence.test_data),
 sequence_type: sequence.sequence_type,
 optimization_rationale: sequence.optimization_rationale,
 })),
 generated_test_cases: stateGeneratedTestCaseRows.value
 .filter((testCase) => testCase.model_id === model.id)
 .map((testCase) => ({
 id: testCase.id,
 source_sequence_id: testCase.source_sequence_id,
 requirement_id: testCase.requirement_id,
 title: testCase.title,
 preconditions: splitPipeText(testCase.preconditions),
 test_steps: splitPipeText(testCase.test_steps),
 test_data: splitPipeText(testCase.test_data),
 expected_result: testCase.expected_result,
 test_priority: testCase.test_priority,
 })),
 coverage_report: stateCoverageReportRows.value.find((report) => report.model_id === model.id) || {},
 traceability: stateTraceabilityTableRows.value
 .filter((row) => row.model_id === model.id)
 .map((row) => ({
 test_case_id: row.test_case_id,
 sequence_id: row.sequence_id,
 states: splitPipeText(row.states),
 transitions: splitPipeText(row.transitions),
 requirement_ids: splitPipeText(row.requirement_ids),
 coverage_item_ids: splitPipeText(row.coverage_item_ids),
 coverage_target_ids: splitPipeText(row.coverage_item_ids),
 })),
 }));
}

async function optimizeCurrentSuite() {
 const blackBoxRows = blackBoxTableRows.value.map((row) => ({
 local_id: `OPT-${row.local_id}`,
 suite_type: "Black-Box",
 id: row.id,
 requirement_id: row.requirement_id,
 coverage_item_id: row.coverage_item_id,
 test_method: row.test_method,
 title: row.title,
 expected_result: row.expected_result,
 test_priority: row.test_priority || "Medium",
 retained_reason: row.test_priority === "High" ? "High-priority requirement coverage" : "Adds black-box coverage",
 }));
 const stateCaseRows = stateGeneratedTestCaseRows.value.map((row) => ({
 local_id: `OPT-${row.local_id}`,
 suite_type: "State Model",
 id: row.id,
 requirement_id: row.requirement_id,
 coverage_item_id: row.related_coverage_items,
 test_method: "State Transition Testing",
 title: row.title,
 expected_result: row.expected_result,
 test_priority: row.test_priority || "Medium",
 retained_reason: "Covers FR 4.0 state sequence and traceability target",
 }));
 const stateSequenceRows = stateSequenceTableRows.value
 .filter((row) => !stateGeneratedTestCaseRows.value.some((testCase) => testCase.source_sequence_id === row.id))
 .map((row) => ({
 local_id: `OPT-${row.local_id}`,
 suite_type: "State Sequence",
 id: row.id,
 requirement_id: row.requirement_id,
 coverage_item_id: row.related_coverage_items,
 test_method: "State Transition Testing",
 title: row.sequence_steps,
 expected_result: row.expected_result,
 test_priority: row.test_priority || "Medium",
 retained_reason: "Covers state model criterion where no derived test case exists",
 }));
 try {
 const payload = await requestJson("/api/suite/optimize", {
 method: "POST",
 body: JSON.stringify({
 black_box_test_cases: blackBoxRows,
 state_generated_test_cases: stateCaseRows,
 state_test_sequences: stateSequenceRows,
 }),
 });
 optimizedSuiteRows.value = payload.optimized_suite || [];
 } catch (error) {
 actionError.value = error.message;
 return;
 }
 actionSuccess.value = `Test Suite Optimization completed, keeping ${optimizedSuiteRows.value.length} items.`;
}

function confirmArtifact(artifactType, count, rationale) {
 const index = reviewLogRows.value.length + 1;
 reviewLogRows.value.push({
 local_id: `REV-${index}`,
 entry_id: `REV-${String(index).padStart(3, "0")}`,
 artifact_type: artifactType,
 artifact_id: `${artifactType}-${count}`,
 designer_action: "Confirmed",
 before: `${count} item(s) generated`,
 after: `${count} item(s) accepted for downstream use`,
 rationale,
 });
 actionSuccess.value = `Recorded ${artifactType} human review entries.`;
}

function exportJsonFile(fileName, data) {
 const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = fileName;
 link.click();
 URL.revokeObjectURL(link.href);
}

function exportCellValue(value) {
 if (Array.isArray(value)) return value.join(" | ");
 if (value && typeof value === "object") return JSON.stringify(value);
 return value ?? "";
}

function isExportTableExpanded(id) {
 return expandedExportTableIds.value.includes(id);
}

function toggleExportTable(id) {
 if (isExportTableExpanded(id)) {
 expandedExportTableIds.value = expandedExportTableIds.value.filter((item) => item !== id);
 return;
 }
 expandedExportTableIds.value = [...expandedExportTableIds.value, id];
}

function downloadExportSectionCsv(section) {
 const escapeCsv = (value) => `"${String(exportCellValue(value)).replace(/"/g, '""')}"`;
 const lines = [
 section.headers.join(","),
 ...section.rows.map((row) => section.headers.map((key) => escapeCsv(row[key])).join(",")),
 ];
 const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = section.csvFile;
 link.click();
 URL.revokeObjectURL(link.href);
}

function downloadExportSectionJson(section) {
 exportJsonFile(section.jsonFile, section.rows);
}

function downloadIeee829Markdown() {
 const markdown = integratedIeee829Document.value?.markdown || "";
 if (!markdown.trim()) {
 actionError.value = "No integrated Markdown document is currently available.";
 return;
 }
 const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8;" });
 const link = document.createElement("a");
 link.href = URL.createObjectURL(blob);
 link.download = "ieee829_integrated_test_document.md";
 link.click();
 URL.revokeObjectURL(link.href);
}

function syncOraclesToBlackBox() {
 if (!oracleTableRows.value.length || !blackBoxTableRows.value.length) return;
 const oracleByTestCaseId = new Map(
 oracleTableRows.value
 .filter((row) => row.test_case_id)
 .map((row) => [row.test_case_id, row])
 );
 blackBoxTableRows.value = blackBoxTableRows.value.map((row) => {
 const oracle = oracleByTestCaseId.get(row.id);
 if (!oracle) return row;
 return {
 ...row,
 expected_result: oracle.expected_result || row.expected_result,
 };
 });
}


async function executeOracleGeneration() {
 const hasUserInput = oracleReqDescription.value.trim() || oracleTestDataInput.value.trim();
 if (!hasUserInput && !structuredTableRows.value.length) {
 actionError.value = "Please complete structured parsing first, or enter the requirement description and test data above directly.";
 return;
 }
 if (!hasUserInput && !blackBoxTableRows.value.length) {
 actionError.value = "Please complete black-box test design first, or enter test data above directly.";
 return;
 }
 setBusy("generateOracle");
 actionError.value = "";
 actionSuccess.value = "";
 oracleTableRows.value = [];
 optimizedSuiteRows.value = [];
 try {
 const userTestData = oracleTestDataInput.value.trim()
 .split("\n")
 .filter((line) => line.trim())
 .map((line) => line.trim());
 const userTestSteps = oracleTestStepsInput.value.trim()
 .split("\n")
 .filter((line) => line.trim())
 .map((line) => line.trim());
 const selectedReq = oracleSelectedReqId.value
 ? structuredTableRows.value.find((r) => r.id === oracleSelectedReqId.value)
 : null;
 const selectedRequirementId = oracleSelectedReqId.value || "MANUAL-REQ";
 const userReqDescription = oracleReqDescription.value.trim() || (selectedReq ? selectedReq.requirement_description : "");

 const directTestCases = hasUserInput
 ? [{
 id: "ORACLE-DIRECT-001",
 requirement_id: selectedRequirementId,
 coverage_item_id: "",
 test_method: "Requirements-Based Testing",
 preconditions: [],
 test_steps: userTestSteps.length ? userTestSteps : ["Execute actions based on test data"],
 test_data: userTestData.length ? userTestData : ["(The user did not provide specific test data)"],
 expected_result: "",
 test_priority: "High",
 }]
 : [];

 const structuredReqs = hasUserInput && !structuredTableRows.value.length
 ? [{ id: "MANUAL-REQ", requirement_description: userReqDescription, conditions: "", expected_actions: "" }]
 : structuredTableRows.value.map((row) => ({
 id: row.id,
 requirement_description: row.requirement_description,
 conditions: row.conditions,
 expected_actions: row.expected_actions,
 }));

 const coverageItems = hasUserInput && !coverageTableRows.value.length
 ? []
 : coverageTableRows.value.map((row) => ({
 id: row.id,
 requirement_id: row.requirement_id,
 risk_id: row.risk_id,
 test_point: row.test_point,
 suggested_test_method: row.suggested_test_method,
 test_priority: row.test_priority,
 }));

 const testCases = directTestCases.length
 ? directTestCases
 : blackBoxTableRows.value.map((row) => ({
 id: row.id,
 requirement_id: row.requirement_id,
 risk_id: row.risk_id,
 coverage_item_id: row.coverage_item_id,
 test_method: row.test_method,
 preconditions: splitPipeText(row.preconditions),
 test_steps: splitPipeText(row.test_steps),
 test_data: splitPipeText(row.test_data),
 expected_result: row.expected_result,
 test_priority: row.test_priority,
 }));

 const payload = await requestJsonWithTimeout("/api/oracle/generate", {
 method: "POST",
 body: JSON.stringify({
 structured_requirements: structuredReqs,
 coverage_items: coverageItems,
	 black_box_test_cases: testCases,
	 state_test_models: buildStateModelsPayload(),
	 remote_workdir: deployment.value?.remote_project_dir || "",
	 }),
 }, REMOTE_GENERATION_TIMEOUT_MS, "Oracle generation");
 oracleTableRows.value = normalizeOracleRows(payload.test_oracles || []);
 syncOraclesToBlackBox();
 actionSuccess.value = `Test oracle generation completed with ${oracleTableRows.value.length} items.`;
 } catch (error) {
 actionError.value = error.message;
 } finally {
 clearBusy("generateOracle");
 }
}

async function refreshAll() {
 await Promise.all([loadStatus(), loadRemoteProjects()]);
}

onMounted(refreshAll);
onBeforeUnmount(stopBusyTimer);
</script>

<template>
 <div :class="['workspace-app', { collapsed: sidebarCollapsed }]">
 <div v-if="isModelBusy" class="busy-banner">
 <div class="busy-card busy-card-inline">
 <div class="busy-spinner" />
 <p class="eyebrow copper">Model Running</p>
 <h3>{{ busyTitle }}</h3>
 <p class="busy-copy">{{ busyDescription }}</p>
 <div class="busy-meta">Elapsed {{ busyElapsedSeconds }}s</div>
 </div>
 </div>

 <aside :class="['sidebar', { collapsed: sidebarCollapsed }]">
 <div class="sidebar-header">
 <button
 :class="['sidebar-brand', { 'is-collapsed-trigger': sidebarCollapsed }]"
 type="button"
 @click="sidebarCollapsed && (sidebarCollapsed = false)"
>
 <div class="brand-mark" v-html="brandIcon" />
 <div class="brand-copy">
 <h1>AutoTestDesign</h1>
 </div>
 </button>
 <button
 v-if="!sidebarCollapsed"
 class="sidebar-toggle"
 type="button"
 @click="sidebarCollapsed = !sidebarCollapsed"
>
 <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
 <path v-if="!sidebarCollapsed" d="M10 4l-4 4 4 4" />
 <path v-else d="M6 4l4 4-4 4" />
 </svg>
 </button>
 </div>

 <div class="sidebar-section-label">Workflow</div>

 <nav class="sidebar-nav">
 <button
 v-for="item in navItems"
 :key="item.key"
 :class="['sidebar-nav-item', { active: page === item.key }]"
 @click="page = item.key"
>
 <span class="nav-pill" v-html="navIcon(item.key)" />
 <span class="nav-copy">
 <strong>{{ item.title }}</strong>
 </span>
 </button>
 </nav>

 <div class="sidebar-footer">
 <span class="footer-label"><span class="footer-dot" /> Current Workspace</span>
 <strong class="footer-project">{{ activeProjectName }}</strong>
 <p class="footer-path">{{ currentWorkspace }}</p>
 </div>
 </aside>

 <main class="content">
 <header v-if="page === 'workflow'" :class="['content-hero', { 'workflow-hero': page === 'workflow' }]">
 <div class="hero-copy-block">
 <p class="eyebrow warm">{{ pageMeta.eyebrow }}</p>
 <h2>{{ pageMeta.title }}</h2>
 <p class="hero-copy">{{ pageMeta.copy }}</p>
 <div class="hero-badges">
 <div class="hero-badge">
 <span>Environment</span>
 <strong>{{ environmentReadyLabel }}</strong>
 </div>
 <div class="hero-badge">
 <span>Current Source</span>
 <strong>{{ activeSourceLabel }}</strong>
 </div>
 <div class="hero-badge">
 <span>Available Projects</span>
 <strong>{{ remoteProjects.length }}</strong>
 </div>
 </div>
 </div>
 <div class="hero-side">
 <button
 class="hero-spotlight workspace-current"
 type="button"
 @click="workspacePickerOpen = !workspacePickerOpen"
>
 <span>Current Workspace</span>
 <strong>{{ activeProjectName }}</strong>
 <p>{{ currentWorkspace }}</p>
 </button>

 <div v-if="workspacePickerOpen" class="workspace-project-popover">
 <div v-if="loadingProjects" class="inline-empty compact-empty">Loading remote projects...</div>
 <div v-else-if="!remoteProjects.length" class="inline-empty compact-empty">No available projects yet.</div>
 <div v-else class="existing-grid workspace-project-list">
 <button
 v-for="project in remoteProjects"
 :key="project.remote_project_dir"
 :class="['existing-item', { active: currentWorkspace === project.remote_project_dir }]"
 type="button"
 @click="selectExistingProject(project); workspacePickerOpen = false"
>
 <strong>{{ project.project_name }}</strong>
 <span>{{ project.remote_project_dir }}</span>
 </button>
 </div>
 </div>

 <div class="workspace-dock">
 <input ref="directoryInput" class="hidden-input" type="file" webkitdirectory directory multiple @change="handleDirectoryChange" />
 <div class="workspace-tabs" aria-label="Project Setup Method">
 <button
 :class="{ active: workspaceImportMode === 'local' }"
 type="button"
 @click="workspaceImportMode = 'local'"
>
 Local
 </button>
 <button
 :class="{ active: workspaceImportMode === 'github' }"
 type="button"
 @click="workspaceImportMode = 'github'"
>
 GitHub
 </button>
 </div>

 <section v-if="workspaceImportMode === 'local'" class="workspace-mode-panel workspace-mode-local">
 <button class="secondary-action compact-action" type="button" @click="openFolderPicker">Choose Folder</button>
 <div class="selection-chip compact-selection">{{ selectedFileSummary }}</div>
 <button class="primary-action compact-action" type="button" :disabled="busyActions.includes('upload')" @click="uploadLocalProject">
 {{ busyActions.includes("upload") ? "Uploading..." : "Upload Project" }}
 </button>
 </section>

 <section v-else-if="workspaceImportMode === 'github'" class="workspace-mode-panel workspace-mode-github">
 <input v-model="githubRepoUrl" class="text-input compact-input" type="url" placeholder="https://github.com/owner/repo.git" />
 <button class="primary-action compact-action" type="button" :disabled="busyActions.includes('clone')" @click="cloneGithubProject">
 {{ busyActions.includes("clone") ? "Cloning..." : "Clone Repository" }}
 </button>
 </section>
 </div>
 </div>
 </header>

 <section v-if="statusError" class="feedback error">{{ statusError }}</section>
 <section v-if="actionError" class="feedback error">{{ actionError }}</section>
 <section v-if="actionSuccess" class="feedback success">{{ actionSuccess }}</section>

 <input ref="structuredCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleStructuredCsvChange" />
 <input ref="riskCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleRiskCsvChange" />
 <input ref="coverageCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleCoverageCsvChange" />
 <input ref="strategyCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleStrategyCsvChange" />
 <input ref="stateModelsCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleStateModelsCsvChange" />
 <input ref="stateStatesCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleStateStatesCsvChange" />
 <input ref="stateTransitionsCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleStateTransitionsCsvChange" />
 <input ref="stateSequencesCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleStateSequencesCsvChange" />
 <input ref="blackBoxCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleBlackBoxCsvChange" />
 <input ref="whiteBoxCoverageCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleWhiteBoxCoverageCsvChange" />
 <input ref="whiteBoxArtifactsCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleWhiteBoxArtifactsCsvChange" />
 <input ref="oracleCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleOracleCsvChange" />
 <input ref="coverageReportCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleCoverageReportCsvChange" />
 <input ref="traceabilityCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleTraceabilityCsvChange" />
 <input ref="optimizedSuiteCsvInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleOptimizedSuiteCsvChange" />

 <template v-if="page === 'workflow'">
 <article class="workflow-map-panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Workflow</p>
 <h3>Branch-Based Workflow Workspace</h3>
 </div>
 <span class="mini-tag">branch map</span>
 </div>
 <div class="workflow-map">
 <div class="workflow-map-spine" aria-hidden="true"></div>

 <section class="workflow-map-section workflow-map-entry">
 <button
 v-for="stage in workflowMap.entry"
 :key="stage.id"
 type="button"
 :class="['workflow-map-node', 'workflow-map-node-common', { active: page === workflowTargetPage(stage.id) }]"
 @click="page = workflowTargetPage(stage.id)"
>
 <span class="workflow-map-dot" aria-hidden="true"></span>
 <span class="workflow-map-kicker">{{ stage.step }}</span>
 <strong>{{ stage.title }}</strong>
 <span>{{ stage.copy }}</span>
 <em>{{ stage.outputs }}</em>
 <b :class="['workflow-status', workflowStatusClass(stage.id)]">{{ workflowStatusById[stage.id] }}</b>
 </button>
 </section>

 <section class="workflow-map-section">
 <button
 v-for="stage in workflowMap.preparation"
 :key="stage.id"
 type="button"
 :class="['workflow-map-node', 'workflow-map-node-common', { active: page === workflowTargetPage(stage.id) }]"
 @click="page = workflowTargetPage(stage.id)"
>
 <span class="workflow-map-dot" aria-hidden="true"></span>
 <span class="workflow-map-kicker">{{ stage.step }}</span>
 <strong>{{ stage.title }}</strong>
 <span>{{ stage.copy }}</span>
 <em>{{ stage.outputs }}</em>
 <b :class="['workflow-status', workflowStatusClass(stage.id)]">{{ workflowStatusById[stage.id] }}</b>
 </button>
 </section>

 <div class="workflow-split-label">
 <span>split</span>
 <strong>Parallel Black-Box and White-Box Design</strong>
 </div>

 <section class="workflow-branch-pair" aria-label="Black-Box and White-Box Branches">
 <div
 v-for="branch in workflowMap.branches"
 :key="branch.id"
 :class="['workflow-branch-lane', `workflow-branch-lane-${branch.id}`]"
>
 <div class="workflow-branch-title">
 <span>{{ branch.label }}</span>
 <strong>{{ branch.title }}</strong>
 <p>{{ branch.summary }}</p>
 </div>

 <div class="workflow-branch-sequence">
 <button
 v-for="stage in branch.stages"
 :key="stage.id"
 type="button"
 :class="['workflow-map-node', `workflow-map-node-${stage.lane}`, { active: page === workflowTargetPage(stage.id) }]"
 @click="page = workflowTargetPage(stage.id)"
>
 <span class="workflow-map-dot" aria-hidden="true"></span>
 <span class="workflow-map-kicker">{{ stage.step }}</span>
 <strong>{{ stage.title }}</strong>
 <span>{{ stage.copy }}</span>
 <em>{{ stage.outputs }}</em>
 <b :class="['workflow-status', workflowStatusClass(stage.id)]">{{ workflowStatusById[stage.id] }}</b>
 </button>
 </div>
 </div>
 </section>

 <div class="workflow-split-label workflow-merge-label">
 <span>merge</span>
 <strong>Evidence Consolidation and Delivery</strong>
 </div>

 <section class="workflow-map-section workflow-map-merge">
 <button
 v-for="stage in workflowMap.merge"
 :key="stage.id"
 type="button"
 :class="['workflow-map-node', 'workflow-map-node-common', { active: page === workflowTargetPage(stage.id) }]"
 @click="page = workflowTargetPage(stage.id)"
>
 <span class="workflow-map-dot" aria-hidden="true"></span>
 <span class="workflow-map-kicker">{{ stage.step }}</span>
 <strong>{{ stage.title }}</strong>
 <span>{{ stage.copy }}</span>
 <em>{{ stage.outputs }}</em>
 <b :class="['workflow-status', workflowStatusClass(stage.id)]">{{ workflowStatusById[stage.id] }}</b>
 </button>
 </section>

 </div>
 </article>

 </template>

 <template v-else-if="page === 'testplan'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Requirements</span>
 <strong>{{ testPlanDependencySummary.requirementsReady ? "Ready" : "Pending" }}</strong>
 <p>{{ structuredTableRows.length }} structured rows.</p>
 </article>
 <article class="summary-card">
 <span>Risk Analysis</span>
 <strong>{{ testPlanDependencySummary.riskReady ? "Ready" : "Pending" }}</strong>
 <p>{{ riskTableRows.length }} risk rows.</p>
 </article>
 <article class="summary-card">
 <span>Test Plan</span>
 <strong>{{ documentSummary.testPlanReady ? "Ready" : "Pending" }}</strong>
 <p>English planning block.</p>
 </article>
 <article class="summary-card">
 <span>Language</span>
 <strong>{{ documentSummary.language }}</strong>
 <p>Document body language.</p>
 </article>
 </section>

 <article class="panel document-block-panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Test Plan</p>
 <h3>Test Plan</h3>
 </div>
 <span class="mini-tag">{{ testPlan?.identifier || "pending" }}</span>
 </div>
 <p class="panel-copy">Generate the plan after requirement structuring and risk analysis. The current workspace returns the fixed sample simulation.</p>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('generateTestPlan') || !testPlanDependencySummary.canGenerate" @click="executeTestPlanGeneration">
 {{ busyActions.includes("generateTestPlan") ? "Generating..." : "Generate Test Plan" }}
 </button>
 </div>
 <div v-if="!testPlan" class="inline-empty">No Test Plan has been generated yet.</div>
 <div v-else class="document-rendered-markdown" v-html="renderedTestPlanHtml" />
 <div v-if="stageHasGeneratedResult('testPlan')" class="regeneration-panel">
 <label class="field-label" for="regenTestPlan">Improvement Advice</label>
 <textarea id="regenTestPlan" v-model="regenerationAdvice.testPlan" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the generated Test Plan should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('testPlan', 'generateTestPlan')" @click="executeTestPlanGeneration(true)">Regenerate with Advice</button>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'overview'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Requirements</span>
 <strong>{{ overviewDependencySummary.requirementsReady ? "Ready" : "Pending" }}</strong>
 <p>{{ structuredTableRows.length }} structured rows.</p>
 </article>
 <article class="summary-card">
 <span>Risk Analysis</span>
 <strong>{{ overviewDependencySummary.riskReady ? "Ready" : "Pending" }}</strong>
 <p>{{ riskTableRows.length }} risk rows.</p>
 </article>
 <article class="summary-card">
 <span>Overview Design</span>
 <strong>{{ documentSummary.testDesignReady ? "Ready" : "Pending" }}</strong>
 <p>Front-loaded design block.</p>
 </article>
 <article class="summary-card">
 <span>Primary Techniques</span>
 <strong>EP / BVA / DT</strong>
 <p>Fixed system design contract.</p>
 </article>
 </section>

 <article class="panel document-block-panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Overview Design</p>
 <h3>Overview Design</h3>
 </div>
 <span class="mini-tag">{{ testDesignSpecification?.identifier || "pending" }}</span>
 </div>
 <p class="panel-copy">Generate the overview design after requirement structuring and risk analysis. It defines the planned design flow before coverage, black-box, and detailed tests are generated.</p>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('generateTestDesign') || !overviewDependencySummary.canGenerate" @click="executeTestDesignGeneration">
 {{ busyActions.includes("generateTestDesign") ? "Generating..." : "Generate Overview Design" }}
 </button>
 </div>
 <div v-if="!testDesignSpecification" class="inline-empty">No Overview Design has been generated yet.</div>
 <div v-else class="document-rendered-markdown" v-html="renderedOverviewDesignHtml" />
 <div v-if="stageHasGeneratedResult('testDesign')" class="regeneration-panel">
 <label class="field-label" for="regenTestDesign">Improvement Advice</label>
 <textarea id="regenTestDesign" v-model="regenerationAdvice.testDesign" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the Overview Design should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('testDesign', 'generateTestDesign')" @click="executeTestDesignGeneration(true)">Regenerate with Advice</button>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'requirements'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Source</span>
 <strong>{{ requirementSummary.source }}</strong>
 <p>{{ requirementSummary.contentLength }} characters to parse.</p>
 </article>
 <article class="summary-card">
 <span>Imported</span>
 <strong>{{ requirementSummary.importedCount }}</strong>
 <p>Raw requirements read from files or text.</p>
 </article>
 <article class="summary-card">
 <span>Structured</span>
 <strong>{{ requirementSummary.structuredCount }}</strong>
 <p>Rows in the structured requirement table.</p>
 </article>
 <article class="summary-card">
 <span>Review Log</span>
 <strong>{{ reviewLogRows.filter((row) => row.artifact_type === 'StructuredRequirement').length }}</strong>
 <p>Requirement table review evidence.</p>
 </article>
 </section>

 <section class="panel-grid">
 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Import</p>
 <h3>Requirements Import</h3>
 </div>
 <span class="mini-tag">input</span>
 </div>
 <p class="panel-copy">Upload a CSV file or paste requirement descriptions directly, then run Structured Parsing.</p>
 <div class="source-toggle-grid">
 <button :class="['choice-chip', { active: requirementSourceType === 'csv' }]" @click="requirementSourceType = 'csv'">CSV</button>
 <button :class="['choice-chip', { active: requirementSourceType === 'plain_text' }]" @click="requirementSourceType = 'plain_text'">Plain Text</button>
 <button :class="['choice-chip', { active: requirementSourceType === 'manual' }]" @click="requirementSourceType = 'manual'">Direct Input</button>
 </div>
 <label class="field-label" for="reqModule">Module Name</label>
	 <input id="reqModule" v-model="requirementModule" class="text-input" type="text" placeholder="Examples: Messenger, Search, Checkout" />
 <template v-if="requirementSourceType === 'csv'">
 <input ref="requirementFileInput" class="hidden-input" type="file" accept=".csv,text/csv" @change="handleRequirementFileChange" />
 <div class="picker-row">
 <button class="secondary-action" @click="openRequirementFilePicker">Choose CSV File</button>
 <div class="selection-chip">{{ selectedRequirementFileName || "No files selected" }}</div>
 </div>
 <label class="field-label" for="csvPaste">Or Paste CSV Content Directly</label>
	 <textarea id="csvPaste" v-model="requirementCsvText" class="text-area" rows="8" placeholder="Requirement ID,Requirement,Input Fields,Conditions,Expected Action&#10;FR-01,Only authenticated users can access protected pages,session,anonymous user requests protected page,redirect to sign-in page" />
 </template>
 <template v-else-if="requirementSourceType === 'plain_text'">
 <label class="field-label" for="plainPaste">Paste Requirements Text</label>
	 <textarea id="plainPaste" v-model="requirementPlainText" class="text-area" rows="10" placeholder="One requirement per line, format: ID - Description&#10;&#10;FR-01 - Only authenticated users can access protected pages.&#10;FR-02 - A user can submit valid content once and repeated submission must remain consistent." />
 </template>
 <template v-else>
 <label class="field-label" for="manualInput">Direct Input Requirements</label>
 <textarea id="manualInput" v-model="requirementManualText" class="text-area" rows="10" placeholder="Enter one requirement description per line in any format" />
 </template>
 <button class="primary-action" :disabled="busyActions.includes('structureRequirements')" @click="executeRequirementParse">
 {{ busyActions.includes("structureRequirements") ? "Parsing..." : "Run Structured Parsing" }}
 </button>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Import Summary</p>
 <h3>Import Notes</h3>
 </div>
 </div>
 <div class="detail-stack">
 <div class="detail-row">
 <span>Current Source</span>
 <strong>{{ requirementSourceLabel }}</strong>
 </div>
 <div class="detail-row">
 <span>Module</span>
 <strong>{{ requirementModule || "Not Set" }}</strong>
 </div>
 <div class="detail-row">
 <span>Imported Requirements</span>
 <strong>{{ importedRequirements.length }} items</strong>
 </div>
 <div class="detail-row">
 <span>Structured Results</span>
 <strong>{{ structuredTableRows.length }} rows</strong>
 </div>
 <div class="detail-row">
 <span>Current Content Length</span>
 <strong>{{ currentRequirementContent.length }} characters</strong>
 </div>
 </div>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Requirements</p>
 <h3>Structured Requirements</h3>
 </div>
 <span class="mini-tag">document schema</span>
 </div>
 <div class="toolbar-row">
 <button class="secondary-action toolbar-secondary" @click="addStructuredRow">Add Requirement</button>
 <button class="secondary-action toolbar-secondary" :disabled="!structuredTableRows.length" @click="cleanAndRenumberRequirements">Normalize IDs</button>
 <button class="secondary-action toolbar-secondary" :disabled="!structuredTableRows.length" @click="downloadStructuredCsv">Download Requirements CSV</button>
 <button class="secondary-action toolbar-secondary" @click="openStructuredCsvPicker">Import Structured CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!structuredTableRows.length" @click="confirmArtifact('StructuredRequirement', structuredTableRows.length, 'Structured requirements were reviewed before risk analysis.')">
 Review Requirements
 </button>
 </div>
 <div v-if="stageHasGeneratedResult('requirements')" class="regeneration-panel">
 <label class="field-label" for="regenRequirements">Improvement Advice</label>
 <textarea id="regenRequirements" v-model="regenerationAdvice.requirements" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the structured requirements should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('requirements', 'structureRequirements')" @click="executeRequirementParse(true)">Regenerate with Advice</button>
 </div>
 <div v-if="!structuredTableRows.length" class="inline-empty">After structured parsing, editable requirement rows will appear here.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Requirement ID</th>
 <th>Requirement</th>
 <th>Input Fields</th>
 <th>Conditions</th>
 <th>Expected Action</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in structuredTableRows" :key="row.local_id">
 <td><input v-model="row.requirement_id" class="cell-editor cell-single" type="text" @input="row.id = row.requirement_id" /></td>
 <td><textarea v-model="row.requirement" class="cell-editor cell-multi cell-wide" rows="3" @input="row.requirement_description = row.requirement" /></td>
 <td><textarea v-model="row.input_fields" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.conditions" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.expected_action" class="cell-editor cell-multi" rows="2" @input="row.expected_actions = row.expected_action" /></td>
 <td><button class="table-delete" @click="removeTableRow(structuredTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'risk'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Requirements</span>
 <strong>{{ structuredTableRows.length }}</strong>
 <p>Structured requirement rows used as risk input.</p>
 </article>
 <article class="summary-card">
 <span>Risks</span>
 <strong>{{ riskSummary.total }}</strong>
 <p>Requirement-derived risk statements.</p>
 </article>
 <article class="summary-card">
 <span>High Priority</span>
 <strong>{{ riskSummary.high }}</strong>
 <p>Risks requiring stronger design response.</p>
 </article>
 <article class="summary-card">
 <span>Average Score</span>
 <strong>{{ riskSummary.averageRisk }}</strong>
 <p>Average risk score across current rows.</p>
 </article>
 <article class="summary-card">
 <span>Areas</span>
 <strong>{{ riskSummary.categories }}</strong>
 <p>Distinct risk areas represented.</p>
 </article>
 <article class="summary-card">
 <span>Review Log</span>
 <strong>{{ reviewLogRows.filter((row) => row.artifact_type === 'RequirementRisk').length }}</strong>
 <p>Risk table review evidence.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Risk Analysis</p>
 <h3>Requirement-Derived Risk Table</h3>
 </div>
 <span class="mini-tag">document schema</span>
 </div>
 <p class="panel-copy">Risk analysis consumes the structured requirement table and outputs one or more requirement-derived risks with likelihood, impact, priority, and design response.</p>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('analyzeRisk') || !structuredTableRows.length" @click="executeRiskAnalysis">
 {{ busyActions.includes("analyzeRisk") ? "Analyzing..." : "Run Risk Analysis" }}
 </button>
 <button class="secondary-action toolbar-secondary" @click="addRiskRow">Add Risk</button>
 <button class="secondary-action toolbar-secondary" @click="openRiskCsvPicker">Import Risk CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!riskTableRows.length" @click="downloadRiskCsv">Download Risk CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!riskTableRows.length" @click="confirmArtifact('RequirementRisk', riskTableRows.length, 'Requirement-derived risks were reviewed before coverage item generation.')">
 Review Risks
 </button>
 </div>
 <div v-if="stageHasGeneratedResult('risk')" class="regeneration-panel">
 <label class="field-label" for="regenRisk">Improvement Advice</label>
 <textarea id="regenRisk" v-model="regenerationAdvice.risk" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the risk analysis should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('risk', 'analyzeRisk')" @click="executeRiskAnalysis(true)">Regenerate with Advice</button>
 </div>
 <div v-if="!riskTableRows.length" class="inline-empty">Run Risk Analysis after requirement structuring; editable risk rows will appear here.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Risk ID</th>
 <th>Requirement</th>
 <th>Area</th>
 <th>Requirement-Derived Risk Statement</th>
 <th>L</th>
 <th>I</th>
 <th>Score</th>
 <th>Priority</th>
 <th>Design Response</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in riskTableRows" :key="row.local_id">
 <td><input v-model="row.risk_id" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.requirement" class="cell-editor cell-multi" rows="2" /></td>
 <td><input v-model="row.area" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.risk_statement" class="cell-editor cell-multi cell-wide" rows="3" /></td>
 <td><input v-model="row.likelihood" class="cell-editor cell-single" type="text" style="width:60px" /></td>
 <td><input v-model="row.impact" class="cell-editor cell-single" type="text" style="width:60px" /></td>
 <td><input v-model="row.score" class="cell-editor cell-single" type="text" style="width:70px" /></td>
 <td>
 <select v-model="row.priority" class="cell-editor cell-single">
 <option v-for="option in priorityOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><textarea v-model="row.design_response" class="cell-editor cell-multi" rows="3" /></td>
 <td><button class="table-delete" @click="removeTableRow(riskTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'coverage'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Requirements</span>
 <strong>{{ coverageSummary.requirements }}</strong>
 <p>Structured requirements available for coverage generation.</p>
 </article>
 <article class="summary-card">
 <span>Risk Rows</span>
 <strong>{{ coverageSummary.risks }}</strong>
 <p>Requirement-derived risks available as generation context.</p>
 </article>
 <article class="summary-card">
 <span>Coverage Items</span>
 <strong>{{ coverageSummary.coverageItems }}</strong>
 <p>Concrete coverage points generated from requirements and risks.</p>
 </article>
 <article class="summary-card">
 <span>Methods</span>
 <strong>{{ coverageSummary.methodCount }}</strong>
 <p>Candidate methods attached to coverage items.</p>
 </article>
 <article class="summary-card">
 <span>Review Log</span>
 <strong>{{ reviewLogRows.filter((row) => row.artifact_type === 'CoverageItem').length }}</strong>
 <p>Coverage item review evidence.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Coverage</p>
 <h3>Coverage Item Table</h3>
 </div>
 <span class="mini-tag">document schema</span>
 </div>
 <p class="panel-copy">Coverage identification consumes generated black-box test cases, then outputs editable CI-compatible coverage IDs and EP/BV/DT labels. Traceability is reviewed in the Traceability Matrix page.</p>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('generateCoverage') || !blackBoxTableRows.length" @click="executeCoverageGeneration">
 {{ busyActions.includes("generateCoverage") ? "Identifying..." : "Run Coverage Identification" }}
 </button>
 <button class="secondary-action toolbar-secondary" @click="addCoverageRow">Add Coverage Item</button>
 <button class="secondary-action toolbar-secondary" @click="openCoverageCsvPicker">Import Coverage CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!coverageTableRows.length" @click="downloadCoverageCsv">Download Coverage CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!coverageTableRows.length" @click="confirmArtifact('CoverageItem', coverageTableRows.length, 'Coverage items were reviewed before detailed test generation.')">
 Review Coverage Items
 </button>
 </div>
 <div v-if="stageHasGeneratedResult('coverage')" class="regeneration-panel">
 <label class="field-label" for="regenCoverage">Improvement Advice</label>
 <textarea id="regenCoverage" v-model="regenerationAdvice.coverage" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the coverage items or mappings should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('coverage', 'generateCoverage')" @click="executeCoverageGeneration(true)">Regenerate with Advice</button>
 </div>
 <div v-if="!coverageTableRows.length" class="inline-empty">After running Coverage Identification from black-box cases, editable coverage rows will appear here.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Coverage ID</th>
 <th>Label</th>
 <th>Coverage Item</th>
 <th>Method</th>
 <th>Requirement</th>
 <th>Risk</th>
 <th>Coverage Dimension</th>
 <th>Coverage Status</th>
 <th>Test Case IDs</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in coverageTableRows" :key="row.local_id">
 <td><input v-model="row.coverage_id" class="cell-editor cell-single" type="text" @input="row.id = row.coverage_id" /></td>
 <td><input v-model="row.coverage_label" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.coverage_item" class="cell-editor cell-multi cell-wide" rows="3" @input="row.test_point = row.coverage_item" /></td>
 <td>
 <select v-model="row.method" class="cell-editor cell-single" @change="row.suggested_test_method = row.method">
 <option v-for="option in blackBoxMethodOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><textarea v-model="row.requirement" class="cell-editor cell-multi" rows="2" @input="row.requirement_id = row.requirement" /></td>
 <td><textarea v-model="row.risk" class="cell-editor cell-multi" rows="2" @input="row.risk_id = row.risk" /></td>
 <td><input v-model="row.coverage_dimension" class="cell-editor cell-single" type="text" /></td>
 <td>
 <select v-model="row.coverage_status" class="cell-editor cell-single">
 <option v-for="option in coverageStatusOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><textarea v-model="row.linked_test_cases" class="cell-editor cell-multi" rows="2" @input="row.source_test_case_ids = row.linked_test_cases" /></td>
 <td><button class="table-delete" @click="removeTableRow(coverageTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>

 </template>

 <template v-else-if="page === 'strategy'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Coverage Items</span>
 <strong>{{ strategySummary.coverageItems }}</strong>
 <p>Input coverage rows for strategy assignment.</p>
 </article>
 <article class="summary-card">
 <span>Strategies</span>
 <strong>{{ strategySummary.strategies }}</strong>
 <p>Selected methods and criteria ready for black-box generation.</p>
 </article>
 <article class="summary-card">
 <span>Methods</span>
 <strong>{{ strategySummary.methodCount }}</strong>
 <p>Distinct selected test strategies.</p>
 </article>
 <article class="summary-card">
 <span>Review Log</span>
 <strong>{{ reviewLogRows.filter((row) => row.artifact_type === 'CoverageStrategy').length }}</strong>
 <p>Strategy table review evidence.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Strategy</p>
 <h3>Coverage Strategy Selection Table</h3>
 </div>
 <span class="mini-tag">document schema</span>
 </div>
 <p class="panel-copy">Strategy selection assigns one optimal test method, criterion, and target coverage level to each coverage item before black-box test design.</p>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('assignTechniques') || !coverageTableRows.length" @click="executeTechniqueAssignment">
 {{ busyActions.includes("assignTechniques") ? "Assigning..." : "Auto-Assign Strategies" }}
 </button>
 <button class="secondary-action toolbar-secondary" @click="addStrategyRow">Add Strategy</button>
 <button class="secondary-action toolbar-secondary" @click="openStrategyCsvPicker">Import Strategy CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!coverageStrategyRows.length" @click="downloadCoverageStrategyCsv">Download Strategy CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!coverageStrategyRows.length" @click="confirmArtifact('CoverageStrategy', coverageStrategyRows.length, 'Coverage strategies were reviewed before black-box and white-box generation.')">
 Review Strategies
 </button>
 </div>
 <div v-if="stageHasGeneratedResult('strategy')" class="regeneration-panel">
 <label class="field-label" for="regenStrategy">Improvement Advice</label>
 <textarea id="regenStrategy" v-model="regenerationAdvice.strategy" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the strategy assignment should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('strategy', 'assignTechniques')" @click="executeTechniqueAssignment(true)">Regenerate with Advice</button>
 </div>
 <div v-if="!coverageStrategyRows.length" class="inline-empty">Run strategy assignment after coverage generation; editable strategy rows will appear here.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Coverage ID</th>
 <th>Requirement</th>
 <th>Risk</th>
 <th>Coverage Point</th>
 <th>Selected Method</th>
 <th>Criterion</th>
 <th>Target Coverage Level</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in coverageStrategyRows" :key="row.local_id || row.strategy_id || row.coverage_id">
 <td><input v-model="row.coverage_id" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.requirement" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.risk" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.coverage_point" class="cell-editor cell-multi cell-wide" rows="3" /></td>
 <td>
 <select v-model="row.selected_method" class="cell-editor cell-single" @change="row.suggested_test_method = row.selected_method">
 <option v-for="option in blackBoxMethodOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><input v-model="row.criterion" class="cell-editor cell-single" type="text" @input="row.coverage_criterion = row.criterion" /></td>
 <td><textarea v-model="row.target_coverage_level" class="cell-editor cell-multi" rows="2" /></td>
 <td><button class="table-delete" @click="removeTableRow(coverageStrategyTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'blackbox'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Requirements</span>
 <strong>{{ blackBoxSummary.coverageItems }}</strong>
 <p>Structured requirements used as black-box input.</p>
 </article>
 <article class="summary-card">
 <span>Cases</span>
 <strong>{{ blackBoxSummary.testCases }}</strong>
 <p>Current Black-Box Test Cases.</p>
 </article>
 <article class="summary-card">
 <span>Mappings</span>
 <strong>{{ blackBoxSummary.mappedItems }}</strong>
 <p>Coverage relationships recorded in the mapping table.</p>
 </article>
 <article class="summary-card">
 <span>Test Method</span>
 <strong>{{ blackBoxSummary.methodCount }}</strong>
 <p>Equivalence class, boundary values, decision table, etc.</p>
 </article>
 <article class="summary-card">
 <span>High Priority</span>
 <strong>{{ blackBoxSummary.highPriority }}</strong>
 <p>Priority black-box cases to run.</p>
 </article>
 <article class="summary-card">
 <span>Expected Result</span>
 <strong>{{ blackBoxSummary.expectedReady }}</strong>
 <p>Expected results already filled in.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Black Box Table</p>
 <h3>Black-Box Test Cases</h3>
 </div>
 <span class="mini-tag">table</span>
 </div>
 <p class="panel-copy">Black-box generation consumes structured requirements and risk analysis. Coverage IDs are not stored on black-box rows; the Coverage step creates the mapping table.</p>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('generateBlackBox') || !structuredTableRows.length || !riskTableRows.length" @click="executeBlackBoxGeneration">
 {{ busyActions.includes("generateBlackBox") ? "Generating..." : "Generate Test Cases" }}
 </button>
 <button class="secondary-action toolbar-secondary" @click="addBlackBoxRow">Add Case</button>
 <button class="secondary-action toolbar-secondary" :disabled="!blackBoxTableRows.length" @click="downloadBlackBoxCsv">Download CSV</button>
 <button class="secondary-action toolbar-secondary" @click="openBlackBoxCsvPicker">Import CSV</button>
 <button class="secondary-action toolbar-secondary" :disabled="!blackBoxTableRows.length" @click="confirmArtifact('BlackBoxTestCase', blackBoxTableRows.length, 'The reviewer confirmed that the black-box test cases cover the reviewed coverage items.')">
 Review Black-Box Cases
 </button>
 </div>
 <div v-if="stageHasGeneratedResult('blackbox')" class="regeneration-panel">
 <label class="field-label" for="regenBlackbox">Improvement Advice</label>
 <textarea id="regenBlackbox" v-model="regenerationAdvice.blackbox" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the black-box test cases should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('blackbox', 'generateBlackBox')" @click="executeBlackBoxGeneration(true)">Regenerate with Advice</button>
 </div>
 <div v-if="!blackBoxTableRows.length" class="inline-empty">After running Black-Box Test Design from structured requirements and risk, an editable table will appear here.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Case ID</th>
 <th>Case Name</th>
 <th>Req</th>
 <th>Risk</th>
 <th>Technique</th>
 <th>Priority</th>
 <th>Input</th>
 <th>Expected Result</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in blackBoxTableRows" :key="row.local_id">
 <td><input v-model="row.case_id" class="cell-editor cell-single" type="text" @input="row.id = row.case_id" /></td>
 <td><textarea v-model="row.case_name" class="cell-editor cell-multi" rows="2" @input="row.title = row.case_name" /></td>
 <td><input v-model="row.req" class="cell-editor cell-single" type="text" @input="row.requirement_id = row.req" /></td>
 <td><input v-model="row.risk" class="cell-editor cell-single" type="text" @input="row.risk_id = row.risk" /></td>
 <td>
 <select v-model="row.technique" class="cell-editor cell-single" @change="row.test_method = row.technique">
 <option v-for="option in blackBoxMethodOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td>
 <select v-model="row.priority" class="cell-editor cell-single" @change="row.test_priority = row.priority">
 <option v-for="option in priorityOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><textarea v-model="row.input" class="cell-editor cell-multi cell-wide" rows="3" @input="row.test_data = row.input" /></td>
 <td><textarea v-model="row.expected_result" class="cell-editor cell-multi" rows="3" /></td>
 <td><button class="table-delete" @click="removeTableRow(blackBoxTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'detailed'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Coverage Items</span>
 <strong>{{ detailedTestSummary.coverageItems }}</strong>
 <p>Coverage items available for detailed design.</p>
 </article>
 <article class="summary-card">
 <span>Detailed Cases</span>
 <strong>{{ detailedTestSummary.detailedCases }}</strong>
 <p>Executable detailed test cases.</p>
 </article>
 <article class="summary-card">
 <span>Avg Coverage</span>
 <strong>{{ detailedTestSummary.averageCoverage }}</strong>
 <p>Average covered items per detailed case.</p>
 </article>
 <article class="summary-card">
 <span>Uncovered</span>
 <strong>{{ detailedTestSummary.uncovered }}</strong>
 <p>Coverage items not yet included in detailed cases.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Detailed Tests</p>
 <h3>Detailed Test Case Table</h3>
 </div>
 <span class="mini-tag">{{ selectedDetailedSolutionLabel }}</span>
 </div>
 <p class="panel-copy">The main table shows the selected detailed-test solution. Choose a solution, then generate it.</p>
 <div class="source-toggle-grid compact-source-toggle detailed-solution-grid">
 <button
 v-for="option in detailedSolutionOptions"
 :key="option.value"
 :class="['choice-chip', { active: detailedSolutionMode === option.value }]"
 @click="applyDetailedSolutionMode(option.value)"
 >
 {{ option.label }}
 </button>
 </div>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('generateDetailedTests') || !blackBoxTableRows.length || !coverageTableRows.length" @click="executeDetailedTestGeneration">
 {{ busyActions.includes("generateDetailedTests") ? "Generating..." : "Generate Detailed Tests" }}
 </button>
 <button class="secondary-action toolbar-secondary" :disabled="!detailedTestCaseRows.length" @click="downloadDetailedTestCasesCsv">
 Download CSV
 </button>
 <button class="secondary-action toolbar-secondary" :disabled="!detailedTestCaseRows.length" @click="confirmArtifact('DetailedTestCase', detailedTestCaseRows.length, 'Detailed test cases were reviewed before traceability analysis.')">
 Review Detailed Tests
 </button>
 </div>
 <div v-if="stageHasGeneratedResult('detailed')" class="regeneration-panel">
 <label class="field-label" for="regenDetailed">Improvement Advice</label>
 <textarea id="regenDetailed" v-model="regenerationAdvice.detailed" class="text-area compact-text-area regeneration-textarea" rows="3" placeholder="Describe how the selected detailed-test solution should be improved." />
 <button class="secondary-action toolbar-secondary" :disabled="!canRegenerate('detailed', 'generateDetailedTests')" @click="executeDetailedTestGeneration(true)">Regenerate with Advice</button>
 </div>
 <div v-if="!detailedTestCaseRows.length" class="inline-empty">After coverage identification, generate detailed tests to create executable steps and expected results.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Test Case ID</th>
 <th>Title</th>
 <th>Source Black-Box IDs</th>
 <th>Covered Coverage Items</th>
 <th>Preconditions</th>
 <th>Steps</th>
 <th>Test Data</th>
 <th>Expected Result</th>
 <th>Isolation Strategy</th>
 <th>Priority</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in detailedTestCaseRows" :key="row.local_id">
 <td><input v-model="row.test_case_id" class="cell-editor cell-single" type="text" @input="row.id = row.test_case_id" /></td>
 <td><textarea v-model="row.title" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.source_black_box_case_ids" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.covered_coverage_items" class="cell-editor cell-multi" rows="2" @input="row.coverage_item_id = row.covered_coverage_items" /></td>
 <td><textarea v-model="row.preconditions" class="cell-editor cell-multi" rows="2" /></td>
 <td><textarea v-model="row.steps" class="cell-editor cell-multi cell-wide" rows="3" /></td>
 <td><textarea v-model="row.test_data" class="cell-editor cell-multi" rows="3" /></td>
 <td><textarea v-model="row.expected_result" class="cell-editor cell-multi" rows="3" /></td>
 <td><textarea v-model="row.isolation_strategy" class="cell-editor cell-multi" rows="2" /></td>
 <td>
 <select v-model="row.priority" class="cell-editor cell-single" @change="row.test_priority = row.priority">
 <option v-for="option in priorityOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><button class="table-delete" @click="removeTableRow(detailedTestCaseRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'statemodel'">
 <section class="summary-grid compact-summary-grid state-model-summary-grid">
 <article class="summary-card">
 <span>States</span>
 <strong>{{ stateModelSummary.stateCount }}</strong>
 <p>Rows in the state table.</p>
 </article>
 <article class="summary-card">
 <span>Transitions</span>
 <strong>{{ stateModelSummary.transitionCount }}</strong>
 <p>Rows in the transition table.</p>
 </article>
 <article class="summary-card">
 <span>Sequences</span>
 <strong>{{ stateModelSummary.sequenceCount }}</strong>
 <p>{{ stateModelSummary.sequenceTypeCount }} coverage criteria represented.</p>
 </article>
 <article class="summary-card">
 <span>Test Cases</span>
 <strong>{{ stateModelSummary.generatedCaseCount }}</strong>
 <p>White-box test case rows.</p>
 </article>
 <article class="summary-card">
 <span>Coverage Criterion</span>
 <strong>{{ selectedStateCoverageCriterion }}</strong>
 <p>Default is All-State Coverage.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">White-Box Modeling</p>
 <h3>State Modeling & Optimal Sequences</h3>
 </div>
 <span class="mini-tag">four tables</span>
 </div>
 <p class="panel-copy">This stage consumes the structured requirement table and the selected coverage criterion, then generates the four white-box tables defined in the detailed test design document.</p>
 <div class="toolbar-row">
 <div class="field-group-inline">
 <label class="field-label-inline" for="coverageCriterionSelect">Coverage Criterion</label>
 <select id="coverageCriterionSelect" v-model="selectedStateCoverageCriterion" class="text-input compact-input" style="width: 240px;">
 <option value="All-State Coverage">All-State Coverage</option>
 <option value="All-Transition Coverage">All-Transition Coverage</option>
 <option value="All-Path Coverage">All-Path Coverage</option>
 <option value="Main-Path Coverage">Main-Path Coverage</option>
 <option value="Risk-Path Coverage">Risk-Path Coverage</option>
 <option value="Shortest-Sequence Coverage">Shortest-Sequence Coverage</option>
 </select>
 </div>
	 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('generateStateModel') || !structuredTableRows.length || !deployment?.remote_project_dir" @click="executeStateModelGen">
 {{ busyActions.includes("generateStateModel") ? "Generating..." : "Generate White-Box Tables" }}
 </button>
 </div>
 <div class="detail-stack compact-detail-stack">
 <div class="detail-row">
 <span>Input</span>
 <strong>{{ structuredTableRows.length }} structured requirements</strong>
 </div>
 <div class="detail-row">
 <span>Current Criterion</span>
 <strong>{{ selectedStateCoverageCriterion }}</strong>
 </div>
	 <div class="detail-row">
	 <span>Workspace</span>
	 <strong>{{ deployment?.remote_project_dir || "Remote workspace required" }}</strong>
	 </div>
	 </div>
	 <div v-if="!stateStatesTableRows.length && !stateTransitionTableRows.length && !stateSequenceTableRows.length && !stateGeneratedTestCaseRows.length" class="inline-empty">Generate white-box tables after requirement structuring and workspace selection.</div>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Table 1</p>
 <h3>State Table</h3>
 </div>
 <span class="mini-tag">{{ stateStatesTableRows.length }} states</span>
 </div>
 <div class="toolbar-row">
 <button class="secondary-action toolbar-secondary" @click="addStateStateRow">Add State</button>
 <button class="secondary-action toolbar-secondary" :disabled="!stateStatesTableRows.length" @click="downloadStateStatesCsv">Download State CSV</button>
 <button class="secondary-action toolbar-secondary" @click="openStateStatesCsvPicker">Import State CSV</button>
 </div>
 <div v-if="!stateStatesTableRows.length" class="inline-empty">No state rows yet.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>State ID</th>
 <th>State Name</th>
 <th>Meaning</th>
 <th>Observable Evidence</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in stateStatesTableRows" :key="row.local_id">
 <td><input v-model="row.state_id" class="cell-editor cell-single" type="text" /></td>
 <td><input v-model="row.state_name" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.meaning" class="cell-editor cell-multi cell-wide" rows="3" @input="row.description = row.meaning" /></td>
 <td><textarea v-model="row.observable_evidence" class="cell-editor cell-multi" rows="3" @input="row.evidence = row.observable_evidence" /></td>
 <td><button class="table-delete" @click="removeTableRow(stateStatesTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Table 2</p>
 <h3>State Transition Table</h3>
 </div>
 <span class="mini-tag">{{ stateTransitionTableRows.length }} transitions</span>
 </div>
 <div class="toolbar-row">
 <button class="secondary-action toolbar-secondary" @click="addStateTransitionRow()">Add Transition</button>
 <button class="secondary-action toolbar-secondary" :disabled="!stateTransitionTableRows.length" @click="downloadStateTransitionsCsv">Download Transitions CSV</button>
 <button class="secondary-action toolbar-secondary" @click="openStateTransitionsCsvPicker">Import Transitions CSV</button>
 </div>
 <div v-if="!stateTransitionTableRows.length" class="inline-empty">No transition rows yet.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Transition ID</th>
 <th>From State</th>
 <th>Event / Guard</th>
 <th>To State</th>
 <th>Expected Action</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in stateTransitionTableRows" :key="row.local_id">
 <td><input v-model="row.transition_id" class="cell-editor cell-single" type="text" @input="row.id = row.transition_id" /></td>
 <td><input v-model="row.from_state" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.event_guard" class="cell-editor cell-multi cell-wide" rows="3" @input="row.event = row.event_guard; row.condition = row.event_guard" /></td>
 <td><input v-model="row.to_state" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.expected_action" class="cell-editor cell-multi" rows="3" /></td>
 <td><button class="table-delete" @click="removeTableRow(stateTransitionTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Table 3</p>
 <h3>All-State Optimal Sequence Table</h3>
 </div>
 <span class="mini-tag">{{ stateSequenceTableRows.length }} sequences</span>
 </div>
 <div class="toolbar-row">
 <button class="secondary-action toolbar-secondary" @click="addStateSequenceRow()">Add Sequence</button>
 <button class="secondary-action toolbar-secondary" :disabled="!stateSequenceTableRows.length" @click="downloadStateSequenceCsv">Download Sequences CSV</button>
 <button class="secondary-action toolbar-secondary" @click="openStateSequencesCsvPicker">Import Sequences CSV</button>
 </div>
 <div v-if="!stateSequenceTableRows.length" class="inline-empty">No sequence rows yet.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Sequence ID</th>
 <th>Coverage Criterion</th>
 <th>Ordered Test Case Sequence</th>
 <th>Corresponding State Path</th>
 <th>Covered States</th>
 <th>Why Optimal</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in stateSequenceTableRows" :key="row.local_id">
 <td><input v-model="row.sequence_id" class="cell-editor cell-single" type="text" @input="row.id = row.sequence_id" /></td>
 <td><input v-model="row.coverage_criterion" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.ordered_test_case_sequence" class="cell-editor cell-multi cell-wide" rows="3" @input="row.sequence_steps = row.ordered_test_case_sequence" /></td>
 <td><textarea v-model="row.corresponding_state_path" class="cell-editor cell-multi" rows="3" /></td>
 <td><textarea v-model="row.covered_states" class="cell-editor cell-multi" rows="3" /></td>
 <td><textarea v-model="row.why_optimal" class="cell-editor cell-multi" rows="3" @input="row.optimization_rationale = row.why_optimal" /></td>
 <td><button class="table-delete" @click="removeTableRow(stateSequenceTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Table 4</p>
 <h3>White-Box Test Case Table</h3>
 </div>
 <span class="mini-tag">{{ stateGeneratedTestCaseRows.length }} cases</span>
 </div>
 <div class="toolbar-row">
 <button class="secondary-action toolbar-secondary" @click="addWhiteBoxTestCaseRow">Add Case</button>
 <button class="secondary-action toolbar-secondary" :disabled="!stateGeneratedTestCaseRows.length" @click="downloadStateGeneratedTestCasesCsv">Download Cases CSV</button>
 </div>
 <div v-if="!stateGeneratedTestCaseRows.length" class="inline-empty">No white-box test cases yet.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Test Case ID</th>
 <th>Purpose</th>
 <th>Precondition</th>
 <th>Operation / Input</th>
 <th>Expected State / Assertion</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in stateGeneratedTestCaseRows" :key="row.local_id">
 <td><input v-model="row.test_case_id" class="cell-editor cell-single" type="text" @input="row.id = row.test_case_id" /></td>
 <td><textarea v-model="row.purpose" class="cell-editor cell-multi" rows="3" @input="row.title = row.purpose" /></td>
 <td><textarea v-model="row.precondition" class="cell-editor cell-multi" rows="3" @input="row.preconditions = row.precondition" /></td>
 <td><textarea v-model="row.operation_input" class="cell-editor cell-multi cell-wide" rows="3" @input="row.test_steps = row.operation_input; row.test_data = row.operation_input" /></td>
 <td><textarea v-model="row.expected_state_assertion" class="cell-editor cell-multi" rows="3" @input="row.expected_result = row.expected_state_assertion" /></td>
 <td><button class="table-delete" @click="removeTableRow(stateGeneratedTestCaseRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>

 </template>

 <template v-else-if="page === 'oracle'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Input Source</span>
 <strong>{{ oracleSummary.selectedInput }}</strong>
 <p>Current requirements used for oracle generation.</p>
 </article>
 <article class="summary-card">
 <span>Black-Box Cases</span>
 <strong>{{ oracleSummary.blackBoxCases }}</strong>
 <p>Cases eligible for expected result sync.</p>
 </article>
 <article class="summary-card">
 <span>White-Box Evidence</span>
 <strong>{{ oracleSummary.whiteBoxArtifacts }}</strong>
 <p>Assists in determining expected_result.</p>
 </article>
 <article class="summary-card">
 <span>Test Oracle</span>
 <strong>{{ oracleSummary.oracles }}</strong>
 <p>Oracle rows already generated.</p>
 </article>
 <article class="summary-card">
 <span>Needs Review</span>
 <strong>{{ oracleSummary.reviewRequired }}</strong>
 <p>Low confidence or requires human review.</p>
 </article>
 <article class="summary-card">
 <span>Synced Back</span>
 <strong>{{ oracleSummary.syncedExpected }}</strong>
 <p>Cases already have expected results.</p>
 </article>
 </section>

 <section class="panel-grid">
 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Oracle Input</p>
 <h3>Test Oracle Input</h3>
 </div>
 <span class="mini-tag">input</span>
 </div>
 <p class="panel-copy">Select a requirement source and fill in test data, then generate expected results based on source code analysis.</p>

 <label class="field-label" for="oracleReqSelect">Select Requirement</label>
 <select id="oracleReqSelect" v-model="oracleSelectedReqId" class="text-input compact-input">
 <option value="">-- Select from Structured Requirements --</option>
 <option v-for="req in structuredTableRows" :key="req.local_id" :value="req.id">{{ req.id }} — {{ req.requirement_description }}</option>
 </select>

 <label class="field-label" for="oracleReqDesc">Requirement Description</label>
 <textarea id="oracleReqDesc" v-model="oracleReqDescription" class="text-area compact-text-area" rows="3" placeholder="or Enter Requirement Description Directly" />

 <label class="field-label" for="oracleTestData">Test Data</label>
 <textarea id="oracleTestData" v-model="oracleTestDataInput" class="text-area compact-text-area" rows="4" placeholder="Enter specific test data, for example:&#10;actor: question owner&#10;question_id: QA-1001&#10;answer_id: ANS-2001&#10;vote_value: up" />

 <label class="field-label" for="oracleTestSteps">Test Steps (Optional)</label>
 <textarea id="oracleTestSteps" v-model="oracleTestStepsInput" class="text-area compact-text-area" rows="3" placeholder="Describe the test execution steps. Leave blank to let the model infer them from the requirements and test data" />

 <button class="primary-action" :disabled="busyActions.includes('generateOracle') || (!oracleSelectedReqId && !oracleReqDescription.trim())" @click="executeOracleGeneration">
 {{ busyActions.includes("generateOracle") ? "Analyzing source code to generate oracles..." : "Generate Test Oracles from Source Code" }}
 </button>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Context Summary</p>
 <h3>Context Summary</h3>
 </div>
 </div>
 <div class="detail-stack">
 <div class="detail-row">
 <span>Selected Requirement</span>
 <strong>{{ oracleSelectedReqId || "Manual Input" }}</strong>
 </div>
 <div class="detail-row">
 <span>Test Data Count</span>
 <strong>{{ oracleTestDataInput.trim().split("\n").filter(l => l.trim()).length }} items</strong>
 </div>
 <div class="detail-row">
 <span>Black-Box Case Count</span>
 <strong>{{ blackBoxTableRows.length }} items</strong>
 </div>
 <div class="detail-row">
 <span>State Model Case Count</span>
 <strong>{{ stateGeneratedTestCaseRows.length }} items</strong>
 </div>
 <div class="detail-row">
 <span>Current Workspace</span>
 <strong>{{ deployment?.remote_project_dir || "Not Set" }}</strong>
 </div>
 <div class="detail-row">
 <span>Generated Oracles</span>
 <strong>{{ oracleTableRows.length }} items</strong>
 </div>
 </div>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Oracle Table</p>
 <h3>Test Oracle Table</h3>
 </div>
 <span class="mini-tag">oracle</span>
 </div>
 <div class="toolbar-row">
 <button v-if="oracleTableRows.length" class="secondary-action toolbar-secondary" @click="syncOraclesToBlackBox">Sync to Cases</button>
 <button v-if="oracleTableRows.length" class="secondary-action toolbar-secondary" @click="downloadOracleCsv">Download CSV</button>
 <button v-if="oracleTableRows.length" class="secondary-action toolbar-secondary" @click="confirmArtifact('TestOracle', oracleTableRows.length, 'The reviewer confirmed that the test oracles and expected-result rationale can be used for final test execution.')">
 Review Oracle
 </button>
 <button class="secondary-action toolbar-secondary" @click="addOracleRow">Add Row Manually</button>
 <button class="secondary-action toolbar-secondary" @click="openOracleCsvPicker">Import CSV</button>
 </div>
 <div v-if="!oracleTableRows.length" class="inline-empty">Enter requirements and test data on the left, then click "Generate Test Oracles from Source Code" and the results will appear in this table.</div>
 <div v-else class="table-shell">
 <div class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Requirement ID</th>
 <th>Test Data</th>
 <th>Expected Result</th>
 <th>Oracle Basis</th>
 <th>Confidence</th>
 <th>Review Required</th>
 <th>Actions</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in oracleTableRows" :key="row.local_id">
 <td><input v-model="row.requirement_id" class="cell-editor cell-single" type="text" /></td>
 <td><textarea v-model="row.test_data" class="cell-editor cell-multi" rows="3" /></td>
 <td><textarea v-model="row.expected_result" class="cell-editor cell-multi" rows="3" /></td>
 <td><textarea v-model="row.oracle_basis" class="cell-editor cell-multi" rows="3" /></td>
 <td><input v-model="row.confidence" class="cell-editor cell-single" type="text" /></td>
 <td>
 <select v-model="row.review_required" class="cell-editor cell-single">
 <option v-for="option in oracleReviewOptions" :key="option" :value="option">{{ option }}</option>
 </select>
 </td>
 <td><button class="table-delete" @click="removeTableRow(oracleTableRows, row.local_id)">Delete</button></td>
 </tr>
 </tbody>
 </table>
 </div>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'analysis'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Coverage Items</span>
 <strong>{{ effectiveAnalysisSummary.totalCoverageItems || 0 }}</strong>
 <p>Total items included in coverage analysis.</p>
 </article>
 <article class="summary-card">
 <span>Coverage Rate</span>
 <strong>{{ effectiveAnalysisSummary.coverageRate || "0%" }}</strong>
 <p>Proportion of covered coverage items.</p>
 </article>
 <article class="summary-card">
 <span>Covered</span>
 <strong>{{ effectiveAnalysisSummary.covered || 0 }}</strong>
 <p>Coverage items with test mappings.</p>
 </article>
 <article class="summary-card">
 <span>Partially Covered</span>
 <strong>{{ effectiveAnalysisSummary.partiallyCovered || 0 }}</strong>
 <p>Items that still need additional validation.</p>
 </article>
 <article class="summary-card">
 <span>Uncovered</span>
 <strong>{{ effectiveAnalysisSummary.uncovered || 0 }}</strong>
 <p>Currently no test mappings.</p>
 </article>
 <article class="summary-card">
 <span>High-Risk Coverage</span>
 <strong>{{ effectiveAnalysisSummary.highRiskCoverageRate || "0%" }}</strong>
 <p>High-priority requirements coverage rate.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Traceability</p>
 <h3>Requirements-Coverage Items-Test Cases Traceability Matrix</h3>
 </div>
 <span class="mini-tag">matrix</span>
 </div>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="busyActions.includes('analyzeCoverage') || !coverageTableRows.length || !detailedTestCaseRows.length" @click="executeCoverageAnalysis">
 {{ busyActions.includes("analyzeCoverage") ? "Building..." : "Build Matrix" }}
 </button>
 <button class="secondary-action toolbar-secondary" :disabled="!effectiveTraceabilityRows.length" @click="downloadTraceabilityCsv">Download Traceability Matrix</button>
 </div>
 <div v-if="!effectiveTraceabilityRows.length" class="inline-empty">After completing Coverage Items and Black-Box Test Design, the Traceability Matrix will appear here.</div>
 <div v-else class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>Requirement ID</th>
 <th>Risk ID</th>
 <th>Coverage Item ID</th>
 <th>Label</th>
 <th>Test Case ID</th>
 <th>Detailed Test ID</th>
 <th>Coverage Status</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in officialTraceabilityRows" :key="`${row.coverage_item_id}-${row.test_case_ids}`">
 <td>{{ row.requirement_id }}</td>
 <td>{{ row.risk_id }}</td>
 <td>{{ row.coverage_item_id }}</td>
 <td>{{ row.coverage_label }}</td>
 <td>{{ row.test_case_ids }}</td>
 <td>{{ row.detailed_test_case_ids }}</td>
 <td>{{ row.coverage_status }}</td>
 </tr>
 </tbody>
 </table>
 </div>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Improvement</p>
 <h3>Coverage Gap Review Table</h3>
 </div>
 <span class="mini-tag">{{ improvementTableRows.length }} rows</span>
 </div>
 <div v-if="!improvementTableRows.length" class="inline-empty">No coverage gaps are currently available in the traceability matrix.</div>
 <div v-else class="table-wrap compact-table-wrap">
 <table class="result-table compact-result-table">
 <thead>
 <tr>
 <th>Coverage Items ID</th>
 <th>Status</th>
 <th>Evidence</th>
 <th>Suggested Action</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="(row, index) in improvementTableRows" :key="`improvement-${index}`">
 <td>{{ row.coverage_item_id }}</td>
 <td>{{ row.status }}</td>
 <td>{{ row.evidence }}</td>
 <td>{{ row.suggested_action }}</td>
 </tr>
 </tbody>
 </table>
 </div>
 </article>

 </template>

 <template v-else-if="page === 'suite'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>Original Suite</span>
 <strong>{{ optimizedSummary.originalCount }}</strong>
 <p>Total of black-box cases and white-box artifacts.</p>
 </article>
 <article class="summary-card">
 <span>Optimized Suite</span>
 <strong>{{ optimizedSummary.optimizedCount }}</strong>
 <p>Items retained after filtering by risk and coverage efficiency.</p>
 </article>
 <article class="summary-card">
 <span>Reduced Count</span>
 <strong>{{ optimizedSummary.removedCount }}</strong>
 <p>Remove duplicate or low-value tests.</p>
 </article>
 <article class="summary-card">
 <span>Coverage Retention</span>
 <strong>{{ optimizedSummary.coverageKept }}</strong>
 <p>Ratio of optimized suite coverage items to original coverage items.</p>
 </article>
 <article class="summary-card">
 <span>High Priority</span>
 <strong>{{ optimizedSummary.highPriority }}</strong>
 <p>High-risk items retained in the optimized suite.</p>
 </article>
 <article class="summary-card">
 <span>Review Log</span>
 <strong>{{ reviewLogRows.length }}</strong>
 <p>Designer review, modifications, and review evidence.</p>
 </article>
 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Optimized Suite</p>
 <h3>Test Suite Optimization Results</h3>
 </div>
 <span class="mini-tag">FR7.0</span>
 </div>
 <div class="toolbar-row">
 <button class="primary-action toolbar-primary" :disabled="!blackBoxTableRows.length && !stateGeneratedTestCaseRows.length && !stateSequenceTableRows.length" @click="optimizeCurrentSuite">
 Run Test Suite Optimization
 </button>
 <button class="secondary-action toolbar-secondary" :disabled="!optimizedSuiteRows.length" @click="downloadOptimizedSuiteCsv">Download Optimized Suite</button>
 <button class="secondary-action toolbar-secondary" @click="openOptimizedSuiteCsvPicker">Import Optimized Suite</button>
 <button class="secondary-action toolbar-secondary" :disabled="!optimizedSuiteRows.length" @click="confirmArtifact('FinalSuite', optimizedSuiteRows.length, 'The reviewer confirmed that the optimized test suite can be used as the final export version.')">
 Human Review Final Suite
 </button>
 </div>
 <div v-if="!optimizedSuiteRows.length" class="inline-empty">After running Test Suite Optimization, retained tests, retention reasons, and risk priorities will appear here.</div>
 <div v-else class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>ID</th>
 <th>Coverage Item ID</th>
 <th>Method</th>
 <th>Priority</th>
 <th>Retained Reason</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in officialOptimizedSuiteRows" :key="`${row.id}-${row.coverage_item_id}`">
 <td>{{ row.id }}</td>
 <td>{{ row.coverage_item_id }}</td>
 <td>{{ row.method }}</td>
 <td>{{ row.priority }}</td>
 <td>{{ row.retained_reason }}</td>
 </tr>
 </tbody>
 </table>
 </div>
 </article>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Human Review</p>
 <h3>Human Review Log</h3>
 </div>
 <span class="mini-tag">evidence</span>
 </div>
 <div class="toolbar-row">
 <button class="secondary-action toolbar-secondary" :disabled="!reviewLogRows.length" @click="downloadReviewLogCsv">Download Review Log</button>
 <button class="secondary-action toolbar-secondary" :disabled="!detailedTestCaseRows.length && !effectiveTraceabilityRows.length" @click="confirmArtifact('Workflow', structuredTableRows.length + riskTableRows.length + blackBoxTableRows.length + coverageTableRows.length + detailedTestCaseRows.length, 'The reviewer completed the end-to-end workflow check and confirmed the results are ready to export.')">
 Record End-to-End Review
 </button>
 </div>
 <div v-if="!reviewLogRows.length" class="inline-empty">After ID cleanup, table review, or suite optimization, human participation evidence will be retained here.</div>
 <div v-else class="table-wrap">
 <table class="result-table">
 <thead>
 <tr>
 <th>ID</th>
 <th>ArtifactType</th>
 <th>Artifact ID</th>
 <th>Reviewer Action</th>
 <th>Rationale</th>
 <th>Time</th>
 </tr>
 </thead>
 <tbody>
 <tr v-for="row in reviewLogRows" :key="row.local_id">
 <td>{{ row.id }}</td>
 <td>{{ row.artifact_type }}</td>
 <td>{{ row.artifact_id }}</td>
 <td>{{ row.designer_action }}</td>
 <td>{{ row.rationale }}</td>
 <td>{{ row.reviewed_at }}</td>
 </tr>
 </tbody>
 </table>
 </div>
 </article>
 </template>

 <template v-else-if="page === 'export'">
 <section class="summary-grid compact-summary-grid">
 <article class="summary-card">
 <span>CSV</span>
 <strong>{{ exportSummary.csvCount }}</strong>
 <p>Exportable table files.</p>
 </article>
 <article class="summary-card">
 <span>JSON</span>
 <strong>{{ exportSummary.jsonCount }}</strong>
 <p>Exportable structured files.</p>
 </article>
 <article class="summary-card">
 <span>Artifact Rows</span>
 <strong>{{ exportSummary.exportableRows }}</strong>
 <p>Current number of records ready for export.</p>
 </article>
 <article class="summary-card">
 <span>Detailed Tests</span>
 <strong>{{ exportSummary.optimizedSuite }}</strong>
 <p>Executable detailed test cases.</p>
 </article>
	 <article class="summary-card">
	 <span>Tables Listed</span>
	 <strong>{{ exportSummary.tableCount }}</strong>
	 <p>Only populated artifact tables are shown here.</p>
	 </article>
	 </section>

 <article class="panel">
 <div class="panel-head">
 <div>
 <p class="eyebrow copper">Export</p>
 <h3>Export Test Artifacts</h3>
	 </div>
	 <span class="mini-tag">{{ exportSummary.tableCount }} tables</span>
	 </div>
	 <div class="export-table-list">
	 <div v-if="!exportTableSections.length" class="inline-empty">No populated artifact tables are available yet.</div>
	 <article v-for="section in exportTableSections" :key="section.id" class="export-table-card">
 <div class="export-table-card-head">
 <button class="export-table-toggle" type="button" :aria-expanded="isExportTableExpanded(section.id)" @click="toggleExportTable(section.id)">
 <span class="export-chevron">{{ isExportTableExpanded(section.id) ? "-" : "+" }}</span>
 <span class="export-table-title">
 <strong>{{ section.title }}</strong>
 <em>{{ section.csvFile }} / {{ section.jsonFile }}</em>
 </span>
 <b>{{ section.rows.length }} rows</b>
 </button>
 <div class="export-table-actions">
 <button class="secondary-action export-download-action" type="button" @click="downloadExportSectionCsv(section)">CSV</button>
 <button class="secondary-action export-download-action" type="button" @click="downloadExportSectionJson(section)">JSON</button>
 </div>
 </div>
 <div v-if="isExportTableExpanded(section.id)" class="table-wrap compact-table-wrap export-table-wrap">
 <table class="result-table compact-result-table export-result-table">
 <thead>
 <tr>
 <th v-for="header in section.headers" :key="header">{{ header }}</th>
 </tr>
 </thead>
	 <tbody>
	 <tr v-for="(row, rowIndex) in section.rows" :key="`${section.id}-${rowIndex}`">
	 <td v-for="header in section.headers" :key="header">{{ exportCellValue(row[header]) }}</td>
	 </tr>
	 </tbody>
	 </table>
 </div>
 </article>
 </div>
 </article>
 </template>

 </main>
 </div>
</template>
