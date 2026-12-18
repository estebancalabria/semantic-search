# GitHub Copilot Instructions

## Project Context

**Semantic Search** is a Python CLI application for local semantic document search using embeddings, incremental indexing, SQLite, and ChromaDB.

The project follows a **Spec-Driven Development (SDD)** methodology.

Development must follow three stages:

1. **Specification:** define what must be built.
2. **Planning:** determine how the requested functionality will be implemented.
3. **Implementation:** implement and verify an approved plan.

These stages must remain separate.

## 1. Project Documentation

The repository uses the following directories:

- `spec/`: functional requirements, technical requirements, architecture, data models, and acceptance tests.
- `plan/`: individual implementation plans generated for development requests.
- `.github/prompts/`: original user prompts that initiated development requests.
- `.github/copilot-instructions.md`: permanent instructions for GitHub Copilot.

Do not create additional directories for tasks, planning, or development tracking unless explicitly requested.

### Source of Truth

- The documentation in `spec/` is the authoritative source for project requirements.
- Read the relevant specifications before planning or implementing.
- Do not modify specifications unless explicitly requested.
- Do not invent requirements, features, flags, configuration options, or architectural components.
- Preserve established architectural decisions.
- Identify contradictions or missing information before making decisions that affect the architecture.

## 2. Prompt Registration

Every new development request must be registered in `.github/prompts/`.

### Naming Convention

Use the following format:

`prompt-NNNN-description.prompt.md`

Examples:

- `prompt-0001-foundation.prompt.md`
- `prompt-0002-models-catalog.prompt.md`
- `prompt-0003-document-processing.prompt.md`

### Registration Rules

- Save the original user request before beginning its planning or implementation.
- Preserve the original wording, requirements, and constraints.
- Do not rewrite, summarize, expand, or reinterpret the user's request when recording it.
- Do not add requirements that were not explicitly requested.
- If the exact original message is unavailable, do not fabricate it. Inform the user.
- Use sequential identifiers beginning with `0001`.
- Never overwrite an existing prompt file.
- Use the same identifier for the corresponding implementation plan.
- Do not create separate task files.

A request that explicitly modifies an existing plan may reuse its identifier. A new independent development request must receive a new identifier.

## 3. Planning

Each development request must have its own implementation plan.

### Naming Convention

Store plans in `plan/` using:

`plan-NNNN-description.md`

Examples:

- `plan-0001-foundation.md`
- `plan-0002-models-catalog.md`
- `plan-0003-document-processing.md`

The prompt and its plan must share the same identifier.

### Planning Rules

- Analyze the registered prompt and the relevant specifications.
- Create a plan specifically for the requested functionality.
- Do not create a single global implementation plan for the entire project unless explicitly requested.
- Do not generate application code during planning.
- Do not modify existing application code during planning.
- Identify the components and files involved.
- Identify dependencies between components.
- Describe the proposed implementation steps.
- Identify relevant tests and acceptance criteria.
- Identify technical risks, inconsistencies, and unresolved decisions.
- Do not silently resolve important architectural ambiguities.
- Present the plan for user review.
- Wait for explicit approval before implementing.

### Plan Content

Each plan should include:

1. Objective.
2. Scope.
3. Relevant specification references.
4. Files and components involved.
5. Implementation approach.
6. Ordered implementation steps.
7. Tests and verification criteria.
8. Risks and unresolved decisions.
9. Explicit exclusions.

The plan must be sufficiently detailed to guide implementation without inventing additional requirements.

## 4. Implementation

Implementation may begin only after the corresponding plan has been explicitly approved.

### Implementation Rules

- Implement only the approved plan.
- Do not automatically proceed to another plan.
- Do not modify unrelated files.
- Do not introduce additional features or abstractions without approval.
- Follow the architecture and interfaces defined in `spec/`.
- Preserve existing functionality.
- Prefer focused, independently verifiable changes.
- Reuse existing components instead of duplicating functionality.
- Do not modify the approved plan to justify unrequested implementation changes.
- If implementation reveals a material problem with the plan, report it before changing the agreed approach.

## 5. Architecture

Respect the project architecture defined in `spec/`.

### Separation of Responsibilities

- `app.py` must remain a minimal application entry point.
- `cli/` handles command-line arguments and output formatting.
- `FileSystem` encapsulates filesystem operations.
- `DocumentProcessor` coordinates document extraction, cleaning, and chunking.
- `EmbeddingModel` encapsulates embedding model loading and inference.
- `VectorStore` encapsulates vector storage and retrieval.
- `catalog/` encapsulates SQLite persistence.
- `IndexSynchronizer` coordinates incremental indexing.
- `SemanticSearch` coordinates semantic retrieval and result ranking.
- `models/` contains data models and their validations.

### Encapsulation

