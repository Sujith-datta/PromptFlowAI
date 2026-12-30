from app.ai.conversation.interview import Memory, run, command
from app.ai.prompt_engine.profiles import Profiles
from app.core.config import Settings
from app.database.history import History
from app.services.models import Cancelled
import pytest, threading


class Engine:
    def __init__(self, *answers):
        self.answers = iter(answers)

    def load(self, *args):
        pass

    def complete(self, *args):
        return next(self.answers)


def turn(tmp, old, *answers, stop=None):
    return run(
        Engine(*answers),
        Profiles(tmp),
        Settings(platform="OpenAI Codex", followups=True),
        old,
        "receptionist",
        "turn",
        stop or threading.Event(),
        print,
        print,
    )


ask = (
    '{"objective":"receptionist","ready_to_generate":false,"question":"What business?"}'
)
done = '{"objective":"receptionist","category":"Coding","ready_to_generate":true}'


def test_interview(tmp_path):
    old = Memory()
    current = turn(tmp_path, old, "bad", ask)
    assert not old.conversation_history and current.question == "What business?"
    new = turn(tmp_path, current, ask, done, "final")
    assert new.prompt == "final" and new.target_platform == "OpenAI Codex"
    assert len(new.conversation_history) == 3
    assert command("Generate now.") == "generate"
    recovered = turn(tmp_path, old, "bad", "{}", "draft")
    assert recovered.prompt == "draft" and recovered.needs_review
    assert recovered.conversation_history == [
        {"role": "user", "content": "receptionist"}
    ]
    stop = threading.Event()
    stop.set()
    with pytest.raises(Cancelled):
        turn(tmp_path, old, done, "test", stop=stop)


def test_history(tmp_path):
    db = History(tmp_path)
    mem = turn(tmp_path, Memory(), done, "draft")
    thread = db.save(mem)
    db.star(thread)
    mem.prompt = "edit"
    db.save(mem, thread)
    assert len(db.list(favourite=True)) == 1
    assert len(db.list(thread=thread)) == 2
    assert db.get(db.list("edit", "Coding")[0]["id"])[1] == mem
    db.delete(thread)
    assert not db.list()


def test_rejects_transcript_echo(tmp_path):
    echo = '{"transcript":[{"role":"assistant","content":"hello"}]}'
    with pytest.raises(ValueError, match="echoed"):
        turn(tmp_path, Memory(), done, echo, echo)
    assert (
        turn(tmp_path, Memory(), done, echo, "Write an app.").prompt == "Write an app."
    )


def test_early_completion_and_compound_question(tmp_path):
    state = run(
        Engine(done, "Which industry, and what channel?"),
        Profiles(tmp_path),
        Settings(followups=True),
        Memory(),
        "Build an AI receptionist",
        "turn",
        threading.Event(),
        print,
        print,
    )
    assert state.question == "Which industry?"
    assert not state.ready_to_generate


def test_repeated_question_preserves_answer(tmp_path):
    first = turn(tmp_path, Memory(), ask)
    result = run(
        Engine(ask, ask, "Draft for a dental clinic"),
        Profiles(tmp_path),
        Settings(followups=True),
        first,
        "Dental clinic",
        "turn",
        threading.Event(),
        print,
        print,
    )
    assert result.needs_review and result.prompt == "Draft for a dental clinic"
    assert result.conversation_history[-1]["content"] == "Dental clinic"
    assert len(result.conversation_history) == 3
    assert first.question and not first.prompt


def test_tolerant_variants():
    from app.ai.conversation.interview import parse

    obj = parse(
        '{"objective":"  Build an app ","ready_to_generate":"False","constraints":null,"requirements":"Support Hindi","missing_information":"Which platform?","question":null}'
    )
    assert obj.requirements == ["Support Hindi"] and not obj.ready_to_generate
    assert obj.objective == "Build an app" and obj.question == "Which platform?"


def test_schema_compiles():
    import json
    from llama_cpp.llama_grammar import json_schema_to_gbnf
    from app.ai.conversation.interview import decision_schema

    grammar = json_schema_to_gbnf(json.dumps(decision_schema()))
    assert "objective-kv" in grammar and "ready-to-generate-kv" in grammar


def test_malformed_interview_never_auto_inserts(tmp_path, qtbot, monkeypatch):
    from app.core.controller import Controller
    from app.integrations import desktop

    c = Controller(tmp_path, True)
    try:
        c.voice_session = True
        c.cfg.insertion = c.cfg.autoInsert = True
        c.target = (1, 2)
        calls = []
        monkeypatch.setattr(desktop, "insert", lambda *args: calls.append(args))
        c.handle("done", turn(tmp_path, Memory(), "bad", "{}", "review this"))
        assert (
            c.data["reviewRequired"] and c.data["prompt"] == "review this" and not calls
        )
    finally:
        c.shutdown()
