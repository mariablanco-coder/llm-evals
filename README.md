# llm-evals

*[Versión en español](README.es.md)*

**A small framework to evaluate LLMs with statistical rigour.** Define test cases in YAML, run them several times against a model, and get success rates **with confidence intervals**, plus latency and cost.

```bash
llm-evals run examples/sql_generation.yaml --model claude-haiku-4-5 --repetitions 5
```

## Why

"The model got 5 out of 5 right" says very little. With 5 trials, the true success rate could be anywhere from about 57% to 100%. Without confidence intervals, it's easy to declare one model better than another when the difference is just noise.

This framework is built around three ideas:

- **Repetitions:** LLMs are not deterministic, so every case runs *k* times to measure how consistent the model is.
- **Confidence intervals:** success rates use the **Wilson score interval**, which behaves well with small samples and with rates close to 0% or 100%, where the usual normal approximation fails. Latency uses a Student-t interval for the mean.
- **Cost awareness:** every call records tokens, latency and cost in USD, and `--dry-run` estimates the cost of a run before spending anything.

## Features

- **Test suites in YAML**: a prompt, an optional system prompt and one or more evaluators per case.
- **Evaluators**: `exact_match`, `contains`, `regex` and `json_valid`. A case passes only if every evaluator passes. Adding a new one means writing one class.
- **Model clients**: Anthropic (Claude) and a **mock client** for testing without API calls.
- **Persistence**: every run is stored in SQLite (`llm_evals.db`) with the full prompt, response and evaluator details, so results can be audited later.
- **CLI**: `run`, `list` (past runs) and `show` (details of one run).

## Quick start

```bash
git clone https://github.com/mariablanco-coder/llm-evals
cd llm-evals
pip install -e ".[anthropic]"
cp .env.example .env        # add your ANTHROPIC_API_KEY

# Estimate the cost first
llm-evals run examples/sql_generation.yaml -m claude-haiku-4-5 -k 5 --dry-run

# Run, then inspect saved runs
llm-evals run examples/sql_generation.yaml -m claude-haiku-4-5 -k 5
llm-evals list
llm-evals show 1
```

Without an API key, use the mock client: `-m mock:default`.

### Writing a suite

```yaml
name: SQL generation basics
system: Return ONLY the SQL query, with no explanation and no Markdown.
cases:
  - id: avg_price_by_category
    prompt: Average price per product category.
    evaluators:
      - type: contains
        substring: "AVG"
        case_insensitive: true
      - type: contains
        substring: "GROUP BY"
        case_insensitive: true
```

## First experiment and what it taught me

In September 2026 I compared three Claude models on the example suite (5 SQL prompts, 5 repetitions each, n=25 per model). The full report is in [`docs/comparativa_2026-09.html`](docs/comparativa_2026-09.html).

| Model | Success | 95% CI (Wilson) | Mean latency | Cost of 25 calls |
|---|---|---|---|---|
| Claude Haiku 4.5 | 25/25 | [86.7%, 100%] | 1,187 ms | $0.007 |
| Claude Sonnet 4.5 | 25/25 | [86.7%, 100%] | 2,366 ms | $0.025 |
| Claude Opus 4.5 | 25/25 | [86.7%, 100%] | 1,607 ms | $0.092 |

**The honest conclusion: this suite can't tell the models apart.** All three score 100% with identical intervals. On this task the only real difference is cost, where Opus is about 13 times more expensive than Haiku.

Getting there also showed three classic evaluation pitfalls:

1. **Measuring form instead of correctness.** "Contains `JOIN`" or "starts with `SELECT`" is also satisfied by wrong SQL. The suite measures whether the output *looks like* the right query, not whether it *is* right.
2. **Format failures counted as capability failures.** In an earlier run, Sonnet "failed" 5 times only because it wrapped correct SQL in a Markdown code block, which broke a regex anchored at the start of the response.
3. **Infrastructure errors counted as model failures.** In the very first run Haiku scored 0/25, but the model never answered: the client sent a parameter the SDK didn't accept. Those 25 "failures" were a bug in my code.

## Roadmap

These are the improvements that would turn the lessons above into a stronger benchmark:

- [ ] **Execution-based evaluator for SQL:** run the generated query on a real database and compare the result with a reference query.
- [ ] **Harder cases**, so that models actually fail and differences can be measured.
- [ ] **Paired comparison between models** with McNemar's test, since both models answer the same cases.
- [ ] **Report infrastructure errors separately** from model failures, and exclude them from the success rate.
- [ ] More providers (OpenAI) behind the same `ModelClient` interface.

## Project structure

```
src/llm_evals/
├── core/
│   ├── case.py         # TestCase / TestSuite (Pydantic, loaded from YAML)
│   ├── executor.py     # runs a suite k times against a model
│   ├── run.py          # results per case and per run
│   ├── stats.py        # Wilson interval, t-interval for the mean
│   └── persistence.py  # SQLite storage (SQLAlchemy)
├── evaluators/         # exact_match, contains, regex, json_valid
├── models/             # Anthropic client, mock client
└── cli.py
```

## Tests

```bash
pip install -e ".[dev]"
pytest
```

## License

All rights reserved. Contact me if you'd like to use it.
