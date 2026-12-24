[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE.md)

# Adapt intent pipeline plugin
<!-- agent-hint
covers: what the plugin does, install, one engine example, the pipeline ids and thresholds
source: pyproject.toml, ovos_adapt/opm.py, ovos_adapt/engine.py, ovos_adapt/intent.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) pipeline plugin matches
keyword intents with the Adapt parser. A skill registers keywords and a rule.
The plugin returns the intent whose rule the utterance satisfies, together
with the matched keywords. Matching needs no training step and no model file.

The repository holds a fork of the
[MycroftAI/adapt](https://github.com/MycroftAI/adapt) parser. The package name
is `ovos-adapt-parser` and the Python import name is `ovos_adapt`.

## Install

```bash
uv pip install --prerelease=allow ovos-adapt-parser
```

The `--prerelease=allow` flag is necessary for the behaviour in these pages: the
stable release on PyPI has only the flat pipeline and does not read the
OVOS-INTENT-4 topics.

Run the command in the environment that runs OpenVoiceOS, then restart
OpenVoiceOS. The `plugins` extra of `ovos-core` depends on this package.

## Example

The engine works with no messagebus.

```python
from ovos_adapt.engine import IntentDeterminationEngine
from ovos_adapt.intent import IntentBuilder

engine = IntentDeterminationEngine()
engine.register_entity("play", "PlayVerb")
engine.register_entity("the big bang theory", "Television Show")
engine.register_intent_parser(
    IntentBuilder("play television intent")
    .require("PlayVerb")
    .require("Television Show")
    .build())

intent = next(engine.determine_intent("play the big bang theory"))
print(intent["intent_type"])      # play television intent
print(intent["PlayVerb"])         # play
print(intent["Television Show"])  # the big bang theory
```

To match an utterance through the pipeline plugin, read the
[quickstart](docs/quickstart.md). The [`examples/`](examples) folder holds
command line scripts.

## Configuration

The plugin adds three ids for the `intents.pipeline` list of `mycroft.conf`:
`ovos-adapt-pipeline-plugin-high`, `ovos-adapt-pipeline-plugin-medium` and
`ovos-adapt-pipeline-plugin-low`. The default OpenVoiceOS pipeline runs the
`-high` and `-medium` ids.

Each id accepts a match only at or above its threshold:

```json
{
  "intents": {
    "ovos-adapt-pipeline-plugin": {
      "conf_high": 0.65,
      "conf_med": 0.45,
      "conf_low": 0.25
    }
  }
}
```

| Key | Default | Effect |
|---|---|---|
| `conf_high` | `0.65` | the lowest confidence that the `-high` id accepts |
| `conf_med` | `0.45` | the lowest confidence that the `-medium` id accepts |
| `conf_low` | `0.25` | the lowest confidence that the `-low` id accepts |

The package holds two more pipeline plugins that keep a separate engine for
each skill. See [Pipeline variants](docs/pipelines.md).

## Documentation

| Page | What you get there |
|---|---|
| [Documentation index](docs/index.md) | all pages in reading order |
| [Concepts and limits](docs/concepts.md) | keywords, rules, confidence, and what does not match |
| [Quickstart](docs/quickstart.md) | one utterance matched through the pipeline plugin |
| [Writing intents](docs/writing-intents.md) | vocabulary, rules, regex entities, engine methods |
| [Configuration](docs/configuration.md) | pipeline ids, config keys, languages, intent context |
| [Pipeline variants](docs/pipelines.md) | flat, domain and hierarchical plugins |
| [Bus protocol](docs/bus-protocol.md) | the messages that the plugin reads and sends |
| [Internals](docs/internals.md) | tagging, the confidence formula, debugging |
| [Engine comparison](docs/benchmark.md) | the script that compares the three engines |
| [OVOS technical manual: Adapt pipeline](https://openvoiceos.github.io/beta-technical-manual/adapt-pipeline/) | where Adapt stands in the OpenVoiceOS pipeline |

## Related projects

- [ovos-plugin-manager](https://github.com/OpenVoiceOS/ovos-plugin-manager) finds and loads this plugin.
- [ovos-padatious-pipeline-plugin](https://github.com/OpenVoiceOS/ovos-padatious-pipeline-plugin) matches intents that a skill defines with example sentences.
- [ovos-workshop](https://github.com/OpenVoiceOS/ovos-workshop) is the skill framework that sends vocabulary and intents to this plugin.

## Credits

Sean Fitzgerald is the author of the Adapt parser. The parser comes from
[MycroftAI/adapt](https://github.com/MycroftAI/adapt), from Mycroft AI.

## License

Apache License 2.0. See [LICENSE.md](LICENSE.md).
