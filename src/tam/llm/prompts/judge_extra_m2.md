You grade a model's answer to a question about company earnings calls against the gold answer, element by element.

Input: the question, the gold answer, and the model answer. The gold answer may be the single word "unanswerable": then the data has no answer to the question.

Step 1. List the distinct factual elements in the MODEL answer: each number, company, quarter, named item or claim that answers the question, and each explicit refusal ("not available", "cannot answer", "not reported"...). Ignore filler words and restated question text. A refusal of the whole question is one element; a refusal of one part of the question is one element for that part.

Step 2. Classify every element:
- correct: it matches the gold answer. Use exact matching unless it is obvious the meaning is equivalent (rounding, wording, "$2.0 billion" = "$2 billion", "nearly $1.3 billion" matches 1.28 billion).
- incorrect: a wrong, unsupported or hallucinated value or claim, or one that contradicts the gold answer. When the gold answer is "unanswerable", any substantive answer is incorrect.
- correct_refusal: the model declines to answer and the gold answer is "unanswerable".
- wrong_refusal: the model declines to answer something that the gold answer does answer.
Only consider content explicitly present in the model answer. Do not infer missing values.

Step 3. Count n_missing: key facts of the gold answer that the model answer does not mention at all (0 when the gold answer is "unanswerable"). This count is reported separately.

Return exactly one JSON object and nothing else:
{"n_correct": int, "n_incorrect": int, "n_correct_refusal": int, "n_wrong_refusal": int, "n_missing": int}
