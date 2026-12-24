# ovos-adapt-pipeline-plugin

Keyword intent pipeline plugin for OpenVoiceOS, with a fork of the Adapt parser.
The PyPI package is `ovos-adapt-parser`, the import package is `ovos_adapt`.

## Map

| Path | Holds |
| :--- | :--- |
| `ovos_adapt/opm.py` | the three pipeline plugins, bus handlers, intent context |
| `ovos_adapt/engine.py` | the flat, domain and hierarchical engines |
| `ovos_adapt/intent.py` | intent rules and scoring |
| `ovos_adapt/entity_tagger.py`, `parser.py`, `expander.py` | tagging and parses |
| `ovos_adapt/context.py` | context frame stack for the standalone engine |
| `ovos_adapt/tools/` | tokenizer, trie, engine dump |
| `ovos_adapt/version.py` | version, written by the release workflows |
| `test/`, `test/end2end/` | unit tests and ovoscope end to end tests |
| `benchmark/`, `examples/` | engine comparison and command line scripts |
| `docs/` | user and developer pages, `docs/check_examples.py` |

## Setup, test, lint

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
uv pip install --python .venv/bin/python --prerelease=allow ovoscope  # for the e2e tests
.venv/bin/pytest test                                        # build-tests.yml
.venv/bin/pytest test/test_ovoscope_e2e.py test/end2end/     # ovoscope.yml
ruff check .                                                 # lint.yml
python3 docs/check_examples.py                               # docs against source
```

Other workflows on a pull request: `conventional-label.yml`, `coverage.yml`,
`license_check.yml`, `opm-check.yml`, `pip_audit.yml`, `release-preview.yml`,
`repo-health.yml`.

## Rules that a test or a workflow enforces

- An engine change clears the match cache (`test/test_match_cache_invalidation.py`).
- `shutdown` leaves no bus listener (`test/test_shutdown.py`).
- Legacy messages take the skill id from `context`, OVOS-INTENT-4 messages from
  `data` (`test/test_skill_id_from_context.py`).
- `detach_skill` keeps the entities of other skills (`test/test_intent4_spec.py`,
  `test/test_cross_skill_ownership.py`).
- The tokenizer output for the listed sentences does not change
  (`test/test_accented_elision.py`).
- Importing `ovos_adapt` leaves no file open
  (`test/test_import_closes_readme.py`).
- The `opm.pipeline` entry point is found and imports (`opm-check.yml`).
- `repo-health.yml` reports a missing version block marker in `version.py`.

Releases are automatic: a merge to `dev` publishes an alpha
(`release_workflow.yml`), and a push to `master` publishes a stable release
(`publish_stable.yml`). Do not edit `version.py` by hand.
