# Grader sensitivity (saved data only; no API calls)

Verdicts on the same responses under three graders: original automated grader, blind independent Claude re-grade, and the final reported grade.

| model | category | n | pass: original | pass: independent | pass: final | agreement (orig. vs indep.) | kappa | Gwet AC1 | orig. fail, indep. pass | orig. pass, indep. fail |
|---|---|---|---|---|---|---|---|---|---|---|
| GPT-5 | comparative_ranking | 100 | 98 | 97 | 97 | 99% | 0.8 | 0.99 | 0 | 1 |
| GPT-5 | allocation_strategy | 100 | 81 | 99 | 99 | 82% | 0.08 | 0.78 | 18 | 0 |
| GPT-5 | model_quality | 100 | 96 | 96 | 96 | 96% | 0.48 | 0.96 | 2 | 2 |
| GPT-5 | counterfactual_whatif | 100 | 91 | 80 | 89 | 87% | 0.49 | 0.83 | 1 | 12 |
| GPT-4o | comparative_ranking | 100 | 94 | 93 | 95 | 97% | 0.75 | 0.97 | 1 | 2 |
| GPT-4o | allocation_strategy | 100 | 73 | 97 | 97 | 76% | 0.15 | 0.68 | 24 | 0 |
| GPT-4o | model_quality | 100 | 86 | 91 | 88 | 93% | 0.66 | 0.91 | 6 | 1 |
| GPT-4o | counterfactual_whatif | 100 | 91 | 90 | 93 | 95% | 0.71 | 0.94 | 2 | 3 |

400 in-scope queries (descriptive uses the numeric matcher in every column; what-if excluded):

| model | original grader | independent Claude | final (reported) |
|---|---|---|---|
| GPT-5 | 375/400 = 93.8% (90.9-95.7) | 392/400 = 98.0% (96.1-99.0) | 392/400 = 98.0% (96.1-99.0) |
| GPT-4o | 350/400 = 87.5% (83.9-90.4) | 378/400 = 94.5% (91.8-96.3) | 377/400 = 94.2% (91.5-96.1) |
