"""Popula (ou atualiza) a tabela `foods` com um banco real de alimentos
angolanos + básicos comuns. Idempotente — pode ser corrido várias vezes
(faz upsert por slug).

Uso:
    python -m app.seed_foods
"""
import asyncio

from app.db.session import AsyncSessionLocal
from app.repositories.food_repository import FoodRepository

# Valores nutricionais por 100g. Pratos compostos (ex: muamba, calulu) são
# estimativas baseadas nos ingredientes típicos e proporções usuais da
# cozinha angolana; alimentos simples (arroz, batata-doce, etc.) seguem
# composição nutricional padrão bem documentada.
FOODS: list[dict] = [
    {
        "slug": "funge-de-bombo",
        "name": "Funge de Bombó",
        "category": "Acompanhamento",
        "description": (
            "Papa espessa feita de farinha de mandioca (bombó) cozida em água até "
            "atingir consistência elástica. Base de praticamente toda refeição angolana."
        ),
        "calories_per_100g": 160, "protein_g": 0.5, "carbs_g": 38, "fat_g": 0.2, "fiber_g": 1.0,
        "vitamins": [], "minerals": ["Potássio"],
        "benefits": ["Fonte de energia rápida", "Fácil digestão", "Sem glúten"],
        "drawbacks": ["Quase nenhum valor proteico", "Baixo teor de vitaminas"],
        "tags": ["sem-gluten", "vegetariano", "vegan", "base"],
        "glycemic_index": 94, "serving_suggestion": "1 porção média (150g)", "image_emoji": "🍚",
    },
    {
        "slug": "kizaca",
        "name": "Kizaca",
        "category": "Vegetais",
        "description": (
            "Folhas de mandioca pisadas e cozinhadas, geralmente com óleo de palma, "
            "cebola e por vezes peixe seco ou amendoim."
        ),
        "calories_per_100g": 120, "protein_g": 4.0, "carbs_g": 8, "fat_g": 8, "fiber_g": 4.0,
        "vitamins": ["Vitamina A", "Vitamina C", "Vitamina K"], "minerals": ["Ferro", "Cálcio"],
        "benefits": ["Rica em fibra e ferro", "Boa fonte de vitamina A", "Baixo índice glicémico"],
        "drawbacks": ["Pode ser rica em sódio conforme tempero", "Óleo de palma eleva gordura saturada"],
        "tags": ["vegetariano", "rico-em-fibra"],
        "glycemic_index": 25, "serving_suggestion": "1 chávena (120g)", "image_emoji": "🥬",
    },
    {
        "slug": "fumbua",
        "name": "Fumbua",
        "category": "Vegetais",
        "description": (
            "Folhas verdes (normalmente de abóbora ou similares) refogadas com "
            "óleo de palma e amendoim moído — comum no centro/leste de Angola."
        ),
        "calories_per_100g": 95, "protein_g": 3.5, "carbs_g": 6, "fat_g": 6.5, "fiber_g": 3.2,
        "vitamins": ["Vitamina A", "Vitamina C"], "minerals": ["Ferro", "Magnésio"],
        "benefits": ["Rica em antioxidantes", "Boa fonte de fibra"],
        "drawbacks": ["Perfil calórico varia bastante conforme quantidade de óleo"],
        "tags": ["vegetariano", "rico-em-fibra"],
        "glycemic_index": 20, "serving_suggestion": "1 chávena (120g)", "image_emoji": "🥬",
    },
    {
        "slug": "muamba-de-galinha",
        "name": "Muamba de Galinha",
        "category": "Prato principal",
        "description": (
            "Ensopado de frango com óleo de palma (dendém), alho, gindungo e "
            "quiabo — o prato mais emblemático da cozinha angolana."
        ),
        "calories_per_100g": 220, "protein_g": 18, "carbs_g": 4, "fat_g": 15, "fiber_g": 1.5,
        "vitamins": ["Vitamina A", "Vitamina E"], "minerals": ["Ferro", "Zinco"],
        "benefits": ["Rica em proteína", "Boa fonte de ferro"],
        "drawbacks": ["Alta em gordura saturada (óleo de palma)", "Calórica em porções grandes"],
        "tags": ["rico-em-proteina"],
        "glycemic_index": 15, "serving_suggestion": "1 concha (200g) com funge à parte", "image_emoji": "🍗",
    },
    {
        "slug": "calulu-de-peixe",
        "name": "Calulu de Peixe",
        "category": "Prato principal",
        "description": (
            "Peixe (fresco ou seco) cozinhado com quiabo, folhas de batata-doce "
            "ou kizaca, tomate e óleo de palma. Servido com funge ou arroz."
        ),
        "calories_per_100g": 150, "protein_g": 15, "carbs_g": 6, "fat_g": 8, "fiber_g": 2.5,
        "vitamins": ["Vitamina A", "Vitamina D"], "minerals": ["Ferro", "Iodo", "Cálcio"],
        "benefits": ["Rico em proteína magra", "Boa fonte de ómega-3 (peixe)"],
        "drawbacks": ["Pode ser rico em sódio (peixe seco)"],
        "tags": ["rico-em-proteina"],
        "glycemic_index": 20, "serving_suggestion": "1 tigela (250g)", "image_emoji": "🐟",
    },
    {
        "slug": "feijao-de-oleo-de-palma",
        "name": "Feijão de Óleo de Palma",
        "category": "Leguminosas",
        "description": "Feijão-catarino ou feijão-frade cozido em molho de óleo de palma, cebola e tomate.",
        "calories_per_100g": 180, "protein_g": 9, "carbs_g": 20, "fat_g": 8, "fiber_g": 6.0,
        "vitamins": ["Vitamina B6", "Ácido fólico"], "minerals": ["Ferro", "Magnésio", "Potássio"],
        "benefits": ["Excelente fonte de fibra e proteína vegetal", "Ajuda na saciedade"],
        "drawbacks": ["Óleo de palma eleva gordura saturada"],
        "tags": ["vegetariano", "rico-em-fibra", "rico-em-proteina"],
        "glycemic_index": 30, "serving_suggestion": "1 concha (180g)", "image_emoji": "🫘",
    },
    {
        "slug": "peixe-seco",
        "name": "Peixe Seco",
        "category": "Proteína",
        "description": "Peixe salgado e seco ao sol, muito usado para dar sabor a ensopados e caluluses.",
        "calories_per_100g": 305, "protein_g": 60, "carbs_g": 0, "fat_g": 6, "fiber_g": 0,
        "vitamins": ["Vitamina D", "Vitamina B12"], "minerals": ["Iodo", "Selénio"],
        "benefits": ["Extremamente rico em proteína", "Boa fonte de iodo"],
        "drawbacks": ["Muito rico em sódio — atenção para hipertensos"],
        "tags": ["rico-em-proteina"],
        "glycemic_index": 0, "serving_suggestion": "1 posta pequena (40g)", "image_emoji": "🐟",
    },
    {
        "slug": "ginguba-torrada",
        "name": "Ginguba Torrada",
        "category": "Snack",
        "description": "Amendoim torrado, comido como snack ou moído para engrossar molhos (fumbua, muamba).",
        "calories_per_100g": 570, "protein_g": 25, "carbs_g": 16, "fat_g": 48, "fiber_g": 8.5,
        "vitamins": ["Vitamina E", "Niacina"], "minerals": ["Magnésio", "Fósforo"],
        "benefits": ["Rico em gorduras boas e proteína", "Bom para energia sustentada"],
        "drawbacks": ["Muito calórico — moderar porção", "Comum alergénio"],
        "tags": ["rico-em-proteina", "alergénio-amendoim"],
        "glycemic_index": 14, "serving_suggestion": "1 punhado (30g)", "image_emoji": "🥜",
    },
    {
        "slug": "arroz-branco-cozido",
        "name": "Arroz Branco Cozido",
        "category": "Acompanhamento",
        "description": "Arroz branco cozido em água e sal, acompanhamento comum ao lado de feijão ou carne.",
        "calories_per_100g": 130, "protein_g": 2.5, "carbs_g": 28, "fat_g": 0.3, "fiber_g": 0.4,
        "vitamins": [], "minerals": ["Manganês"],
        "benefits": ["Fonte prática de energia", "Fácil de digerir"],
        "drawbacks": ["Baixo em fibra e micronutrientes", "Índice glicémico alto"],
        "tags": ["sem-gluten", "vegetariano", "vegan", "base"],
        "glycemic_index": 73, "serving_suggestion": "1 chávena (150g)", "image_emoji": "🍚",
    },
    {
        "slug": "frango-grelhado",
        "name": "Frango Grelhado",
        "category": "Proteína",
        "description": "Peito de frango grelhado sem pele, tempero simples — base proteica magra e versátil.",
        "calories_per_100g": 165, "protein_g": 31, "carbs_g": 0, "fat_g": 3.6, "fiber_g": 0,
        "vitamins": ["Vitamina B6", "Niacina"], "minerals": ["Fósforo", "Selénio"],
        "benefits": ["Muito rico em proteína magra", "Baixo teor de gordura"],
        "drawbacks": ["Pode ficar seco se cozinhado em excesso"],
        "tags": ["rico-em-proteina", "sem-gluten"],
        "glycemic_index": 0, "serving_suggestion": "1 peito médio (120g)", "image_emoji": "🍗",
    },
    {
        "slug": "banana-pao-cozida",
        "name": "Banana-pão Cozida",
        "category": "Vegetais",
        "description": "Plátano verde ou maduro, cozido ou assado — acompanhamento comum em pratos de peixe.",
        "calories_per_100g": 122, "protein_g": 1.3, "carbs_g": 32, "fat_g": 0.4, "fiber_g": 2.3,
        "vitamins": ["Vitamina A", "Vitamina C", "Vitamina B6"], "minerals": ["Potássio", "Magnésio"],
        "benefits": ["Rica em potássio", "Boa fonte de energia de digestão lenta"],
        "drawbacks": ["Rica em carboidratos — atenção em dietas de baixo carbo"],
        "tags": ["sem-gluten", "vegetariano", "vegan"],
        "glycemic_index": 55, "serving_suggestion": "1 unidade média (150g)", "image_emoji": "🍌",
    },
    {
        "slug": "batata-doce-cozida",
        "name": "Batata-doce Cozida",
        "category": "Vegetais",
        "description": "Batata-doce cozida com casca, rica em betacaroteno — comum ao pequeno-almoço ou como acompanhamento.",
        "calories_per_100g": 86, "protein_g": 1.6, "carbs_g": 20, "fat_g": 0.1, "fiber_g": 3.0,
        "vitamins": ["Vitamina A", "Vitamina C"], "minerals": ["Potássio", "Manganês"],
        "benefits": ["Excelente fonte de vitamina A", "Rica em fibra", "Baixa em gordura"],
        "drawbacks": ["Índice glicémico moderado-alto quando bem madura"],
        "tags": ["sem-gluten", "vegetariano", "vegan", "rico-em-fibra"],
        "glycemic_index": 63, "serving_suggestion": "1 unidade média (130g)", "image_emoji": "🍠",
    },
    {
        "slug": "mandioca-cozida",
        "name": "Mandioca Cozida",
        "category": "Acompanhamento",
        "description": "Raiz de mandioca cozida em água e sal, servida inteira como acompanhamento.",
        "calories_per_100g": 160, "protein_g": 1.4, "carbs_g": 38, "fat_g": 0.3, "fiber_g": 1.8,
        "vitamins": ["Vitamina C"], "minerals": ["Potássio", "Manganês"],
        "benefits": ["Boa fonte de energia", "Sem glúten"],
        "drawbacks": ["Baixa em proteína", "Índice glicémico alto"],
        "tags": ["sem-gluten", "vegetariano", "vegan", "base"],
        "glycemic_index": 78, "serving_suggestion": "2-3 pedaços (150g)", "image_emoji": "🥔",
    },
    {
        "slug": "bombo",
        "name": "Bombó",
        "category": "Acompanhamento",
        "description": "Massa de mandioca fermentada, embrulhada em folhas e cozida a vapor — semelhante ao funge mas fermentado.",
        "calories_per_100g": 150, "protein_g": 1.0, "carbs_g": 35, "fat_g": 0.3, "fiber_g": 1.2,
        "vitamins": [], "minerals": ["Potássio"],
        "benefits": ["Fermentação facilita digestão", "Sem glúten"],
        "drawbacks": ["Baixo valor proteico e vitamínico"],
        "tags": ["sem-gluten", "vegetariano", "vegan", "base"],
        "glycemic_index": 80, "serving_suggestion": "1 porção média (150g)", "image_emoji": "🍚",
    },
    {
        "slug": "camarao-grelhado",
        "name": "Camarão Grelhado",
        "category": "Proteína",
        "description": "Camarão fresco grelhado com alho e limão — comum na costa (Luanda, Benguela, Namibe).",
        "calories_per_100g": 99, "protein_g": 24, "carbs_g": 0.2, "fat_g": 0.3, "fiber_g": 0,
        "vitamins": ["Vitamina B12"], "minerals": ["Iodo", "Selénio", "Zinco"],
        "benefits": ["Muito rico em proteína", "Baixíssimo em gordura"],
        "drawbacks": ["Rico em colesterol", "Comum alergénio"],
        "tags": ["rico-em-proteina", "alergénio-marisco"],
        "glycemic_index": 0, "serving_suggestion": "8-10 unidades (100g)", "image_emoji": "🍤",
    },
]


async def run() -> None:
    async with AsyncSessionLocal() as session:
        repo = FoodRepository(session)
        for food in FOODS:
            data = dict(food)
            slug = data.pop("slug")
            await repo.upsert_by_slug(slug=slug, **data)
        await session.commit()
    print(f"Seed concluído: {len(FOODS)} alimentos.")


if __name__ == "__main__":
    asyncio.run(run())
