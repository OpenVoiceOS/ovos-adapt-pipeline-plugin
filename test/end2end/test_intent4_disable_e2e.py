"""OVOS-INTENT-4 §8.5 end to end: a disable reaches the sessions of its scope.

Two satellites send an utterance through the intent service, each with a named
session and its device name in ``source``.
"""
import pytest

pytest.importorskip("ovoscope", reason="ovoscope not installed; skipping E2E tests")

from ovos_bus_client.message import Message  # noqa: E402
from ovos_bus_client.session import Session  # noqa: E402
from ovos_spec_tools import SpecMessage  # noqa: E402
from ovoscope import DEFAULT_IGNORED, CaptureSession, get_minicroft  # noqa: E402

SKILL = "music.skill"
IDENTITY = {"skill_id": SKILL, "intent_name": "play_music", "lang": "en-US"}
SESSIONS = {"sat-7": "abc", "sat-8": "def"}  # device name: session id


@pytest.fixture(scope="module", params=["ovos-adapt-pipeline-plugin",
                                        "ovos-adapt-domain-pipeline-plugin",
                                        "ovos-adapt-hierarchical-pipeline-plugin"])
def minicroft(request):
    minicroft = get_minicroft([], default_pipeline=[request.param])

    def answer(message):
        minicroft.bus.emit(message.forward(SpecMessage.SPEAK, {"utterance": "playing"}))
        # the signal with which a skill tells ovos-core that its handler ended
        minicroft.bus.emit(message.forward("mycroft.skill.handler.complete", IDENTITY))

    minicroft.bus.on(f"{SKILL}:play_music", answer)
    yield minicroft
    minicroft.stop()


@pytest.fixture(autouse=True)
def registration(minicroft):
    minicroft.bus.emit(Message(SpecMessage.INTENT_REGISTER_KEYWORD, {
        **IDENTITY, "required": [{"name": "Play", "samples": ["play music"]}],
        "optional": [], "one_of": [], "excluded": []}, {"skill_id": SKILL}))
    yield
    minicroft.bus.emit(Message(SpecMessage.SKILL_DEREGISTER, {"skill_id": SKILL},
                               {"skill_id": SKILL}))


def toggle(minicroft, topic, session_id):
    minicroft.bus.emit(Message(topic, IDENTITY, {
        "source": "admin-tool", "session": Session(session_id).serialize()}))


def is_answered(minicroft, device):
    """Send the utterance as ``device``. Is the answer spoken to that device?"""
    session_id = SESSIONS[device]
    # ovoscope sends this topic from a timer, so it can arrive in the next capture
    capture = CaptureSession(minicroft, ignore_messages=DEFAULT_IGNORED + [
        "recognizer_loop:audio_output_end"])
    capture.capture(Message(
        SpecMessage.UTTERANCE, {"utterances": ["play music"], "lang": "en-US"},
        {"source": device, "destination": "skills",
         "session": Session(session_id).serialize()}), timeout=20)
    messages = capture.finish()
    assert not capture.timed_out
    for message in messages:
        context = message.context
        assert context["session"]["session_id"] == session_id, message.msg_type
        assert device in (context.get("source"), context.get("destination")), message.msg_type
    speech = [m for m in messages if m.msg_type == SpecMessage.SPEAK]
    assert all(m.context["destination"] == device for m in speech)
    return bool(speech)


def test_disable_of_one_satellite(minicroft):
    assert is_answered(minicroft, "sat-7")
    toggle(minicroft, SpecMessage.INTENT_DISABLE, "abc")
    assert not is_answered(minicroft, "sat-7")
    assert is_answered(minicroft, "sat-8")

    toggle(minicroft, SpecMessage.INTENT_ENABLE, "abc")
    assert is_answered(minicroft, "sat-7")


def test_disable_of_the_default_session_reaches_the_satellites(minicroft):
    toggle(minicroft, SpecMessage.INTENT_DISABLE, "default")
    assert not is_answered(minicroft, "sat-7")
    assert not is_answered(minicroft, "sat-8")

    toggle(minicroft, SpecMessage.INTENT_ENABLE, "default")
    assert is_answered(minicroft, "sat-7")
    assert is_answered(minicroft, "sat-8")
