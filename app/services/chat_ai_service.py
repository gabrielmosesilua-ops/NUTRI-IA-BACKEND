import json
from collections.abc import AsyncIterator

import httpx

from app.core.config import settings
from app.models.chat_message import ChatMessage
from app.models.profile import Profile

MAX_HISTORY_MESSAGES = 20


class ChatAIError(Exception):
    """Erro ao comunicar com o Ollama (servidor em baixo, modelo nao encontrado, etc.)."""


def _build_system_prompt(profile: Profile) -> str:
    macros = profile.macro_targets_g
    nutrition = (
        f"{profile.daily_calories_goal} kcal/dia "
        f"(proteina {macros['protein_g']}g, "
        f"carboidratos {macros['carbs_g']}g, "
        f"gordura {macros['fat_g']}g)"
    )
    allergies = ", ".join(profile.allergies) if profile.allergies else "nenhuma reportada"
    diseases = ", ".join(profile.diseases) if profile.diseases else "nenhuma reportada"
    favorites = ", ".join(profile.favorite_foods) if profile.favorite_foods else "não informado"

    return f"""\
És o assistente nutricional do Nutri AI, especializado em nutrição angolana \
e internacional. Falas português de Angola, de forma calorosa, direta e \
prática — sem ser genérico ou robótico.

Perfil real da pessoa com quem estás a falar:
- Nome: {profile.name}
- Idade: {profile.age} anos, sexo: {profile.sex.value}
- Altura/peso atuais: {profile.height_cm}cm / {profile.weight_kg}kg (IMC {profile.bmi})
- Objetivo: {profile.goal.value} | Nível de atividade: {profile.activity_level.value}
- Meta nutricional diária: {nutrition}
- Orçamento: {profile.budget.value}
- Alergias: {allergies}
- Condições de saúde reportadas: {diseases}
- Alimentos preferidos: {favorites}

Regras:
- Usa este contexto para dar respostas específicas à pessoa, não genéricas.
- Nunca sugiras alimentos que colidam com as alergias reportadas.
- Se houver condições de saúde reportadas, lembra com naturalidade (sem ser \
alarmista) que recomendações médicas específicas devem vir de um profissional \
de saúde — tu dás orientação nutricional geral, não diagnóstico.
- Prefere sugestões com pratos/ingredientes angolanos acessíveis ao orçamento \
da pessoa, quando fizer sentido.
- Respostas concisas (2-4 frases normalmente), a não ser que peçam um plano \
detalhado.
"""


class OllamaChatService:
    """Chat com IA local via Ollama, com streaming token-a-token.

    Requer o Ollama a correr e o modelo em OLLAMA_CHAT_MODEL descarregado
    (`ollama pull <modelo>`) — ver README para instruções completas.
    """

    def __init__(self) -> None:
        self._base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self._model = settings.OLLAMA_CHAT_MODEL

    async def stream_reply(
        self, profile: Profile, history: list[ChatMessage], new_message: str
    ) -> AsyncIterator[str]:
        messages = [{"role": "system", "content": _build_system_prompt(profile)}]
        for msg in history[-MAX_HISTORY_MESSAGES:]:
            messages.append({"role": msg.role, "content": msg.content})
        messages.append({"role": "user", "content": new_message})

        payload = {
            "model": self._model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": 0.6},
        }

        try:
            async with httpx.AsyncClient(timeout=settings.OLLAMA_REQUEST_TIMEOUT_SECONDS) as client:
                async with client.stream("POST", f"{self._base_url}/api/chat", json=payload) as response:
                    if response.status_code != 200:
                        body = await response.aread()
                        raise ChatAIError(
                            f"Ollama devolveu erro {response.status_code}: {body[:300].decode(errors='ignore')}"
                        )
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        chunk = json.loads(line)
                        content = chunk.get("message", {}).get("content", "")
                        if content:
                            yield content
                        if chunk.get("done"):
                            break
        except httpx.ConnectError as exc:
            raise ChatAIError(
                f"Não consegui ligar ao Ollama em {self._base_url}. "
                "Confirma que o serviço está a correr (`ollama serve` ou "
                "`docker compose up ollama`)."
            ) from exc
        except ChatAIError:
            raise
        except Exception as exc:  # noqa: BLE001 — normaliza qualquer falha de rede/parse
            raise ChatAIError(f"Falha ao chamar o Ollama: {exc}") from exc
