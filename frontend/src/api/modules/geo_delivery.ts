import { request } from "@/api/client";
import type { BaseResponse, GenerationType } from "./geo_trusted";

export interface Branding {
  publisher: string;
  color: string;
  footer: string;
  logo: string;
}
export interface DeliverySettings {
  white_label: boolean;
  api_access: boolean;
  batch_generation: boolean;
  branding: Branding | null;
  keys: {
    id: number;
    name: string;
    expires: number;
    last_used: number | null;
    can_generate: boolean;
  }[];
}
export type Industry =
  | "software"
  | "manufacturing"
  | "travel"
  | "education"
  | "logistics"
  | "exhibition";
export type BriefTemplate =
  "summary" | "acceptance" | "manuscript" | "revision" | "cover" | "delivery";
export interface Rhythm {
  compact?: boolean;
  questions?: boolean;
  sentence_chars?: number;
}
export interface ProductionRow {
  id: number;
  project: string;
  campaign: number;
  created: number;
  total: number;
  done: number;
  failed: number;
  review: number;
  missing: number;
  blocked: number;
  cancelled: number;
  attempts: Record<string, number>;
}
export interface ProductionPage {
  items: ProductionRow[];
  next: number | null;
}
export interface BatchRequest {
  strict?: boolean;
  compare?: boolean;
  routing?: "auto" | "fixed";
  priority?: "high" | "low";
  auto_retry?: boolean;
  delay_minutes?: number;
  longform?: boolean;
  depth?: 2000 | 3500 | 5000;
  industry?: Industry;
  request_id: string;
  knowledge_snapshot_id: number;
  question_ids: number[];
  types: GenerationType[];
  style: string;
}
export type Platform = "wechat" | "social" | "qa";
export interface Edition {
  summary?: string;
  keywords?: string[];
  channels?: Partial<Record<Platform, string>>;
  cover_id?: number | null;
  cover?: { alt: string; png: string };
}
export interface LibraryItem {
  scope: "project" | "team";
  id: number;
  label: string;
  kind: "topic" | "excerpt" | "image";
  body: string;
  mine: boolean;
}
export interface Article {
  title: string;
  content: string;
  edition: Edition;
}
export interface Proof {
  line: number;
  status: "check" | "conflict" | "quoted" | "mixed" | "unbound";
  related?: { revision: number; sources: number[] }[];
  refs: { revision: number; sources: number[] }[];
  flags: string[];
}
export interface BufferData extends Article {
  serial: number;
}
export interface BatchItem {
  blind?: boolean;
  remedies?: { reason: string; action: string }[];
  edition?: Edition;
  priority?: number;
  not_before?: number;
  completed_chapters?: number;
  diagnosis?: { kind: string; action: string };
  id: number;
  question_id: number;
  question?: string;
  type: GenerationType;
  status: string;
  error: string | null;
  attempts: number;
  version_id: number | null;
  retryable: boolean;
  cost_usd: string | number | null;
  quality_passed: boolean | null;
  scores?: {
    overall?: number;
    citation?: number;
    originality: number;
    consistency: number;
    readability: number;
  };
  route?: {
    latency_ms?: number;
    snapshot_count?: number;
    evidence_count?: number;
    selected: string;
    style: string;
    reason: string;
    prior: { model: string; reason: string }[];
  };
  edits?: string[];
  overlap?: number | null;
  depth?: number | null;
  writing?: {
    strict?: boolean;
    prose_units?: number;
    quality_rewrites?: number;
    latency_ms?: number;
    inspection?: Inspection;
    coverage?: {
      available: number;
      linked: number;
      chapters: number[][];
      sentences: number;
      total: number;
    };
    early_cuts?: number;
    comparison?: {
      shared_plan?: boolean;
      qualified?: number;
      guarded?: { time?: number; claim?: number }[];
      selected: number;
      scores: number[];
      reason: string;
    };
    semantic_cuts?: number;
    roadmap?: { topic: string; role: string; references: number[] }[];
    copy_review?: {
      semantic?: {
        chapter: number;
        earlier: number;
        quote: string;
        fix: string;
      }[];
      alerts: string[];
      title_matches?: number;
      sections: { chapter: number; novelty: number; hints: string[] }[];
    };
    outline?: string[];
    rewrites?: number;
    resumed?: number;
    recoveries?: number;
    steps: string[];
    sections: number;
    diagnostics?: {
      quoted: number;
      prose_chars: number;
      max_paragraph_overlap: number;
    };
  };
  extractive?: boolean;
  source_count?: number;
  review_notes?: string[];
  draft?: string;
  title?: string;
  reviewer_id?: number | null;
  approval?: string;
  revision?: number;
  reason?: string;
  structure?: Record<string, unknown>;
  sources?: { paragraph?: number; text: string; source_ids: number[] }[];
}
export interface Batch {
  progress?: {
    finished: number;
    blocked: number;
    percent: number;
    expected_at: number | null;
  };
  estimate?: {
    seconds: number;
    pending: number;
    fallback: number;
    slots?: number;
    serial_seconds?: number;
    delayed?: number;
  };
  id: number;
  request_id: string;
  created: number;
  items: BatchItem[];
}
export interface BatchRow {
  id: number;
  count: number;
  created: number;
}

