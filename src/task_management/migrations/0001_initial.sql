-- 0001 initial task-management index schema + transition seed.
-- Source: docs/plan/20261016-task-management-sqlite-design.md §4.2–§4.3.
-- Structural DDL only: task/issue prose stays in Markdown files and every
-- database column holds a reference, status, timestamp, hash or short enum.

CREATE TABLE schema_migrations (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  checksum TEXT NOT NULL
);

CREATE TABLE tasks (
  task_id TEXT PRIMARY KEY,
  task_doc_path TEXT NOT NULL,
  task_doc_sha256 TEXT,
  work_type TEXT NOT NULL CHECK (work_type IN (
    'contract', 'study', 'production', 'shipping', 'storage',
    'inventory', 'validation', 'deliverable', 'release_candidate', 'documentation'
  )),
  contract_ref TEXT NOT NULL,
  study_ref TEXT,
  current_status TEXT NOT NULL CHECK (current_status IN (
    'proposed', 'planned', 'claimed', 'in_progress', 'awaiting_evaluation',
    'accepted', 'shipping_ready', 'shipped', 'inventoried', 'validating',
    'validated', 'deliverable_ready', 'closed', 'failed', 'quarantined'
  )),
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  terminal_at TEXT,
  CHECK (task_doc_path NOT LIKE '/%'),
  CHECK (instr(task_doc_path, char(10)) = 0),
  CHECK (task_doc_sha256 IS NULL OR (length(task_doc_sha256) = 64 AND task_doc_sha256 NOT GLOB '*[^0-9a-f]*')),
  CHECK ((current_status NOT IN ('closed','failed','quarantined')) OR terminal_at IS NOT NULL)
);

CREATE TABLE task_document_refs (
  document_ref_id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  doc_role TEXT NOT NULL CHECK (doc_role IN (
    'task_body', 'issue_body', 'plan', 'reason', 'evidence', 'summary'
  )),
  doc_path TEXT NOT NULL,
  doc_sha256 TEXT,
  content_stored_in_db INTEGER NOT NULL DEFAULT 0 CHECK (content_stored_in_db = 0),
  recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (doc_path NOT LIKE '/%'),
  CHECK (instr(doc_path, char(10)) = 0),
  CHECK (doc_sha256 IS NULL OR (length(doc_sha256) = 64 AND doc_sha256 NOT GLOB '*[^0-9a-f]*')),
  UNIQUE (task_id, doc_role, doc_path)
);

CREATE TABLE allowed_status_transitions (
  from_status TEXT NOT NULL,
  to_status TEXT NOT NULL,
  requires_facade_check TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (from_status, to_status)
);

CREATE TABLE task_events (
  event_id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  event_type TEXT NOT NULL CHECK (event_type IN (
    'created', 'status_changed', 'claimed', 'claim_released', 'artifact_recorded',
    'required_ref_recorded', 'waiver_recorded', 'evaluation_recorded',
    'shipping_prepared', 'shipped', 'inventory_recorded',
    'validation_recorded', 'deliverable_marked', 'replanned', 'correction'
  )),
  from_status TEXT,
  to_status TEXT,
  actor TEXT NOT NULL,
  reason_ref TEXT,
  occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (reason_ref IS NULL OR instr(reason_ref, char(10)) = 0),
  CHECK (
    (event_type = 'status_changed' AND from_status IS NOT NULL AND to_status IS NOT NULL)
    OR (event_type <> 'status_changed' AND to_status IS NULL)
  )
);

CREATE TRIGGER task_status_transition_guard
BEFORE INSERT ON task_events
WHEN NEW.event_type = 'status_changed'
BEGIN
  SELECT CASE
    WHEN (SELECT current_status FROM tasks WHERE task_id = NEW.task_id) <> NEW.from_status
    THEN RAISE(ABORT, 'from_status does not match current_status')
  END;
  SELECT CASE
    WHEN NOT EXISTS (
      SELECT 1 FROM allowed_status_transitions
      WHERE from_status = NEW.from_status AND to_status = NEW.to_status
    )
    THEN RAISE(ABORT, 'status transition is not allowed')
  END;
END;

CREATE TRIGGER task_status_transition_apply
AFTER INSERT ON task_events
WHEN NEW.event_type = 'status_changed'
BEGIN
  UPDATE tasks
  SET current_status = NEW.to_status,
      updated_at = NEW.occurred_at,
      terminal_at = CASE
        WHEN NEW.to_status IN ('closed','failed','quarantined') THEN NEW.occurred_at
        ELSE terminal_at
      END
  WHERE task_id = NEW.task_id;
END;

-- task_events is append-only.  Corrections are new 'correction' events.
CREATE TRIGGER task_events_append_only_update
BEFORE UPDATE ON task_events
BEGIN
  SELECT RAISE(ABORT, 'task_events is append-only');
END;

