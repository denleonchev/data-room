# Data Room

Virtual data room MVP — securely store, organize, and share documents for due
diligence. Full-stack app: NestJS + Postgres/Prisma backend, being ported to
FastAPI route by route, React frontend.

## Live demo

- Frontend: https://data.bonadev.xyz
- Backend API: https://api.data.bonadev.xyz — health check:
  [`/health`](https://api.data.bonadev.xyz/health)
- Python API (10 of 21 routes): https://api-py.data.bonadev.xyz —
  [`/health`](https://api-py.data.bonadev.xyz/health)

## Architecture

Full diagram + rationale in [docs/architecture.md](docs/architecture.md).

```mermaid
flowchart TB
    SPA["React SPA<br/>data.bonadev.xyz<br/>(Vercel)"]
    API["NestJS API<br/>api.data.bonadev.xyz<br/>(AWS EC2)"]
    PG[("Postgres<br/>(Supabase)")]
    Storage[("Storage<br/>(Supabase, private)")]

    SPA -- "cookie session" --> API
    SPA -- "signed URL<br/>upload/download" --> Storage
    API -- "Prisma" --> PG
    API -- "issues signed URLs" --> Storage
```

File bytes go straight from the browser to Storage via signed URLs the API
issues — they never pass through the API itself.

## Tech stack

See [docs/architecture.md](docs/architecture.md) for full rationale.

- Frontend: React (Vite SPA), TypeScript, Tailwind, Shadcn — hosted on Vercel at
  `data.bonadev.xyz`
- Backend: NestJS — Docker behind Caddy on AWS EC2 at
  `api.data.bonadev.xyz`, called directly (no proxy); infra in Terraform
- Backend, in migration: FastAPI on Vercel Functions at
  `api-py.data.bonadev.xyz`, taking over from NestJS route by route
- Database: Postgres via Supabase
- File storage: Supabase Storage
- Auth: Better Auth (Google OAuth2 + email/password), httpOnly cross-subdomain
  cookie session (`.data.bonadev.xyz`)
- Package manager: pnpm
- Frontend data: TanStack Query + TanStack Table
- Monorepo: pnpm workspaces — `apps/web`, `apps/api`, `packages/shared`
- CI/CD: Vercel auto-deploys the web on push to `main`; a GitHub Actions
  workflow deploys the API to EC2; GitHub Actions runs
  typecheck/lint/tests as a required check on PRs

## Design decisions

Full rationale lives in [docs/architecture.md](docs/architecture.md). Summary:

- Frontend: Vite SPA, not Next (not the task's named stack) or TanStack Start
  (immature, and its main draw — same-origin auth — is already solved by
  cross-subdomain cookies on a shared root domain)
- Auth: Better Auth (not Passport), httpOnly cross-subdomain cookie session
  (frontend and backend call each other directly, no proxy), not a client-held
  JWT
- Supabase used for DB + Storage only, not Auth — auth is rolled by hand since the
  task names NestJS + Postgres + Prisma as the expected stack
- pnpm as package manager
- TanStack Table (headless) drives both list and grid views of files/folders from
  one shared sort/filter/pagination state; TanStack Query handles server state
- pnpm workspaces monorepo (no Turborepo/Nx): `apps/web`, `apps/api`,
  `packages/shared` for types/DTOs/zod schemas shared between frontend and backend
- API on one EC2 instance (Docker + Caddy), cheapest AWS option, in
  Supabase's region; deployed by a GH Actions workflow over OIDC and SSM,
  since EC2 has no git integration; the web stays on Vercel's native git integration
- File storage: private Supabase bucket, object key = `fileId`, client uploads
  directly to Storage via backend-issued signed URLs, authorization stays in
  Postgres (no Supabase Storage RLS policies)
- API being rewritten in Python (FastAPI on Vercel Functions, $0 hosting);
  both APIs run side by side, the frontend routes each endpoint
  to one of them, and contract tests run against both
- Data model: one `node` table for folders and files, a Data Room being a folder
  without a parent; deletion is permanent and cascades down the subtree

## Data model / ERD

```mermaid
erDiagram
    user ||--o{ node : owns
    node ||--o{ node : contains
    node ||--o{ share : "is shared by"

    user {
        text id PK
        text email UK
        text name
    }
    node {
        uuid id PK
        NodeType type "FOLDER | FILE"
        text name
        text ownerId FK
        uuid parentId FK "null on a Data Room"
        int size "files only"
        text mimeType "files only"
        FileStatus status "PENDING | READY, files only"
        timestamp createdAt
        timestamp updatedAt
    }
    share {
        uuid id PK
        uuid nodeId FK
        ShareMode mode "PUBLIC_LINK | RESTRICTED"
        ShareRole role "VIEWER"
        text token UK "public links only"
        text granteeEmail UK "nodeId+granteeEmail; restricted shares only"
        timestamp createdAt
        timestamp updatedAt
    }
```

A **Data Room is a folder without a parent** — one per user, enforced by a partial
unique index — so it needs no entity of its own, and sharing a room, a folder or a
file is one code path rather than three. Folders and files live in **one table**
discriminated by `type`, which lets the subtree walk behind counts, sizes, deletion
and access checks be written once. Names are unique within a folder and
case-sensitive; deleting a folder deletes its subtree for good, by cascade.

`share` ships with the tree but isn't read until the sharing slices. Both modes
have shipped: `PUBLIC_LINK` (anyone with the token) and `RESTRICTED` (one row per
invited email, resolved against the caller's session email at read time, no `User`
foreign key). `role` still only ever holds `VIEWER` — per-user roles (viewer/editor)
remain a declared extension point, see "How it scales" below. Rationale for each of
these: [docs/architecture.md](docs/architecture.md#data-model).

## Setup instructions

```bash
corepack enable
pnpm install

cp apps/api/.env.example apps/api/.env   # fill in DB/Supabase/auth values
cp apps/web/.env.example apps/web/.env

pnpm dev   # runs apps/api and apps/web together
```

`apps/api` needs a Postgres connection (`DATABASE_URL`/`DIRECT_URL`) before it can do
anything beyond `/health`. Apply the schema with
`pnpm --filter @data-room/api exec prisma migrate deploy`.

`pnpm test` runs the unit tests; they need no database.

### Python API (`apps/api-py`)

Needs [uv](https://docs.astral.sh/uv/); it installs Python 3.14 if missing.

```bash
cd apps/api-py
cp .env.example .env                      # fill in DB/Supabase/auth values
uv sync                                   # deps into .venv
uv run uvicorn app.main:app --reload      # http://localhost:8000/health

uv run ruff check . && uv run ruff format --check .
uv run pyright
uv run pytest
```

#### Migration status

NestJS and Python serve the same HTTP contract. One pytest suite,
[`apps/api-py/tests/contract`](apps/api-py/tests/contract), runs against either
backend, so a route moves only when the same tests pass on both.

| Domain        | Routes                                                                                                                                                                          | Nest | Python  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---- | ------- |
| Health and me | `GET /health`, `GET /me`                                                                                                                                                        | yes  | yes     |
| Nodes         | `GET /data-room`, `GET /nodes`, `GET /nodes/child-stats`, `GET /nodes/:id/breadcrumb`, `GET /nodes/:id/subtree-stats`, `POST /folders`, `PATCH /nodes/:id`, `DELETE /nodes/:id` | yes  | yes     |
| Files         | `POST /files/upload-url`, `POST /files/:id/complete`, `GET /files/:id/download-url`                                                                                             | yes  | planned |
| Shares        | `POST /shares`, `GET /shares`, `GET /shares/shared-with-me`, `DELETE /shares/:id`                                                                                               | yes  | planned |
| Public links  | `GET /s/:token`, `GET /s/:token/nodes`, `GET /s/:token/nodes/:id/breadcrumb`, `GET /s/:token/files/:id/download-url`                                                            | yes  | planned |

10 of 21 routes are on Python, not counting Better Auth's own `/api/auth/*`,
which stays on NestJS until last. Tests written before their route is ported are
marked `python_pending`.

#### Run the contract suite against either backend

From the repo root, after the setup above. The suite **truncates the database it
runs on**, so give it a throwaway one:

```bash
docker run -d --rm --name contract-db -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:17
until docker exec contract-db pg_isready -h localhost; do sleep 1; done

export DIRECT_URL=postgresql://postgres:postgres@localhost:5432/postgres
export TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/postgres
export BETTER_AUTH_SECRET=contract-tests-secret-at-least-32-chars
export CORS_ORIGIN=http://localhost:5173
export SUPABASE_URL=http://localhost:54399
export SUPABASE_SERVICE_ROLE_KEY=contract-tests
export SUPABASE_STORAGE_BUCKET=test-bucket

pnpm --filter @data-room/api exec prisma migrate deploy
```

NestJS on port 4000:

```bash
pnpm --filter @data-room/shared build && pnpm --filter @data-room/api build
PORT=4000 DATABASE_URL=$DIRECT_URL BETTER_AUTH_URL=http://localhost:4000 \
  node apps/api/dist/main &
until curl -sf http://localhost:4000/health; do sleep 1; done

(cd apps/api-py && BASE_URL=http://localhost:4000 uv run pytest tests/contract)
```

Python on port 8000:

```bash
(cd apps/api-py && DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/postgres \
  uv run uvicorn app.main:app --port 8000) &
until curl -sf http://localhost:8000/health; do sleep 1; done

(cd apps/api-py && BASE_URL=http://localhost:8000 uv run pytest tests/contract -m "not python_pending")
```

The values are the ones CI uses
([`ci.yml`](.github/workflows/ci.yml), job `contract`), except the ports. The API
and the tests have to agree on them:

- `BASE_URL` — the API under test
- `TEST_DATABASE_URL` — the same database as the API's `DATABASE_URL`; the tests
  seed it directly
- `BETTER_AUTH_SECRET` — must equal the secret of the API under test: the tests
  sign session cookies with it
- `SUPABASE_URL` — the tests start a Storage stub on this port, so any free one
  works
- `SUPABASE_STORAGE_BUCKET` — `test-bucket`, the only bucket the stub knows;
  `SUPABASE_SERVICE_ROLE_KEY` can be anything
- `DIRECT_URL` — read by `prisma migrate deploy` only

## How it scales

**Sharing already extends to per-user roles (viewer/editor) without remodeling.**
`share.role` sits on the same row as `mode` and `granteeEmail`, scoped to one
`(node, grantee)` pair — adding `EDITOR` is a new `ShareRole` enum value plus a
check in `AccessService`, not a new table or migration shape. `RESTRICTED` mode
already proves the row-per-grantee shape holds: extending it to carry write
permission is additive, the same way `RESTRICTED` was additive to `PUBLIC_LINK`.

**Item count is already a single indexed query, and total size is the same query.**
`subtreeStats` (`apps/api/src/nodes/node-tree.service.ts`) counts a folder's whole
subtree with one `groupBy` filtered on `path: { startsWith: subtreePrefix(node) }` —
an indexed prefix-range scan on the materialized `path` column (the `text_pattern_ops`
index from the S2 model), not a recursive walk. `Node.size` already exists on every
file row, so total size is the same query with `_sum: { size: true }` added next to
`_count: { _all: true }` — no new index, no extra round trip.

**At 100,000 files, listing needs a page size and a real cursor — everything else
already holds.** `listChildrenOf` currently returns a folder's children unpaginated,
sorted `[{ type: "asc" }, { name: "asc" }]`. `name` is already unique per folder
(`@@unique([parentId, name])`, S2), so `(type, name)` is a valid keyset cursor on its
own — pagination doesn't need `id` as a tiebreaker, just a `take` limit and a
`WHERE (type, name) > (cursor)`-style continuation on the same sort. The frontend
side is a `NodeTable` prop change, not a rewrite: it already renders off TanStack
Table, and TanStack Virtual slots into that same row model to cap rendered DOM nodes
regardless of page size. `subtreeStats` and the `path`-prefix indexes above are
already `O(subtree size)` via the index, not `O(Data Room size)`, so neither needs
anything new at this scale.

## AI usage note

Built with Claude Code throughout, not just for scaffolding:

- Architectural calls made by hand, AI implementing to spec — the materialized
  `path` for subtree reads and the Better Auth vs Passport trade-off (see
  `docs/architecture.md`) were reasoned through and decided first, then handed
  to Claude Code to implement, not proposed by it
- The task → roadmap slice breakdown (`docs/architecture.md`,
  `docs/roadmap.md`) planned with AI, decisions still made by hand
- Planning and implementing individual slice PRs
- Claude Code's first pass isn't trusted by default: [#52](https://github.com/denleonchev/data-room/pull/52)
  (a file-rooted share 404ing the children query right after creation) was its
  logic, not caught on the first pass — found by the manual E2E script below and
  fixed in the same PR
- Manual end-to-end verification for every PR: disposable Playwright/tsx scripts
  run against the real dev server and dev Supabase, cleaned up after. CI adds
  the contract suite against Postgres on both backends, but only for the routes
  already ported to Python — the rest still rely on the manual scripts
- Hand-written Prisma migrations where `prisma migrate dev` needed an
  interactive shell it didn't have, verified afterward against the real schema
- Documentation kept in sync with the code inside the same PRs, not as a
  separate pass at the end
- PR and issue formatting to the repo's own conventions (`CLAUDE.md`)
