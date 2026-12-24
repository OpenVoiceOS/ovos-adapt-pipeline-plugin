# Pipeline variants
<!-- agent-hint
covers: the flat, domain and hierarchical pipeline plugins and their limits
source: pyproject.toml, ovos_adapt/opm.py, ovos_adapt/engine.py
generated: no
verify: python3 docs/check_examples.py
see: docs/configuration.md, docs/benchmark.md
-->

The package holds three pipeline plugins. This page says how they differ and
which one to use.

## Plugins

| Class | Entry point id | Engine class | Second config section |
|---|---|---|---|
| `AdaptPipeline` | `ovos-adapt-pipeline-plugin` | `IntentDeterminationEngine` | `intents.adapt` |
| `DomainAdaptPipeline` | `ovos-adapt-domain-pipeline-plugin` | `DomainIntentDeterminationEngine` | `intents.ovos_adapt_domain_pipeline` |
| `HierarchicalAdaptPipeline` | `ovos-adapt-hierarchical-pipeline-plugin` | `HierarchicalIntentDeterminationEngine` | `intents.ovos_adapt_hierarchical_pipeline` |

Each plugin first reads the `intents` section with the name of its entry point
id. It reads the second section only when that one is absent or empty. All three
accept `conf_high`, `conf_med` and `conf_low`. For each one, the pipeline list
takes the id with the suffix `-high`, `-medium` or `-low`.

`ovos-core` loads each installed pipeline plugin, also one that your pipeline
list does not name. So all three receive each registration, and each one answers
the query messages of the [bus protocol](bus-protocol.md). With `ovos-core`
2.6.0a1 or later, add an id to `intents.blacklisted_pipelines` to stop that
plugin from loading.

## Flat

`AdaptPipeline` puts the vocabulary and the intents of all skills into one
engine for each language. The default OpenVoiceOS pipeline uses it.

## Domain

`DomainAdaptPipeline` keeps one engine for each skill, called a **domain**. It
asks each domain for a match and takes the highest score.

A domain holds only the vocabulary of that skill. The score formula divides by
the number of tags, so vocabulary of other skills does not lower the score. The
context entities of the session, from all skills, go to every domain and count
as tags. Each domain checks only its first parse.

## Hierarchical

`HierarchicalAdaptPipeline` picks one domain first. It counts the characters of
the utterance that the registered values of each domain cover, and asks only the
domain with the most. It returns no match when that domain gives none, also when
another domain could match. That domain also checks only its first parse.

The first step has these limits:

- It reads each registered value as written. It does not expand `(a|b)` or
  `[text]`, so such a value does not help to pick a domain.
- It does not count regular expression entities.
- An utterance with no registered value of any domain gives no match.

## Limits of the domain and hierarchical plugins

The `ovos.entity.deregister` message raises an error in both plugins and removes
nothing.

## Which plugin to use

Use the flat plugin unless you measured a gain with another one on your own
utterances. The [engine comparison](benchmark.md) shows how the three engines
can give different results.

---

[← Configuration](configuration.md) · [Home](index.md) · [Bus protocol →](bus-protocol.md)
