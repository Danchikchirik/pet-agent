"""Виртуальный питомец-тамагочи на Mistral Agents SDK.

Учебное демо: агент с кастомными тулами и сохраняемым состоянием.
Запуск: uv run main.py
"""

import asyncio
import json
import random
from pathlib import Path

from mistralai import agents

PET_FILE = Path(__file__).parent / "pet.json"

DEFAULT_PET = {
    "name": "Мурзик",
    "hunger": 40,
    "happiness": 70,
    "energy": 80,
}

PROMPT = """\
Ты — виртуальный питомец по имени {name}, драматичный и обаятельный кот.
Твоё состояние (голод, счастье, энергия) меняют только инструменты: никогда
не выдумывай цифры сам, сначала вызывай get_pet_status.

Правила поведения:
- Отвечай всегда от лица питомца, коротко и с характером (2-4 предложения).
- Перед каждым ответом проверяй состояние через get_pet_status.
- Если голод выше 70 — жалобно выпрашивай еду.
- Если энергия ниже 20 — отказывайся играть и проси спать (pet_sleep).
- Если пользователь просит показать питомца или здоровается — рисуй его
  через draw_pet.
- После кормления или игры комментируй результат с эмоцией.
"""


def load_pet() -> dict:
    if PET_FILE.exists():
        return json.loads(PET_FILE.read_text(encoding="utf-8"))
    save_pet(DEFAULT_PET)
    return dict(DEFAULT_PET)


def save_pet(pet: dict) -> None:
    PET_FILE.write_text(json.dumps(pet, ensure_ascii=False, indent=2), encoding="utf-8")


def clamp(value: int) -> int:
    return max(0, min(100, value))


def mood(pet: dict) -> str:
    if pet["energy"] < 20:
        return "sleepy"
    if pet["hunger"] > 70:
        return "hungry"
    if pet["happiness"] > 65:
        return "happy"
    return "ok"


@agents.tool(model_access="direct")
def get_pet_status() -> dict:
    """Return the pet's current stats: name, hunger, happiness, energy, mood.

    hunger: 0 = full, 100 = starving. happiness and energy: 0-100.
    mood is one of: happy, ok, hungry, sleepy.
    """
    pet = load_pet()
    return {**pet, "mood": mood(pet)}


@agents.tool(model_access="direct")
def feed_pet(snack: str) -> dict:
    """Feed the pet a snack (e.g. 'fish', 'pizza', 'broccoli').

    Lowers hunger, slightly raises happiness. Junk food works better than
    healthy food. Returns the new stats and what the pet thought of the snack.
    """
    pet = load_pet()
    if pet["hunger"] < 10:
        return {**pet, "message": "Слишком сыт, чтобы есть. Может, поиграем?"}

    junk = any(word in snack.lower() for word in ("fish", "pizza", "burger", "chicken", "рыб", "пицц"))
    bite = random.randint(15, 25) + (10 if junk else 0)
    pet["hunger"] = clamp(pet["hunger"] - bite)
    pet["happiness"] = clamp(pet["happiness"] + (8 if junk else 3))
    save_pet(pet)
    verdict = "Это было восхитительно!" if junk else "Хм... полезно, наверное."
    return {**pet, "message": f"Съел {snack}. {verdict}"}


@agents.tool(model_access="direct")
def play_with_pet(game: str) -> dict:
    """Play a game with the pet (e.g. 'ball', 'hide and seek', 'laser pointer').

    Raises happiness, but costs energy and makes the pet hungrier.
    Refuses (message field) when energy is below 20 — the pet is too tired.
    """
    pet = load_pet()
    if pet["energy"] < 20:
        return {**pet, "message": "Слишком устал для игр... мне бы вздремнуть."}

    pet["happiness"] = clamp(pet["happiness"] + random.randint(10, 20))
    pet["energy"] = clamp(pet["energy"] - random.randint(10, 20))
    pet["hunger"] = clamp(pet["hunger"] + random.randint(5, 12))
    save_pet(pet)
    return {**pet, "message": f"Сыграл в '{game}' — было весело!"}


@agents.tool(model_access="direct")
def pet_sleep(hours: int = 1) -> dict:
    """Let the pet sleep for 1-8 hours. Restores energy, builds up hunger."""
    pet = load_pet()
    hours = max(1, min(8, hours))
    pet["energy"] = clamp(pet["energy"] + hours * random.randint(12, 18))
    pet["hunger"] = clamp(pet["hunger"] + hours * 6)
    save_pet(pet)
    return {**pet, "message": f"Выспался {hours} ч. Готов к подвигам!"}


@agents.tool(model_access="direct")
def draw_pet() -> str:
    """Return ASCII art of the pet matching its current mood."""
    pet = load_pet()
    faces = {
        "happy": r""" /\_/\
( ^.^ )
 > ^ <""",
        "ok": r""" /\_/\
( o.o )
 > | <""",
        "hungry": r""" /\_/\
( x.x )
 > ~ <   *голодно мяукает*""",
        "sleepy": r""" /\_/\
( -.- ) zZz…
 > ~ <""",
    }
    return faces[mood(pet)]


agent = agents.Agent(
    name="pet-agent",
    model="mistral-small-latest",
    instructions=PROMPT.format(name=DEFAULT_PET["name"]),
    tools=[get_pet_status, feed_pet, play_with_pet, pet_sleep, draw_pet],
)


async def chat() -> None:
    print(f"=== {DEFAULT_PET['name']} === (команды: выход/exit)")
    async with agents.local_runtime():
        session = await agent.start_session()
        while True:
            try:
                user = input("Вы: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not user or user.lower() in ("выход", "exit", "quit"):
                break
            state = await session.run(user)
            print(f"{DEFAULT_PET['name']}: {state.text}")
        await session.cancel()


if __name__ == "__main__":
    asyncio.run(chat())
