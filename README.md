# MetricGuard AI

[Open the live KPI checker](https://codewithpratech.github.io/metricguard-ai/) · [Download the trained weights](weights.json) · [Inspect the benchmark](predictions.csv)

**A reproducible audit of business KPI claims.** A team reports that conversion improved by 50%. Conversions rose from 100 to 150, but the audience doubled from 1,000 to 2,000. Conversion went from 10% to 7.5%. That is a drop of 2.5 percentage points, or a relative decline of 25%.

MetricGuard asks which metric the analyst means, suggests a formula from the English question, then checks the reported value against structured counts. The analyst can review the denominator, change the formula and rerun the check.

## Try the demo

Download [the self-contained HTML demo](docs/index.html) using GitHub's **Download raw file** button and open it directly in a modern browser. All calculations and model inference run on the device. To rebuild it from the weights and interface, run `python build_demo.py`.

Clone this repository with Python 3.10 or newer. Inference uses the standard library and the included [open weights](weights.json).

```bash
git clone https://github.com/CodeWithPraTech/metricguard-ai.git
cd metricguard-ai
python app.py
```

Open [the local dashboard](http://127.0.0.1:8864). Pick one of five example audits, or type your question and choose **Suggest formula**. Confirm the formula before entering values. Select **Check claim** to see the recalculated result. Examples load a known formula alongside the live suggestion so the arithmetic stays inspectable.

```bash
python audit.py "Calculate relative growth in the conversion rate." --values old_success=100 old_total=1000 new_success=150 new_total=2000 --claim 50
```

Expected verdict: `mismatch`. The calculated rate change is `-25.00 %`.

## How a claim is checked

```mermaid
flowchart LR
 Q[English KPI question] --> R[Formula classifier]
 R --> V{Score at least 0.5?}
 V -->|Yes| P[Suggest formula]
 V -->|No| C[Ask for clarification]
 C --> S[Analyst selects formula]
 P --> S
 S --> D[Validate source values]
 D --> A[Decimal calculation]
 A --> B[Compare with reported KPI]
 B --> E[Show result, unit and calculation]
```

| Label | Meaning | Unit |
|---|---|---|
| relative_change | Change in a quantity divided by its starting value | % |
| rate_growth | New rate divided by old rate, minus one | % |
| point_change | New rate minus old rate, multiplied by 100 | pp |
| pooled_rate | Combined successes divided by combined exposures | % |
| share | Part divided by total | % |
| margin | Gross profit divided by revenue | % |
| markup | Gross profit divided by cost | % |

Percentage results use a factor of 100. Supply amounts and counts, and enter a claim as a displayed percentage or point value. The checker rounds both sides to two decimals with decimal half-up rounding. Missing data, nonpositive denominators and impossible part/total combinations trigger review.

## Model card · local router v1

The TF-IDF classifier learns a seven-way mapping from English questions to formulas. The local model uses multinomial logistic regression with C=10 and unigrams. Its [JSON parameters](weights.json) include vocabulary order, IDF values, class weights and intercepts. [audit.py](audit.py) reconstructs L2-normalized TF-IDF vectors and applies softmax. Training checks prediction parity on every test example.

| Held-out results | Correct / 504 | Accuracy | Macro-F1 |
|---|---:|---:|---:|
| TF-IDF + multinomial Naive Bayes | 356 | 70.63% | 0.6887 |
| MetricGuard logistic regression | 431 | 85.52% | 0.8460 |

The gain was **75 additional correct routes** or **14.88 percentage points** using unrounded values. The table covers raw formula selection before abstention. It measures neither numeric calculation accuracy nor the accuracy of a fine-tuned language model. See [per-question predictions](predictions.csv) and [confusion matrices](results.json). Confusion matrix rows are actual labels and columns are predictions.

**Error analysis.** The model classified 36 of 72 markup questions as margin and 36 of 72 quantity-growth questions as rate growth. The phrasing of the denominator matters. A model score is an uncalibrated ranking signal. Manual formula review is especially valuable for ambiguous requests.

## Data and validation

[generate.py](generate.py) builds 3,024 synthetic instruction/response pairs using 84 original question frames, 36 business nouns and seven contexts. Seed 1642 fixes the randomized context and ordering. Each class uses eight training frames, two validation frames and two test frames. Business nouns recur across splits. Each held-out split has 14 distinct core frames and 504 surface variants, so these results have limited linguistic diversity. Some synthetic product and metric combinations sound unnatural. There is no customer data in the corpus.

| Split | Examples | Purpose |
|---|---:|---|
| [Train](data/train.csv) | 2,016 | Fit both classifiers and prepare Adaption data |
| [Validation](data/validation.csv) | 504 | Choose unigram vs bigram features and C among 1, 10 and 50 |
| [Test](data/test.csv) | 504 | Compare the selected classifier with the baseline |

The source files use `instruction` and `response`. The shared instruction prefix lists every possible label, so the local vectorizer strips it before fitting. The label is determined by the frame. Adaption Visualize checked 288 training rows per label, zero invalid or missing labels and zero exact duplicate instructions. Adaptive Data was configured for English prompt rephrasing with single-label answers. The local benchmark uses the original generated splits.

## Reproduction

### Adaption and ambiguity checks

Adaptive Data received only the training split. Prompt rephrasing and metadata injection were enabled with a one-label blueprint. In a 100-row preview, 22 enhanced completions differed from the original labels. One example turned markup over acquisition cost into margin. The AutoScientist run pairs enhanced prompts with original completions. Review adapted phrasing too, since a rewrite can change the intended denominator.

On December 17, 2026, AutoScientist accepted a Qwen3.5 2B LoRA run on the 2,016 training rows with zero added augmentation rows. The launch confirmation showed three epochs, rank 16, alpha 32 and a learning rate of 0.00001. The dashboard reported Running. The [earlier recipe preview](adaption_recipe.json) records parameters from setup. The benchmark and currently published weights are for the local classifier. [Hugging Face release](https://huggingface.co/psp290/MetricGuard-AI) · [Kaggle release](https://www.kaggle.com/datasets/pratiktech9o/metricguard-ai-kpi-formula-benchmark)

For a separate check, run `python evaluate.py` on [28 individually written challenge questions](data/challenge.csv). The local classifier got 20 of 28 right (71.43%, macro-F1 0.7018). These examples were written after the synthetic benchmark run. They probe phrasing such as "out of every hundred" and "what we paid the supplier". Compare another model by saving its raw formula labels in row order, one per line, and running `python evaluate.py --predictions labels.txt`. Extra text or unknown labels count as errors. Keep reference answers out of prompts.

### Local training

Training was tested with Python 3.14. Run these commands in a fresh environment.

```bash
python -m pip install -r requirements.txt
python generate.py
python train.py
python -m unittest -v
```

The unit tests cover class balance, split separation, formula arithmetic, inconsistent inputs, rounding and zero denominators. The demo accepts one English request at a time. Users must supply the underlying numbers and confirm their meaning. It cannot establish the accuracy of upstream business records, infer causality or identify arbitrary spreadsheet errors.

## Attribution

Created for the HackCulture Adaptive Intelligence Challenge with AI-assisted code and synthetic question authoring. The original code, generated CSVs and local JSON weights are available under the [MIT license](LICENSE). Third-party tools retain their own terms.
