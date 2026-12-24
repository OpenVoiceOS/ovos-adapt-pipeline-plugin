"""OVOS-INTENT-4 §8.5: the sessions that ``ovos.intent.disable`` reaches."""
from contextlib import suppress
from threading import Thread

import pytest
from ovos_bus_client.message import Message
from ovos_bus_client.session import Session, SessionManager
from ovos_spec_tools import SpecMessage
from ovos_utils.fakebus import FakeBus

from ovos_adapt.opm import (AdaptPipeline, DomainAdaptPipeline,
                            HierarchicalAdaptPipeline)

SKILL = "music.skill"
LABEL = f"{SKILL}:play_music"


def context(session_id=None):
    """Message context of the default session, or of a named one."""
    ctx = {"skill_id": SKILL}
    if session_id:
        ctx["session"] = Session(session_id).serialize()
    return ctx


def register(pipeline, intent_name="play_music", samples=("play music",)):
    pipeline.bus.emit(Message(SpecMessage.INTENT_REGISTER_KEYWORD, {
        "skill_id": SKILL, "intent_name": intent_name, "lang": "en-US",
        "required": [{"name": "Play", "samples": list(samples)}],
        "optional": [], "one_of": [], "excluded": []}, context()))


def toggle(pipeline, topic, session_id=None, extra=None):
    pipeline.bus.emit(Message(topic, {
        "skill_id": SKILL, "intent_name": "play_music", "lang": "en-US",
        **(extra or {})}, context(session_id)))


def matched_intent(pipeline, session_id=None):
    message = Message(SpecMessage.UTTERANCE,
                      {"utterances": ["play music"]}, context(session_id))
    match = pipeline.match_high(["play music"], "en-US", message)
    return match and match.match_type


def matches(pipeline, session_id=None):
    return matched_intent(pipeline, session_id) is not None


@pytest.fixture(autouse=True)
def clean_default_session():
    """The default session is one object for the whole process."""
    SessionManager.default_session.blacklisted_intents = []
    yield
    SessionManager.default_session.blacklisted_intents = []


@pytest.fixture(params=[AdaptPipeline, DomainAdaptPipeline,
                        HierarchicalAdaptPipeline])
def pipeline(request):
    pipeline = request.param(FakeBus())
    register(pipeline)
    yield pipeline
    pipeline.shutdown()


