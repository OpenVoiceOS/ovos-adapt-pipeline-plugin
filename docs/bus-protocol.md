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
| `detach_intent` | `intent_name`: the full name, `<skill_id>:<intent_name>` | removes one intent |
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
| `ovos.intent.enable` | `skill_id`, `intent_name` | makes a disabled intent match again ([rules](#disable-and-enable-an-intent)) |
| `ovos.intent.disable` | `skill_id`, `intent_name` | stops the intent from matching ([rules](#disable-and-enable-an-intent)) |

A vocabulary in `required`, `optional`, `one_of` or `excluded` is an object with
`name` and `samples`. `one_of` is a list of groups.

The plugin ignores a keyword registration when `skill_id` or `intent_name` is
absent, or when `required` and `one_of` are both empty. When a `required`
vocabulary has no `name` or no `samples`, the plugin does not add the intent.
The `required` vocabularies before that one stay registered.

## Disable and enable an intent

`ovos.intent.disable` stops an intent from matching, and `ovos.intent.enable`
makes it match again. Any component can send them, for example an admin tool.
`message.data` for both needs these two fields. The plugin ignores a message
without one of them.

| Field | Meaning |
|---|---|
| `skill_id` | the skill that owns the intent, not the sender |
| `intent_name` | the intent's name, without the `skill_id:` prefix |

### Normal OVOS skills

Normal OVOS skills use the `ovos-workshop` library. This includes the skills
that you install from a store or with `pip`. Such a skill also listens for these
two messages, and it looks only at `intent_name`:

- On a disable, each loaded skill that has an intent with this name removes the
  intent. It does this also when `skill_id` names another skill.
- The intent then stops in every session, and the manifest messages below do not
  list it. You cannot stop it for one satellite only.
- An enable under any session restores it.

### Intents of other components

The rules below apply to intents that other components register, for example a
skill framework of your own. The session in `message.context` sets the scope.
The `default` session is the local device. A named session belongs to one
client, for example a satellite.

| `message.context` | The intent stops matching |
|---|---|
| `{"session": {"session_id": "default"}}` | in every session, satellites included |
| `{"session": {"session_id": "kitchen"}}` | in the session `kitchen` only |

To stop an intent in the whole house, always write the `default` session. A
message that reaches the plugin without a session also counts as `default`. But
a bus client that has its own session adds that session to each message that has
none, and the intent then stops in that session only.

`kitchen` stands for the `session_id` in the context of a message that the
client sent. It must be inside `session`: the context
`{"session_id": "kitchen"}` has no session.

In this example, `bus` is a connected `MessageBusClient`:

```python
from ovos_bus_client.message import Message

data = {"skill_id": "music.framework", "intent_name": "play_music"}
context = {"session": {"session_id": "kitchen"}}

# stop the intent in the session "kitchen"
bus.emit(Message("ovos.intent.disable", data, context))

# later: make it match again
bus.emit(Message("ovos.intent.enable", data, context))
```

An enable cancels only a disable that was sent under the same session. For
example, an enable under `kitchen` does not cancel a disable under `default`.

- The plugin keeps the registration of a disabled intent. A second registration
  keeps the intent disabled.
- `detach_intent`, `detach_skill`, `ovos.intent.deregister` and
  `ovos.skill.deregister` clear the disabled state in all sessions. A restart
  of the plugin does the same.
- A disable for an intent that is not registered has no effect. After a
  restart, send the disable again when the skill has registered its intent.
- Both messages apply to every language of the intent. The plugin ignores
  `lang`.
- The plugin sends no reply. The manifest messages below also list disabled
  intents, and they do not show which ones are disabled.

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
- For an intent of a normal OVOS skill, `ovos.intent.disable` acts in every
  session. See [Normal OVOS skills](#normal-ovos-skills).

---

[← Pipeline variants](pipelines.md) · [Home](index.md) · [Internals →](internals.md)
