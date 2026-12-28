# Quickstart: match an utterance through the pipeline
<!-- agent-hint
covers: register a keyword intent on a bus and match one utterance with AdaptPipeline
source: ovos_adapt/opm.py, test/test_intent4_spec.py
generated: no
verify: python3 docs/check_examples.py
see: docs/writing-intents.md, docs/bus-protocol.md
-->

This page shows one utterance and its match, from registration to result. The
[README](../README.md) gives the install command.

## Example

The script uses `FakeBus`, an in-process bus from `ovos-utils`. It registers one
keyword intent and asks the pipeline for a match.

```python
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_adapt.opm import AdaptPipeline

bus = FakeBus()
pipeline = AdaptPipeline(bus)

bus.emit(Message("ovos.intent.register.keyword", {
    "skill_id": "lighting.skill",
    "intent_name": "set_brightness",
    "lang": "en-US",
    "required": [
        {"name": "set", "samples": ["set", "change", "adjust"]},
        {"name": "brightness", "samples": ["brightness", "light level"]},
    ],
}, {"skill_id": "lighting.skill"}))

match = pipeline.match_low(["set the brightness"], "en-US",
                           Message("recognizer_loop:utterance"))
print(match.match_type)  # lighting.skill:set_brightness
print(match.skill_id)    # lighting.skill
```

The plugin keeps one engine for each configured language. The example needs
`en-US`, the default value of `lang`.

## Steps

1. The registration names two vocabularies, `set` and `brightness`, and makes
   both required.
2. The plugin adds the skill id to each vocabulary name, so two skills can use
   the same name.
3. The utterance holds `set` and `brightness`, so the rule is satisfied.
4. The result has `match_type` `lighting.skill:set_brightness`. The part before
   the colon is the `skill_id`.

The utterance `set the volume` gives no match, because no word of the
`brightness` vocabulary occurs in it.

## In a running OpenVoiceOS

A skill does not call the plugin. `ovos-workshop` reads the `.voc` files of the
skill and sends the registrations on the messagebus. The intent service calls
`match_high`, `match_medium` or `match_low` for each id in the pipeline list.
See [Configuration](configuration.md).

---

[← Concepts](concepts.md) · [Home](index.md) · [Writing intents →](writing-intents.md)
