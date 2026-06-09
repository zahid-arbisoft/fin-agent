"""Orchestration layer — LangGraph supervisor + specialist agent subgraphs.

Empty in Phase 0. Phase 1 wires the first agent (Spending) into FastAPI; Phase 2
adds the Finance Supervisor, the Postgres checkpointer, the long-term Store, and
human-in-the-loop interrupts. See doc/plan/backend/plan.md §3-§4.

langgraph is consumed from the in-tree submodule (external/langgraph) via the
editable installs configured in pyproject.toml [tool.uv.sources].
"""
