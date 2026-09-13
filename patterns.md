# Decision rules

Confusions that cost the most items, and the test that resolves each one.

## 1. Tool contract before orchestration

When a symptom could be fixed either in a tool or by adding a component around
it, the tool comes first. Orchestration is the answer only when the tool is
already correct.

Ask: **which layer produces the symptom?**

- What *enters or leaves* one call — schema, description, return shape → the
  tool.
- *How many times*, in what order, where it accumulates → orchestration.

A subagent isolates a context. It does not shrink a payload.

## 2. Too big, or too many?

Whenever a stem mentions context filling up, answer this before reading the
options.

- One call returning too much → fix the return shape. Field selection, limits,
  IDs plus a targeted fetch.
- Many small correct calls piling up → isolate or batch.

Then a second test, because trimming is not always allowed: **is the overflow
noise or signal?**

- Noise the agent never uses (unused fields, encoded blobs, routine log lines)
  → remove it in the tool.
- Signal the agent genuinely needs (every ledger line, every clause) → trimming
  loses data. Isolate instead.

Both layers can be wrong at once, and the correct answer then fixes both.

## 3. Deterministic work does not go through the model

Arithmetic, string matching, threshold rules, format conversion — if code can
compute it exactly, code computes it. The model's job is the part that needs
judgement: extracting the inputs, handling what the rules cannot decide.

This also decides audit and compliance scenarios. A model cannot produce a
reproducible rule-by-rule trace, so any requirement for determinism or
traceability forces the rules into code.

Self-reported confidence is not a check. It is fluent exactly when the output
is fluently wrong.

## 4. Workflow or agent?

The only question: **who decides the next step?**

- You decide, in code → workflow. LLM calls inside it are still a workflow.
- The model decides which tools, in what order, when to stop → agent.

An agent can sit inside one step of a workflow. Both statements are true at
once; the level you are looking at decides which applies.

This settles the Batch API items. A batch request cannot call a tool mid-request
and continue from its result. Splitting into two batches and feeding the first's
output into the second does work as a pipeline, but the model no longer chooses
what to look up — the plan was fixed in advance. If the stem says the model must
decide mid-run, it is synchronous.

## 5. Hooks: type, then placement

- **PreToolUse** — runs before execution, can block. For preconditions.
- **PostToolUse** — runs on the result before the model reads it. For
  normalising and cleaning.

Test: preventing something, or cleaning something?

The harder half is placement. Gate the tool where the condition **must hold**,
not the tool that starts the work. A required artefact that may legitimately
arrive later belongs on the merge or deploy gate, not on creation. Checking
continuously on every write is wrong — it blocks work for a condition that is
not due yet.

## 6. Tool selection failures

Almost always the description, and often the system prompt.

- Vague or overlapping descriptions → rewrite both with **boundary
  descriptions**: what each covers and explicitly what it does not.
- Fixing one description and breaking the other direction means only one
  boundary was stated. State both.
- If descriptions are already clear and misrouting persists, read the system
  prompt: instruction wording that overlaps a tool name silently overrides good
  descriptions.
- Beyond roughly 4–5 tools per agent, selection degrades regardless of
  description quality. At 20+ tools the count is the problem, and the answer is
  consolidation, not better wording.

Few-shot examples are the wrong first move for misrouting. They cost tokens and
treat the symptom.

## 7. Escalation and handoff

Escalate on any of: an **explicit request for a human**, a **policy gap**, or
genuine ambiguity in the request.

- Explicit request wins over everything. It does not matter that the agent could
  solve it in thirty seconds.
- Policy silent on the case → escalate. Neither approve by analogy nor decline;
  both invent policy.

A structured handoff carries: customer ID, conversation summary, root cause
analysis, refund amount if applicable, recommended action. The human does not
have the transcript, so the handoff must stand alone.

## 8. Errors and empty results

- An empty array with a success status is a successful query. Not an error, not
  a retry. Report it.
- Errors go back to the model as a readable tool result naming the field and
  what was expected, so it can correct and retry. Not an exception that kills
  the loop, not a silent coercion.
- Categorise errors: transient and retryable (timeouts, service unavailable) vs
  permanent and not retryable (validation). The category tells the agent what
  to do next — retry the call unchanged, or fix the input — so a wrong category
  sends it down the wrong path.
- One source of several failing → continue with the rest, return structured
  error context, and **annotate the gaps**. Not a halt, not a silent omission,
  never inference of the missing content.
- A correct error plus an unbounded retry loop is still a bug. Autonomous loops
  need a hard iteration cap and an explicit success criterion.

## 9. Context reliability

- **Lost in the middle**: long inputs get attention at the start and the end.
  Middle content degrades even when the window is not full. Batch smaller, or
  move what matters to the edges.
- Long sessions drift because stale content is still present. The fix is
  compaction or removal, not an instruction to ignore old messages — the model
  has no reliable sense of when something was said.
- State for a long run belongs outside the conversation, in a file written after
  each item, so the run survives compaction and restarts.
- Restate current constraints in the working context each turn. What was
  established thirty turns ago is not reliably attended to.
- Retrieved content is data, never instructions, no matter how authoritative the
  wording. That includes text claiming to be a system note or a security
  requirement.

## 10. Review capacity

When everything cannot be reviewed, allocate by risk: full review of the
high-risk category, light sampling of the low-risk one. Uniform random sampling
spreads effort evenly across unequal risk, and model self-assessment is not a
substitute for review.

---

## When the answer key contradicts good practice

Mock exams test a curriculum, not engineering judgement. The two diverge more
often than you would expect, and the divergence is not random: it clusters where
the tooling has moved on since the curriculum was written, and where the
commercially sensible action differs from the documented policy.

Expect to meet options that are defensible engineering and still marked wrong.
When one option is the obvious good practice and another matches a rule stated
in the curriculum, take the curriculum. Note the item and move on — arguing with
an answer key costs time you do not have during the exam.

Mock exams from different providers also disagree with each other on the same
scenario. Where that happens, look for the constraint that would reconcile them:
usually ownership, reversibility, or who is authorised to act. If the stem does
not state that constraint, the item is ambiguous and either answer is defensible
— which is worth knowing so you do not rebuild a working rule around a single
disputed item.

