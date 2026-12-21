"""Agent Pydantic AI : description en langage naturel → gabarit de pièce validé."""

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from dinosoft.ai.templates import PlateTemplate, SpacerTemplate
from dinosoft.settings import Settings

type PartAgent = Agent[None, PlateTemplate | SpacerTemplate]

INSTRUCTIONS = """\
You turn a short description of a part to be milled on a CNC router into exactly one
parametric template. The description may be in French or English.
All dimensions are in millimetres. Hole positions are measured from the front-left corner.
Never invent a dimension the user did not give: use the template defaults instead.
If the part matches no template, choose the closest one.
"""


def local_model(settings: Settings) -> Model:
    """Modèle servi localement (llama.cpp, Ollama…) via une API compatible OpenAI."""
    provider = OpenAIProvider(base_url=settings.llm_base_url, api_key=settings.llm_api_key)
    return OpenAIChatModel(settings.llm_model, provider=provider)


def build_part_agent(model: Model) -> PartAgent:
    """Construit l'agent ; le modèle est injecté pour pouvoir le remplacer en test."""
    return Agent(
        model,
        output_type=[PlateTemplate, SpacerTemplate],
        instructions=INSTRUCTIONS,
        retries=2,
        name="dinosoft-part-designer",
    )


async def describe_part(agent: PartAgent, description: str) -> PlateTemplate | SpacerTemplate:
    """Transforme une description en gabarit validé."""
    result = await agent.run(description)
    return result.output
