# Writing intents
<!-- agent-hint
covers: register vocabulary and regex entities, build intents, call the engine
source: ovos_adapt/engine.py, ovos_adapt/intent.py
generated: no
verify: python3 docs/check_examples.py
see: docs/concepts.md, docs/bus-protocol.md
-->

This page shows how to define vocabulary and intents, and lists the methods of
the engine.

## A complete example

```python
from ovos_adapt.engine import IntentDeterminationEngine
from ovos_adapt.intent import IntentBuilder

engine = IntentDeterminationEngine()

for word in ["turn on", "switch on"]:
    engine.register_entity(word, "OnKeyword")
for word in ["turn off", "switch off"]:
    engine.register_entity(word, "OffKeyword")
for word in ["light", "lights", "lamp"]:
    engine.register_entity(word, "LightKeyword")
for word in ["kitchen", "bedroom", "hallway"]:
    engine.register_entity(word, "RoomKeyword")

for name, action in [("lights:on", "OnKeyword"), ("lights:off", "OffKeyword")]:
    engine.register_intent_parser(
        IntentBuilder(name)
        .require(action)
        .require("LightKeyword")
        .optionally("RoomKeyword")
        .build())

intents = engine.determine_intent("switch on the kitchen lights", num_results=100)
best = max(intents, key=lambda i: i["confidence"], default=None)
if best:
    print(best["intent_type"], best.get("RoomKeyword"))
```

## Vocabulary

Register each form that a person can say: plurals, synonyms and verb forms.

A value can use template syntax. `(a|b)` gives alternatives and `[text]` gives
an optional part. The engine registers each sentence that the template
describes.

```python
engine.register_entity("turn (on|off) the [bright] lights", "LightCommand")
```

`alias_of` reports one form as another value:

```python
engine.register_entity("NYC", "City", alias_of="New York")
```

A `require` or `optionally` slot reports `New York` for the utterance word
`NYC`. A `one_of` slot does not apply `alias_of`: it reports the matched text in
lower case.

## Intents

```python
media = IntentBuilder("media.skill:stop") \
    .one_of("StopKeyword", "PauseKeyword") \
    .require("MediaKeyword") \
    .exclude("QuestionKeyword") \
    .build()
```

`require` and `optionally` take a second argument, the name of the slot in the
result. The default is the entity type. Call `one_of` once for each group.

Name an intent `skill_id:intent_name`. The pipeline reads the skill id from the
part before the colon.

## Regular expressions

Use a regular expression for a value that you cannot list, such as a number.
The name of each named group is an entity type.

```python
engine.register_regex_entity(r"for (?P<Duration>\d+) minutes")
```

The utterance `set a timer for 10 minutes` gives a `Duration` tag with the value
`10`. The engine lowers the case of an utterance before it tags it, so a value
from a regular expression is in lower case. A regex tag has a confidence of
`0.5`, and a registered word has `1.0`.

## The result

`determine_intent` yields dictionaries. Each one has `intent_type`,
`confidence`, `target` and one key for each filled slot. With
`include_tags=True` it also has `__tags__`.

The engine yields only intents with a confidence above zero. `num_results` is
the number of parses that the engine checks. With the default of `1`, an intent
that needs another parse is not found. The flat pipeline plugin passes `100`.
The domain and hierarchical plugins pass `1`. The results are not always in
order of confidence, so take the maximum.

## Engine methods

| Method | Use |
|---|---|
| `register_entity(entity_value, entity_type, alias_of=None)` | add a word or a phrase |
| `register_regex_entity(regex_str)` | add a regular expression |
| `register_intent_parser(intent_parser)` | add an intent; raises `ValueError` for another object |
| `determine_intent(utterance, num_results=1, include_tags=False, context_manager=None, excluded_intents=())` | yield the matches; `excluded_intents` holds the names of intents to leave out |
| `drop_intent_parser(parser_names)` | remove intents by name |
| `drop_entity(entity_type=None, match_func=None)` | remove the values of a type |
| `drop_regex_entity(entity_type=None, match_func=None)` | remove regular expressions by group name |

## In a skill

A skill built with `ovos-workshop` does not call the engine. It registers `.voc`
and `.rx` files and `IntentBuilder` rules, and `ovos-workshop` sends them on the
messagebus. See [Bus protocol](bus-protocol.md).

---

[← Quickstart](quickstart.md) · [Home](index.md) · [Configuration →](configuration.md)