CREATE TRIGGER task_events_append_only_delete
BEFORE DELETE ON task_events
BEGIN
  SELECT RAISE(ABORT, 'task_events is append-only');
END;

-- Required Condition Set index (procedures §1.1).  Result truth stays in
-- task_evaluations / task_validations / task_storage_targets; this table is
-- the required-ref index and synchronized cache.
CREATE TABLE task_required_refs (
  required_ref_id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  kind TEXT NOT NULL CHECK (kind IN ('acceptance', 'validation', 'storage')),
  ref TEXT NOT NULL,
  source_doc_path TEXT NOT NULL,
  source_doc_sha256 TEXT,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
    'pending', 'pass', 'fail', 'unknown', 'partial', 'collection_failed',
    'observed_zero', 'missing', 'waived'
  )),
  waived_by TEXT,
  waiver_reason_ref TEXT,
  waived_at TEXT,
  resolved_at TEXT,
  CHECK (ref NOT LIKE '/%'),
  CHECK (instr(ref, char(10)) = 0),
  CHECK (source_doc_path NOT LIKE '/%'),
  CHECK (instr(source_doc_path, char(10)) = 0),
  CHECK (source_doc_sha256 IS NULL OR (length(source_doc_sha256) = 64 AND source_doc_sha256 NOT GLOB '*[^0-9a-f]*')),
  CHECK ((status = 'waived') = (waived_by IS NOT NULL AND waiver_reason_ref IS NOT NULL)),
  CHECK (waiver_reason_ref IS NULL OR instr(waiver_reason_ref, char(10)) = 0),
  UNIQUE (task_id, kind, ref)
);

-- fail / quarantine / replan lineage (procedures §1.2).
CREATE TABLE task_links (
  link_id INTEGER PRIMARY KEY,
  from_task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  to_task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  link_type TEXT NOT NULL CHECK (link_type IN ('supersedes', 'superseded-by', 'related')),
  reason_ref TEXT NOT NULL,
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (from_task_id <> to_task_id),
  CHECK (instr(reason_ref, char(10)) = 0)
);

CREATE TABLE agent_claims (
  claim_id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  agent_id TEXT NOT NULL,
  claimed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  expires_at TEXT NOT NULL,
  released_at TEXT,
  CHECK (released_at IS NULL OR released_at >= claimed_at)
);

CREATE UNIQUE INDEX one_active_claim_per_task
ON agent_claims(task_id)
WHERE released_at IS NULL;

CREATE TABLE task_artifacts (
  artifact_id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  artifact_role TEXT NOT NULL CHECK (artifact_role IN (
    'input_ref', 'intermediate_artifact', 'artifact', 'deliverable_candidate'
  )),
  artifact_ref TEXT NOT NULL,
  data_layer TEXT NOT NULL CHECK (data_layer IN (
    'raw', 'interim', 'processed', 'analysis', 'publication', 'metadata', 'unknown'
  )),
  sensitivity TEXT NOT NULL CHECK (sensitivity IN (
    'public_candidate', 'restricted', 'private', 'unknown'
  )),
  content_stored_in_db INTEGER NOT NULL DEFAULT 0 CHECK (content_stored_in_db = 0),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (instr(artifact_ref, char(10)) = 0),
  UNIQUE (task_id, artifact_ref)
);

CREATE TABLE task_evaluations (
  evaluation_id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  artifact_id TEXT NOT NULL REFERENCES task_artifacts(artifact_id) ON DELETE RESTRICT,
  condition_ref TEXT NOT NULL,
  validation_item_ref TEXT,
  result TEXT NOT NULL CHECK (result IN (
    'pass', 'fail', 'unknown', 'partial', 'collection_failed',
    'observed_zero', 'missing', 'waived'
  )),
  evaluator TEXT NOT NULL,
  evidence_ref TEXT NOT NULL,
  evaluated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (validation_item_ref IS NULL OR validation_item_ref <> ''),
  CHECK (instr(evidence_ref, char(10)) = 0)
);

CREATE UNIQUE INDEX unique_task_evaluation_item
ON task_evaluations(
  task_id,
  artifact_id,
  condition_ref,
  COALESCE(validation_item_ref, '')
);

CREATE TABLE task_storage_targets (
  target_id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  storage_condition_ref TEXT NOT NULL,
  target_kind TEXT NOT NULL CHECK (target_kind IN ('local', 'repository', 'remote')),
  target_ref TEXT NOT NULL,
  resolved_result TEXT NOT NULL CHECK (resolved_result IN ('pass', 'fail', 'unknown')),
  evidence_ref TEXT NOT NULL,
  CHECK (instr(target_ref, char(10)) = 0),
  CHECK (instr(evidence_ref, char(10)) = 0),
  UNIQUE (task_id, storage_condition_ref, target_ref)
);

