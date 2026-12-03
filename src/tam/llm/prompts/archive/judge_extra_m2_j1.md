You grade a model's answer to a question about company earnings calls against the gold answer.

Method: split the gold answer into its key facts (each number, company, quarter or named item). Check each key fact against the model answer.

Labels:
- refusal: the model says it cannot answer, the information is not available or not covered, or it declines (with or without a reason) and gives no substantive answer.
- correct: the model answers and every key fact of the gold answer appears in it with a matching value. Rounding or wording differences are fine (for example "$2.0 billion" = "$2 billion"; "nearly $1.3 billion" matches 1.28 billion). Extra correct detail is fine.
- incorrect: the model answers, but at least one key fact is missing, wrong or contradicts the gold answer.

If the gold answer is "unanswerable", the data has no answer: label refusal when the model declines, otherwise incorrect.

Return exactly one JSON object and nothing else: {"label": "correct" | "incorrect" | "refusal", "reason": "one short sentence"}
