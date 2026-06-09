# packages/shared-types (placeholder)

TypeScript types **generated from the backend's OpenAPI schema**, shared by the
web app (and later React Native). This is the single source of truth that stops
the client and server from drifting.

**Generated in Phase 1.** The backend already serves an OpenAPI schema at
`http://localhost:8000/openapi.json`; Phase 1 wires a generator (e.g.
`openapi-typescript`) into the build to emit types here.
