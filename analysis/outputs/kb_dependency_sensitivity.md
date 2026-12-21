# KB-dependency sensitivity (no API calls)

| Subset | GPT-5 pass/n (acc %, 95% CI) | GPT-4o pass/n (acc %, 95% CI) |
|---|---|---|
| all in-scope (n=400) | 392/400 (98.0, 96.1-99.0) | 377/400 (94.2, 91.5-96.1) |
| STRICT set only | 74/75 (98.7, 92.8-99.8) | 68/75 (90.7, 82.0-95.4) |
| excluding STRICT set | 318/325 (97.8, 95.6-99.0) | 309/325 (95.1, 92.2-96.9) |
| BROAD set only | 163/165 (98.8, 95.7-99.7) | 156/165 (94.5, 90.0-97.1) |
| excluding BROAD set | 229/235 (97.4, 94.5-98.8) | 221/235 (94.0, 90.2-96.4) |

GPT-5 failures inside the STRICT set: ['comp_079']
GPT-4o failures inside the STRICT set: ['desc_020', 'desc_039', 'desc_056', 'comp_039', 'comp_048', 'comp_079', 'alloc_078']
