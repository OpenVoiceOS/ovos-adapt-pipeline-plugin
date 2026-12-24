# Bus protocol
<!-- agent-hint
covers: registration, control and query messages, intent context, the match result
source: ovos_adapt/opm.py
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md
-->

This page lists the messages that the plugin reads and sends. Use it to write a
skill framework or to find why a registration has no effect.

## Legacy registration

`register_vocab` and `detach_skill` take the skill id from `context.skill_id`.

| Legacy topic | Data fields | Effect |
|---|---|---|
| `register_vocab` | `entity_value`, `entity_type`, `alias_of`, `lang`; or `regex`, `lang` | adds one word, phrase or regular expression |
| `register_intent` | `name`, `requires`, `at_least_one`, `optional`, `excludes`, `requires_context`, `excludes_context` | adds an intent in each language |
| `detach_intent` | `intent_name` | removes one intent |
| `detach_skill` | none | removes the intents and vocabulary of the skill |

The plugin drops `register_vocab` and `detach_skill` when `context.skill_id` is
absent. It drops `register_vocab` with no `regex` when `entity_value` or
`entity_type` is absent.

## OVOS-INTENT-4 registration

The data field `skill_id` names the skill that the message acts on.
`context.skill_id` names the sender. The two can differ.

| Spec topic | Data fields | Effect |
|---|---|---|
| `ovos.intent.register.keyword` | `skill_id`, `intent_name`, `lang`, `required`, `optional`, `one_of`, `excluded`, `requires_context`, `excludes_context` | adds the vocabulary and the intent |
| `ovos.entity.register` | `skill_id`, `entity_name`, `samples`, `lang` | adds the values of one entity |
| `ovos.intent.deregister` | `skill_id`, `intent_name` | removes one intent |
| `ovos.entity.deregister` | `skill_id`, `entity_name` | removes the values of one entity |
| `ovos.skill.deregister` | `skill_id` | removes the intents and vocabulary of the skill |
| `ovos.intent.enable` | `skill_id`, `intent_name` | takes the intent out of `blacklisted_intents` of the session |
| `ovos.intent.disable` | `skill_id`, `intent_name` | adds the intent to `blacklisted_intents` of the session |

A vocabulary in `required`, `optional`, `one_of` or `excluded` is an object with
`name` and `samples`. `one_of` is a list of groups.

The plugin ignores a keyword registration when `skill_id` or `intent_name` is
absent, or when `required` and `one_of` are both empty. When a `required`
vocabulary has no `name` or no `samples`, the plugin does not add the intent.
The `required` vocabularies before that one stay registered.

## Query messages

| Query topic | Reply topic | Reply data |
|---|---|---|
| `intent.service.adapt.get` | `intent.service.adapt.reply` | `intent`: the match data, or `null` |
| `intent.service.adapt.manifest.get` | `intent.service.adapt.manifest` | `intents`: the registered intents |
| `intent.service.adapt.vocab.manifest.get` | `intent.service.adapt.vocab.manifest` | `vocab`: the vocabulary registrations |

`intent.service.adapt.get` takes `utterance` and `lang`. It applies no
threshold. A detach does not remove entries from the vocabulary manifest.

## Intent context

The plugin follows OVOS-CONTEXT-1 for the session field `intent_context`.

- **Gates.** An intent can declare `requires_context` and `excludes_context`. A
  plain string names a key of the skill, stored as `<skill_id>:<key>`. An object
  `{"key": "...", "scope": "shared"}` names a shared key.
- **Keywords.** A live entry with a text value fills a keyword of the same name.
  A value in the utterance wins over the context value. The utterance must hold
  at least one registered word or phrase, or a match of a registered regular
  expression.

## The match result

The tier methods return an `IntentHandlerMatch`:

- `match_type` is the intent name, `skill_id:intent_name`.
- `skill_id` is the part before the colon.
- `utterance` is the text that matched.
- `match_data` holds `intent_type`, `confidence`, `target`, `utterance`,
  `__tags__` and one key for each filled slot.

A slot key of a skill intent is the entity type, which starts with the skill id.
In that prefix, `.` and `-` become `_`.

## Limits

- `ovos.intent.deregister` ignores `lang` and removes the intent in all
  languages. See
  [issue #73](https://github.com/OpenVoiceOS/ovos-adapt-pipeline-plugin/issues/73).
- The plugin does not apply all the OVOS-INTENT-4 §5.3 checks on a registration.
  See
  [issue #74](https://github.com/OpenVoiceOS/ovos-adapt-pipeline-plugin/issues/74).
- In the domain and hierarchical plugins, `ovos.entity.deregister` raises an
  error and removes nothing.
- `ovos.intent.disable` can fail to stop a match. See
  [issue #97](https://github.com/OpenVoiceOS/ovos-adapt-pipeline-plugin/issues/97).

---

[← Pipeline variants](pipelines.md) · [Home](index.md) · [Internals →](internals.md)
