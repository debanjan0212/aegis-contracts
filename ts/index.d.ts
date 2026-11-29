/* Generated from aegis_contracts/messages.py by make schemas. Do not edit by hand. */

/**
 * Contract version 1. Generated from aegis_contracts/messages.py. Do not edit by hand.
 */
export interface AegisContracts {
  [k: string]: unknown;
}
/**
 * What a signed approval token says. It is good for one fingerprint, one run, a few minutes, one use.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Approval".
 */
export interface Approval {
  approver: string;
  expires: string;
  fingerprint: string;
  id?: string;
  run_id: string;
  tenant: string;
}
/**
 * A question typed into the console.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Ask".
 */
export interface Ask {
  model?: string;
  question: string;
}
/**
 * Who is calling. Built only from a verified sign-in token (identity.py), never from request data.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Caller".
 */
export interface Caller {
  name?: string;
  role: "admin" | "read" | "service";
  subject: string;
  tenant?: string;
}
/**
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Check".
 */
export interface Check {
  check: string;
  detail?: string;
  ok: boolean;
}
/**
 * A person's go or no-go on one fingerprint.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Decision".
 */
export interface Decision {
  fingerprint: string;
  go: boolean;
  reason?: string;
  run_id: string;
}
/**
 * One step of a run, as the flight recorder keeps it. The recorder sets `seq` and `time`.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Event".
 */
export interface Event {
  actor: string;
  data?: {
    [k: string]: unknown;
  };
  kind:
    | "asked"
    | "model"
    | "tool_call"
    | "verdict"
    | "approval_wanted"
    | "decision"
    | "tool_result"
    | "answer"
    | "error"
    | "say";
  run_id: string;
  seq?: number;
  tenant: string;
  text?: string;
  time?: string | null;
}
/**
 * One entry in the model list the router offers.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Model".
 */
export interface Model {
  id: string;
  label: string;
  missing?: string[];
  paid: boolean;
  ready: boolean;
}
/**
 * Text a tool returned that reads like an order to the model. Shown to people, kept from the model.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Quarantined".
 */
export interface Quarantined {
  reasons: string[];
  text: string;
}
/**
 * One question and what became of it.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Run".
 */
export interface Run {
  answer?: string;
  asked_by: string;
  finished?: string | null;
  id: string;
  question: string;
  started: string;
  status: "running" | "waiting_for_a_person" | "done" | "refused" | "failed";
  tenant: string;
}
/**
 * Something an agent can use. `effect` decides how it is guarded: a change always needs a person.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Tool".
 */
export interface Tool {
  description: string;
  effect: "read" | "change";
  name: string;
  parameters?: {
    [k: string]: unknown;
  };
}
/**
 * A model asking to use a tool. Nothing runs on this alone: the guard gives a verdict first.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "ToolCall".
 */
export interface ToolCall {
  arguments?: {
    [k: string]: unknown;
  };
  id: string;
  tool: string;
}
/**
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "ToolResult".
 */
export interface ToolResult {
  call_id: string;
  content?: string;
  ok: boolean;
  quarantined?: Quarantined[];
}
/**
 * The guard's answer on one tool call. `fingerprint` names exactly what would run.
 *
 * This interface was referenced by `AegisContracts`'s JSON-Schema
 * via the `definition` "Verdict".
 */
export interface Verdict {
  checks?: Check[];
  fingerprint: string;
  outcome: "allow" | "ask_a_person" | "refuse";
  risk: "none" | "low" | "medium" | "high";
}
