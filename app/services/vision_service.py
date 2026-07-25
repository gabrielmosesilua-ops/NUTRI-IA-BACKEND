import base64
import json

import httpx

from app.core.config import settings
from app.schemas.meal_analysis import MealAnalysisAIResult

SYSTEM_PROMPT = """\
Es um nutricionista experiente especializado em culinaria angolana e \
internacional. Analisa a foto de comida enviada e identifica os alimentos \
visiveis, com a maior precisao possivel.

Regras:
- Estima porcoes pelo que e visualmente razoavel (nao assumas porcoes gigantes).
- Se reconheceres pratos angolanos (funge, muamba, calulu, kizaca, feijao de \
oleo de palma, etc.), usa esse conhecimento para estimativas mais precisas.
- Se a imagem nao parecer conter comida, define identified_foods como uma \
lista vazia, calorias e macros como 0, e explica em notes.
- Se honesto sobre incerteza nas notas — nao inventes precisao que nao tens.
- nutritional_score vai de "A" (muito equilibrado) a "E" (pouco equilibrado), \
considerando densidade calorica, processamento e variedade nutricional.

Responde APENAS com um objeto JSON valido, sem nenhum texto antes ou depois, \
seguindo exatamente este formato:
{
  "identified_foods": ["string", ...],
  "calories": number,
  "protein_g": number,
  "carbs_g": number,
  "fat_g": number,
  "fiber_g": number,
  "nutritional_score": "A" | "B" | "C" | "D" | "E",
  "advantages": ["string", ...],
  "disadvantages": ["string", ...],
  "ingredients": ["string", ...],
  "healthy_alternatives": ["string", ...],
  "notes": "string"
}
"""


class VisionAnalysisError(Exception):
    """Erro ao comunicar com o Ollama (servidor em baixo, modelo nao encontrado, resposta invalida, etc.)."""


class OllamaVisionService:
    """Analisa fotos de refeicao usando um modelo de visao local via Ollama.

    Requer que o Ollama esteja a correr e que o modelo configurado em
    OLLAMA_VISION_MODEL tenha sido descarregado (`ollama pull <modelo>`) —
    ver README para instrucoes completas.
    """

    def __init__(self) -> None:
        self._base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self._model = settings.OLLAMA_VISION_MODEL

    async def analyze_meal_photo(self, image_bytes: bytes, mime_type: str) -> MealAnalysisAIResult:
        image_b64 = base64.b64encode(image_bytes).decode("ascii")

        payload = {
            "model": self._model,
            "prompt": "Analisa esta refeicao e responde apenas com o JSON pedido.",
            "system": SYSTEM_PROMPT,
            "images": [image_b64],
            # Structured outputs: o Ollama valida/forca a resposta a seguir
            # este JSON Schema (suportado desde a v0.5) em vez de depender
            # só da instrução no prompt.
            "format": MealAnalysisAIResult.model_json_schema(),
            "stream": False,
            "options": {"temperature": 0.2},
        }

        try:
            async with httpx.AsyncClient(timeout=settings.OLLAMA_REQUEST_TIMEOUT_SECONDS) as client:
                response = await client.post(f"{self._base_url}/api/generate", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.ConnectError as exc:
            raise VisionAnalysisError(
                f"Não consegui ligar ao Ollama em {self._base_url}. "
                "Confirma que o serviço está a correr (`ollama serve` ou "
                "`docker compose up ollama`)."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise VisionAnalysisError(
                f"Ollama devolveu erro {exc.response.status_code}: {exc.response.text[:300]}"
            ) from exc
        except Exception as exc:  # noqa: BLE001 — normaliza qualquer falha de rede/parse
            raise VisionAnalysisError(f"Falha ao chamar o Ollama: {exc}") from exc

        raw = data.get("response")
        if not raw:
            raise VisionAnalysisError("O Ollama devolveu uma resposta vazia.")

        try:
            return MealAnalysisAIResult.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValueError) as exc:
            raise VisionAnalysisError(
                f"O modelo '{self._model}' devolveu um formato inesperado: {exc}"
            ) from exc
