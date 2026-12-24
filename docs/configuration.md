# Configuration
<!-- agent-hint
covers: pipeline ids, thresholds, config sections, languages, intent context, blacklists
source: ovos_adapt/opm.py
generated: no
verify: python3 docs/check_examples.py
see: docs/pipelines.md, docs/bus-protocol.md
-->

This page lists what you can set in `mycroft.conf` for the Adapt pipeline.

## Pipeline ids

The `intents.pipeline` list sets the order of the matching stages. The flat
plugin gives three ids:

| Pipeline id | Threshold key | In the default OpenVoiceOS pipeline |
|---|---|---|
| `ovos-adapt-pipeline-plugin-high` | `conf_high` | yes |
| `ovos-adapt-pipeline-plugin-medium` | `conf_med` | yes |
| `ovos-adapt-pipeline-plugin-low` | `conf_low` | no |

The intent service asks each stage in the order of the list and takes the first
match that it accepts. To add the `-low` id, add it to your list and keep the other stages.

## Thresholds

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
| `conf_high` | `0.65` | the lowest confidence that `match_high` accepts |
| `conf_med` | `0.45` | the lowest confidence that `match_medium` accepts |
| `conf_low` | `0.25` | the lowest confidence that `match_low` accepts |

A value of `0` selects the default. The three ids use the same score, so keep
`conf_low <= conf_med <= conf_high`.

The flat plugin reads `intents.adapt` only when the
`intents.ovos-adapt-pipeline-plugin` section is absent or empty. The other two
plugins have their own sections, see [Pipeline variants](pipelines.md).

The plugin does not try to match an utterance of 50 words or more. No config key
changes this limit.

## Languages

The plugin creates one engine for `lang` and one for each entry of
`secondary_langs`. It adds each intent to every engine. It puts vocabulary and
an utterance into the engine of the closest configured language. It drops
vocabulary for a language that is not close to a configured language.

## Intent context

The session field `intent_context` can fill a keyword and can gate an intent.
[Bus protocol](bus-protocol.md) gives the rules.

After a match, the plugin writes a matched keyword into the session context only
in two cases: `context.greedy` is `true`, or `context.keywords` lists the entity
type. Both settings are off by default.

## Blacklists

The plugin skips an intent that `blacklisted_intents` of the session lists, and
an intent of a skill that `blacklisted_skills` lists. When the best intent for
an utterance is on a list, the plugin does not take the second best intent for
that utterance.

## Tuning

- **The assistant acts on casual speech.** Raise `conf_high` and `conf_med`, or
  add `require` rules to the intent.
- **A command does not match.** Make sure that the utterance holds a registered
  form for each required type.
- **A correct match has a low score.** Register longer forms, or add
  `optionally` rules that cover more of the utterance.

---

[← Writing intents](writing-intents.md) · [Home](index.md) · [Pipeline variants →](pipelines.md)
