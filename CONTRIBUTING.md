# Contributing

## Reporting bugs

Please report bugs through GitHub Issues: https://github.com/azagreev/bpmn-process-modeler/issues/new/choose. Include the input process description, expected output, actual output, skill version, and environment.

## Security issues

For security issues, contact Telegram [@zagreev](https://t.me/zagreev) as described in `SECURITY.md`.

## Pull requests

Open pull requests against the `main` branch.

## Running the checks locally

From the repository root:

```bash
# Text, metadata, packaging, rules lint, mutant tables (Python 3, standard library)
python3 -m unittest discover -s tests/release -v

# Engine checks: Java 21 and Maven; embedded Camunda 7.24.0 with its default configuration
mvn -B -f tests/engine/pom.xml test
```

The engine checks deploy and run every golden diagram in `tests/golden/` along its scenarios, recompute the verdicts of the mutants in `tests/mutants/` and compare them with `tests/mutants/engine_verdicts.tsv`, and deploy the update-scenario originals in `tests/fixtures/mixed_input/` with history TTL enforcement off (as old user diagrams are).

After a deliberate change to a mutant or to the engine version, refresh the stored verdicts and review the diff:

```bash
python3 tests/mutants/make_mutants.py
UPDATE_VERDICTS=1 mvn -B -f tests/engine/pom.xml test
```

A golden diagram is a directory `tests/golden/<NN_name>/` with one or more `.bpmn` files and `scenarios/*.scn`. The scenario format is described in `tests/engine/src/test/java/engine/Scenario.java`. A diagram becomes golden only after a person has reviewed it once; record that in `tests/golden/README.md`.
