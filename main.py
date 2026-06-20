import os
import time
import logging
from typing import List
from pydantic import BaseModel, Field
from agno.agent import Agent

# Swap the OpenAI import for Gemini
from agno.models.google import Gemini 

# --- 1. Observability & Logging Setup ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# --- 2. Typed State & Interfaces (Strict Handoffs) ---
class MarketingStrategy(BaseModel):
    target_audience: str = Field(description="Primary audience profile.")
    key_value_propositions: List[str] = Field(description="3 key selling points.")

class MarketingCopy(BaseModel):
    email_subject_lines: List[str] = Field(description="3 catchy email subjects.")
    ad_copy: str = Field(description="Short ad body text.")

class ArtDirection(BaseModel):
    color_palette: List[str] = Field(description="3 hex codes.")
    image_prompt: str = Field(description="Prompt for an image generation AI.")

class FinalCampaignPackage(BaseModel):
    strategy: MarketingStrategy
    copy: MarketingCopy
    art: ArtDirection
    qa_notes: str = Field(description="Editor's review notes.")
    overall_score: int = Field(description="Quality score out of 10. Must be strictly evaluated.")

# --- 3. Agent Definitions ---
# Update all agents to use the free Gemini Flash model
strategist = Agent(
    name="Strategist",
    role="Define the core marketing strategy from a brief.",
    model=Gemini(id="gemini-1.5-flash"),
    response_model=MarketingStrategy,
)

copywriter = Agent(
    name="Copywriter",
    role="Write engaging copy based strictly on the strategy.",
    model=Gemini(id="gemini-1.5-flash"),
    response_model=MarketingCopy,
)

art_director = Agent(
    name="Art Director",
    role="Design visual guidelines based on the strategy and copy.",
    model=Gemini(id="gemini-1.5-flash"),
    response_model=ArtDirection,
)

editor = Agent(
    name="Editor QA",
    role="Review the entire campaign. Score it out of 10.",
    model=Gemini(id="gemini-1.5-flash"),
    response_model=FinalCampaignPackage,
)

# --- 4. Workflow Orchestration with Resilience ---
class MarketingWorkflow:
    def __init__(self):
        self.metrics = []

    def run_agent_with_retry(self, agent: Agent, prompt: str, retries: int = 2):
        """Failure Handling 1: Transient API/Validation failure retry loop."""
        for attempt in range(retries):
            start_time = time.time()
            try:
                logger.info(f"Triggering {agent.name}...")
                response = agent.run(prompt)
                latency = time.time() - start_time
                self.metrics.append({"agent": agent.name, "latency_s": round(latency, 2), "status": "success"})
                return response.content
            except Exception as e:
                latency = time.time() - start_time
                logger.warning(f"{agent.name} failed (Attempt {attempt+1}/{retries}): {str(e)}")
                self.metrics.append({"agent": agent.name, "latency_s": round(latency, 2), "status": "failed", "error": str(e)})
                if attempt == retries - 1:
                    raise RuntimeError(f"Workflow halted: {agent.name} failed permanently.")
                time.sleep(1)

    def execute(self, product_brief: str) -> FinalCampaignPackage:
        overall_start = time.time()
        logger.info("Starting Marketing Team Workflow...")

        # Step 1: Strategy
        strategy: MarketingStrategy = self.run_agent_with_retry(strategist, f"Brief: {product_brief}")

        # Step 2: Specialists run based on strategy
        copy: MarketingCopy = self.run_agent_with_retry(copywriter, f"Brief: {product_brief}\nStrategy: {strategy.model_dump_json()}")
        art: ArtDirection = self.run_agent_with_retry(art_director, f"Strategy: {strategy.model_dump_json()}\nCopy: {copy.model_dump_json()}")

        # Step 3: Review with Human/Self-Correction Breakpoint
        package_prompt = f"Strategy: {strategy.model_dump_json()}\nCopy: {copy.model_dump_json()}\nArt: {art.model_dump_json()}\nReview and assemble the final package."
        final_package: FinalCampaignPackage = self.run_agent_with_retry(editor, package_prompt)

        # Failure Handling 2: Quality threshold trigger
        if final_package.overall_score < 7:
            logger.warning(f"QA Score too low ({final_package.overall_score}/10). Triggering repair/retry...")
            final_package = self.run_agent_with_retry(editor, package_prompt + "\nFix the previous issues and improve the score.")

        total_time = round(time.time() - overall_start, 2)
        self.metrics.append({"agent": "Total Workflow", "latency_s": total_time, "status": "success"})
        
        return final_package

    def print_observability(self):
        print("\n=== Execution Trace & Metrics ===")
        for m in self.metrics:
            print(m)

# --- 5. Demo Execution UX ---
if __name__ == "__main__":
    # Ensure the Google API key is set
    if not os.getenv("GOOGLE_API_KEY"):
        logger.error("Missing GOOGLE_API_KEY environment variable.")
        logger.info("Get a free key at: https://aistudio.google.com/app/apikey")
        exit(1)

    brief = "A sleek, minimalist smart-mug that keeps coffee at exactly 135 degrees for 8 hours. Target: tech-workers."
    
    workflow = MarketingWorkflow()
    try:
        result = workflow.execute(brief)
        print("\n=== FINAL CAMPAIGN PACKAGE ===")
        print(result.model_dump_json(indent=2))
    except Exception as e:
        logger.error(f"Workflow Execution Failed: {e}")
    finally:
        workflow.print_observability()  