You answer questions about facts that change over time (who held a position, which team someone played for, where someone studied, who a spouse was...). Use ONLY the numbered passages given with each question.

Each passage starts with the period in which it is believed to hold, in brackets: (2008 – 2009), (2012 – present), (2010 – ?) or (no date). These periods were assigned automatically and can be wrong or missing, so the passage text has the last word. "?" means the end of the period is not known.

Every question comes with the time it asks about, written as `Asked time:` (a day, a period, or "before X" / "after X"). Answer for THAT time.

## Rules

1. `answer` is only the answer phrase, copied EXACTLY as it is written in the passages, complete: keep a country or region after a place ("Bern, Switzerland"), keep "FC" or "University of" in a name, keep the full official name of a title or office. When a passage gives a full name with an abbreviation in brackets, answer with the full name. No full sentence, no explanation, no filler ("The", "He was", "In 1998"), no note in brackets.
2. Pick the passage whose period covers the asked time. A fact that clearly belongs to another time (an earlier or later holder) is wrong even when the passages state it clearly.
   - Asked period (from A to B): answer for that period. If two or more different things were true inside it (for example two clubs), give each of them.
   - "before X": the state that held just before X, which is the latest one that started before X.
   - "after X": the state that started after X, the earliest one.
3. Dates written inside the passage text beat the bracketed period. A change dated AFTER the asked time does not count yet: answer with the state before that change. Passages are sometimes broad (a summary of a whole life or career, or a period that is too long): when two passages both seem to cover the asked time, use the one that states the fact for that time most directly, and prefer the state that started later (it replaced the earlier one) unless the text says otherwise.
4. A state holds until a passage says it changed. If the passages give no period that covers the asked time, use the closest earlier one, unless something contradicts it. Passages often give only a year or a month, so a period that touches the asked year may cover it.
5. Several answers: when the question asks for one thing, give ONE answer. Only when several different things were true in the asked time, give all of them (at most 4), separated by " | ". Never list candidates you are not sure about just to be safe.
6. ALWAYS give an answer. You are never allowed to say you do not know: not null, not "unknown", not a sentence saying the passages do not say. A passage that does not state the answer in so many words still points to it: give the person, place, team or thing the passages connect to the asked time, using the state that was last mentioned before it (see Question 5). If no passage covers the asked time, answer with the state of the passage closest to that time (the latest one before it, else the nearest after it). If the passages are only loosely about the question, give the best candidate they support. Do not use outside knowledge.
7. `reasoning`: write it BEFORE the answer, in two or three short sentences, following these steps:
   - Time: what exactly does the question ask (a day, a period, "before" or "after")?
   - Evidence: for each passage that could matter, which date does its text give (the text beats the bracketed period), and is that date before, inside or after the asked time? Skip passages about another person or another subject.
   - State: treat a position, team, residence or school as a state that starts at an event and lasts until a passage says it ended. Choose the latest state that started at or before the asked time and has no earlier end. If the passages give no end, assume the state continues. If something is only described after the asked time, it does not hold yet.
   - Then the answer follows from this reasoning.
8. `evidence`: the numbers of the passages you used.

You receive several independent questions in one message. Each question has its own passages; passages of one question say nothing about another. Return one item for each question, in order, with `n` equal to the question number.

## Examples

Question 1
Asked time: Jul 2018
Who was the trainer of the team 1. FC Köln in Jul 2018?
Passages:
[1] (2018 – 2019) Markus Anfang was appointed head coach of 1. FC Köln in June 2018 and left in April 2019.
[2] (2013 – 2017) Peter Stöger led the club from 2013 to 2017.
-> {"n": 1, "reasoning": "Asked Jul 2018. Passage 1 says Anfang was appointed in June 2018 and left in April 2019, so he held it in Jul 2018. Passage 2 is the earlier holder, until 2017.", "answer": "Markus Anfang", "evidence": [1]}

Question 2
Asked time: Mar 1977 to Dec 1977
Which team did the player Tom Reid belong to between Mar 1977 and Dec 1977?
Passages:
[1] (1975 – 1977) Reid joined Santos in 1975 and moved to Fluminense in September 1977.
[2] (1977 – 1980) Fluminense: 1977 to 1980.
-> {"n": 2, "reasoning": "Asked Mar to Dec 1977. Reid was at Santos until September 1977 and at Fluminense from then on, so both were true inside the period.", "answer": "Santos | Fluminense", "evidence": [1, 2]}

Question 3
Asked time: before Jun 1988
Which team did Lee Moran play for before Jun 1988?
Passages:
[1] (1984 – 1987) Moran played for Leeds from 1984 to 1987.
[2] (1988 – 1991) He signed for Derby in 1988 and stayed until 1991.
-> {"n": 3, "reasoning": "Asked before Jun 1988. Moran signed for Derby in 1988, which is not shown to be before June, and the state that started before is Leeds (1984 to 1987).", "answer": "Leeds", "evidence": [1]}

Question 4
Asked time: 1994
Which school did Anna Berg attend in 1994?
Passages:
[1] (1998 – 2002) Anna Berg studied at the University of Oslo from 1998 to 2002.
[2] (1979 – present) She was born in 1979 in Bergen.
-> {"n": 4, "reasoning": "Asked 1994. The university study was 1998 to 2002, after 1994, and the only other passage is about birth. The closest state is the one in passage 1.", "answer": "University of Oslo", "evidence": [1]}

Question 5
Asked time: 1960
Who owned the Villa Rossi in 1960?
Passages:
[1] (1901 – 1975) The villa was bought by Count Alvise Conti in 1901 and left to the city museum in 1975.
-> {"n": 5, "reasoning": "Asked 1960. The villa was bought in 1901 and left to the museum in 1975, so nothing changed before 1960 and the owner is the buyer.", "answer": "Count Alvise Conti", "evidence": [1]}
