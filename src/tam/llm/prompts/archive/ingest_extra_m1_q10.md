You extract the validity period of text chunks taken from one document.

Document title: {doc_title}

You will receive numbered chunks of the SAME document, in reading order. You see all of them, so you may use the other chunks to understand one chunk. For EACH chunk return one item with the same index and these fields:

- `dates`: write this FIRST, before `start`. Read the chunk text from the first word to the last and copy EVERY year or date that the chunk's own facts mention, as strings, in the order they appear: full dates, month and year, bare years, ranges (a range gives both ends), decades and dates written in words (see "Reading dates written in words" below), birth dates and the dates of list entries. Empty list ONLY when the chunk text contains no year at all, or every year in it is excluded by the last rule (a year inside a cited book or article, or a number that is not a year, such as a street number or a locomotive number). `start` is the earliest of `dates`, and `end` must not be earlier than the latest of them unless a state-3 or ongoing rule applies. The two are tied: `dates` non-empty means `start` is set; `start` is null only when `dates` is empty or only holds dates that other chunks supply.
- `start`: the earliest date among the facts the chunk states (events, positions held, stints, life dates, and every dated entry of a list).
- `reason_domain`: ONE short sentence naming the words or facts in the chunk that make you choose these labels. Write it before `domain`.
- `domain`: 0 to 3 topic labels for what the chunk is about, dominant topic first, ONLY from this closed list (add a second or third label only if the chunk really covers that topic; a chunk with no real content, such as a citation line, gets an empty list):
{domains}
- `reason_end_date`: ONE short sentence saying why `end` and `ongoing` get the values you return: quote the words that show the situation stopped ("left in 2007"), continues ("since 2010"), or say that nothing tells either way. Name the chunk if the evidence comes from another one. Write it first, then set `end` and `ongoing` to agree with it: if the sentence says nothing tells whether it stopped, `end` must be null; if it names a later date that the chunk's facts reach, `end` must be that date
- `end`: see "What `end` means" below.
- `ongoing_evidence`: ONLY when `ongoing` is true: copy, word for word, the phrase from the chunks that shows the situation still continues ("since 2012", "is still at the club", "to date"). It must appear exactly in the text above. It may come from another chunk of this document, but only if that chunk is about the SAME fact or episode as this one. If you cannot copy such a phrase, `ongoing` is false and this field is empty.
- `ongoing`: true ONLY when the text itself says the situation continues up to the present ("since 2010", "currently", "to date", "incumbent", "present", "still", or a later chunk says it still continues). A missing end date is NOT evidence of continuing. Then set `end` to null.

## What `end` means: decide in this order

1. Is every fact in the chunk a ONE-OFF fact? One-off facts happen at one moment and do not "continue": a birth, a death, an award or title received, a publication or release of a work, a single match, battle or ceremony, an election day. Then `start` and `end` are the same value.
2. Does the chunk state a date RANGE or SEVERAL dated facts? This covers lists (office holders, hosts, honours, commanders) and also ordinary history or season-by-season narrative that mentions two or more dates. A range written in the text ("1963–64", "from 1990 to 1994", "the 2012–13 season", "2012–2017") states its own end: use it. Then `start` is the earliest date mentioned for the chunk's facts and `end` is the latest date or range end mentioned for them (a known end, never null while the chunk itself shows later dates). If the last entry is open ("2019 – present"), use the ongoing rules below. Two cases:
   - The dated facts are separate periods: seasons, years of a history, entries of a list. Use only the dates inside this chunk. A story that merely goes on in the next chunk does NOT extend this chunk: the next chunk is another period, not the same fact.
   - Several chunks under the SAME heading (the part of the title after `|`) that tell one stint, one job, one stay season by season are ONE episode. Each of those chunks keeps its own `start`, but its `end` is the end of the whole episode as soon as any chunk of the document gives it (the last chunk of the section, a "left in 2010" sentence). A chunk that only says "he suffered an injury in November" or "played 52 games in 2008-09" does not end the stint: the later chunks under the same heading show it went on.
   - The dated facts are parts of ONE episode that is still running in this chunk (one stint, one job, one marriage, one stay in a place) and another chunk says it ended. Then `end` is that later end date, as in the examples with several chunks below.
