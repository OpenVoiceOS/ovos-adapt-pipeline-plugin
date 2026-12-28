# ovos-adapt-pipeline-plugin documentation
<!-- agent-hint
covers: the reading order of the documentation
source: ovos_adapt/opm.py, ovos_adapt/engine.py
generated: no
verify: python3 docs/check_examples.py
see: README.md
-->

The Adapt pipeline plugin turns an utterance into an intent with keywords and
rules, without training.

```mermaid
flowchart LR
    U[utterance] --> T[tag registered words]
    T --> P[build parses with no overlap]
    P --> R[check intent rules]
    R --> S{score at or above<br/>the threshold?}
    S -->|yes| M[intent and keywords]
    S -->|no| N[no match]
```

The [README](../README.md) gives the install command and a first example.

## Pages

| Page | What you get there |
|---|---|
| [Concepts](concepts.md) | entities, rules, confidence, and what does not match |
| [Quickstart](quickstart.md) | one utterance matched through the pipeline plugin |
| [Writing intents](writing-intents.md) | vocabulary, rules, regular expressions, engine methods |
| [Configuration](configuration.md) | pipeline ids, config keys, languages, blacklists |
| [Pipeline variants](pipelines.md) | the flat, domain and hierarchical plugins |
| [Bus protocol](bus-protocol.md) | the messages that the plugin reads and sends |
| [Internals](internals.md) | tagging, the confidence formula, debugging |
| [Engine comparison](benchmark.md) | the script that compares the three engines |
