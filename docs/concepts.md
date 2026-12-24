# Concepts
<!-- agent-hint
covers: entities, intent rules, parses, confidence, and the limits of keyword matching
source: ovos_adapt/engine.py, ovos_adapt/intent.py, ovos_adapt/entity_tagger.py, ovos_adapt/opm.py
generated: no
verify: python3 docs/check_examples.py
see: docs/internals.md, docs/writing-intents.md
-->

This page explains how Adapt decides which intent an utterance belongs to. It
also lists what Adapt cannot match.

## Entities

An **entity** is a word or a phrase with a **type**. You register each form that
a person can say:

```text
type "WeatherKeyword"  ->  "weather", "forecast"
type "Location"        ->  "Seattle", "San Francisco", "Tokyo"
```

When an utterance holds a registered form, Adapt **tags** it. The word `Tokyo`
becomes a tag of type `Location`. By default, the match is exact and does not
depend on letter case. The pipeline has no fuzzy match. It tags registered forms
and the matches of registered regular expressions. It also takes values from the
[intent context](bus-protocol.md#intent-context) of the session.

## Intents

An **intent** is a rule over entity types. You build it with `IntentBuilder`:

```python
from ovos_adapt.intent import IntentBuilder

weather = IntentBuilder("weather.skill:forecast") \
    .require("WeatherKeyword") \
    .require("Location") \
    .optionally("WeatherType") \
    .build()
```

| Rule | Effect |
|---|---|
| `require(type)` | a tag of this type must be present |
| `optionally(type)` | Adapt takes the value when the tag is present |
| `one_of(type, type, ...)` | a tag of at least one of these types must be present |
| `exclude(type)` | a tag of this type rejects the intent |

An intent that fails a rule scores zero and is not returned.

## Parses

Two tags can cover the same words. One answer cannot use both. Adapt builds
**parses**: sets of tags that do not overlap. It checks each intent against a
parse.

## Confidence

Each match has a confidence score. Three things set it:

- The part of the utterance that the tags cover, counted in characters.
- The number of tags that the intent uses.
- The number of tags in the parse. A tag that the intent does not use adds to
  this number and also to the covered part. So it can lower or raise the score.

A short keyword in a long sentence gives a low score. [Internals](internals.md)
gives the formula. The pipeline accepts a score only at or above the threshold
of the pipeline id. See [Configuration](configuration.md).

## Limits

- The words of a phrase such as `turn off` must be adjacent in the utterance.
  `turn the lights off` does not hold the form `turn off`.
- The pipeline does not try to match an utterance of 50 words or more.
- All languages use the same tokenizer, which has English rules for
  contractions.
- A keyword with an English contraction, such as `what's` or `don't`, does not
  match. Register the parts that do not contain the contraction. See
  [issue #102](https://github.com/OpenVoiceOS/ovos-adapt-pipeline-plugin/issues/102).
- The straight apostrophe `'` and the typographic apostrophe `’` are different
  characters. Register both forms. See
  [issue #103](https://github.com/OpenVoiceOS/ovos-adapt-pipeline-plugin/issues/103).
- With many skills, the flat pipeline can return no match for an utterance that
  has extra words. See
  [issue #65](https://github.com/OpenVoiceOS/ovos-adapt-pipeline-plugin/issues/65).

---

[Home](index.md) · [Quickstart →](quickstart.md)