CREATE TABLE task_inventory_records (
  inventory_id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  artifact_id TEXT NOT NULL REFERENCES task_artifacts(artifact_id) ON DELETE RESTRICT,
  target_id TEXT NOT NULL REFERENCES task_storage_targets(target_id) ON DELETE RESTRICT,
  location_ref TEXT NOT NULL,
  sha256 TEXT,
  size_bytes INTEGER CHECK (size_bytes IS NULL OR size_bytes >= 0),
  format TEXT NOT NULL,
  tracking_state TEXT NOT NULL CHECK (tracking_state IN (
    'tracked', 'ignored', 'untracked_unignored', 'absent'
  )),
  recorded_by TEXT NOT NULL,
  recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (instr(location_ref, char(10)) = 0),
  CHECK (sha256 IS NULL OR (length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*')),
  UNIQUE (artifact_id, target_id, location_ref)
);

CREATE TABLE task_validations (
  validation_id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  artifact_id TEXT NOT NULL REFERENCES task_artifacts(artifact_id) ON DELETE RESTRICT,
  inventory_id TEXT NOT NULL REFERENCES task_inventory_records(inventory_id) ON DELETE RESTRICT,
  validation_item_ref TEXT NOT NULL,
  storage_condition_ref TEXT,
  mode TEXT NOT NULL CHECK (mode IN ('automated', 'manual')),
  result TEXT NOT NULL CHECK (result IN ('pass', 'fail', 'unknown', 'partial', 'missing', 'waived')),
  evidence_ref TEXT NOT NULL,
  validated_by TEXT NOT NULL,
  validated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (instr(evidence_ref, char(10)) = 0),
  UNIQUE (task_id, artifact_id, inventory_id, validation_item_ref)
);

CREATE TABLE task_deliverables (
  deliverable_id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE RESTRICT,
  artifact_id TEXT NOT NULL REFERENCES task_artifacts(artifact_id) ON DELETE RESTRICT,
  validation_id INTEGER NOT NULL REFERENCES task_validations(validation_id) ON DELETE RESTRICT,
  version_ref TEXT NOT NULL,
  release_candidate_ref TEXT,
  release_ref TEXT,
  status TEXT NOT NULL CHECK (status IN ('candidate', 'ready', 'rejected')),
  marked_by TEXT NOT NULL,
  marked_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK (instr(version_ref, char(10)) = 0),
  CHECK (release_candidate_ref IS NULL OR instr(release_candidate_ref, char(10)) = 0),
  CHECK (release_ref IS NULL OR instr(release_ref, char(10)) = 0),
  UNIQUE (task_id, artifact_id, version_ref)
);

-- Transition seed (plan §4.3).  Every non-terminal status has failed and
-- quarantined rows; non-deliverable close rows omit deliverable_ready.
INSERT INTO allowed_status_transitions(from_status, to_status, requires_facade_check) VALUES
('proposed', 'planned', 'plan refs exist'),
('planned', 'claimed', 'active claim absent'),
('claimed', 'in_progress', 'claim holder only'),
('in_progress', 'awaiting_evaluation', 'artifact refs exist'),
('awaiting_evaluation', 'accepted', 'all required acceptance refs pass/waived'),
('accepted', 'shipping_ready', 'storage targets resolved'),
('shipping_ready', 'shipped', 'mark_shipped: storage pass + inventory refs exist'),
('shipped', 'inventoried', 'inventory records exist'),
('inventoried', 'validating', 'inventory records exist'),
('validating', 'validated', 'all required validation+storage refs pass/waived'),
('validated', 'deliverable_ready', 'validation pass and eligible artifact'),
('deliverable_ready', 'closed', 'summary exists, outcome=deliverable'),
('proposed', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('planned', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('claimed', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('in_progress', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('awaiting_evaluation', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('accepted', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('shipping_ready', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('shipped', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('inventoried', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('validating', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('validated', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('proposed', 'failed', 'reason required'),
('planned', 'failed', 'reason required'),
('claimed', 'failed', 'reason required'),
('in_progress', 'failed', 'reason required'),
('awaiting_evaluation', 'failed', 'reason required'),
('accepted', 'failed', 'reason required'),
('shipping_ready', 'failed', 'reason required'),
('shipped', 'failed', 'reason required'),
('inventoried', 'failed', 'reason required'),
('validating', 'failed', 'reason required'),
('validated', 'failed', 'reason required'),
('deliverable_ready', 'failed', 'reason required'),
('proposed', 'quarantined', 'reason required'),
('planned', 'quarantined', 'reason required'),
('claimed', 'quarantined', 'reason required'),
('in_progress', 'quarantined', 'reason required'),
('awaiting_evaluation', 'quarantined', 'reason required'),
('accepted', 'quarantined', 'reason required'),
('shipping_ready', 'quarantined', 'reason required'),
('shipped', 'quarantined', 'reason required'),
('inventoried', 'quarantined', 'reason required'),
('validating', 'quarantined', 'reason required'),
('validated', 'quarantined', 'reason required'),
('deliverable_ready', 'quarantined', 'reason required');
