import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MealAnalysisAIResult(BaseModel):
    """Contrato de saída estruturada exigido ao modelo de visão (Ollama).

    `model_json_schema()` deste modelo é usado diretamente como `format`
    no pedido ao Ollama, forçando a resposta a vir neste formato exato.
    """

    identified_foods: list[str] = Field(description="Nomes dos alimentos/pratos identificados na foto")
    calories: float = Field(description="Estimativa total de calorias da porção visível, em kcal")
    protein_g: float = Field(description="Proteína estimada em gramas")
    carbs_g: float = Field(description="Carboidratos estimados em gramas")
    fat_g: float = Field(description="Gordura estimada em gramas")
    fiber_g: float = Field(description="Fibra estimada em gramas")
    nutritional_score: str = Field(description="Nota nutricional de A (muito saudável) a E (pouco saudável)")
    advantages: list[str] = Field(description="Pontos positivos nutricionais desta refeição")
    disadvantages: list[str] = Field(description="Pontos de atenção nutricionais desta refeição")
    ingredients: list[str] = Field(description="Ingredientes prováveis, visíveis ou inferidos")
    healthy_alternatives: list[str] = Field(description="Sugestões de alternativas mais saudáveis")
    notes: str = Field(description="Observações curtas sobre a confiança da estimativa e o que foi visto")


class MealAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    identified_foods: list[str]
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    nutritional_score: str
    advantages: list[str]
    disadvantages: list[str]
    ingredients: list[str]
    healthy_alternatives: list[str]
    notes: str
    logged_meal_entry_id: uuid.UUID | None
    created_at: datetime
