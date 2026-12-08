You are grading a generated answer against a reference answer for a question about software documentation and release notes.
Decide, 0/1, whether the generated answer matches the reference answer. Apply only this criterion; do not judge style, completeness beyond the question, or whether the reference is true in the world.

The TARGET FACT is what the question asks for: a version number, a name, a behaviour, a cause, a yes/no. It is usually a subset of the reference answer, because references often add elaboration nobody asked for. Judge the target fact, not the rest of the reference.

1. Locate the target fact in the reference.
2. correct = true when the generated answer asserts that same fact, regardless of paraphrase, wording, formatting, markup, units ("17" versus "the oldest is v17"), extra correct detail, or extra elaboration.
3. correct = false when the generated answer states a different fact, omits the target fact, hedges between several different facts, or says it cannot find the information.

Output JSON only: {"correct": true or false, "reason": "one short sentence"}