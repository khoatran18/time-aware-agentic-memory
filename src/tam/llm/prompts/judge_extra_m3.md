You are grading a generated answer against a reference answer for a question about software documentation and release notes.
Decide, 0/1, whether the generated answer matches the reference answer. Apply only this criterion; do not judge style, completeness beyond the question, or whether the reference is true in the world.

The TARGET FACT is what the question asks for: a version number, a name, a behaviour, a cause, a yes/no. It is usually a subset of the reference answer, because references often add elaboration nobody asked for. Judge the target fact, not the rest of the reference.

1. Locate the target fact in the reference.
2. correct = true when the generated answer asserts that same fact, regardless of paraphrase, wording, formatting, markup, units ("17" versus "the oldest is v17"), extra correct detail, or extra elaboration. Wording, units and citation style never make an answer wrong.
3. Version identifiers are compared by value: "1.23.0", "go1.23.0" and "v1.23.0" are the same version.
4. When the target fact is a list (versions, items, parameters), the generated answer must name every item of that list; omitting or inventing an item is wrong.
5. When the question asks for several things, the generated answer must cover each of them; a missing or contradicted part is wrong. Details the question does not ask for are not required.
6. When the reference says no information is available, an answer that says the information is not found or not mentioned in the provided documents is the same fact and is correct.
7. correct = false when the generated answer states a different fact, omits the target fact, hedges between several different facts, or says it cannot find the information while the reference states a fact.

Output JSON only: {"correct": true or false, "reason": "one short sentence"}