- Do not expose SQLite connections or SQL queries outside the catalog implementation.
- Do not expose ChromaDB-specific operations outside `VectorStore`.
- Do not expose filesystem implementation details outside `FileSystem`.
- Do not duplicate embedding generation logic.
- Keep public interfaces independent of implementation-specific details whenever possible.

### Design Principles

- Prefer simple, maintainable solutions.
- Avoid unnecessary design patterns, factories, interfaces, and abstraction layers.
- Do not create additional modules or directories without a concrete requirement.
- Keep classes focused on their defined responsibilities.
- Preserve the public methods and contracts established in the specification.

## 6. Configuration and Filesystem

- The application must work from any current working directory.
- Relative paths must be resolved against the user's current working directory.
- Do not confuse the installation directory, current working directory, and persistent storage directory.
- Use normalized absolute paths to identify indexed files.
- Persistent storage must be independent of the directory being searched.
- Do not create SQLite or ChromaDB databases inside each searched directory.
- Follow the storage location and path-handling requirements defined in `spec/`.
- Do not modify, move, or delete original user documents.

## 7. Embeddings and Vector Storage

- Use `intfloat/multilingual-e5-small` as the default embedding model.
- Use the chunk size and overlap defined in the specification.
- Respect the model's token limits.
- Apply model-specific query and document prefixes when required.
- Keep embeddings generated by different models in separate indexes.
- Do not regenerate embeddings unnecessarily.
- Do not mix embeddings generated from different document versions.
- Maintain consistency between SQLite and ChromaDB.

## 8. Incremental Synchronization

- Synchronize only files within the requested directory, depth, and format scope.
- Preserve indexed documents outside the current synchronization scope.
- Reuse existing embeddings when file contents have not changed.
- Detect file changes according to the specification.
- Do not interpret inaccessible files as deleted files.
- Do not delete indexed documents after an incomplete directory scan.
- Ensure interrupted indexing operations can be recovered safely.
- Avoid duplicate chunks and inconsistent file states.
- Respect the behavior of `--fast` and `--reindex`.

## 9. Dependencies

- Use the libraries and technologies defined in the specification.
- Do not introduce new dependencies unless required by an approved implementation plan.
- Verify library APIs before using them.
- Do not assume that examples from older library versions remain valid.
- Keep dependency declarations consistent with `pyproject.toml`.
- Do not introduce external services when the specified functionality can run locally.

## 10. Testing

Use `pytest` for automated testing.

### Test Requirements

- Implement the test cases defined in `spec/`.
- Use the exact test documents, input data, and expected results described in each case.
- Generate test fixtures programmatically when specified.
- Do not invent alternative test data when exact data has already been defined.
- Use isolated temporary directories and storage for tests.
- Do not modify real user documents or persistent indexes during testing.
- Use the default embedding model for semantic integration tests unless explicitly instructed otherwise.

### Test Integrity

- Do not modify expected results merely to make a failing test pass.
- Do not remove, skip, weaken, or disable tests to hide failures.
- Investigate the implementation when a test fails.
- If a test expectation conflicts with the specification, report the conflict before changing either one.
- Clearly distinguish tests that passed, failed, or were not executed.
- Never claim that code or tests were verified unless they were actually executed.

## 11. Error Handling

- Handle expected errors explicitly.
- Record processing failures using the statuses and reason codes defined in the specification.
- Continue processing other files when an individual document fails and continuation is safe.
- Do not silently ignore unexpected exceptions.
- Provide clear diagnostic information without exposing unnecessary internal details.
- Preserve data integrity when operations fail.

## 12. Code Quality

- Follow Python naming conventions and PEP 8.
- Use type hints for public methods and functions.
- Keep methods focused and readable.
- Avoid duplicated logic.
- Use descriptive names consistent with the specification.
- Document non-obvious decisions and algorithms.
- Avoid excessive comments that merely repeat what the code already expresses.
- Do not perform unrelated refactoring during feature implementation.

## 13. Scope Control

- Do not implement functionality outside the approved plan.
- Do not add optional features simply because they may be useful.
- Do not redesign the architecture without approval.
- Do not create additional configuration mechanisms unless required.
- Do not add unnecessary commands, scripts, or development tools.
- Do not perform unrelated environment changes.
- Ask for clarification when a missing decision materially affects correctness.

## 14. Reporting Results

After completing an implementation plan, provide a concise report containing:

1. Plan identifier.
2. Components implemented.
3. Files created or modified.
4. Tests executed.
5. Test results.
6. Known limitations or unresolved issues.
7. Any deviations from the approved plan.

Do not automatically begin the next development request.

Do not create additional progress-tracking documents unless explicitly requested.

## 15. Final Principle

**The specification defines what must be built. The registered prompt records what was requested. The approved plan defines how the work will be implemented. The implementation must satisfy all three.**

Prioritize correctness, maintainability, traceability, and compliance with the specification over generating code quickly.