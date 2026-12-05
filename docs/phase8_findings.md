# Phase 8 quantitative findings

These findings are generated from `reports/phase8/findings.json`. Proportion intervals are 95% Wilson intervals. Model uncertainty uses match-level bootstrap resampling. They describe the 2022 World Cup release and do not establish causal effects.

## 1. Most recorded passes have a rankable visible-option frame

PassIQ ranked at least one visible teammate for **57,330 of 68,515 recorded passes: 83.7%** (95% CI **83.4%–83.9%**). The remaining passes should not silently enter option-ranking denominators.

## 2. Named comparisons require a much stricter denominator

Only **7,085 of 57,330 ranked events: 12.4%** (95% CI **12.1%–12.6%**) have a recorded pass end that can be confidently associated with one visible teammate under the conservative distance-and-separation rule. This is why most alternatives remain anonymous and why player-level claims are deliberately limited.

## 3. More than one-third of leading options are sensitivity-dependent

The leading option remained unchanged in **36,972 of 57,330 events: 64.5%** (95% CI **64.1%–64.9%**). The other **20,358 events: 35.5%** were inconclusive under the prespecified perturbations. This challenges the tempting initial story that every event has one clear model-preferred alternative.

## 4. The recorded pass is rarely the model's first-ranked candidate in the auditable subset

Among the **7,085** reliably matched recorded passes, the recorded destination ranked first by expected positive threat in **1,288 cases: 18.2%** (95% CI **17.3%–19.1%**). A typical ranked event contained seven candidates (interquartile range **5–8**). This does not mean the other options were better decisions: the model cannot observe intent, body orientation, off-ball motion, or the outcome of an unattempted pass.

## 5. Calibrated xPass improves on a constant-rate baseline, with weaker long-pass performance

On **9,868 passes from ten held-out matches**, calibrated xPass achieved a Brier score of **0.1147** (95% match-bootstrap interval **0.1046–0.1232**), versus **0.1435** for the constant training-completion-rate baseline—a 20.0% relative reduction. Brier score was **0.0887** for 4,033 medium passes and **0.1636** for 1,758 long passes, identifying long passes as the weakest reported distance segment.

The full baseline, game-state, distance-band, calibration, log-loss, and ROC-AUC evidence is stored in the machine-readable findings artifact.
