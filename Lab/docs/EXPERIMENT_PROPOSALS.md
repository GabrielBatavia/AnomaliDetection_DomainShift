# Experiment proposals

Experiments distinguishes immutable imported evidence from editable workspace proposals. Stable IDs use EXP/AUDIT followed by 3–6 digits. LABTEST IDs are reserved for explicit software fixtures. Existing source IDs cannot be replaced by a proposal; EXP004 remains an unauthorized source record.

Create experiment proposal opens a form for title, description, objective, research question, hypotheses, JSON configuration, dataset/model references, evaluation protocol, evidence references, limitations and interpretation. The API is `/api/experiment-proposals`. Updates require expected_revision; stale changes return 409 and leave the editor's draft available. Revision history stores contributor, content, state, timestamp and reason.

An edited protocol returns to proposed. Only proposed/awaiting_approval protocols are editable. After authorization the protocol is frozen; a changed protocol requires a new proposal and approval.

Record lifecycle status is a human-owner metadata operation. States are proposed, awaiting_approval, authorized, running, interrupted, failed, execution_completed, awaiting_verification, verified_with_limitations, reviewed and archived. Transitions are constrained by the API. An approved research decision must name the exact experiment ID in affected_records before authorization. A superseded authorization cannot record a transition back to running. Completion and review require explicit evidence references and notes.

Lab never executes the protocol, grants operating-system permission, starts a process or infers verification from an exit code. Running/completed states are explicitly human-reported. An agent can propose or edit an unapproved protocol; its token cannot perform lifecycle transitions or approve decisions. Original results, reviewer verdicts and imported experiment records remain unchanged.
