"""Tests for the markdown plan parser and goal -> plan generation."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import FakeLLM

from studypilot import planner
from studypilot.llm import LLMError

EXAMPLE_PLAN = Path(__file__).resolve().parents[1] / "examples" / "operations-automation-study-plan.md"


def test_parse_title_from_first_heading():
    draft = planner.parse_markdown_plan("# Il mio piano\n\n## M\n- lezione con tre parole\n")
    assert draft.title == "Il mio piano"


def test_parse_title_fallback_and_default():
    draft = planner.parse_markdown_plan("## M\n- lezione con tre parole\n", fallback_title="Fallback")
    assert draft.title == "Fallback"
    draft = planner.parse_markdown_plan("## M\n- lezione con tre parole\n")
    assert draft.title == "Piano di studio"


def test_parse_description_between_title_and_first_module():
    markdown = "# Titolo\n\nPrima riga della descrizione.\nSeconda riga.\n\n## Modulo\n- lezione con tre parole\n"
    draft = planner.parse_markdown_plan(markdown)
    assert draft.description == "Prima riga della descrizione. Seconda riga."


def test_parse_h3_lessons_with_notes_objective_and_estimate():
    markdown = (
        "# Piano\n\n## Sezione uno\n\nIntroduzione al modulo.\n\n"
        "### Prima lezione\n"
        "Questa è la prima frase dell'obiettivo. Seconda frase.\n"
        "- un punto\n- altro punto\n(25 min)\n\n"
        "### Seconda lezione\n"
        "- punto uno\n- punto due\n"
    )
    draft = planner.parse_markdown_plan(markdown)
    assert len(draft.modules) == 1
    module = draft.modules[0]
    assert module.title == "Sezione uno"
    assert module.description == "Introduzione al modulo."
    assert len(module.lessons) == 2
    first, second = module.lessons
    assert first.title == "Prima lezione"
    assert first.objective == "Questa è la prima frase dell'obiettivo."
    assert "Questa è la prima frase" in first.notes_md
    assert "(25 min)" in first.notes_md
    assert first.est_minutes == 25
    assert second.objective == "Seconda lezione"  # body has only bullets -> title fallback
    assert second.est_minutes == 20
    assert module.est_minutes == 45


def test_parse_ignores_fenced_code_blocks():
    markdown = (
        "# Piano\n\n## Modulo vero\n\n"
        "```markdown\n## Modulo finto\n### Lezione finta\n```\n\n"
        "### Lezione vera\nContenuto vero.\n"
    )
    draft = planner.parse_markdown_plan(markdown)
    assert [m.title for m in draft.modules] == ["Modulo vero"]
    assert [lesson.title for lesson in draft.modules[0].lessons] == ["Lezione vera"]
    assert "Modulo finto" not in draft.modules[0].lessons[0].notes_md


def test_parse_bullet_modules_with_checkboxes_and_short_bullet_skip():
    markdown = (
        "# Piano\n\n## Modulo elenco\n"
        "Descrizione breve del modulo.\n\n"
        "- [ ] Lezione con checkbox a tre parole\n"
        "- [x] Altra lezione completata con parole\n"
        "- troppo corta\n"
        "1. Lezione numerata con tre parole\n"
        "* Lezione con asterisco e tre parole\n"
    )
    draft = planner.parse_markdown_plan(markdown)
    module = draft.modules[0]
    assert module.description == "Descrizione breve del modulo."
    titles = [lesson.title for lesson in module.lessons]
    assert titles == [
        "Lezione con checkbox a tre parole",
        "Altra lezione completata con parole",
        "Lezione numerata con tre parole",
        "Lezione con asterisco e tre parole",
    ]


def test_parse_module_without_bullets_becomes_single_lesson():
    markdown = "# Piano\n\n## Modulo unico\nTesto di studio del modulo. (30 min)\n"
    draft = planner.parse_markdown_plan(markdown)
    module = draft.modules[0]
    assert len(module.lessons) == 1
    lesson = module.lessons[0]
    assert lesson.title == "Modulo unico"
    assert lesson.notes_md == "Testo di studio del modulo. (30 min)"
    assert lesson.est_minutes == 30


def test_parse_lesson_title_cleanup_and_truncation():
    long_title = "Titolo " + " ".join(["parola"] * 30)
    markdown = (
        "# Piano\n\n## M\n\n"
        f"### 3. **Titolo** con `codice` e *enfasi*\nCorpo.\n\n"
        f"### 12) {long_title}\nAltro corpo.\n"
    )
    draft = planner.parse_markdown_plan(markdown)
    first, second = draft.modules[0].lessons
    assert first.title == "Titolo con codice e enfasi"
    assert len(second.title) <= 90
    assert second.title.startswith("Titolo parola")


def test_parse_lesson_title_truncates_at_word_boundary():
    markdown = "# P\n\n## M\n\n### " + ("parola " * 30) + "\ncorpo\n"
    draft = planner.parse_markdown_plan(markdown)
    title = draft.modules[0].lessons[0].title
    assert len(title) <= 90
    assert not title.endswith(" ")
    assert title.split()[-1] == "parola"


def test_parse_objective_skips_headings_and_lists_and_truncates():
    long_sentence = "Questa frase è molto lunga " + "e continua " * 30 + "fino alla fine."
    markdown = (
        "# P\n\n## M\n\n### Lezione\n"
        "- voce di elenco\n"
        f"{long_sentence}\n"
    )
    draft = planner.parse_markdown_plan(markdown)
    objective = draft.modules[0].lessons[0].objective
    assert objective.startswith("Questa frase è molto lunga")
    assert len(objective) <= 180


def test_parse_est_minutes_formats_and_clamping():
    markdown = (
        "# P\n\n## M\n\n"
        "### A\nTesto (2 min) qui.\n\n"
        "### B\nTesto (999 min) qui.\n\n"
        "### C\nTesto (45') qui.\n\n"
        "### D\nNessuna durata indicata.\n"
    )
    est = [lesson.est_minutes for lesson in planner.parse_markdown_plan(markdown).modules[0].lessons]
    assert est == [5, 180, 45, 20]


def test_parse_caps_modules_and_total_lessons():
    parts = ["# Grande piano\n"]
    for index in range(15):
        parts.append(f"\n## Modulo {index}\n")
        for lesson_index in range(6):
            parts.append(f"### Lezione {index}-{lesson_index}\nTesto.\n")
    draft = planner.parse_markdown_plan("".join(parts))
    # 60 total lessons cap: 10 modules of 6 lessons.
    assert len(draft.modules) == 10
    assert sum(len(module.lessons) for module in draft.modules) == 60
    parts = ["# Grande piano\n"]
    for index in range(15):
        parts.append(f"\n## Modulo {index}\n")
        for lesson_index in range(4):
            parts.append(f"### Lezione {index}-{lesson_index}\nTesto.\n")
    draft = planner.parse_markdown_plan("".join(parts))
    assert len(draft.modules) == 12
    assert sum(len(module.lessons) for module in draft.modules) == 48


def test_parse_raises_when_no_modules():
    with pytest.raises(planner.PlanParseError):
        planner.parse_markdown_plan("# Solo titolo\n\nTesto senza moduli.\n")
    with pytest.raises(planner.PlanParseError):
        planner.parse_markdown_plan("")


def test_parse_example_plan_counts():
    markdown = EXAMPLE_PLAN.read_text(encoding="utf-8")
    draft = planner.parse_markdown_plan(markdown)
    assert draft.title.startswith("Operations & Payroll Automation")
    assert len(draft.modules) == 7
    all_lessons = [lesson for module in draft.modules for lesson in module.lessons]
    assert len(all_lessons) == 25
    first = all_lessons[0]
    assert first.title == "Dove si perde tempo in un team payroll"
    assert first.est_minutes == 25
    assert first.objective.startswith("Osserva i processi di un team payroll e individua i passaggi manuali")
    payroll = draft.modules[1]
    assert payroll.title == "2. Payroll italiano essenziale"
    assert payroll.est_minutes == 100


def test_template_plan_structure_and_determinism():
    goal = "voglio imparare SQL per analisi operativa"
    first = planner.template_plan(goal)
    second = planner.template_plan(goal)
    assert first == second
    assert len(first.modules) == 5
    lessons = [lesson for module in first.modules for lesson in module.lessons]
    assert 12 <= len(lessons) <= 14
    for module in first.modules:
        assert 2 <= len(module.lessons) <= 3
        assert module.est_minutes == sum(lesson.est_minutes for lesson in module.lessons)
        assert module.description
    for lesson in lessons:
        assert 15 <= lesson.est_minutes <= 45
        assert lesson.objective.endswith(".")
        assert "SQL per analisi operativa" in lesson.title
    module_titles = [module.title for module in first.modules]
    assert any("Fondamenti" in title for title in module_titles)
    assert any("Concetti chiave" in title for title in module_titles)
    assert any("Pratica guidata" in title for title in module_titles)
    assert any("Esercizi e autoverifica" in title for title in module_titles)
    assert any("Progetto finale e ripasso" in title for title in module_titles)


def test_template_plan_extracts_topic_words():
    assert planner._extract_topic("voglio imparare SQL per analisi operativa") == "SQL per analisi operativa"
    assert planner._extract_topic("Vorrei studiare a usare Excel") == "Excel"
    assert planner._extract_topic("") == "l'argomento"
    plan = planner.template_plan("voglio imparare Python")
    assert "Python" in plan.title
    assert all("Python" in lesson.title for module in plan.modules for lesson in module.lessons)


def test_plan_from_goal_uses_ai_when_valid():
    ai_payload = {
        "title": "SQL operativo",
        "description": "Un piano AI",
        "modules": [
            {
                "title": "Basi",
                "description": "Fondamenta",
                "est_minutes": 50,
                "lessons": [
                    {"title": "SELECT", "objective": "Leggere dati.", "est_minutes": 20},
                    {"title": "WHERE", "objective": "Filtrare righe.", "est_minutes": 30},
                ],
            },
            {
                "title": "Avanzato",
                "description": "Query complesse",
                "est_minutes": 40,
                "lessons": [{"title": "JOIN", "objective": "Unire tabelle.", "est_minutes": 40}],
            },
        ],
    }
    fake = FakeLLM(json_responses=[ai_payload])
    draft, source_type = planner.plan_from_goal("imparare SQL", client=fake)
    assert source_type == "goal_ai"
    assert draft.title == "SQL operativo"
    assert len(draft.modules) == 2
    assert draft.modules[0].lessons[1].title == "WHERE"
    assert draft.modules[0].est_minutes == 50
    assert fake.calls[0][0] == "complete_json"
    assert "imparare SQL" in fake.calls[0][1][0]["content"]


def test_plan_from_goal_falls_back_on_invalid_ai_payload():
    invalid_payload = {"title": "X", "modules": [{"title": "Solo uno", "lessons": []}]}
    fake = FakeLLM(json_responses=[invalid_payload])
    draft, source_type = planner.plan_from_goal("imparare SQL", client=fake)
    assert source_type == "goal_template"
    assert len(draft.modules) == 5


def test_plan_from_goal_falls_back_on_llm_error():
    fake = FakeLLM(error=LLMError("boom"))
    draft, source_type = planner.plan_from_goal("imparare SQL", client=fake)
    assert source_type == "goal_template"
    assert len(draft.modules) == 5


def test_plan_from_goal_skips_unconfigured_client():
    fake = FakeLLM(json_responses=[{"title": "Mai usato"}])
    fake.configured = False
    draft, source_type = planner.plan_from_goal("imparare SQL", client=fake)
    assert source_type == "goal_template"
    assert fake.calls == []
    assert len(draft.modules) == 5


def test_validate_ai_plan_clamps_and_rejects_bad_shapes():
    base = {
        "title": "Piano",
        "description": "Desc",
        "modules": [
            {
                "title": "M1",
                "description": "D1",
                "est_minutes": 999,
                "lessons": [{"title": "L1", "objective": "O1", "est_minutes": 1}],
            },
            {
                "title": "M2",
                "description": "D2",
                "lessons": [
                    {"title": "L2", "objective": "O2", "est_minutes": 200},
                    {"title": "L3", "objective": "O3"},
                ],
            },
        ],
    }
    draft = planner.validate_ai_plan(base)
    assert draft is not None
    assert draft.modules[0].est_minutes == 180
    assert draft.modules[0].lessons[0].est_minutes == 5
    assert draft.modules[1].lessons[0].est_minutes == 180
    assert draft.modules[1].lessons[1].est_minutes == 20
    assert draft.modules[1].est_minutes == 200
    assert planner.validate_ai_plan({**base, "title": ""}) is None
    assert planner.validate_ai_plan({**base, "modules": base["modules"][:1]}) is None
    assert planner.validate_ai_plan([]) is None
    bad_lessons = {**base, "modules": [{**base["modules"][0], "lessons": []}] * 2}
    assert planner.validate_ai_plan(bad_lessons) is None
