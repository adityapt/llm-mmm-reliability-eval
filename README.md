# LLM interface to a marketing mix model: 500-query reliability evaluation

Data, prompts, saved model responses, grades and analysis scripts for an evaluation of a large language model (LLM) copilot placed over the outputs of a fitted marketing mix model (MMM). The MMM is fitted to the public simulated dataset distributed with Meta's Robyn package.

## Layout
- `empirical_rerun/data/`: the 500 queries (five files of 100: descriptive lookup, comparative ranking, allocation strategy, model quality, counterfactual what-if), the 48-query documentation-quality experiment (`queries_baseline_n48.json`), and the Robyn demo dataset with its provenance note.
- `empirical_rerun/results/`: the fitted-model outputs (`robyn_mmm_fit.json`), the knowledge base sent to the model (`robyn_knowledge_base.json` and the degraded versions used in the 48-query experiment), every saved model response and grade, the independent re-grades, the counterfactual coding records, and `FINAL_VERIFIED_NUMBERS.json`.
- `empirical_rerun/human_review/`: the packet given to the human reviewer and the completed review of 40 responses.
- `empirical_rerun/scripts/`: the scripts that built the knowledge base, ran the evaluation, graded and re-graded.
- `analysis/`: scripts that recompute headline numbers from the saved files with no API calls (`reproduce_all.py`), a sensitivity check that excludes queries depending on two knowledge-base parameter descriptions (`kb_dependency_sensitivity.py`), a grader sensitivity analysis that compares the original automated grader, the blind independent Claude re-grade and the reported grades (`grader_sensitivity.py`), and effect sizes (risk differences, odds ratios, Cohen's h) for the main contrasts (`effect_sizes.py`).
  `paper_statistics.py` recomputes the tables, statistical tests and in-text counts from the saved files and compares each with the value printed in the paper. `make_figures.py` draws Figures 1-4 into `analysis/figures/` (needs matplotlib and Pillow).

## Reproduce the numbers without API calls
Run from the repository root (needs Python 3 and the standard library only):

    python3 analysis/reproduce_all.py

It recomputes the sensitivity analysis and asserts GPT-5 392/400 in-scope queries, 318/325 excluding parameter-dependent queries, GPT-4o 377/400, and GPT-5 89/100 on the what-if queries, plus the grader sensitivity totals (GPT-5 375, 392 and 392 of 400 under the original grader, the independent re-grade and the reported grades). It also writes `analysis/outputs/reproduce_all_manifest.json` with SHA-256 hashes of the input files.

To redraw the figures (run after the command above):

    python3 analysis/make_figures.py

The MCMC diagnostics quoted in the paper (divergences, R-hat, tree depth) come from the posterior draws file, which is not included.

## Re-running the model calls
The scripts read their API keys from environment variables (names are at the top of each script: for example `OPENAI_BASE_URL`, `OPENAI_API_KEY_MAIN_GPT5`, `OPENAI_API_KEY_JUDGE_GPT5`, `ANTHROPIC_API_KEY`) and load an optional `empirical_rerun/.env` file, which is not included. Scripts are run from the repository root.

Important: the GPT-5 model used for the main results, `gpt-5-chat-latest`, has been deprecated by its provider (a request on 2026-12-20 returned HTTP 404 "model has been deprecated"). The GPT-5 responses therefore cannot be regenerated, and the saved responses and grades in `empirical_rerun/results/` are the record of that evaluation. Each query was answered once per model. Responses were collected in July 2026 (GPT-5, GPT-4o) and August 2026 (Claude Sonnet 5).

## Notes
- The five-level coding of counterfactual responses reported in the paper comes from the saved codes in `empirical_rerun/results/counterfactual_coding_inputs/` (`codes_agent.json` with the blind key `cf_blind_key.json`). `empirical_rerun/scripts/code_counterfactual_levels.py` is an approximate re-run with a prompt written from the paper's scheme. Its output (`counterfactual_coding_rerun.json`) agrees with the saved levels on 148 of 200 responses, so it does not reproduce the reported counts.
- The posterior draws files (`*.nc`, 141 MB) are not included because of their size. `fit_robyn_mmm.py` regenerates `robyn_mmm_idata.nc`, which `build_knowledge_base.py` reads. The knowledge base built from the original fit is included.
- Two parameter descriptions in the original knowledge base (alpha and lambda) do not match the model implementation. They were kept unchanged, and `analysis/` quantifies their effect.

## Licence
Code: MIT (see `LICENSE`). The Robyn dataset keeps its original MIT licence (see `LICENSE-DATA-ROBYN.md`).