def test_disable_on_default_session_is_device_wide(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    assert not matches(pipeline)
    assert not matches(pipeline, "sat-1")

    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert matches(pipeline)
    assert matches(pipeline, "sat-1")


def test_disable_on_named_session_stays_in_that_session(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE, "sat-1")
    assert not matches(pipeline, "sat-1")
    assert matches(pipeline, "sat-2")
    assert matches(pipeline)

    toggle(pipeline, SpecMessage.INTENT_ENABLE, "sat-1")
    assert matches(pipeline, "sat-1")


def test_disable_applies_to_an_utterance_that_matched_before(pipeline):
    assert matches(pipeline)
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    assert not matches(pipeline)


def test_disabled_intent_does_not_hide_the_next_best_intent(pipeline):
    """The disabled intent leaves the candidates, so an equal one can win."""
    register(pipeline, "resume_music")
    assert matched_intent(pipeline) == LABEL
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    assert matched_intent(pipeline) == f"{SKILL}:resume_music"


def test_enable_on_named_session_keeps_the_default_disable(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    toggle(pipeline, SpecMessage.INTENT_ENABLE, "sat-1")
    assert not matches(pipeline, "sat-1")


def test_enable_on_default_session_keeps_the_named_disable(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE, "sat-1")
    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert not matches(pipeline, "sat-1")
    assert matches(pipeline)


def test_disable_leaves_the_session_field_alone(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    assert not SessionManager.default_session.blacklisted_intents


def test_enable_does_not_lift_a_session_blacklist(pipeline):
    SessionManager.default_session.blacklisted_intents = [LABEL]
    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert SessionManager.default_session.blacklisted_intents == [LABEL]
    assert not matches(pipeline)


def test_disable_of_an_unregistered_intent_is_a_noop(pipeline):
    pipeline.detach_skill(SKILL)
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    register(pipeline)
    assert matches(pipeline)


def test_registration_keeps_the_disable(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    register(pipeline)
    assert not matches(pipeline)


@pytest.mark.parametrize("session_id", [None, "sat-1"])
@pytest.mark.parametrize("topic", [SpecMessage.INTENT_DEREGISTER,
                                   SpecMessage.SKILL_DEREGISTER])
def test_deregistration_resets_the_disable(pipeline, topic, session_id):
    toggle(pipeline, SpecMessage.INTENT_DISABLE, session_id)
    toggle(pipeline, topic)
    register(pipeline)
    assert matches(pipeline, session_id)


def test_session_id_in_the_data_is_ignored(pipeline):
    """The session comes from the context only (§11.1)."""
    toggle(pipeline, SpecMessage.INTENT_DISABLE, "sat-1", {"session_id": "sat-2"})
    assert not matches(pipeline, "sat-1")
    assert matches(pipeline, "sat-2")

    toggle(pipeline, SpecMessage.INTENT_ENABLE, "sat-1", {"session_id": "sat-2"})
    assert matches(pipeline, "sat-1")


def test_deregistration_keeps_the_disable_of_other_intents(pipeline):
    register(pipeline, "resume_music")
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    pipeline.detach_intent(f"{SKILL}:resume_music")
    pipeline.detach_skill("music")
    assert not matches(pipeline)
    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert matches(pipeline)


def test_deregistration_during_a_disable_leaves_no_disabled_state(pipeline):
    """Bus handlers run concurrently. A deregistration that starts after the
    disable found the intent must still reset the state (§8.1)."""
    threads = []

    class Keywords(dict):
        def __contains__(self, label):
            found = super().__contains__(label)
            if not threads:
                threads.append(Thread(target=pipeline.detach_intent, args=(LABEL,)))
                threads[0].start()
                threads[0].join(0.5)
            return found

    pipeline._intent_keywords = Keywords(pipeline._intent_keywords)
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    threads[0].join(10)
    register(pipeline)
    assert matches(pipeline)


@pytest.fixture
def disable_while_storing(pipeline, monkeypatch):
    """Send a disable after each vocabulary sample that is stored."""
    store = pipeline.register_vocabulary

    def store_then_disable(*args, **kwargs):
        store(*args, **kwargs)
        toggle(pipeline, SpecMessage.INTENT_DISABLE)

    pipeline.detach_skill(SKILL)
    monkeypatch.setattr(pipeline, "register_vocabulary", store_then_disable)
    yield
    monkeypatch.undo()


def test_disable_during_the_registration_is_kept(pipeline, disable_while_storing):
    register(pipeline)
    assert not matches(pipeline)
    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert matches(pipeline)


@pytest.mark.parametrize("samples", [[], ["play music", 5]])
def test_failed_registration_leaves_no_disabled_state(
        pipeline, disable_while_storing, monkeypatch, samples):
    """A registration that fails registers nothing that a disable can act on."""
    with suppress(TypeError):
        register(pipeline, samples=samples)
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    monkeypatch.undo()
    register(pipeline)
    assert matches(pipeline)


def test_failed_second_registration_keeps_the_disable(pipeline):
    toggle(pipeline, SpecMessage.INTENT_DISABLE)
    with suppress(TypeError):
        register(pipeline, samples=["play music", 5])
    assert not matches(pipeline)
    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert matches(pipeline)


def test_failed_registration_keeps_the_disable_of_a_parallel_one(pipeline, monkeypatch):
    """Two languages of one intent register at the same time, and one fails."""
    store = pipeline.register_vocabulary

    def fail_in_between(*args, **kwargs):
        monkeypatch.undo()
        toggle(pipeline, SpecMessage.INTENT_DISABLE)
        with suppress(TypeError):
            register(pipeline, samples=[5])
        store(*args, **kwargs)

    pipeline.detach_skill(SKILL)
    monkeypatch.setattr(pipeline, "register_vocabulary", fail_in_between)
    register(pipeline)
    assert not matches(pipeline)
    toggle(pipeline, SpecMessage.INTENT_ENABLE)
    assert matches(pipeline)
