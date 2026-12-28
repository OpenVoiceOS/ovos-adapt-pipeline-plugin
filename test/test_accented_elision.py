"""A keyword with an apostrophe or a hyphen beside an accented letter matches."""
import pytest

from ovos_adapt.engine import DomainIntentDeterminationEngine, IntentDeterminationEngine
from ovos_adapt.intent import IntentBuilder


def _keyword_found(utterance, keywords, engine_class=IntentDeterminationEngine):
    """The keyword that the engine finds in ``utterance``, or None."""
    engine = engine_class()
    for keyword in keywords:
        engine.register_entity(keyword, "Word")
    engine.register_intent_parser(IntentBuilder("Test").require("Word").build())
    intent = next(engine.determine_intent(utterance), None)
    return intent["Word"] if intent else None


@pytest.mark.parametrize("engine_class", [IntentDeterminationEngine,
                                          DomainIntentDeterminationEngine])
@pytest.mark.parametrize("mark", ["'", "’"])
@pytest.mark.parametrize("keyword, utterance", [
    ("s'échapper", "je veux s'échapper d'ici"),
    ("jusqu'à", "répéter jusqu'à demain"),
    ("l'été", "j'aime l'été"),
    ("d'où", "d'où viens tu"),
    ("aujourd'hui", "quel temps aujourd'hui"),
    ("l'àvia", "truca a l'àvia"),
    ("c'è", "c'è tempesta"),
    ("c'è tempesta", "oggi c'è tempesta"),
    ("dov'è", "dov'è la torre"),
    ("п'ять", "постав п'ять хвилин"),
    ("kū'oko'a", "he lā kū'oko'a"),
])
def test_a_keyword_with_an_apostrophe(keyword, utterance, mark, engine_class):
    keyword, utterance = (text.replace("'", mark) for text in (keyword, utterance))
    assert _keyword_found(utterance, [keyword], engine_class) == keyword


@pytest.mark.parametrize("letter", "àáâãäåæçèéêëìíîïñòóôõöøùúûüýœšžабвαβγ")
def test_each_letter_that_is_not_ascii(letter):
    keyword = f"l'{letter}bc"
    assert _keyword_found(f"xx {keyword} yy", [keyword]) == keyword


def test_a_hyphen_before_an_accented_letter():
    assert _keyword_found("la météo à saint-étienne demain", ["saint-étienne"]) == "saint-étienne"


def test_the_noun_after_an_elided_article_still_matches():
    assert _keyword_found("éteins l'éclairage", ["éclairage"]) == "éclairage"


def test_a_part_of_a_word_does_not_match():
    assert _keyword_found("je veux s'échapper", ["s'é"]) is None


@pytest.mark.parametrize("utterance, tokens", [
    ("what's the time", ["what", "'s", "the", "time"]),
    ("don't stop", ["do", "n't", "stop"]),
    ("the dogs' bowl", ["the", "dogs", "'", "bowl"]),
    ("it is five o'clock", ["it", "is", "five", "o'clock"]),
    ("what’s the time", ["what’s", "the", "time"]),
    ("don’t stop", ["don’t", "stop"]),
    ("l’été", ["l’été"]),
])
def test_the_tokens_do_not_change(utterance, tokens):
    assert IntentDeterminationEngine().tokenizer.tokenize(utterance) == tokens
