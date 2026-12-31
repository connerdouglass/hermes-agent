"""A scheduled run's first message shows the job's own prompt; the model still reads the whole frame."""

from session_rules.typed_ask import typed_ask_view


def test_a_run_stamps_the_jobs_prompt_on_its_first_row(tmp_path, monkeypatch, cron_owner):
    import run_agent
    from agent.turn_context import _stage_turn_user_message
    from cron import scheduler
    from cron.jobs import create_job

    home = tmp_path / ".hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    seen = []

    class Agent:
        session_id = "run"

        def __init__(self, *args, **kwargs):
            pass

        def run_conversation(self, prompt, *args, **kwargs):
            seen.append((prompt, _stage_turn_user_message(self, prompt, None, None, None, None, None)[0]))
            return {"final_response": "done", "completed": True}

    monkeypatch.setattr(run_agent, "AIAgent", Agent)
    monkeypatch.setattr("hermes_cli.runtime_provider.resolve_runtime_provider",
                        lambda **kwargs: {"provider": "openai", "api_key": "fixture"})
    ok, _output, _final, error = scheduler.run_job(create_job(prompt="Sum up my inbox", schedule="0 8 * * *"))
    assert ok, error
    (prompt, row), = seen
    assert prompt.startswith("[IMPORTANT: You are running as a scheduled cron job.")
    assert row["content"] == prompt
    assert typed_ask_view(row)["content"] == "Sum up my inbox"
