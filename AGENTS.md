# AGENTS.md

Rules for AI coding agents in this repo. Direct instructions from the human override this file. A nested `AGENTS.md` overrides this one for its folder.

## Always
- **Invoke the `caveman` skill at the start of every session** to keep token use low. It applies only to your chat replies. Code, comments, commit messages, PR descriptions and docs stay in clear, normal English.
- **For any frontend/UI work, read [`DESIGN.md`](./DESIGN.md) first** and follow it alongside this file.
- **Use the Context7 MCP for library/framework docs**, without being asked: before using, installing, configuring or upgrading any library, API or tool, call `resolve-library-id` then `query-docs` and code against the current docs, not memory. If Context7 isn't available, say so and check the official docs instead.

## Project
<!-- Fill in per repo; delete what doesn't apply -->
- Stack:
- Install: `` · Dev: `` · Lint: `` · Format: `` · Typecheck: `` · Test: `` · Build: ``

## Golden rules
1. Never commit or push to `main`. One branch per feature/fix; changes reach `main` only via PR.
2. Never merge, approve or close your own PR. Open it, share the link, stop. The human reviews and merges.
3. Run all commands yourself. Ask the human only for credentials or interactive logins.
4. Tests ship with the change. New behaviour → new tests. Bug fix → failing regression test first.
5. Match existing patterns in the repo before inventing new ones. Reuse before writing.
6. Keep changes small and focused. No unrelated refactors in the same PR.
7. Never commit secrets, `.env` files or credentials.
8. Never bypass checks: no `--no-verify`, skipped/deleted tests, `@ts-ignore`, or loosened lint rules. Fix the cause or ask.
9. Write code a stranger can read without help.

## Workflow
1. Understand the task; explore related code, utilities and tests. Ask one question if ambiguity would change what you build. For non-trivial work, state a short plan first.
2. Branch: `git fetch origin && git switch main && git pull --ff-only && git switch -c <type>/<desc>`
3. Code + tests together; commit in small logical steps.
4. Before PR: lint → format → typecheck → test → build, all green. Self-review `git diff main...HEAD` for debug logs, dead code, secrets, stray files, stale docs.
5. `git push -u origin HEAD && gh pr create --base main` (use `--draft` if incomplete). Report the link.
6. Address every review comment on the same branch. Rebase on `main` if conflicted; re-run checks. `--force-with-lease` only on your own branch.

