# Academic register: before and after in biomedical prose

Scientific prose has its own correct voice: neutral, exact, mostly plural "we" or the passive where the actor does not matter, and every claim tied to its number, figure or citation. The aim of an edit is to remove machine habits without moving into chatty or promotional writing, and without touching a fact.

Each pair below is written for this skill from invented text. The rule for every pair: **the after sentence uses only facts that are in the before sentence.** Where a before sentence gives too little to edit safely, the right fix is a placeholder for the author, shown in the last section. The numbers are made up for illustration and say nothing about any real study.

## Over-claiming verbs

The verb must match the design. Observational data show an association; a randomized comparison can support an effect; "proves" is rarely earned.

| Before | After |
|---|---|
| Our cohort study proves that statin use prevents dementia (n = 4,210). | In our cohort (n = 4,210), statin use was associated with a lower risk of dementia. |
| These results demonstrate that the compound cures the disease in mice (disease score 4.1 to 1.9, n = 12 per arm; 9 of 12 treated animals scored 0). | In mice, the compound lowered the disease score from 4.1 to 1.9 (n = 12 per arm); 9 of 12 treated animals scored 0. |
| The knockout confirms that gene X drives the phenotype. | The knockout line showed the phenotype, which is consistent with a role for gene X. |

The third after sentence is more cautious than the before sentence. That is allowed here because "confirms ... drives" claimed more than a single knockout shows; an edit that lowers a claim must be listed in the change log so the author can accept or reject it. If the author's data do support the stronger wording, keep the original.

## Significance inflation

| Before | After |
|---|---|
| This study sheds light on a pivotal pathway of paramount importance in inflammation. | This study examines one pathway in inflammation. |
| Our findings pave the way for a new era of precision oncology. | [what the finding changes, in the author's words] |

The second pair has no safe after, because the before names no fact. The edit is a placeholder, not a guess.

## Empty intensifiers and vague magnitude

| Before | After |
|---|---|
| We performed extensive experiments across a wide range of cell lines (HEK293, HeLa, A549, MCF7 and U2OS). | We tested five cell lines: HEK293, HeLa, A549, MCF7 and U2OS. |
| There was a marked improvement in outcomes. | Outcomes improved. [add the measure, the size and the comparator from the results] |
| The method is somewhat more accurate and relatively robust. | The method is more accurate. [state by how much, and the range across the repeats] |

In the third row "robust" is dropped as a vague adjective. If the draft means robust in a stated statistical sense (for example "robust to outliers, tested by leave-one-out"), keep it and cite the test.

## Novelty padding and formulaic openers

| Before | After |
|---|---|
| In recent years, microbiome research has attracted increasing attention. | [open with the specific gap the paper addresses] |
| We present a novel scoring model and are, as far as we know, the first group to apply it to rare-variant burden. | We present a scoring model for rare-variant burden. [name the earlier burden tests it differs from, if the draft cites them] |

## Hollow verbs and trailing participles

| Before | After |
|---|---|
| Hypertension serves as a major risk factor for stroke, highlighting the importance of screening. | Hypertension is a major risk factor for stroke, and screening for it is important. |
| The cohort boasts a diverse sample of 2,300 adults from 12 sites, reflecting a broader trend toward inclusion. | The cohort includes 2,300 adults from 12 sites. |

In the first row, the participle tail "highlighting the importance" becomes a plain second clause with the same content. In the second row, "diverse" is claimed without a measure and "a broader trend toward inclusion" names no trend, so both are dropped; list such drops in the change log so the author can restore a measure of diversity if there is one.

## Connectives and stacked sentences

| Before | After |
|---|---|
| Moreover, the assay is fast. Furthermore, it is cheap. Additionally, it scales. | The assay is fast, cheap and scalable. |
| Current variant callers, while useful, depend on tuned thresholds, whose rationale is rarely stated, which makes their calls hard to trust across labs. | Current variant callers depend on tuned thresholds. The rationale for the thresholds is rarely stated, so their calls are hard to trust across labs. |

## Vague attribution and citation dumping

| Before | After |
|---|---|
| Studies show that sleep loss raises blood pressure. | [name the study or studies and year: Author, year] Sleep loss raised blood pressure in [population]. |
| Numerous burden tests have been described [4, 8, 11, 19, 23]. | The closest test is [8]. [say how it differs, in the author's words] |

## Things not to flatten

Keep these even when they look like patterns:

- "Suggests", "is consistent with", "may indicate": calibrated hedges. Turning one into a firm verb is an over-claim.
- "Significant" together with a named test and a threshold ("p = 0.03 by a Wilcoxon signed-rank test"). Cut it only when it stands alone with neither.
- Technical senses: robust regression, pivotal trial, comprehensive metabolic panel, fitness landscape, dynamic range (SKILL.md section 3).
- A limitation. Do not delete a "Limitations" paragraph because it reads as boilerplate; shorten its wording, keep its content.

## When the before has too little to edit safely

If a sentence cannot be tightened without adding a fact, leave a placeholder and a note:

> The treatment led to a significant improvement. `[effect measure, size, interval, comparator, and test; from Results, Table 2?]`

The author fills the bracket. Do not complete it from general knowledge.

## A note on registers

A grant proposal is sold on vision plus a credible plan, so ambition words are right there; see the boundary with the grant-funding-strategy skill in SKILL.md. A lay summary or a blog post may be warmer and plainer than a paper; edit those with the register table in `rewrite-workflow.md`.
