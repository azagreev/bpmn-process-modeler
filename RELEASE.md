# Release process

This document defines the release process for `bpmn-process-modeler`.

## Supported identity

Use this Git identity for signed release tags:

```text
Andrey Zagreev <a.zagreev@gmail.com>
```

Use this GitHub SSH signing key title:

```text
Andrey Zagreev SSH signing key
```

Do not reuse SSH authentication keys or repository deploy keys as release signing keys. GitHub treats deploy keys, account authentication keys, and SSH signing keys as separate key roles. A key already registered as a deploy key cannot also be registered as an SSH signing key.

## Key types

- SSH authentication key: lets a local machine authenticate to GitHub for clone, fetch, and push.
- Deploy key: grants one repository access to a specific public key. It may be read-only or read-write.
- SSH signing key: lets GitHub verify signatures on commits or annotated tags.

Release tags must be signed with an SSH signing key registered on the releasing GitHub account.

## Pre-release checklist

### v2.4.0 — 2026-12-10

Release scope: the Camunda 7 reference is read in full in every run; Context7
(`/websites/camunda_manual`) replaces Kapa as an optional source; seven
engine-verified rules are marked; `snapshot_expiry` and `requires_mcp` removed.

Required local checks:
- `python3 -m unittest discover -s tests/release -v` — all tests pass,
  including the new module `tests/release/test_docs_source.py`.
- Manual gate П0б.5 (engine): control inputs A, B and C are generated without
  Context7 (and with it, where a session with the connector is available) and
  run on an embedded Camunda 7.24 engine with the default configuration:
  every file deploys, every scenario completes, `camunda:initiator` is not
  passed; the protocol records the mode, number of Context7 queries, variables
  passed, stubbed called processes and forced timers.
- Probe П0б.2 (claude.ai): Context7 connects, the tool name matches `SKILL.md`,
  control questions return pages from `docs.camunda.org/manual/7.24/`.

New test module:
- `tests/release/test_docs_source.py`

### v2.3.2 — 2026-12-10

Release scope: generation rules fix for Camunda 7.20+ default engine config
(historyTimeToLive, JUEL conditions, XOR default flow, BPMN20.xsd child order,
calledElement, initiator, one process per pool). No new test modules.

Required local checks:
- `python3 -m unittest discover -s tests/release -v` — all tests pass.
- Manual gate П0.4 (engine): three control inputs from the change plan
  (business trip, supplier onboarding, change management) are generated with
  this version and run on an embedded Camunda 7.24 engine with the default
  configuration (`enforceHistoryTimeToLive=true`):
  - every file deploys;
  - every scenario instance completes; `camunda:initiator` is not passed;
  - the protocol records the variables passed, stubbed called processes and
    forced timers.

### v2.3.1 — 2026-04-27

Release scope: documentation hygiene patch (no behavior changes).

Required local checks:
- `python3 -m unittest discover -s tests/release -v`
- All existing release tests must pass.
- The 6 new tests in `tests/release/test_metadata.py` must pass for v2.3.1:
  - `test_changelog_release_date_is_filled`
  - `test_historic_changelog_dates_are_filled`
  - `test_readme_snapshot_date_matches_frontmatter`
  - `test_readme_bpmn_patterns_count_matches_source`
  - `test_readme_best_practices_count_matches_validation_checklist`
  - `test_release_md_has_current_version_section`

No new test modules in v2.3.1. Existing module `tests/release/test_metadata.py`
gets six new test methods.

### v2.3.0 — 2026-04-27

Release scope:
- Step 0 input classification
- Clarification Wizard
- Mixed input / Update scenario with reuse-ID
- 5-level severity documentation
- «Допущения» sheet in Excel template

Required local checks:
- `pytest tests/release/test_input_classification.py -v`
- `pytest tests/release/test_wizard.py -v`
- `pytest tests/release/test_mixed_input.py -v`
- Snapshot freshness check passes: `snapshot_expiry=2026-10-23`, 179 days after 2026-04-27

New v2.3.0 test modules:
- `tests/release/test_input_classification.py`
- `tests/release/test_wizard.py`
- `tests/release/test_mixed_input.py`

General checklist:

1. Start from a clean `main` synchronized with `origin/main`.
2. Create a release branch, for example `release/v2.0.2`.
3. Make only release-scope changes: version, changelog, tests, CI, packaging, and release documentation.
4. Run local release tests:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/release -v
```

5. Push the branch and open a PR into `main`.
6. Wait for `Release Checks` to pass.
7. Merge the PR only after review.

## Tag and release

The tag is always placed on an explicit commit SHA: the merge commit of the release PR, written out in full. Never tag `HEAD` of `main`: later PRs (tests, tooling) may already be merged on top of the release commit.

```bash
git fetch origin main
RELEASE_SHA=<full SHA of the release PR merge commit>
git cat-file -t "$RELEASE_SHA"            # must print: commit
git show -s --format='%H %s' "$RELEASE_SHA"  # check it is the release PR
git tag -s vX.Y.Z "$RELEASE_SHA" -m "Release vX.Y.Z - <summary>"
git push origin vX.Y.Z
```

Do not retag an existing public tag unless the correction is explicitly approved. If a tag must be repaired, keep the target commit unchanged and document the reason.

## Verify a release

Run the manual `Release Verify` workflow for the tag. It checks:

- the tag exists;
- the tag is an annotated tag object;
- the tag points to a commit;
- GitHub tag verification is `verified=true` and `reason=valid`;
- the tagger email is `a.zagreev@gmail.com`;
- the GitHub Release exists for the tag;
- the Release is neither draft nor prerelease;
- `bpmn-process-modeler.skill` exists;
- the asset unzips successfully;
- `SKILL.md` inside the asset matches the tag version;
- required package files exist.

Equivalent local smoke-test:

```bash
mkdir -p /tmp/bpmn-release-check
gh release download vX.Y.Z -R azagreev/bpmn-process-modeler \
  -p bpmn-process-modeler.skill \
  -D /tmp/bpmn-release-check \
  --clobber
sha256sum /tmp/bpmn-release-check/bpmn-process-modeler.skill
unzip -t /tmp/bpmn-release-check/bpmn-process-modeler.skill
unzip -p /tmp/bpmn-release-check/bpmn-process-modeler.skill \
  bpmn-process-modeler/SKILL.md | sed -n '1,10p'
```

## Release asset upload policy

`build-skill.yml` intentionally sets `overwrite_files: true` for `softprops/action-gh-release`. A repeated tag workflow may replace `bpmn-process-modeler.skill` on the existing GitHub Release.

Repeated tag pushes are allowed only for explicit release repair, such as correcting tag metadata or signature verification while keeping the target commit unchanged. After any repeated tag push, run `Release Verify` and repeat the release asset smoke-test.

## Post-release checklist

1. Confirm the GitHub tag is verified.
2. Confirm the build workflow is green.
3. Confirm the Release is not draft or prerelease.
4. Confirm the asset SHA256.
5. Download and unzip the published `.skill`.
6. Confirm `SKILL.md` inside the package has the release version.
7. Run one manual smoke-test in the target skill environment.
8. Delete the merged release branch after the release is verified.