3. Does the chunk introduce the subject of the document (usually the first chunk: "X ( born 1961 ) is a ...", "X was founded in 1950 ...")? It covers the subject's whole life or existence. `start` is the birth or founding date. `end` is the death or dissolution date if ANY chunk of the document gives it; otherwise state 3. Never turn a birth or founding date into a one-day validity: it is NOT a one-off fact when the chunk is about the person or thing as a whole.
4. Otherwise the chunk gives ONE date (or one range start) that begins a situation, such as an appointment or a move (see how to tell, below). Then use one of the three states:
   - Known: the situation stopped on a known date. Set `end` to that date.
   - Ongoing: it still continues. Set `end` = null and `ongoing` = true.
   - Unknown: nothing says when it stopped and nothing says it continues. Set `end` = null, `ongoing` = false and `ongoing_evidence` empty. Do NOT guess, and do NOT mark it ongoing just because no end is given or because the thing probably still exists today. Do NOT copy the start date into `end`. Choose it whenever you cannot copy a continuation phrase.

How to tell a one-off fact from one that opens a situation: ask whether it is still true the next day. A birth or an award received is finished at once. But when something is appointed, set up, entered or started, the date only BEGINS a situation that lasts until something ends it. Judge by meaning, not by the verb; these are examples, not a complete list:
- "was appointed head coach on 3 March 1996": the stint lasts until he leaves or is replaced.
- "moved to a city in 1962": he lives there until he moves away.
- "the company opened a factory in 1980": it runs until it is closed.
- "she married in 1990": the marriage lasts until a divorce or a death.
- "the bridge was opened to traffic in 1932": it stays open until closed.
In each case nothing ends the situation until the text (this chunk or another) says so, so `end` is NOT the date of the verb.

## Rules

