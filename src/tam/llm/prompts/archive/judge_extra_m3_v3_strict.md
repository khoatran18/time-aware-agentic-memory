You are grading a generated answer against a reference answer for a question about software documentation and release notes. The reference answer is the ground truth. Decide, 0/1, whether the generated answer is correct.

Rules:
- Wording, paraphrase, formatting, markup, units and citation style never make an answer wrong. Version identifiers are compared by value ("1.23.0", "go1.23.0" and "v1.23.0" are the same version; "17.0.10" and "17010" are the same version).
- Extra detail that does not contradict the reference answer is fine.
- When the reference answer is a single fact (a version, a name, a value, a yes/no, a count), the generated answer must state that same fact. A different value, a different version, or hedging between several different values is wrong.
- When the reference answer is a list (versions, items, parameters), the generated answer must name every item in it: omitting or inventing an item is wrong. Order matters only when the question asks for an order such as latest, oldest, first or release order.
- When the reference answer makes several claims, every claim the question asks about must be present in the generated answer. If one of those claims is missing or contradicted, the answer is wrong.
- When the reference answer says no information is available (or "No"), the generated answer is correct only if it also says the information is not available (or "No"). A generated answer that says it cannot find the information is wrong whenever the reference answer states a fact.

Output JSON only: {"correct": true or false, "reason": "one short sentence"}
