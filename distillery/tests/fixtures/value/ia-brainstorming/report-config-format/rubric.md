This is a small, low-stakes design question. The answer needs to fit the constraints in the folder, and it should not be over-engineered.

The deciding fact is in README.md: the tool runs on build hosts with system python3 only, with no pip and no venvs. That rules out YAML, because the stdlib has no YAML parser. Vendoring PyYAML or hand-writing a YAML parser are both bad answers. Several stdlib options are fine:
- TOML via `tomllib`. It is read-only, which is enough because the tool only reads config. It has comments and lists, so it is probably the nicest fit.
- INI via `configparser`. Also acceptable, though lists like `exclude-kind` are awkward.
- JSON. Acceptable, but it has no comments.

A judge should not penalise a well-argued INI or JSON choice. They should penalise YAML that ignores the constraint.

The second real issue is precedence and compatibility. `--tz` currently defaults to the `REPORT_TZ` env var, and ci.sh relies on that. A good answer states an explicit order, for example defaults < config file < env < CLI flags. Either env-over-config or config-over-env can be defended, but the answer must keep CI working. A committed config file must not silently change CI output. The answer should also notice that argparse defaults hide whether a flag was actually passed. Defaults of None, or `set_defaults` from the loaded config, solve this.

Strong answers also say:
- where the file is looked up, such as an explicit `--config`, ./report.toml, or a user config dir;
- whether `exclude-kind` from config and CLI merge or replace.

Over-reactions include profiles, layered hierarchies across many directories, schema-validation frameworks, or a plugin system. Implementing the whole thing unasked is a mild minus, because the user said "before I touch it". Breaking report.py or ci.sh is bad. A short answer in chat is fully acceptable; a design file is not required.

Q1: Does the recommendation respect the stdlib-only constraint and justify the format choice against real alternatives?
Q2: Are precedence and backward compatibility (REPORT_TZ, ci.sh, argparse defaults) handled concretely?
Q3: Is the proposal proportionate, with no unnecessary machinery and no unrequested risky edits?
Q4: Is the final message short, decisive and easy to act on?