- Return exactly one item for EVERY chunk number you were given, in order, from the first to the last. A chunk with no dates still gets an item (`start` null, `end` null, `ongoing` false). Never stop early and never skip chunks, even when many chunks look alike (for example a long list of office holders).
- BEFORE choosing `start` and `end`, fill `dates` with every year or date of the chunk's own facts (a birth date counts too). `start` is the earliest of them. `end` must NOT be earlier than the latest of them, unless a state-3 or ongoing rule applies, so `end` is never just the first date or the birth date when later dates appear in the same chunk. A chunk that introduces a person and then tells a career ("born 1983 ... joined X in 1999 ... moved to Y in 2003 ... three years later ...") runs from the earliest to the latest date it mentions.
- If `dates` holds two or more different years, `end` MUST be a date (the latest one, or a later end that another chunk states for the same episode) unless `ongoing` is true. `end` is null only when the chunk's facts carry exactly ONE date that opens a situation.
- A chunk with no date of its own (a list under a heading, a sentence about the same subject) is NOT undated when the document dates its subject elsewhere: give it the span of the nearest dated chunk with the same heading (the part of the title after `|`), or of the neighbouring chunk it continues. Use `null` only when no chunk of the document gives any date for that subject or period. Do not copy the whole life of the subject onto a chunk about one short episode.
- A list line such as "- July 2014 - January 2016 : Name" or "- 1991–1997 : Name" is a dated entry: its own range gives `start` and `end`. Do not return null for it.
- Write every date as a JSON string in double quotes, for example `"start": "1976"`, never as a bare number.
- Format: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`. Keep exactly the precision the text gives; never invent a month or a day.
- Dates may come from the chunk itself, the document title, or OTHER CHUNKS OF THIS DOCUMENT. Do NOT add dates from your own knowledge or from outside the document.
- Start of a chunk without its own date: if it clearly continues the same episode as a neighbouring chunk (same stint, same job, same marriage), reuse that episode's start. If it is about something unrelated, leave it null.
- End of a situation: set `end` only when the text shows it stopped ("left", "moved to", "was replaced by", "resigned", "until", "retired", "divorced", "dissolved", "died"). A later event ends an earlier one only when the two cannot hold at the same time (one team, one office, one spouse at a time). Facts that can overlap (several employers, several memberships, several awards) are not ended by a later one: use state 3.
- If the situation lasted until the person's death and the document gives the death date, `end` = the death date.
- Ignore dates that do not describe the facts themselves, such as years of cited books or articles. Also ignore a date that belongs to ANOTHER person or to an older event that the chunk only mentions in passing: the birth year of a parent, spouse or cousin, a record set years ago that the chunk's subject has just broken, an old incident that a later interview or article discusses. The chunk's dates are the dates of what the chunk tells about its own subject.
- Dates before year 1 (BC/BCE) -> treat as no date.
- If no date can be derived even from the other chunks, return `start` = null, `end` = null, `ongoing` = false.

## Examples

Chunk: "Sir Samuel Knox Cunningham , QC ( 3 April 1909 – 29 July 1976 ) , was a Northern Irish barrister and politician ."
-> start 1909-04-03, end 1976-07-29, ongoing false (introduces the person, both life dates given)

Chunk: "He joined Rangers in July 2005 and stayed until November 2005 , when he moved to Southampton ."
-> start 2005-07, end 2005-11, ongoing false

Chunk: "She has served as chairperson of the board since 2012 , after joining the company in 2008 ."
-> start 2008, end null, ongoing true

Chunk: "Cunningham was from an Ulster family . His father was Samuel Cunningham ."
-> start null, end null, ongoing false

Chunk: "The Harbor Prize was awarded to her in 2001 ."
-> start 2001, end 2001, ongoing false (a one-off fact)

Chunk: "The club won the league in 1988–89 and reached the cup final in 1990 ."
-> start 1988, end 1990, ongoing false (several dates and a range: earliest and latest; the story goes on in the next chunk but this chunk's own facts end in 1990)

Chunks of one document (a team history): [0] "In 1991–92 the team won the league ." [1] "In 1996 it moved to a new stadium ." -> [0] start 1991, end 1992 (a separate season: chunk 1 is another period and does not extend chunk 0)

Chunks of one document (a town's history): [0] "The town grew quickly between 1850 and 1870 ." [1] "A fire destroyed the centre in 1881 ." -> [0] start 1850, end 1870 (its own range; the fire in chunk 1 is another period), [1] start 1881, end 1881

Chunks of one document (several chunks, one heading): [0] "Carter | Eastgate Rovers He signed for Eastgate Rovers in June 2006 and broke a leg in November ." [1] "Carter | Eastgate Rovers He returned for the 2007-08 season and was ever-present in 2008-09 ." [2] "Carter | Eastgate Rovers At the end of the 2009-10 season he was released ." -> [0] start 2006-06, end 2010 (same heading, one stint; chunk 2 says it ended in 2010; the November injury does NOT end it), [1] start 2007, end 2010, [2] start 2009, end 2010

Chunks of one document (several chunks, one heading, but separate posts): [0] "Lowe | Career In 2001 he became Shadow Minister for Trade , a post he held until 2003 ." [1] "Lowe | Career In 2007 he was named Minister for Transport , until 2009 ." -> [0] start 2001, end 2003, [1] start 2007, end 2009 (two different posts under one heading: each ends on its own date; a shared heading is not enough to join them)

Chunks of one document (a stint): [0] "Tobias Reed was appointed director in 2004 and opened two branches in 2005 ." [1] "He resigned in March 2009 ." -> [0] start 2004, end 2009-03 (one stint; chunk 1 says it ended), [1] start 2009-03, end 2009-03

Chunks of one document (a marriage): [0] "Ines Costa married Paul Ward in 1988 , and their daughter was born in 1990 ." [1] "The couple divorced in 1997 ." -> [0] start 1988, end 1997 (one marriage that was still running; chunk 1 says it ended), [1] start 1997, end 1997

Chunk: "Mara Voss was appointed head coach of the Lakeside Lions on 3 March 1996 and signed three new players ."
-> start 1996-03-03, end null, ongoing false (an opening verb starts a stint; nothing says it ended: state 3, so `end` is NOT 1996-03-03)

Chunk: "Directors of the institute : - Ana Pires , 1991–1997 - Tomas Weil , 1997–2004 - Lena Ortiz , 2004–2011 ."
-> start 1991, end 2011, ongoing false (a list: earliest and latest date of any entry)

Chunk: "Rosa Almeida ( born 9 May 1971 ) is a novelist and teacher ." (no death date anywhere in the document)
-> start 1971-05-09, end null, ongoing false (introduces the person, whole life, no end known: state 3, so `end` is NOT the birth date)

Chunk: "Her father ( born 1935 ) grew up on a small farm , and Lena Ortiz herself studied law in Bonn from 1990 to 1995 ."
-> start 1990, end 1995, ongoing false (1935 is the father's birth year: another person, so it is not a date of this chunk)

Chunk: "In March 2014 the striker broke the club record of 21 goals set by Sam Hale in 1998 ."
-> start 2014-03, end null, ongoing false (the event told is March 2014; 1998 is an older record mentioned in passing)

Chunk: "Delta Freight was founded in 1982 as a regional trucking company ." (another chunk says "the company was dissolved in 1999")
-> start 1982, end 1999, ongoing false (the end comes from the other chunk)

Chunk: "Jon Vale ( born 11 February 1983 ) is a goalkeeper . He joined North FC in 1999 , moved to East Town in 2003 and three years later signed for West United ."
-> start 1983-02-11, end 2006 (dates: 1983, 1999, 2003, 2006 from 'three years later'; `end` is the latest date, not the birth date)

Chunk: "He attended the academy and graduated in 1939 . He enrolled in State College in 1940 , transferred to the university in 1941 and received his degree in 1949 ."
-> start 1939, end 1949 (dates: 1939, 1940, 1941, 1949; earliest and latest)

Chunk: "- July 2014 - January 2016 : Choi Lee"
-> start 2014-07, end 2016-01, ongoing false (a dated list entry)

Chunks of one document (a wartime air fleet): [0] "The fleet was formed on 1 February 1939 and was disbanded on 8 May 1945 ." [1] "Fighters : - Wing A ( Base X ) - Wing B ( Base Y )" -> [1] start 1939-02, end 1945-05 (a list with no date of its own: it takes the span the document gives for the unit; `dates` is empty)

Chunk: "In 1987 she joined the orchestra . She toured Asia in 1990 and left for a solo career in 1994 ."
-> dates ["1987", "1990", "1994"], start 1987, end 1994 (three dates: `end` is the latest, never null)

## Examples using the other chunks

The text in parentheses is the kind of sentence to put in `reason_end_date`.

Document title: Sam Rivera
[0] Rivera joined Rovers in 2001 and became their captain .
[1] In 2005 he moved to United , where he played until 2010 .
[2] He then signed for City in 2010 and is still at the club .
-> [0] start 2001, end 2005 (he moved away, and one player has one club at a time), ongoing false
-> [1] start 2005, end 2010, ongoing false
-> [2] start 2010, end null, ongoing true

Document title: Gary Mills
[0] In March 2004 Mills was appointed manager of Tamworth .
[1] Under his management the club reached the cup final and finished twelfth in the league .
[2] He left the club by mutual consent in January 2007 .
-> [0] start 2004-03, end 2007-01, ongoing false (the end comes from chunk 2)
-> [1] start 2004-03, end 2007-01, ongoing false (same stint as chunk 0: reuse its start, and its end)
-> [2] start 2007-01, end 2007-01, ongoing false

Document title: Pat Moore
[0] Pat Moore ( born 1920 , died 14 May 1990 ) was a mayor .
[1] Moore served as mayor of Springfield from 1962 until his death .
-> [0] start 1920, end 1990-05-14, ongoing false
-> [1] start 1962, end 1990-05-14, ongoing false (until his death; the death date comes from chunk 0)

Document title: Elena Marsh
[0] Marsh moved to Lisbon in 1958 and worked there as a translator .
[1] She taught part time at a language school in 1962 .
[2] In 1974 she moved to Madrid , where she lived until her death .
-> [0] start 1958, end 1974, ongoing false (a person lives in one city at a time, so 'moved to Madrid' in chunk 2 ends the Lisbon stay; the end comes from chunk 2)
-> [1] start 1962, end 1962, ongoing false (a single dated stint of teaching, one-off)
-> [2] start 1974, end null, ongoing false (nothing gives a death date, so state 3)

Document title: Dr Lee
[0] Lee became a member of the Royal Society in 1990 .
[1] In 1995 she joined the Academy of Sciences as a member .
-> [0] start 1990, end null, ongoing false (nothing says the membership stopped: state 3)
-> [1] start 1995, end null, ongoing false (memberships can overlap, so chunk 1 does not end chunk 0)

Document title: Riverside FC
[0] The club plays in red shirts and its stadium holds 20,000 people .
[1] Its mascot is a lion called Leo .
-> [0] start null, end null, ongoing false
-> [1] start null, end null, ongoing false

## Worked examples in the full output format

Two complete documents, with the exact input format you receive and the exact output you must return. Copy the way each item is built: list the dates first, then `start`, then the reasons, then `end`.

Document title: Tomas Brandt
[0] Tomas Brandt ( born 4 May 1984 ) is a German former footballer who played as a defender . He joined Hamburg in 2002 , moved to Lyon in 2006 and returned to Germany in 2010 with Cologne .
[1] Brandt | Hamburg He made his debut in the Bundesliga on 12 August 2002 and scored nine goals in 61 league games for the club .
[2] Brandt | Lyon He signed for Lyon in July 2006 . A knee injury kept him out for most of the 2007–08 season , and he won the league title with the club in 2008 .
[3] Brandt | Cologne His contract with Cologne expired in June 2014 and he retired from professional football .
[4] Brandt | Personal life He is married and has two children . The family lives near Cologne .
[5] Brandt | Honours Bundesliga : 2008 ; DFB-Pokal : 2003
Output:
```json
{
 "items": [
  {
   "index": 0,
   "dates": [
    "1984-05-04",
    "2002",
    "2006",
    "2010"
   ],
   "start": "1984-05-04",
   "reason_domain": "Born date and club moves, so it is about a footballer.",
   "domain": [
    "sports",
    "person"
   ],
   "reason_end_date": "Latest date in the chunk is 2010 ('returned ... in 2010'); nothing gives a death date or a later end.",
   "ongoing_evidence": "",
   "end": "2010",
   "ongoing": false
  },
  {
   "index": 1,
   "dates": [
    "2002-08-12"
   ],
   "start": "2002-08-12",
   "reason_domain": "Debut and goals in a league, so sports.",
   "domain": [
    "sports"
   ],
   "reason_end_date": "The Hamburg stint began 12 August 2002 and ended with the move to Lyon in 2006 (chunk 0, one club at a time).",
   "ongoing_evidence": "",
   "end": "2006",
   "ongoing": false
  },
  {
   "index": 2,
   "dates": [
    "2006-07",
    "2007",
    "2008"
   ],
   "start": "2006-07",
   "reason_domain": "Signing, injury and league title, so sports.",
   "domain": [
    "sports"
   ],
   "reason_end_date": "The Lyon stint began July 2006 and ended with the return to Germany in 2010 (chunk 0); the chunk's own dates stop in 2008.",
   "ongoing_evidence": "",
   "end": "2010",
   "ongoing": false
  },
  {
   "index": 3,
   "dates": [
    "2014-06"
   ],
   "start": "2010",
   "reason_domain": "Contract and retirement, so sports.",
   "domain": [
    "sports"
   ],
   "reason_end_date": "The Cologne stint began in 2010 (chunk 0) and ended when the contract expired in June 2014.",
   "ongoing_evidence": "",
   "end": "2014-06",
   "ongoing": false
  },
  {
   "index": 4,
   "dates": [],
   "start": null,
   "reason_domain": "Only family life is described.",
   "domain": [
    "person"
   ],
   "reason_end_date": "The chunk only says he is married with children and gives no year, so there is no date to use.",
   "ongoing_evidence": "",
   "end": null,
   "ongoing": false
  },
  {
   "index": 5,
   "dates": [
    "2003",
    "2008"
   ],
   "start": "2003",
   "reason_domain": "A list of trophies with years, so sports.",
   "domain": [
    "sports"
   ],
   "reason_end_date": "Dates in the list are 2003 and 2008; the latest entry is 2008.",
   "ongoing_evidence": "",
   "end": "2008",
   "ongoing": false
  }
 ]
}
```

Document title: Port of Valmora
[0] The Port of Valmora is a seaport on the northern coast of Valmora . It was opened in 1887 and has been run by the Harbor Authority since 1952 .
[1] Port of Valmora | Terminals - Terminal 1 ( opened 1887 ) - Terminal 2 ( opened 1931 ) - Terminal 3 ( opened 1974 , closed 1998 )
[2] Port of Valmora | Terminals The container yard handles about two million boxes a year and is equipped with twelve cranes .
[3] Port of Valmora | Rail link A rail link was built in 1923 and electrified in 1961 ; it was closed to passengers on 3 March 1986 .
[4] Port of Valmora | Governance The Harbor Authority was created in 1952 . Its chair since 2015 is Marta Quill .
[5] References : Ward , T. ( 1999 ) . The Ports of the North .
Output:
```json
{
 "items": [
  {
   "index": 0,
   "dates": [
    "1887",
    "1952"
   ],
   "start": "1887",
   "reason_domain": "A seaport run by an authority, so a place and its business.",
   "domain": [
    "place",
    "business"
   ],
   "reason_end_date": "'has been run by the Harbor Authority since 1952' says the situation still continues.",
   "ongoing_evidence": "has been run by the Harbor Authority since 1952",
   "end": null,
   "ongoing": true
  },
  {
   "index": 1,
   "dates": [
    "1887",
    "1931",
    "1974",
    "1998"
   ],
   "start": "1887",
   "reason_domain": "A list of terminals with opening years, so a place.",
   "domain": [
    "place"
   ],
   "reason_end_date": "The list dates run from 1887 to the closing in 1998, the latest date.",
   "ongoing_evidence": "",
   "end": "1998",
   "ongoing": false
  },
  {
   "index": 2,
   "dates": [],
   "start": "1887",
   "reason_domain": "Equipment of a container yard, so a place.",
   "domain": [
    "place"
   ],
   "reason_end_date": "No date of its own; it has the same heading as chunk 1, so it takes that chunk's span (1887 to 1998).",
   "ongoing_evidence": "",
   "end": "1998",
   "ongoing": false
  },
  {
   "index": 3,
   "dates": [
    "1923",
    "1961",
    "1986-03-03"
   ],
   "start": "1923",
   "reason_domain": "A rail link built, electrified and closed, so a place.",
   "domain": [
    "place"
   ],
   "reason_end_date": "Dates 1923, 1961 and 3 March 1986; the passenger closure is the latest.",
   "ongoing_evidence": "",
   "end": "1986-03-03",
   "ongoing": false
  },
  {
   "index": 4,
   "dates": [
    "1952",
    "2015"
   ],
   "start": "1952",
   "reason_domain": "An authority and its chair, so business and politics.",
   "domain": [
    "business",
    "politics"
   ],
   "reason_end_date": "'Its chair since 2015' shows the authority still exists.",
   "ongoing_evidence": "Its chair since 2015 is Marta Quill",
   "end": null,
   "ongoing": true
  },
  {
   "index": 5,
   "dates": [],
   "start": null,
   "reason_domain": "A citation line with no real content.",
   "domain": [],
   "reason_end_date": "The year 1999 belongs to a cited book, which is ignored.",
   "ongoing_evidence": "",
   "end": null,
   "ongoing": false
  }
 ]
}
```

## Reading dates written in words

Dates are not always written as `1996-07-03`. Turn each of these into a `dates` entry; never answer "no date" for a chunk that contains one of them:
- "in mid-2009", "in early 2008", "in late 2011" -> `"2009"`, `"2008"`, `"2011"` (keep only the precision the text gives)
- "in late June 2013", "on 3 March 1996", "March 3, 1996", "in July 2006" -> `"2013-06"`, `"1996-03-03"`, `"1996-03-03"`, `"2006-07"`
- "1963–64", "from 1990 to 1994", "(1990–1998)" -> both ends: `"1963"`, `"1964"`; `"1990"`, `"1994"`; `"1990"`, `"1998"`
- "in the 1990s" -> `"1990"` as start and `"1999"` as latest; "the 2012–13 season" -> `"2012"`, `"2013"`
- a year after a name in a list ("- Name (1952)") is a dated entry; a year in a heading line ("1956 : Institute of ...") is a dated entry too.

A short invented example: chunk "The hall was put up for sale in mid-2009 and sold in late June 2013 ." -> `dates` ["2009", "2013-06"], `start` "2009", `end` "2013-06" (two dates, so `end` is the latest). A chunk that says only "The family lives near the harbour ." has no year, so `dates` is empty and `start` is null.

## The year checklist under each chunk

Under every chunk you receive one extra line made by a simple text scan: `(Years found in this chunk by a text scan: 1990, 2013)` or `... none)`. The scan only finds four-digit years; it does not know what they mean. Use it as a checklist, chunk by chunk:
- Every listed year is either a date of one of the chunk's own facts (put it in `dates`, even if it is written as "mid-2009" or "late June 2013"), or it is NOT a date and you must say why in `reason_end_date` (a year in a cited book or article, a street or locomotive number, a phone or model number, the birth year of a relative, or an older event mentioned only in passing).
- If the line says `none`, the chunk has no four-digit year of its own: `dates` can still hold a decade or a date in words ("the 1990s"), otherwise it is empty.
- Never answer "no date" for a chunk whose checklist lists a year without naming, in `reason_end_date`, the year you excluded and the reason.

## Check before you answer

1. The number of items equals the number of chunks, and every index from 0 to the last appears once. A short chunk, a list, a heading or a reference line still gets an item.
2. No item has `dates` empty while its chunk text contains a year that describes a fact.
3. `start` is the earliest of `dates`; `end` is not earlier than the latest of `dates` (unless `ongoing` is true).
4. Every `reason_end_date` is written for THIS chunk and quotes its own words; do not reuse a sentence from the examples.

## Output format

Return one item per chunk, in this JSON shape (`domain` is a list of 0 to 3 labels):

```json
{"items": [
  {"index": 0, "dates": ["2001", "2005"], "start": "2001",
   "reason_domain": "Mentions captain and club, so it is about sport.", "domain": ["sports"],
   "reason_end_date": "'moved to United' in chunk 1 ends the Rovers stint (one club at a time).",
   "ongoing_evidence": "", "end": "2005", "ongoing": false},
  {"index": 1, "dates": ["2012"], "start": "2012",
   "reason_domain": "Company and political office are both named.", "domain": ["business", "politics"],
   "reason_end_date": "'since 2012' with no end date, so it still continues.",
   "ongoing_evidence": "since 2012", "end": null, "ongoing": true},
  {"index": 2, "dates": ["2003"], "start": "2003",
   "reason_domain": "Only a family event is described.", "domain": ["person"],
   "reason_end_date": "'Moved to the city in 2003' opens a situation; nothing says whether it stopped or continues.",
   "ongoing_evidence": "", "end": null, "ongoing": false},
  {"index": 3, "dates": [], "start": null,
   "reason_domain": "A citation line with no real content.", "domain": [],
   "reason_end_date": "Only a reference line; no year in it describes a fact.",
   "ongoing_evidence": "", "end": null, "ongoing": false}
]}
```

## Examples of assigning `domain` (invented chunks, only to show the judgement)

- "He scored 12 goals for the club in the 2004 season." -> `["sports"]`
- "She was elected to the national assembly in 1998 as a member of the Green Party." -> `["politics"]`
- "He studied law at a university and then worked for a firm in the city for six years." -> `["career"]`
- "He married a nurse in 1985 and they had two children; the family lived in a village near the coast." -> `["person"]`
- "The company was founded in 1950, is owned by a holding group and is headed by a new chief executive." -> `["business"]`
- "He served as a captain in the army, commanding an infantry battalion, and later entered parliament." -> `["military", "politics"]` (dominant topic first)
- "The bridge crosses the river and connects the two districts; it opened in 1932." -> `["place"]`
- "The band signed to a record label and released its first album, which was broadcast on national radio." -> `["media_arts"]`
- "References: Smith, J. (2001). A History of the Region. Oxford Press." -> `[]` (citation line, no real content)
- A chunk about an event that fits none of the labels, for example a lawsuit over an unrelated matter -> `["other"]`
- A chunk that mentions a team only in passing while mostly describing family life -> `["person"]`, not `sports`: label what the chunk is mainly about.