const path = (id: number) => "/geo-promotion/campaigns/" + id + "/delivery";
async function data<T>(promise: Promise<BaseResponse<T>>): Promise<T> {
  const result = await promise;
  if (result?.data == null)
    throw new Error(result?.message || "未获取到交付数据");
  return result.data;
}
export interface Thread {
  reviewer_id: number | null;
  decided_by: number | null;
  comments: { author: string; message: string; created: number }[];
}
export interface Decision {
  id: number;
  label: string;
  state: string;
  rating: number | null;
  note: string | null;
  item: number | null;
  created: number;
  decided: number | null;
  reminder: number | null;
  expires: number;
}
export interface Comparison {
  versions: { id: number; number: number; state: string }[];
  before: number;
  after: number;
  changes: (
    | { field: "edition"; old: Edition | null; new: Edition | null }
    | { field: "title" | "content" | "structure"; old: unknown; new: unknown }
  )[];
}
export interface Knowledge {
  total: number;
  items: {
    id: number;
    kind: string;
    text: string;
    sources: string[];
    duplicate: number | null;
    soon: boolean;
    expires: string | null;
  }[];
}
export interface QueueRow {
  batch: number;
  label: string;
  state: string;
  overdue: boolean;
}
export interface ReviewNote {
  id: number;
  item: number;
  line: number;
  quote: string;
  message: string;
  answer: string | null;
  created: number;
  answered: number | null;
}
export interface Workspace {
  annotations?: (ReviewNote & {
    seat: number;
    ticket: number;
    open: boolean;
  })[];
  seats?: {
    id: number;
    username: string;
    role: string;
    ticket_id: number;
    revoked: number | null;
    signed: number | null;
    metrics: boolean;
  }[];
  receipts: Decision[];
  insights: {
    costs: {
      model: string;
      jobs: number;
      requests: number;
      tokens: number;
      missing_tokens: number;
      unknown: number;
      known_usd: string;
      estimated_usd: string;
      retries: number;
    }[];
    duplicates: {
      job: number;
      similar: number;
      percent: number;
      prose?: number | null;
    }[];
  };
  members: { id: number; name: string }[];
  threads: Record<string, Thread>;
  release: { label: string; expires: number } | null;
}
export type FileFormat = "pdf" | "md" | "docx";
const base = (id: number, batch: number) => path(id) + "/batches/" + batch;
const inbox = "/geo-promotion/review-inbox";
interface Stat {
  name: string;
  period: string;
  value: number;
  change: number;
  count: number;
}
interface Observation extends Stat {
  issue: number;
  metric: string;
  suggestion: string;
}
export interface Studio {
  voice: {
    tone: string;
    audience: string;
    industry: Industry | null;
    terms: string[];
  };
  observations: Observation[];
  plans: {
    id: number;
    due: number;
    days: number;
    remaining: number;
    batch: number | null;
    error: string | null;
    recipe: BatchRequest;
    state: string;
    attempts: number;
  }[];
  tasks: {
    id: number;
    context: Observation;
    state: string;
    note: string;
    review: null | (Observation & { improvement: number; next_step: string });
  }[];
}
export interface ClientRound {
  id: number;
  label: string;
  state: string;
  role: string;
  available: boolean;
  created: number;
  expires: number;
}
export interface ClientDoc extends Branding {
  receipt?: {
    item: number | null;
    rating: number;
    note: string;
    decided: number;
  };
  annotations?: ReviewNote[];
  label: string;
  decision: string;
  role: string;
  metrics: Stat[];
  items: {
    title: string;
    content: string;
    structure: Record<string, unknown>;
    edition?: Edition;
  }[];
}
export interface ProjectRow {
  production?: {
    jobs: number;
    failed: number;
    checked: number;
    passed: number;
    score: number | null;
    requests: number;
    known_tokens: number;
    incomplete: number;
  } | null;
  id: number;
  brand: string;
  project: string;
  client: string;
  status: string;
  group: string;
  snapshots: number;
  frozen: number;
  assets: number;
  approved: number;
  reports: number;
  active: number[];
  calendar?: {
    id: number;
    state: string;
    due: number;
    days: number;
    remaining: number;
  }[];
  blocked: number;
  tasks: number;
  changes: number;
  expiring?: number;
  deadline?: number | null;
  pending: number;
  tab: string;
  next: string;
}
export interface Portfolio {
  items: ProjectRow[];
  batch_generation: boolean;
  white_label: boolean;
  api_access: boolean;
}
const portfolio = "/geo-promotion/portfolio";
const room = "/geo-promotion/client-space";
const studio = (id: number) => path(id) + "/studio";
export interface Publication {
  offline: boolean;
  rules: {
    snapshot: number | null;
    guidance: string;
    avoid: string[];
    cadence?: "brief" | "analysis" | "balanced";
    perspective?: "reader" | "advisor" | "team" | null;
    ending?: "question" | "action" | "comparison" | null;
    standards?: Record<string, string>;
    preferred?: string[];
  };
  layout: null | {
    headline: string;
    accent: string;
    compact: boolean;
    introduction?: string;
    signoff?: boolean;
    order: "metrics" | "catalog";
    catalog_title?: string;
    closing?: string;
    hide_metrics?: boolean;
    page_catalog?: boolean;
    per_page?: number;
  };
}
export interface WritingStyle {
  score: number | null;
  checks: { name: string; passed: boolean; hint: string }[];
}
export interface LineReview {
  missing_times?: string[];
  references?: { revision: number | null; text: string }[];
  question_run?: number;
  line: number;
  before: string;
  after: string | null;
  reasons: string[];
}
export interface EditorMark {
  fidelity: number;
  clarity: number;
  substance: number;
  note: string;
}
export interface EditorReview {
  history: (EditorMark & {
    version_id: number;
    revision: number;
    serial: number;
    at: number;
  })[];
  actions: string[];
  ready: boolean;
}
export function editorApi(
  campaign: number,
  batch: number,
  job: number,
  version_id: number,
) {
  const base =
    path(campaign) + "/batches/" + batch + "/jobs/" + job + "/editor";
  return {
    evaluations: () =>
      data<EditorReview>(
        request.get(base + "/evaluation", { params: { version_id } }),
      ),
    evaluate: (mark: EditorMark, previous: number) =>
      data<EditorReview>(
        request.post(base + "/evaluation", { ...mark, version_id, previous }),
      ),
    open: () =>
      data<{
        history: { id: number; revision: number; title: string }[];
        recovery: BufferData | null;
      }>(request.get(base, { params: { version_id } })),
    restore: (id: number) =>
      data<Article>(
        request.get(base + "/history/" + id, { params: { version_id } }),
      ),
    save: (copy: BufferData) =>
      data<number>(request.put(base + "/buffer", { ...copy, version_id })),
    discard: (serial: number) =>
      data<boolean>(
        request.delete(base + "/buffer", { params: { version_id, serial } }),
      ),
    style: (title: string, content: string) =>
      data<WritingStyle>(
        request.post(base + "/style", { version_id, title, content }),
      ),
    suggestions: (title: string, content: string) =>
      data<LineReview[]>(
        request.post(base + "/suggestions", { version_id, title, content }),
      ),
    proof: (title: string, content: string) =>
      data<Proof[]>(
        request.post(base + "/proof", { version_id, title, content }),
      ),
    suggest: (mode: Platform | "seo", title: string, content: string) =>
      data<{
        title?: string;
        keywords?: string[];
        summary?: string;
        extractive?: boolean;
        text?: string;
      }>(
        request.post(
          base + "/suggest",
          { version_id, title, content, mode },
          { timeout: 105000 },
        ),
      ),
  };
}
export interface Pin {
  job: number;
  version: number;
}
export interface BulkInput {
  items: Pin[];
  action: "submit" | "save" | "approve" | "reject" | "repair";
  prefix: string;
  find: string;
  replacement: string;
  reason: string;
  apply: boolean;
}
export interface BulkPreview extends Pin {
  before: string;
  title: string;
  replacements: number;
  quality?: {
    before: number | null;
    after: number | null;
    delta: number | null;
    passed: boolean;
  };
  edits?: { before: string; after: string }[];
  content: string;
  warnings: string[];
}
export interface Preset {
  layout?: Publication["layout"];
  id: string;
  kind: "template" | "example";
  label: string;
  voice?: Studio["voice"];
  rules?: Partial<Publication["rules"]>;
  source?: Pin & { batch: number };
  rhythm?: Rhythm;
}
export interface ReviewTicket {
  id: number;
  batch: number;
  state: string;
  label: string;
  unanswered: number;
  expires: number;
  created: number;
  item: number | null;
  started: number | null;
  closed: number | null;
}
export type HubTab = "knowledge" | "runs" | "deliveries";
export interface KnowledgeAlert {
  id: number;
  kind: string;
  title: string;
  kb: number;
  revision: number | null;
  newest: number | null;
  review: string | null;
  expires: number | null;
  starts: number | null;
  expired: boolean;
  soon: boolean;
  duplicate: boolean;
  pending: boolean;
  missing: boolean;
  future: boolean;
  copies: number;
}
export type BatchControl = "pause" | "resume" | "cancel";
export interface DeliveryChange {
  hunk_count?: number;
  hunks?: {
    kind: string;
    start: number;
    target: number;
    removed: number;
    added: number;
    before: string;
    after: string;
  }[];
  round: number;
  job: number;
  version: number;
  title: string;
  changes: string[];
  difference: null | { offset: number; before: string; after: string };
}
export interface Variants {
  article: string;
  social: string;
  script: string;
}
export interface WorkJob {
  version?: number | null;
  model?: string | null;
  saved?: number;
  started?: string | null;
  finished?: string | null;
  requests?: number | null;
  id: number;
  batch: number;
  kind: GenerationType;
  status: string;
  priority: number | null;
  depth: number | null;
  approval: string | null;
  error: string | null;
  attempt: number;
  retryable: boolean;
  created: number;
}
export type WorkPin = Pick<WorkJob, "id" | "batch" | "attempt">;
export interface HubPage<T> {
  items: T[];
  next: number | null;
  counts: Record<string, number>;
  production?: boolean;
  delivery?: boolean;
}
export type HubItem = KnowledgeAlert | WorkJob | ReviewTicket;
export interface AssetPin {
  batch: number;
  job: number;
  version: number;
}
export interface DeskAsset extends AssetPin {
  id: number;
  title: string;
  kind: string;
  state: string;
  category: string;
}
export interface PlatformCheck {
  channel: string;
  label: string;
  specific: boolean;
  size: number;
  limit: number;
  issues: string[];
}
export interface Cleaning {
  new: number;
  existing: number;
  duplicates: number;
  blanks: number;
  cleaned: number;
  examples: { file: string; text: string }[];
}
export interface Inspection {
  density: number;
  overlap: number;
  penalty: number;
  chapters: {
    chapter: number;
    total: number;
    specific: number;
    fixes: string[];
  }[];
}
export interface PairText {
  title: string;
  content: string;
}
export interface Grades {
  fidelity: number;
  clarity: number;
  substance: number;
}
export interface PerformanceRow {
  total: number;
  success: number;
  failed: number;
  checked: number;
  passed: number;
  score: number | null;
  density: number | null;
  linked: number;
  available: number;
  requested: number;
  paired: number;
  requests: number | null;
  tokens: number | null;
  unknown_tokens: number;
  usd: string | null;
  unknown_cost: number;
}
export interface KnowledgeCounts {
  total: number;
  ready: number;
  sourced: number;
  missing: number;
  duplicate: number;
  expired: number;
  soon: number;
}
export interface CoverageReport {
  source_percent: number | null;
  totals: KnowledgeCounts;
  items: (KnowledgeCounts & { kind: string })[];
}
export interface JobMetrics {
  job: number;
  batch: number;
  type: string;
  version: number | null;
  approval: string | null;
  status: string;
  model: string | null;
  score: number | null;
  requests: number | null;
  tokens: number | null;
  usd: string | null;
  queue_ms: number | null;
  elapsed_ms: number | null;
  model_wait_ms: number | null;
  inference_ms: number | null;
  attempt: number;
  chapters: number[];
  alerts: string[];
}
export interface ProductionReport {
  calibration?: {
    jobs: number;
    count: number;
    agree: number;
    comparable: number;
    delta: number | null;
    mae: number | null;
    machine: number | null;
    preview: number | null;
    held_out_mae: number | null;
    dimensions: Partial<Record<"fidelity" | "clarity" | "substance", number>>;
  };
  items?: JobMetrics[];
  summary: PerformanceRow;
  batches: (PerformanceRow & { batch: number })[];
  models: (PerformanceRow & { model: string })[];
}
export interface PairPreview extends PairText {
  changed: boolean;
  passed: boolean;
  issues: string[];
  units: number | null;
}
export interface PairResult {
  editable?: boolean;
  outline?: string[];
  bias?: {
    count: number;
    comparable: number;
    agree: number;
    delta: number | null;
    mae: number | null;
  };
  candidates: (PairText & { score: number; inspection: Inspection })[];
  feedback: { choice: number | "tie"; grades: Grades[]; note: string }[];
}
export interface InternalReport extends AssetPin {
  brand?: {
    publisher: string;
    accent: string;
    warnings: string[];
    style?: WritingStyle;
  } | null;
  title: string;
  approved: boolean;
  blockers: string[];
  quality: boolean;
  citations: number;
  attention: number;
  platforms: PlatformCheck[];
}
export type PackFormat = "standard" | "office" | "editorial";
export interface ClaimRef {
  latest: number;
  review: string;
  entry: number;
  revision: number;
  title: string;
  value: string;
}
export interface Correction {
  revision: number;
  other: number;
  latest: number;
}
export interface Conflicts {
  scanned: number;
  truncated: boolean;
  items: {
    subject: string;
    attribute: string;
    left: ClaimRef;
    right: ClaimRef;
  }[];
}
export const delivery = {
  conflicts: (id: number) =>
    data<Conflicts>(request.get(studio(id) + "/hub/conflicts")),
  inspectConflict: (id: number, pin: Correction) =>
    data<{
      original: string;
      sources: number[];
      revision_sources: number[];
      proposed: string | null;
    }>(request.post(studio(id) + "/hub/conflicts/correction", pin)),
  correctConflict: (id: number, pin: Correction, content: string) =>
    data<{ revision: number }>(
      request.post(studio(id) + "/hub/conflicts/correction", {
        ...pin,
        content,
      }),
    ),
  coverage: (id: number) =>
    data<CoverageReport>(request.get(studio(id) + "/hub/coverage")),
  performance: (id: number) =>
    data<ProductionReport>(request.get(studio(id) + "/hub/performance")),
  previewPair: (id: number, pin: AssetPin, base: number, chapters: number[]) =>
    data<PairPreview>(
      request.post(studio(id) + "/hub/compose", {
        ...pin,
        base,
        chapters,
        apply: false,
      }),
    ),
  savePair: (id: number, pin: AssetPin, base: number, chapters: number[]) =>
    data<{ version: number }>(
      request.post(studio(id) + "/hub/compose", {
        ...pin,
        base,
        chapters,
        apply: true,
      }),
    ),
  candidates: (id: number, pin: AssetPin) =>
    data<PairResult>(request.post(studio(id) + "/hub/candidates", pin)),
  blind: (version: number) =>
    data<PairText[]>(request.get(inbox + "/" + version + "/blind")),
  vote: (
    version: number,
    body: {
      choice: "A" | "B" | "tie" | "skip";
      a?: Grades;
      b?: Grades;
      note?: string;
    },
  ) => data<boolean>(request.post(inbox + "/" + version + "/blind", body)),
  inspect: (id: number, items: AssetPin[]) =>
    data<InternalReport[]>(
      request.post(studio(id) + "/hub/inspection", { items }),
    ),
  categories: (id: number, items: AssetPin[], category: string) =>
    data<number>(
      request.put(studio(id) + "/hub/categories", { items, category }),
    ),
  assets: (
    id: number,
    params: { q: string; category: string; kind: string; before?: number },
  ) =>
    data<{ items: DeskAsset[]; categories: string[]; next: number | null }>(
      request.get(studio(id) + "/hub/assets", { params }),
    ),
  classify: (id: number, pin: AssetPin, category: string) =>
    data<boolean>(
      request.put(studio(id) + "/hub/category", { ...pin, category }),
    ),
  precheck: (id: number, pin: AssetPin) =>
    data<PlatformCheck[]>(request.post(studio(id) + "/hub/precheck", pin)),
  packageAssets: (
    id: number,
    items: AssetPin[],
    format: PackFormat = "standard",
  ) =>
    request.post<Blob>(
      studio(id) + "/hub/package",
      { items, format },
      { responseType: "blob" },
    ),
  dispatch: (items: { id: number; due: number }[], confirm: boolean) =>
    data<{ jobs: number; projects: number; batches: number[] }>(
      request.post(portfolio + "/dispatch", { items, confirm }),
    ),
  previewDocuments: (id: number, kb: number, files: File[]) => {
    const body = new FormData();
    files.forEach((f) => body.append("files", f));
    return data<Cleaning>(
      request.post(studio(id) + "/knowledge/" + kb + "/documents", body, {
        params: { preview: true },
        headers: { "Content-Type": "multipart/form-data" },
      }),
    );
  },
  controlBatch: (
    id: number,
    batch: number,
    action: BatchControl,
    target?: { job: number; attempt: number },
  ) =>
    data<number>(
      request.post(studio(id) + "/hub/batches/" + batch + "/control", {
        action,
        ...target,
      }),
    ),
  compareRounds: (id: number, batch: number, rounds: number[]) =>
    data<DeliveryChange[]>(
      request.post(studio(id) + "/hub/batches/" + batch + "/compare", {
        rounds,
      }),
    ),
  reuse: (id: number, row: WorkJob) =>
    data<Variants>(
      request.get(
        studio(id) + "/hub/batches/" + row.batch + "/reuse/" + row.id,
        { params: { version: row.version } },
      ),
    ),
  blend: (id: number, keys: string[], apply: boolean) =>
    data<Rhythm>(request.post(studio(id) + "/blend", { keys, apply })),
  hub: (id: number, tab: HubTab, filter_by: string, before?: number) =>
    data<HubPage<HubItem>>(
      request.get(studio(id) + "/hub/" + tab, {
        params: { filter_by, before },
      }),
    ),
  retryGroup: (id: number, items: WorkPin[]) =>
    data<number>(request.post(studio(id) + "/hub/retry", { items })),
  bulk: (id: number, batch: number, body: BulkInput) =>
    data<{ preview?: BulkPreview[]; batch?: Batch }>(
      request.post(base(id, batch) + "/bulk", body),
    ),
  archive: (id: number, batch: number, items: Pin[], formats: FileFormat[]) =>
    request.post<Blob>(
      base(id, batch) + "/archive",
      { items, formats },
      { responseType: "blob" },
    ),
  presets: (id: number) => data<Preset[]>(request.get(studio(id) + "/presets")),
  capture: (id: number, label: string, includeLayout = false) =>
    data<Preset>(
      request.post(studio(id) + "/presets", {
        label,
        ...(includeLayout ? { include_layout: true } : {}),
      }),
    ),
  bookmark: (id: number, batch: number, ref: Pin) =>
    data<Preset>(request.post(studio(id) + "/examples", { batch, ...ref })),
  applyPreset: (id: number, key: string) =>
    data<boolean>(request.post(studio(id) + "/presets/" + key + "/apply")),
  removePreset: (id: number, key: string) =>
    data<boolean>(request.delete(studio(id) + "/presets/" + key)),
  board: (id: number) =>
    data<ReviewTicket[]>(request.get(studio(id) + "/review-board")),
  library: (id: number) =>
    data<LibraryItem[]>(request.get(studio(id) + "/library")),
  share: (
    id: number,
    item: Pick<LibraryItem, "label" | "kind" | "body" | "scope">,
  ) => data<number>(request.post(studio(id) + "/library", item)),
  unshare: (id: number, key: number) =>
    data<boolean>(request.delete(studio(id) + "/library/" + key)),
  publication: (id: number) =>
    data<Publication>(request.get(studio(id) + "/publication")),
  configure: (id: number, body: Publication) =>
    data<boolean>(
      request.put(studio(id) + "/publication", {
        rules: body.rules,
        layout: body.layout,
      }),
    ),
  move: (id: number, plan: number, previous: number, due: number) =>
    data<Studio["plans"][number]>(
      request.post(studio(id) + "/plans/" + plan + "/move", { previous, due }),
    ),
  documents: (id: number, kb: number, files: File[]) => {
    const body = new FormData();
    files.forEach((f) => body.append("files", f));
    return data<{ drafts: number[]; skipped: number }>(
      request.post(studio(id) + "/knowledge/" + kb + "/documents", body, {
        headers: { "Content-Type": "multipart/form-data" },
      }),
    );
  },
  production: (before?: number) =>
    data<ProductionPage>(
      request.get("/geo-promotion/production", { params: { before } }),
    ),
  recover: (row: ProductionRow) =>
    data<{ count: number }>(
      request.post(path(row.campaign) + "/batches/" + row.id + "/recover", {
        attempts: row.attempts,
      }),
    ),
  rhythm: (id: number) => data<Rhythm>(request.get(path(id) + "/rhythm")),
  resetRhythm: (id: number) =>
    data<Rhythm>(request.delete(path(id) + "/rhythm")),
  learn: (id: number, batch: number, item: BatchItem) =>
    data<Rhythm>(
      request.post(path(id) + "/batches/" + batch + "/rhythm", {
        job_id: item.id,
        version_id: item.version_id,
      }),
    ),
  portfolio: () => data<Portfolio>(request.get(portfolio)),
  group: (projects: number[], label: string) =>
    data<number>(request.put(portfolio + "/group", { projects, label })),
  pause: (plans: number[]) =>
    data<number>(request.post(portfolio + "/pause", { plans })),
  brief: (
    id: number,
    template: BriefTemplate = "summary",
    fmt: "pdf" | "html" = "html",
  ) =>
    request.get<Blob>(room + "/" + id + "/brief", {
      responseType: "blob",
      params: fmt === "pdf" ? { template, fmt } : { template },
    }),
  studio: (id: number) => data<Studio>(request.get(studio(id))),
  voice: (id: number, voice: Studio["voice"]) =>
    request.put(studio(id) + "/voice", voice),
  schedule: (
    id: number,
    recipe: BatchRequest,
    days: number,
    runs: number,
    due: number,
  ) => request.post(studio(id) + "/plans", { recipe, days, runs, due }),
  control: (id: number, pid: number, action: string) =>
    request.post(studio(id) + "/plans/" + pid, { action }),
  task: (id: number, m: Observation) =>
    request.post(studio(id) + "/tasks", {
      issue_id: m.issue,
      metric: m.metric,
    }),
  transition: (id: number, tid: number, action: string, note = "") =>
    request.post(studio(id) + "/tasks/" + tid, { action, note }),
  grant: (
    id: number,
    batch: number,
    ticket_id: number,
    username: string,
    role: string,
    include_metrics: boolean,
  ) =>
    request.post(base(id, batch) + "/seats", {
      ticket_id,
      username,
      role,
      include_metrics,
    }),
  unseat: (id: number, batch: number, sid: number) =>
    request.delete(base(id, batch) + "/seats/" + sid),
  rounds: () => data<ClientRound[]>(request.get(room)),
  annotate: (id: number, item: number, line: number, message: string) =>
    data<ReviewNote>(
      request.post(room + "/" + id + "/annotations", { item, line, message }),
    ),
  answer: (id: number, batch: number, key: number, message: string) =>
    data<ReviewNote>(
      request.post(base(id, batch) + "/annotations/" + key + "/reply", {
        message,
      }),
    ),
  clientDoc: (id: number) => data<ClientDoc>(request.get(room + "/" + id)),
  clientFile: (id: number, fmt: FileFormat) =>
    request.get<Blob>(room + "/" + id + "/file/" + fmt, {
      responseType: "blob",
    }),
  decide: (
    id: number,
    decision: string,
    rating: number,
    note: string,
    item: number | null,
  ) =>
    request.post(room + "/" + id + "/decision", {
      decision,
      rating,
      note,
      item,
    }),
  queue: (id: number) => data<QueueRow[]>(request.get(path(id) + "/queue")),
  knowledge: (id: number, snapshot: number, q: string) =>
    data<Knowledge>(
      request.get(path(id) + "/knowledge/" + snapshot, { params: { q } }),
    ),
  compare: (
    id: number,
    batch: number,
    job: number,
    before?: number,
    after?: number,
  ) =>
    data<Comparison>(
      request.get(base(id, batch) + "/jobs/" + job + "/compare", {
        params: { before, after },
      }),
    ),
  startRevision: (id: number, batch: number, ticket: number) =>
    data<number>(
      request.post(base(id, batch) + "/tickets/" + ticket + "/start"),
    ),
  inbox: () =>
    data<
      (Thread & {
        project: string;
        item: Pick<
          BatchItem,
          | "blind"
          | "title"
          | "draft"
          | "structure"
          | "question"
          | "sources"
          | "scores"
          | "version_id"
        >;
      })[]
    >(request.get(inbox)),
  reply: (version: number, action: string, message: string) =>
    request.post(inbox + "/" + version, { action, message }),
  workspace: (id: number, batch: number) =>
    data<Workspace>(request.get(base(id, batch) + "/workspace")),
  collaborate: (
    id: number,
    batch: number,
    job: number,
    body: Record<string, unknown>,
  ) => request.post(base(id, batch) + "/jobs/" + job + "/collaborate", body),
  document: (
    id: number,
    batch: number,
    versions: number[],
    label: string,
    fmt: FileFormat,
  ) =>
    request.post<Blob>(
      base(id, batch) + "/document/" + fmt,
      { versions, label },
      { responseType: "blob" },
    ),
  release: (id: number, batch: number, versions: number[], label: string) =>
    data<{ token: string; expires: number }>(
      request.post(base(id, batch) + "/release", { versions, label }),
    ),
  withdraw: (id: number, batch: number) =>
    request.delete(base(id, batch) + "/release"),
  settings: (id: number) => data<DeliverySettings>(request.get(path(id))),
  brand: (id: number, body: Branding) =>
    request.put(path(id) + "/branding", body),
  reset: (id: number) => request.delete(path(id) + "/branding"),
  issue: (id: number, name: string, can_generate: boolean) =>
    data<{ key: string; id: number }>(
      request.post(path(id) + "/keys", { name, can_generate }),
    ),
  revoke: (id: number, key: number) =>
    request.delete(path(id) + "/keys/" + key),
  submit: (id: number, body: BatchRequest) =>
    data<Batch>(request.post(path(id) + "/batches", body)),
  history: (id: number, offset: number) =>
    data<BatchRow[]>(
      request.get(path(id) + "/batches", { params: { offset } }),
    ),
  detail: (id: number, batch: number) =>
    data<Batch>(request.get(path(id) + "/batches/" + batch)),
  previous: (id: number, batch: number, job: number, version: number) =>
    data<{ revision: number; title: string; content: string }>(
      request.get(
        path(id) + "/batches/" + batch + "/jobs/" + job + "/previous",
        { params: { version_id: version } },
      ),
    ),
  rewrite: (
    id: number,
    batch: number,
    job: number,
    body: Record<string, unknown>,
  ) =>
    data<{ text: string }>(
      request.post(
        path(id) + "/batches/" + batch + "/jobs/" + job + "/rewrite",
        body,
        { timeout: 105000 },
      ),
    ),
  review: (
    id: number,
    batch: number,
    job: number,
    body: Record<string, unknown>,
  ) =>
    data<Batch>(
      request.post(
        path(id) + "/batches/" + batch + "/jobs/" + job + "/review",
        body,
      ),
    ),
  approved: (id: number, batch: number, versions: number[]) =>
    data<{ items: unknown[] }>(
      request.post(path(id) + "/batches/" + batch + "/export", { versions }),
    ),
  repairFailed: (
    id: number,
    batch: number,
    items: { job: number; attempt: number; keep: number }[],
  ) =>
    data<boolean>(
      request.post(path(id) + "/batches/" + batch + "/repair-failed", {
        items,
      }),
    ),
  retry: (id: number, batch: number, item: BatchItem) =>
    data<Batch>(
      request.post(
        path(id) +
          "/batches/" +
          batch +
          "/jobs/" +
          item.id +
          "/retry?attempt=" +
          item.attempts,
      ),
    ),
};
