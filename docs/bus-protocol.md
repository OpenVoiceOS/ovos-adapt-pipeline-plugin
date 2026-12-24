# Bus protocol

In a full OVOS install the plugin is driven entirely over the messagebus.
Skills emit registration messages. The plugin matches utterances and emits
results. This page documents that contract, useful when writing a skill
framework, debugging, or integrating a non-standard skill.

## Registration messages (skill → plugin)

A skill can use the four messages below, or these topics of the
[INTENT-4 specification](https://github.com/OpenVoiceOS/architecture/blob/dev/intent-4.md):
`ovos.intent.register.keyword`, `ovos.entity.register`, `ovos.intent.deregister`,
`ovos.entity.deregister` and `ovos.skill.deregister`. The plugin also takes
`ovos.intent.disable` and `ovos.intent.enable` ([below](#disable-and-enable-an-intent)).

### `register_vocab`

Registers one entity. `message.data`:

| Field | Meaning |
|---|---|
| `entity_value` | the surface form, e.g. `"Tokyo"` |
| `entity_type` | the type, e.g. `"Location"` |
| `regex` | a regex string (instead of `entity_value`/`entity_type`) |
| `alias_of` | optional canonical form this value resolves to |
| `lang` | language tag; routed to that language's engine |

A plain keyword sends `entity_value` + `entity_type`. A regex entity sends
`regex` (with a named group). One message registers one entity, so a skill
emits many.

### `register_intent`

Registers a built intent. The data is an intent envelope produced by
`IntentBuilder(...).build()` and serialised by `ovos_workshop.intents`. The
plugin reconstructs the parser and adds it to the engine.

### `detach_intent`

Removes a single intent. `message.data['intent_name']` is the full name,
`<skill_id>:<intent_name>`, for example `music.skill:play_music`.

### `detach_skill`

Removes every intent and vocab item belonging to a skill. Emitted when a skill
unloads. Set `skill_id` in both `message.data` and `message.context`: the plugin
takes the skill of this message from the context.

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

### `intent.service.adapt.get`

Ask the plugin to match an utterance directly (debugging / introspection). The
plugin replies with the best intent or a null match.

### `intent.service.adapt.manifest.get`

Replies with the list of registered intents.

### `intent.service.adapt.vocab.manifest.get`

Replies with the list of registered vocabulary.

## Matching flow

The plugin does not match on `register_*`. Matching is driven by the OVOS
intent service, which calls the tier methods (`match_high`, `match_medium`,
`match_low`) as it walks the configured pipeline. Each call:

1. takes the incoming utterance(s) for the session language,
2. skips anything longer than `max_words`,
3. runs the engine's `determine_intent`,
4. returns the best result **if** its confidence clears the tier threshold,
5. on a returned match, feeds the matched entities back into the session
   context so follow-up utterances can use them.

## Result shape

A match is an `IntentHandlerMatch` carrying:

- `match_type`, the intent name (`skill_id:intent_name`)
- `match_data`, the parsed intent dict: `confidence`, every matched slot keyed
  by entity type, and `__tags__` (the raw tags, used for context)
- `skill_id`, the owning skill, taken from the intent-name prefix
- `utterance`, the utterance that matched

## Sessions and context

Each match updates the `Session` context with the entities it consumed.
A later utterance can then satisfy a `require`d slot from context instead of
from its own words, this is how follow-up commands ("...and the bedroom one
too") resolve. Context is per-session. See [Internals](internals.md).

---
[← Pipeline variants](pipelines.md) · [Home](index.md) · [Internals →](internals.md)
