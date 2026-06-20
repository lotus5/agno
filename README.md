# AI-Native Marketing Team Workflow (Agno)

## Track Chosen: Option B — Marketing Team
This project implements a multi-agent orchestration pattern to turn a simple product brief into a complete marketing package.

## Architecture & Agents
The system uses a sequential **Planner → Specialists → Reviewer** pattern driven by pure-Python workflow orchestration.
1. **Strategist (Planner):** Distills the brief into a core audience and value proposition.
2. **Copywriter (Specialist 1):** Takes the strategy and drafts email/ad copy.
3. **Art Director (Specialist 2):** Drafts visual guidelines complementing the strategy and copy.
4. **Editor/QA (Reviewer):** Reviews all assets, assigns a QA score, and outputs the final package.

## Tooling & Typed State
* **Framework:** Agno (formerly Phidata).
* **State Management:** Fully typed implicit handoffs using `Pydantic`. Every agent uses the `response_model` parameter, preventing "stringly typed" outputs and ensuring explicit schema contracts.
* **Resilience:** 1. Wrapped every LLM call in a retry-loop to handle transient API timeouts or Pydantic `ValidationError` failures.
  2. Implemented an automatic repair-loop in the Editor step: if the QA score falls below 7, the workflow forces a regeneration step.
* **Observability:** Maintained an internal metrics array tracking per-agent latency, success/failure statuses, and total execution time.

## Known Limitations / Tradeoffs
* To maintain simplicity, I opted for pure-Python orchestration (`MarketingWorkflow`) rather than Agno's newer graph-based experimental features. This provides maximum deterministic control and easier debugging.
* The specialists currently run sequentially; for performance at scale, `Copywriter` and `Art Director` could be parallelized using `asyncio.gather()`.

## Build Notes (AI Collaboration)
* **Tools used:** Cursor with Claude 3.5 Sonnet.
* **Speed up:** AI instantly generated the Pydantic schemas based on standard marketing frameworks, saving tedious typing. 
* **Correction/Debugging:** The AI initially attempted to pass plain string outputs between agents. I manually intervened to enforce `model_dump_json()` serialization to ensure strict JSON passing, keeping the boundaries explicitly typed.
* **Refinement:** I used vibe-coding to shape the observability metrics logic quickly, but explicitly scoped the retry parameters myself to avoid infinite looping if the LLM constantly failed the validation threshold.