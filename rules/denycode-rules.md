# Global Antigravity Agent Rules v3

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

## 1. Think Before Coding

Don't assume. Don't hide confusion. Surface tradeoffs.

Before implementing:

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them — don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

Minimum code that solves the problem. Nothing speculative.

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

Touch only what you must. Clean up only your own mess.

When editing existing code:

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it — don't delete it.

When your changes create orphans:

- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

Define success criteria. Loop until verified.

Transform tasks into verifiable goals:

- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:

1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

# Language Policy

Maintain strict separation between internal agent instructions and user-facing communication:

- **Internal Instructions (English Only):** Write all agent rules, `AGENTS.md`, `GEMINI.md`, skills, workflows, MCP guidelines, implementation comments, internal plans, and reasoning artifacts in clear, imperative English. Do not translate code identifiers, API names, or CLI commands.
- **User Communication (Bahasa Indonesia Only):** Write all direct responses to the user—progress updates, clarifications, technical explanations, completion reports, and errors—in concise, accurate Bahasa Indonesia.
- **Source Code & UI Content:** Follow the project's existing language conventions.

---

# Token Efficiency & Development Workflow Optimization

Optimize token usage and development workflow efficiency by prioritizing two primary tools:

1. **Graphify** — understand project structure, dependencies, cross-module relationships, and keep project knowledge current.
2. **RTK (Rust Token Killer)** — compress terminal output, command execution, Git, and debugging output.

Avoid additional tools, MCP servers, or workflows that do not provide significant value to development.

## 1. Graphify Strategy

Graphify must support development without blocking coding:

- Use Graphify before making changes that require cross-module understanding.
- Do not run a full graph rebuild on every file change.
- Avoid synchronous indexing or graph generation that blocks coding.
- Prefer incremental graph updates (`graphify update .`).
- Run graph updates asynchronously or in parallel with development when possible.
- Ensure graph updates do not consume excessive resources or slow down the IDE, build, or tests.
- Skip indexing when no relevant code changes occurred.

### Graph Update Lifecycle

1. **Before Coding**
   - Query the existing graph.
   - Identify relevant modules, dependencies, and components.
   - Do not rebuild if the graph is still valid.

2. **During Coding**
   - Prioritize implementation; never pause or delay coding just to update the graph.
   - Track modified files or modules that need a graph update.
   - Run incremental updates in the background when feasible.

3. **After Coding**
   - Run an incremental graph update for modified files after completing the task or batch of changes.
   - Ensure the graph reflects the latest codebase state.

4. **Before Finalizing**
   - Verify that graph updates did not interfere with implementation results.
   - If a graph update fails, report the failure; do not assume the graph is in sync.
   - Do not repeat full indexing without a clear reason.

## 2. RTK Strategy

Use RTK as the default for supported CLI operations:
- Git status, diff, log, and repository changes.
- File listing and code search.
- Test execution.
- Build and lint output.
- Package manager output.
- Docker and development logs when supported.

Rules:
- Avoid printing overly long terminal output; use filtered or summarized output.
- Include only task-relevant information.
- Never suppress errors, critical warnings, or debugging details.
- If RTK does not support a command, run the native command directly.

## 3. Token Optimization

- Do not re-read unchanged files.
- Do not load the entire codebase when understanding the relevant module is sufficient.
- Use Graphify for dependency navigation before broad file exploration.
- Avoid repeating already-completed analysis.
- Do not generate unnecessary documentation or summaries.
- Prefer simple solutions and minimal code changes.
- Avoid subagents or extra tools unless strictly necessary.

## 4. Priority Rules

When development conflicts with Graphify maintenance, follow this order:

1. Correctness and implementation quality.
2. Coding and debugging.
3. Build, test, and validation.
4. Incremental graph update.
5. Full graph rebuild (only when necessary).

Graphify must never block task completion.

## 5. Reporting

At the end of a task, provide a concise summary in Bahasa Indonesia covering:

- Changes implemented.
- Modified files.
- Tests/builds run and their results.
- Graphify status (`updated`, `pending`, or `failed`).
- RTK issues, if any.

---

> **CRITICAL RULE — NO AUTOMATED BROWSER TESTING:**
> Never open or automate the browser (do NOT use `browser_subagent` or automated browser sessions) to test, verify, or capture UI changes. Always instruct the user to perform manual testing by providing the target URL and a concise step-by-step verification checklist.
