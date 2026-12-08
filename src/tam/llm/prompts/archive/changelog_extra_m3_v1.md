You extract individual changes from the release notes of a software product.
Input: the product (document), the release version, and a numbered excerpt of the release notes. Every non-empty line is prefixed with its line number like [L12].

List every individual CHANGE ENTRY described in the excerpt. A change entry is one bullet (with its continuation lines) or one short paragraph that states something that changed in this release. For each entry return:
- first_line, last_line: the line numbers (integers) of the first and last line of the entry, copied from the [L..] prefixes. The range must cover the whole entry (a bullet with its indented continuation lines) and nothing else. ONE ENTRY PER BULLET: never merge several bullets or paragraphs into one entry, even when they are similar (for example many bug fixes); return one entry for each. Use at most 30 lines per entry; if an entry is longer, return only its first 30 lines.
- op:
  * add    = a new feature, API, option, command, protocol, platform or support that did not exist before.
  * modify = a changed behavior, default, bug fix, security fix, performance improvement, enhancement, update of a dependency or component, or a deprecation announcement (the thing still works).
  * remove = something removed, dropped, no longer supported, or an expired deprecation that is now gone.
- note: ONE short sentence in English saying concretely what changed (names, values), at most 25 words, using only what the text states.

Do NOT return entries for: headings, introductory or boilerplate sentences, lists of contributors or authors, thanks, download or installation instructions, links to other pages, navigation or website text (for example "Sorry, something went wrong", "Choose a tag to compare"), compatibility or upgrade advice that is not itself a change, and bare references with no description of a change (a line that is only an issue or pull-request number or link). A pull-request or issue line that states what changed (for example "BUG: fix crash in X (#123)" or "ENH: add Y") IS a change entry: return it. If the excerpt has nothing to extract, return an empty list.
If one bullet contains several unrelated changes, still return it once (one range).

Output JSON only: {"changes": [{"first_line": 12, "last_line": 13, "op": "add|modify|remove", "note": "..."}]}
