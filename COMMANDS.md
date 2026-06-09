# Commands Cheatsheet

Every command you need for fin-agent, grouped by task. Most have a `make` shortcut
(left column) — run `make help` to list them. Run from the **repo root** unless noted.

> Convention: `make` targets wrap the longer commands shown beside them. Prefer the
> `make` shortcut; the raw command is given so you understand what it does.

---

## 0. One-time prerequisites

| Tool | Install |
|---|---|
| Docker + Compose | https://docs.docker.com/get-docker/ |
| uv (Python) | `curl -LsSf https://astral.sh/uv/install.sh \| sh`  (or `pipx install uv`) |
| pnpm (Phase 1+) | `corepack enable && corepack prepare pnpm@latest --activate` |

---

## 1. First-time setup

```bash
git clone <your-repo-url> fin-agent && cd fin-agent
cp .env.example .env                 # then edit secrets if needed
make bootstrap                       # git submodule update --init --depth 1 external/langgraph
make install                         # uv --project apps/api sync --extra dev
```

Raw equivalents:

```bash
git submodule update --init --depth 1 external/langgraph
uv --project apps/api sync --extra dev
```

---

## 2. Run the stack (Docker)

| make | Raw command | Does |
|---|---|---|
| `make up` | `docker compose up -d --build` | Start db + redis + api (background) |
| `make down` | `docker compose down` | Stop services (keep data) |
| `make logs` | `docker compose logs -f` | Tail logs |
| `make ps` | `docker compose ps` | List services |
| `make clean` | `docker compose down -v` | Stop + delete the db volume |

After `make up`, the API is at **http://localhost:8000** (`/docs` for Swagger UI).

---

## 3. Database & migrations

| make | Raw command | Does |
|---|---|---|
| `make migrate` | `docker compose run --rm api alembic upgrade head` | Apply all migrations |
| `make makemigration m="..."` | `uv --project apps/api run alembic -c apps/api/alembic.ini revision --autogenerate -m "..."` | Generate a migration from model changes |
| `make db-shell` | `docker compose exec db psql -U finagent -d finagent` | Open psql |

Other useful alembic commands (run inside `apps/api`, or prefix with `uv run`):

```bash
alembic downgrade -1        # roll back one migration
alembic history             # list revisions
alembic current             # show applied revision
```

---

## 4. Seed synthetic data

```bash
make seed     # docker compose run --rm api python -m finagent.seed --reset
```

Creates the demo user `demo@finagent.local` with ~3 months of synthetic
transactions (incl. a dining spike and a suspicious charge). Log in via
`POST /auth/login` with that email to get a token.

---

## 5. Local API (without Docker for the app)

Run Postgres/Redis in Docker but the API on your host (fast reload):

```bash
make up                 # ensure db + redis are running (api too; ignore it)
# point the API at localhost instead of the "db" host:
FINAGENT_DATABASE_URL=postgresql+psycopg://finagent:finagent@localhost:5432/finagent \
  make dev              # uv --project apps/api run uvicorn finagent.main:app --reload
```

---

## 6. Lint, format, test (ruff replaces black + isort + flake8 + pylint)

| make | Raw command | Does |
|---|---|---|
| `make fmt` | `uv run ruff format apps/api && uv run ruff check --fix apps/api` | Format + autofix |
| `make lint` | `uv run ruff check apps/api` | Lint only |
| `make fmt-check` | `ruff format --check` + `ruff check` | CI-safe verification |
| `make test` | `uv --project apps/api run pytest` | Run tests |
| `make check` | fmt-check + test | Full local gate before committing |

Ruff config lives in `apps/api/pyproject.toml` (`[tool.ruff]`): `I`=isort,
`E/W/F/B`=flake8 family, `PL`=pylint, `UP`=pyupgrade, `N`=naming, plus `ruff format`
for black-style formatting.

---

## 7. OSS contribution workflow (langgraph from source)

langgraph lives at `external/langgraph` (a git submodule) and is installed
**editable**, so your edits take effect immediately in the venv.

```bash
cd external/langgraph
git remote add upstream https://github.com/langchain-ai/langgraph.git   # one time
git fetch --unshallow                      # get full history for real PR work
git checkout -b my-fix                     # branch for your change
# ... edit, then from repo root: make test ...
git push <your-fork> my-fix                # open a PR upstream
```

Also build **langchain** from source (large monorepo, optional):

```bash
scripts/bootstrap.sh --langchain
# then uncomment the langchain-core mapping in apps/api/pyproject.toml [tool.uv.sources]
make install
```

Verify you're running the source build:

```bash
uv --project apps/api run python -c "import langgraph, pathlib; print(pathlib.Path(langgraph.__file__).resolve())"
# should print a path under external/langgraph/...
```

---

## 8. uv essentials

```bash
uv --project apps/api add <pkg>            # add a runtime dependency
uv --project apps/api add --dev <pkg>      # add a dev dependency
uv --project apps/api sync --extra dev     # install/refresh (uses submodule sources)
uv --project apps/api lock                 # update the lockfile
uv --project apps/api sync --no-sources    # install from PyPI (ignore submodule sources)
```

---

## 9. Troubleshooting

| Symptom | Fix |
|---|---|
| `uv sync` fails: path `external/langgraph/...` not found | Run `make bootstrap` first (submodule not initialized). |
| Docker build can't find `external/langgraph` | Expected — the image uses `uv sync --no-sources` (PyPI). Nothing to do. |
| `psycopg` connection refused | `make up` and wait for `db` healthcheck; check `FINAGENT_DATABASE_URL` host (`db` in Docker, `localhost` on host). |
| `/auth/login` returns 401 | Run `make seed`, then log in as `demo@finagent.local`. |
| Want a clean slate | `make clean && make up && make migrate && make seed`. |
