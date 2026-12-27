# Data Room

Requirements: docs/scope.md. Architecture decisions + rationale: docs/architecture.md.
Rules below take precedence.

## Stack (see docs/architecture.md for rationale)

- Domain: bonadev.xyz. Frontend: Vite SPA (not Next/TanStack Start), Vercel,
  `data.bonadev.xyz`. Backend: NestJS on AWS EC2 with Docker + Caddy
  (eu-west-1, Terraform in `infra/`), `api.data.bonadev.xyz` —
  frontend calls it directly, no proxy.
- Backend migration in progress: FastAPI in `apps/api-py` on Vercel Functions
  (`dub1`), `api-py.data.bonadev.xyz`, running beside NestJS and taking over
  route by route until cutover. Python: uv, SQLAlchemy 2.0 async + asyncpg,
  Pydantic v2, ruff, pyright, pytest; Prisma owns the schema until cutover.
- DB + file storage: Supabase (Postgres + Storage).
- Auth: Better Auth (not Passport), Google OAuth2 + email/password, httpOnly
  cross-subdomain cookie session (`.data.bonadev.xyz`, same-site not cross-site)
  — no JWT in localStorage/client state.
- Package manager: pnpm.
- Frontend data: TanStack Query (server state) + TanStack Table (headless,
  drives both list and grid view of files/folders).
- Monorepo: pnpm workspaces, no Turborepo/Nx. `apps/web`, `apps/api`,
  `packages/shared` (shared TS types/DTOs/zod schemas — validate once, use on
  both sides).
- CD: web via native Vercel git integration; API via its own GH Actions
  workflow (image → ECR, SSM Run Command on the instance, OIDC, env from
  SSM Parameter Store).
  CI (typecheck/lint/tests) is a required GitHub Actions check on PRs into
  `main`, even solo.
- File storage: private Supabase bucket, object key = `fileId` (not
  name/path), client uploads directly to Storage via backend-issued signed
  URLs (backend checks Postgres `Share` rows first), backend uses
  service_role key, no Supabase Storage RLS policies.

## Priorities

UX and edge cases > visual polish > code quality. Ship working slices end-to-end.
Don't build features not in docs/scope.md, even if they seem obviously useful.

## Docs

architecture.md is the single source of truth for architecture rationale.
CLAUDE.md's Stack list and README.md's Design decisions section only summarize
it with a link back — don't restate rationale there. When an architectural
decision changes, update architecture.md first, then check whether the Stack
list (here) or README summary needs a one-line edit to match.

## Conventions

- Never commit, push, or open a PR unless explicitly told to. Leave finished work
  in the working tree and say it's ready. Branches may be created freely.
- `apps/api-py` layers: one package per domain, router → service → repository,
  classes wired with `Depends`. Only repositories query the database; only
  routers know about HTTP and build DTOs; services raise domain errors.
- `apps/api-py` type names: database models are bare nouns (`Node`), everything
  crossing HTTP is `…Dto`, named as in `apps/api`: `NodeDto`, `list[NodeDto]`,
  `CreateFolderDto`, `ListNodesQueryDto`.
- Commits: feat|fix|refactor|chore|docs(scope): imperative
- Scopes: api, web, infra, auth, nodes, uploads, sharing
- Branches: type/short-description
- Issues: one per slice of docs/roadmap.md, titled `Slice N: short description`
  (`Slice 1: Auth`). Keep every section tight — these are size caps, not
  targets to fill. Body sections, in this order:
  - `## Slice` — one or two sentences: what works end-to-end once it's done.
  - `## Scope` — `In:` what the slice covers; `Out:` what it deliberately
    leaves. One line each, items comma-separated, not a sentence per item.
  - `## Acceptance` — checklist, including error/edge-case states; ticked off
    as the slice lands. One line per item.
  - `## Notes` — decisions worth recording, deferred work. Two sentences max.
- PRs: title in commit format, body always linking an issue with `Part of #N` —
  the slice it implements, or the slice it was done under for infra and process
  work. Never `Closes`: issues are closed by hand. Keep every section tight —
  these are size caps, not targets to fill. Sections, in this order:
  - `## What` — one or two sentences: what now works or changed, ending with the
    issue link.
  - `## Why` — only when the decision isn't obvious: why this way, not another.
    Three sentences max, one decision per sentence — if it needs more, it
    belongs in architecture.md, linked from here instead.
  - `## How to test` — manual steps, or "covered by tests". Four sentences max.
  - `## Notes` — what was deliberately left out, what's deferred. Two sentences
    max.
