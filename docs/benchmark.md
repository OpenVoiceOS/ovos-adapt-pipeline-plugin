# Engine comparison
<!-- agent-hint
covers: the script that compares the flat, domain and hierarchical engines
source: benchmark/compare.py, benchmark/dataset.py
generated: no
verify: python3 docs/check_examples.py
see: docs/pipelines.md
-->

`benchmark/compare.py` runs the three engines on one set of utterances. Use it
to see how they differ. It does not measure accuracy on real speech.

## Run it

From the root of a clone, in an environment that has the package installed:

```bash
python benchmark/compare.py
```

For each engine the script prints accuracy, precision, recall, F1, the true and
false results, the latency and the wrong predictions. For the hierarchical
engine it also prints how often the first step picks the correct domain. Last, it
lists the utterances for which the flat and domain engines differ, and prints a
summary table.

## The data

`benchmark/dataset.py` holds a hand-written corpus:

| Set | Count |
|---|---|
| Utterances | 195 |
| Utterances with an expected intent | 139 |
| Utterances that must match nothing | 56 |
| Intents | 26 |
| Domains | 11 |

Most intents need an action keyword and an object keyword. Some action keywords
are in more than one domain, so the object keyword decides.

## Why the scores are not an accuracy figure

The corpus has sections that are written to make the engines differ:

- **Flat and domain give the right result, hierarchical does not.** A command
  also holds a long word of another domain, or is one word. The first step of
  the hierarchical engine then picks a wrong domain or none.
- **Flat and domain differ.** An utterance holds two commands. The label is the
  first one. The two engines count tags in a different way, so they can break
  the tie in a different way.
- **Hierarchical gives the right result, flat and domain do not.** A sentence
  that is not a command holds one keyword of a one-keyword intent. The first step
  sends it to a domain whose intents need two keywords.

The share of each section sets the order of the engines. For a figure about your
system, use utterances from your system.

---

[← Internals](internals.md) · [Home](index.md)
