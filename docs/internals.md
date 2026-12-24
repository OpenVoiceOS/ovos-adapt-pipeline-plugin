# Internals
<!-- agent-hint
covers: tagging, parses, the confidence formula, context entities, debugging
source: ovos_adapt/engine.py, ovos_adapt/intent.py, ovos_adapt/parser.py, ovos_adapt/expander.py, ovos_adapt/entity_tagger.py, ovos_adapt/tools/debug/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/concepts.md, docs/pipelines.md
-->

This page says what `IntentDeterminationEngine.determine_intent` does with an
utterance. Read it to change the engine or to explain a score.

## Stages

| Stage | Code | Output |
|---|---|---|
| 1. Tag | `EntityTagger` | each entity in the utterance |
| 2. Expand | `BronKerboschExpander` | parses: sets of tags that do not overlap |
| 3. Check | `Intent.validate_with_tags` | the best intent for each parse |
| 4. Yield | `determine_intent` | the intents with a confidence above zero |

## Tagging

The engine stores each registered form in a prefix tree (`Trie`). The tagger
splits the utterance into tokens with `EnglishTokenizer` and looks up the tokens
in the tree. It also runs each regular expression on each run of adjacent
tokens.

The tokenizer knows only ASCII letters. Beside a letter that is not ASCII, the
tagger also looks up the whole word, so a form such as `l'été` can match.

`register_entity` also adds the name of the entity type to the tree, as type
`Concept`. It does not do this for an alias. So the type name in an utterance
makes one more tag.

## Parses

Tags that overlap cannot be in one parse. The expander searches for maximal sets
of tags that do not overlap. Within a group of overlapping tags, it puts the set
with the highest weighted coverage first. `num_results` limits the number of
parses.

## Confidence

```text
parse_confidence  = sum over the tags of the parse of
                    tag_confidence * length of matched text / length of utterance

intent_confidence = sum of tag_confidence over the tags that the intent uses

confidence        = intent_confidence / number of tags * parse_confidence
```

`number of tags` counts all tags of the parse. It also counts each context
entity that is not a tag of the parse.

A tag of the utterance that the intent does not use raises this number by one.
It also adds its own term to `parse_confidence`. Compare that term with
`parse_confidence / number of tags` without the tag. The score goes down when the
term is smaller, and goes up when the term is larger. An unused context entity
that is not a tag of the parse adds no matched text, so it lowers the score.

A missing `require` type, a `one_of` group with no tag, or an `exclude` tag
gives a confidence of zero.

## Context

`determine_intent` accepts a `context_manager`. Its entities count as tags, so a
`require` type can come from context. `ContextManager` in `ovos_adapt/context.py`
keeps a stack of frames and gives an older frame a lower confidence.

The pipeline plugin does not use that stack. It builds context entities from
`session.intent_context`, see [Bus protocol](bus-protocol.md).

## Debugging

- **No match.** A required type has no tag. Compare the utterance with the
  registered forms.
- **The wrong intent.** Pass `include_tags=True` and read `__tags__`.
- **Run the engine alone.** Call `determine_intent` with `num_results=100` and
  print each result.

For a bug report, `ovos_adapt.tools.debug` writes an engine to a file:

```python
from ovos_adapt.engine import IntentDeterminationEngine
from ovos_adapt.tools import debug

engine = IntentDeterminationEngine()
# register the vocabulary and the intents here

debug.dump(engine, "engine.pickle")
```

The file is a Python pickle and holds the registered vocabulary. Read it before
you share it, and load a pickle only from a source that you trust.

---

[← Bus protocol](bus-protocol.md) · [Home](index.md) · [Engine comparison →](benchmark.md)
