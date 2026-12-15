"""Smoke-test агента без модели и API-ключа: модель заменена скриптом.

Запуск: uv run smoke_test.py
"""

import asyncio
import json

from mistralai import agents

import main


async def run() -> None:
    scripted = main.agent.override(
        model=agents.testing.ScriptedModel(
            [
                agents.testing.call("get_pet_status"),
                agents.testing.call("feed_pet", snack="fish"),
                agents.testing.reply("Ням! Рыба была восхитительна."),
            ]
        )
    )
    state = await scripted.run("Покорми кота рыбой")

    assert isinstance(state, agents.Completed), f"неожиданный исход: {state}"
    print("Ответ:", state.text)
    print("Тулы:", [c.name for c in state.tool_calls])

    pet = json.loads(main.PET_FILE.read_text(encoding="utf-8"))
    assert pet["hunger"] < main.DEFAULT_PET["hunger"], "голод должен был снизиться"
    assert pet["happiness"] >= main.DEFAULT_PET["happiness"], "счастье должно было вырасти"
    print("OK: состояние питомца изменилось правильно")


if __name__ == "__main__":
    main.PET_FILE.unlink(missing_ok=True)
    asyncio.run(run())