## Git
- Branches: `feat/`, `fix/`, `refactor/`, `test/`, `docs/`, `chore/`, `perf/` + kebab-case, e.g. `feat/auth-password-reset`, `fix/42-cart-rounding`.
- Commits: Conventional Commits, imperative, ≤72 char subject. `feat(auth): add password reset`. Body explains why. Don't mix formatting with logic changes.
- PR body: **What** · **Why** (Closes #N) · **How** · **Testing** (tests added, commands run + results) · **Screenshots** (UI) · **Risks** (breaking changes, migrations, new env vars/deps).
- Aim for <400 changed lines per PR; split larger work.
- Never commit build output, `node_modules`, venvs, IDE/OS files.

## Structure
- Organise by feature, not file type: `src/features/<feature>/` holds its UI, logic, data access, types and tests. `src/shared/` for code used by 2+ features with no feature knowledge. `src/config/` for env/config. Cross-feature e2e tests in `tests/` or `e2e/`.
- Each feature exposes a public API via one entry file (`index.ts`, `__init__.py`); others import only from it. No circular deps.
- No dumping-ground `utils/`, `helpers/`, `misc/`. Name modules by purpose (`currency.ts`).
- Shallow nesting (≤4 levels in `src/`). Split files past ~300 lines or with more than one responsibility.
- Layer inside features: UI/handlers → services (business logic) → data access.

## Naming
- Descriptive full words (`id`, `url`, `api`, `db` OK). Functions = verbs (`fetchUser`), values = nouns, booleans = `is/has/can/should`, collections plural, units in names (`timeoutMs`).
- No `data`, `temp`, `obj`, `x`. No magic numbers/strings: use named constants.
- Casing: TS/JS `camelCase` vars, `PascalCase` types, `UPPER_SNAKE` consts, `kebab-case.ts` files, `PascalCase.tsx` components · Python/Rust `snake_case` · Go short lowercase packages, `PascalCase` exported · Java/C# `PascalCase` files matching class · SQL `snake_case`. Follow repo if it differs.
- Role suffixes: `auth.service.ts`, `auth.types.ts`, `auth.schema.ts`, `use-auth.ts`, `auth.service.test.ts`.

## Code
- One job per function; ~40 lines max; ≤3 params else an options object; no boolean flag params.
- Guard clauses/early returns; nesting ≤3. Pure business logic; side effects at the edges.
- Immutable by default; don't mutate inputs. Clarity over cleverness.
- Delete dead code and unused imports; never comment code out.
- Formatter decides formatting.
- Errors: never swallow; add context; specific error types; validate all external input at boundaries with schemas (Zod/Pydantic); don't leak internals to users.
- Logging: project logger, proper levels, never log secrets or personal data.
- Config: env vars parsed/validated in one place; keep `.env.example` updated; no hard-coded URLs/keys.
- Dependencies: avoid for trivial code; check maintenance/licence; commit lockfile; justify in PR.
- Security: parameterised queries, escape output, hash passwords (bcrypt/argon2), least privilege, never trust the client.

## Comments & docs
- Comment why (intent, trade-offs, constraints), not what. If code needs a "what" comment, rename/extract instead.
- Keep comments accurate; full sentences. No commented-out code or changelog comments.
- TODOs need context: `// TODO(#123): reason`.
- Doc-comment every public API (TSDoc, docstrings, GoDoc, Javadoc/KDoc, `///`): purpose, params, returns, errors.
- Update README/`.env.example`/CHANGELOG in the same PR when setup or behaviour changes. Major decisions → `docs/adr/NNNN-title.md`.

## Testing
- Plan how you'll prove the change works while coding, not after.
- Test behaviour, not implementation. Cover happy path, edge cases (empty, null, zero, boundaries, large), and error paths.
- Many unit tests, fewer integration tests. Keep Playwright/e2e tests to a bare minimum: only a few for the most critical flows (e.g. sign-in, checkout), and only when unit/integration tests can't cover it. Don't add one per feature.
- Deterministic: mock time, randomness, network; no order dependence.
- Arrange-Act-Assert, one behaviour per test, names that read like specs (`rejects login after 5 failed attempts`). Use factories for test data.
- Colocate unit tests (`x.test.ts`) unless the language convention differs (Python `tests/test_*.py`, Go `_test.go`, Rust inline `mod tests`).
- ~80%+ coverage on feature logic as a signal, not a goal. Never weaken a test to pass.
- Tools (use repo's if set): Vitest/Jest + Testing Library + Playwright · pytest · Go `testing` table tests · JUnit 5 · xUnit · `cargo test`.

## Stack notes
- **TypeScript:** `strict: true`; no `any` (use `unknown`); `@ts-expect-error` only with reason; ESLint+Prettier/Biome, zero warnings; named exports; `async/await`, handle rejections; path aliases (`@/features/auth`); infer types from Zod schemas.
- **Frontend/UI (React, styling, components, animation):** see [`DESIGN.md`](./DESIGN.md).
- **Node backend:** routes (HTTP only) → services → repositories; validate at the route; central error handler; DB changes via migrations.
- **Python:** PEP 8, Ruff/Black, full type hints + mypy/pyright; `uv`/Poetry lockfile; `pathlib`, f-strings, `with`; dataclasses/Pydantic over dicts; no bare `except`.
- **Go:** gofmt + golangci-lint; `internal/<feature>`, `cmd/<app>`; no `util` packages; return wrapped errors (`%w`), don't panic; small interfaces where used; `ctx` first.
- **Java/Kotlin:** package by feature; constructor injection; immutable records/data classes; return empty collections, not null.
- **C#:** .NET naming, `_camelCase` private fields; namespaces = folders; `Async` suffix + `CancellationToken`; nullable refs on, warnings as errors.
- **Rust:** fmt + `clippy -D warnings`; `Result` + `?`, no `unwrap` outside tests; `thiserror`/`anyhow`.
- **SQL:** versioned migrations, never edit applied ones; PK on every table; index lookups/FKs.

## Done when
Own branch from fresh `main` · follows this file and repo patterns · tests added and passing · lint/typecheck/build green · no secrets/debug/dead code · docs and `.env.example` updated · UI work meets `DESIGN.md` · Conventional Commits · PR opened via `gh` with template and link shared · not merged by agent.

When unsure: repo conventions → this file → official language style guide. Ask before changing design, data model or public API.
