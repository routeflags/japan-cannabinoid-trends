-- migration-requires: foreign-keys-off
-- Consolidate proposal/planning/claim into `open`; evaluation happens while
-- work remains `in_progress`. Preserve legacy records and their meaningful
-- status history while dropping transitions that now collapse to no-ops.

DROP TRIGGER task_events_append_only_update;
DROP TRIGGER task_events_append_only_delete;
DROP TRIGGER task_status_transition_guard;
DROP TRIGGER task_status_transition_apply;

DELETE FROM task_events
WHERE event_type = 'status_changed'
  AND CASE from_status
        WHEN 'proposed' THEN 'open'
        WHEN 'planned' THEN 'open'
        WHEN 'claimed' THEN 'open'
        WHEN 'awaiting_evaluation' THEN 'in_progress'
        ELSE from_status
      END
      = CASE to_status
          WHEN 'proposed' THEN 'open'
          WHEN 'planned' THEN 'open'
          WHEN 'claimed' THEN 'open'
          WHEN 'awaiting_evaluation' THEN 'in_progress'
          ELSE to_status
        END;

UPDATE task_events
SET from_status = CASE from_status
        WHEN 'proposed' THEN 'open'
        WHEN 'planned' THEN 'open'
        WHEN 'claimed' THEN 'open'
        WHEN 'awaiting_evaluation' THEN 'in_progress'
        ELSE from_status
    END,
    to_status = CASE to_status
        WHEN 'proposed' THEN 'open'
        WHEN 'planned' THEN 'open'
        WHEN 'claimed' THEN 'open'
        WHEN 'awaiting_evaluation' THEN 'in_progress'
        ELSE to_status
    END
WHERE event_type = 'status_changed';

CREATE TABLE tasks_v2 (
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
    'open', 'in_progress', 'accepted', 'shipping_ready', 'shipped',
    'inventoried', 'validating', 'validated', 'deliverable_ready',
    'closed', 'failed', 'quarantined'
  )),
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  terminal_at TEXT,
  CHECK (task_doc_path NOT LIKE '/%'),
  CHECK (instr(task_doc_path, char(10)) = 0),
  CHECK (task_doc_sha256 IS NULL OR (length(task_doc_sha256) = 64 AND task_doc_sha256 NOT GLOB '*[^0-9a-f]*')),
  CHECK ((current_status NOT IN ('closed','failed','quarantined')) OR terminal_at IS NOT NULL)
);

INSERT INTO tasks_v2 (
  task_id, task_doc_path, task_doc_sha256, work_type, contract_ref, study_ref,
  current_status, created_by, created_at, updated_at, terminal_at
)
SELECT
  task_id, task_doc_path, task_doc_sha256, work_type, contract_ref, study_ref,
  CASE current_status
    WHEN 'proposed' THEN 'open'
    WHEN 'planned' THEN 'open'
    WHEN 'claimed' THEN 'open'
    WHEN 'awaiting_evaluation' THEN 'in_progress'
    ELSE current_status
  END,
  created_by, created_at, updated_at, terminal_at
FROM tasks;

DROP TABLE tasks;
ALTER TABLE tasks_v2 RENAME TO tasks;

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

DELETE FROM allowed_status_transitions;
INSERT INTO allowed_status_transitions(from_status, to_status, requires_facade_check) VALUES
('open', 'in_progress', 'active claim holder only'),
('in_progress', 'accepted', 'all required acceptance refs pass/waived'),
('accepted', 'shipping_ready', 'storage targets resolved'),
('shipping_ready', 'shipped', 'mark_shipped: storage pass + inventory refs exist'),
('shipped', 'inventoried', 'inventory records exist'),
('inventoried', 'validating', 'inventory records exist'),
('validating', 'validated', 'all required validation+storage refs pass/waived'),
('validated', 'deliverable_ready', 'validation pass and eligible artifact'),
('deliverable_ready', 'closed', 'summary exists, outcome=deliverable'),
('open', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('in_progress', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('accepted', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('shipping_ready', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('shipped', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('inventoried', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('validating', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('validated', 'closed', 'outcome=non-deliverable, reason required, no deliverables'),
('open', 'failed', 'reason required'),
('in_progress', 'failed', 'reason required'),
('accepted', 'failed', 'reason required'),
('shipping_ready', 'failed', 'reason required'),
('shipped', 'failed', 'reason required'),
('inventoried', 'failed', 'reason required'),
('validating', 'failed', 'reason required'),
('validated', 'failed', 'reason required'),
('deliverable_ready', 'failed', 'reason required'),
('open', 'quarantined', 'reason required'),
('in_progress', 'quarantined', 'reason required'),
('accepted', 'quarantined', 'reason required'),
('shipping_ready', 'quarantined', 'reason required'),
('shipped', 'quarantined', 'reason required'),
('inventoried', 'quarantined', 'reason required'),
('validating', 'quarantined', 'reason required'),
('validated', 'quarantined', 'reason required'),
('deliverable_ready', 'quarantined', 'reason required');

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
