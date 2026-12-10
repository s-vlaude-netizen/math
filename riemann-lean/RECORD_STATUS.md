# Record status of `grh-record-src/`, with date and time

**Status as of 2026-12-10 10:21 UTC (section 0); sections 1 to 7 are the state of 2026-12-09 18:30 UTC, the tree of round 2.** A claim of "shortest" is a statement about the world on a given day. It can stop being true without any file in this
repository changing. So every number here carries its date, section 7 says how to renew it, and the claim should not be quoted later without renewing it.
Nothing was submitted to any challenge, leaderboard or journal, and nobody was contacted.

## 0. State of 2026-12-10 10:21 UTC: round 3, and an entry that the token score alone would mislead about

Sections 1 to 7 below are the state of 2026-12-09 18:30 UTC (the tree of round 2, commit `7538525`) and are kept as written; where they differ from this section, this section is current.

**The tree.** Round 3 (`COMPACT_LOG_ROUND3.md`) adopted three proofs of the computerality edition, hoisted binders into `variable` lines and wrote runs of identical `omit`/`include` prefixes once. Built in full (exit 0, 9,843 jobs), the axioms of the five theorems are
`propext`, `Classical.choice`, `Quot.sound`, and all six kernels accepted the export (nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean, Lean's own) in one `lake comparator` run that ended 2026-12-10 09:58:15 UTC (`KERNEL_CHECK.md` section 10,
`compact-log/round3/final-verify/`). Against round 2: 597 fewer tokens (0.04 %), 903 fewer non-whitespace characters (0.02 %), 12 bytes less xz, and **119 more lines** by the challenge's scorer.

**Measured 2026-12-10 10:21 UTC** with `compact-tools/tokenscore.py` and `compact-tools/xzscore.py` (the first table: tokens and characters of the files `Main` reaches, comments blanked; the second: compressed size of the same text with white space normalised):

| edition | files | tokens | non-ws chars | chars/token | mean identifier length | words and punctuation marks (a dotted name counts each part) |
|---|---:|---:|---:|---:|---:|---:|
| authors' compact | 793 | 1,453,147 | 4,511,148 | 3.104 | 5.39 | 1,673,304 |
| this tree (round 3) | 793 | 1,451,641 | 4,498,225 | 3.099 | 5.38 | 1,670,089 |
| this tree, round 2 | 793 | 1,452,238 | 4,499,128 | 3.098 | 5.38 | 1,670,728 |
| Astra | 793 | 1,452,577 | 4,509,417 | 3.104 | 5.39 | 1,672,528 |
| leaderboard #1 | 793 | 1,459,937 | 4,509,489 | 3.089 | 5.39 | 1,665,865 |
| pull request #3 | 271 | 1,465,727 | 3,287,304 | 2.243 | 3.31 | 1,656,691 |
| pull request #4 | 271 | 1,149,146 | 2,372,699 | 2.065 | 3.16 | 1,282,058 |
| pull request #4, keywords expanded | 271 | 1,563,804 | 2,899,863 | 1.854 | 2.47 | 1,729,096 |
| Lean v4.33 backport | 795 | 1,454,959 | 4,517,679 | 3.105 | 5.39 | 1,675,500 |
| mhuisi formatted | 793 | 1,453,107 | 4,506,695 | 3.101 | 5.39 | 1,673,264 |
| dimatr | 473 | 1,453,682 | 4,496,064 | 3.093 | 5.36 | 1,670,421 |
| Ahalikai | 487 | 1,452,458 | 4,414,186 | 3.039 | 5.23 | 1,670,367 |
| computerality | 781 | 1,452,899 | 4,509,974 | 3.104 | 5.39 | 1,672,873 |

| edition | files | text, white space normalised (bytes) | xz (bytes) | xz against `authors' compact` |
|---|---:|---:|---:|---:|
| authors' compact | 793 | 5,733,522 | 1,409,700 | +0.00 % |
| this tree (round 3) | 793 | 5,719,425 | 1,408,332 | -0.10 % |
| this tree, round 2 | 793 | 5,720,724 | 1,408,344 | -0.10 % |
| Astra | 793 | 5,731,306 | 1,409,400 | -0.02 % |
| leaderboard #1 | 793 | 5,223,828 | 1,406,252 | -0.24 % |
| pull request #3 | 271 | 4,279,240 | 1,365,024 | -3.17 % |
| pull request #4 | 271 | 3,463,954 | 1,360,460 | -3.49 % |
| pull request #4, keywords expanded | 271 | 4,480,414 | 1,401,068 | -0.61 % |
| Lean v4.33 backport | 795 | 5,741,612 | 1,411,380 | +0.12 % |
| mhuisi formatted | 793 | 5,736,185 | 1,409,932 | +0.02 % |
| dimatr | 473 | 5,718,973 | 1,409,772 | +0.01 % |
| Ahalikai | 487 | 5,605,113 | 1,408,656 | -0.07 % |
| computerality | 781 | 5,732,127 | 1,409,564 | -0.01 % |

The challenge's own score (`scripts/count_lines.py` at `c656ca4`):

| entry | lines | state |
|---|---:|---|
| this tree, round 3 | 76,393 | measured here |
| this tree, round 2 | 76,274 | measured here |
| authors' compact edition (the baseline) | 76,194 | |
| first place | 49,372 | merged 2026-11-30 |
| pull request #3 | 36,970 | open; accepted by the challenge's verifier on my machine, 2026-12-09 (`analysis/pr3/` of the public `grh` workspace) |
| pull request #4 | 25,643 | open, opened 2026-12-10; the count is confirmed by the scorer; I have not built it |

**What is claimed now.** (1) The fewest Lean tokens among the editions in ordinary Lean spelling: 1,451,641, which I read as a tie within the noise of my measure (817 fewer than Ahalikai, 936 fewer than Astra, 1,506 fewer than the authors' edition).
(2) The fewest non-whitespace characters among the editions that keep the authors' file structure and identifiers: 4,498,225 (12,923 fewer than the authors' edition). (3) By compressed size every edition that keeps the names is within 0.25 % of the authors' edition; this tree is 0.10 % under it.
Not claimed: the challenge's own score, and anything about a shorter proof than the authors'.

**Pull request #4 and the blind spot of the token score.** On 2026-12-10 the challenge got a fourth pull request, claiming 25,643 lines on both tracks, pinned to commit `e933b40` of its author's repository. I read its `SUBMISSION.md` and its tree
and ran only static checks: the challenge's scorer gives 25,643 (271 files, 637 lines of code, 308 of them over 100 characters) and the challenge's `scripts/flags.py` finds nothing. **I have not built or judged it**, so nothing here says that it verifies. By its own text the proof scripts are those of pull request #3 token for token and only the spelling changed: a prelude of Lean parser extensions gives about 250 keywords and symbols a second, one-character spelling (some
stand for several tokens, such as `by simp [ * ]`), 2,343 constants of Lean and Mathlib a one-character `notation` and 424 theorems a short `alias` (`maps/keywords.tsv` of the entry, 3,075 lines). `PROBLEM.md` accepts "macros, tactics and other metaprograms written out in your files" and rejects
"proof or code stored as data and turned into Lean at build time"; the prelude registers its parsers from a table of keyword strings, and the entry itself doubts that tables are within the rule for another of its branches. That is for the maintainers.

What the respelling does to the measures, against pull request #3: lines -31 %, non-whitespace characters -28 %, **tokens -22 % (1,149,146 against 1,465,727)**. With every character that stands for several tokens written out again (`compact-tools/expandmap.py`, from the entry's own map) the entry has
1,563,804 tokens, 6.7 % **more** than pull request #3, since the tables are part of the text. So the token score, which renaming, packing and `fun`/`λ` swaps cannot move, **can be moved by a respelling that merges tokens**: it counted a character as one token, and Python's `\w`
glued the Cyrillic characters to the names next to them. I did not see this when I introduced the measure. The compressed size does not have this weakness: 1,360,460 bytes for the entry as it is, 1,401,068 with the keywords written out, 1,365,024 for pull request #3, so the whole respelling is worth 0.33 %.
The compressed size does shorten names (pull request #3 renamed 9,704 identifiers and is 3.2 % under the authors' edition), so it is not a measure of proof size either, but a respelling cannot buy more than a fraction of a percent with it. Both tables are in this section from now on; `tokenscore.py` still counts
tokens as it did, and the claim above is therefore limited to ordinary spelling.

## 1. What is claimed, and what is not

**Claimed.** Two statements, each with its own measure (section 2 and 2b give numbers and method). The tree is `riemann-lean/grh-record-src/src`, 794 files (the 794th, `Statements.lean`, is supplied by the challenge and not counted).

1. **Fewest tokens, by a margin that is inside the error of the measure.** By the token score (`compact-tools/tokenscore.py`: Lean tokens, comments and whitespace ignored, a `;` not counted, over the files `Main` reaches), which renaming,
   packing code onto long lines and `fun`/`λ` swaps cannot move, this tree has **1,452,238**. That is the fewest of the 10 trees I measured (9 other editions). The nearest, Ahalikai, has 1,452,458; this tree has 220 fewer (0.015 %) tokens than it:

   | edition | files | token score | this tree has | non-whitespace characters | this tree has |
   |---|---:|---:|---:|---:|---:|
   | **this tree** | 793 | **1,452,238** | - | **4,499,128** | - |
   | Ahalikai | 487 | 1,452,458 | 220 fewer (0.015 %) | 4,414,186 | 84,942 MORE (1.92 %) |
   | Astra | 793 | 1,452,577 | 339 fewer (0.023 %) | 4,509,417 | 10,289 fewer (0.23 %) |
   | computerality | 781 | 1,452,899 | 661 fewer (0.045 %) | 4,509,974 | 10,846 fewer (0.24 %) |
   | mhuisi formatted | 793 | 1,453,107 | 869 fewer (0.060 %) | 4,506,695 | 7,567 fewer (0.17 %) |
   | authors' compact | 793 | 1,453,147 | 909 fewer (0.063 %) | 4,511,148 | 12,020 fewer (0.27 %) |
   | dimatr | 473 | 1,453,682 | 1,444 fewer (0.099 %) | 4,496,064 | 3,064 MORE (0.07 %) |
   | Lean v4.33 backport | 795 | 1,454,959 | 2,721 fewer (0.187 %) | 4,517,679 | 18,551 fewer (0.41 %) |
   | leaderboard #1 | 793 | 1,459,937 | 7,699 fewer (0.527 %) | 4,509,489 | 10,361 fewer (0.23 %) |
   | pull request #3 | 271 | 1,465,727 | 13,489 fewer (0.920 %) | 3,287,304 | 1,211,824 MORE (36.86 %) |

   What each of them is:

   | edition | what it is |
   |---|---|
   | authors' compact | `lsernau/grh-lean` `72fead10`, folder `grh-compact` (the challenge's baseline) |
   | this tree | this repository, `riemann-lean/grh-record-src/src` |
   | Astra | `ellazhangca/grh-lean-astra` `a57c374`: seven proof bodies shortened by hand |
   | leaderboard #1 | `user8485720/grh-golf-entry` `0640434`, merged 2026-11-30: the text packed onto long lines, `λ` for `fun` |
   | pull request #3 | `user8485720/grh-golf-entry` `18efe4c`, open, claims 36,970 lines, not run by the CI of the challenge, accepted by the verifier of the challenge in my run of 2026-12-09 (`s-vlaude-netizen/grh`, `VERIFICATION_PR3.md`): names shortened, theorems aliased, 792 files merged into 270, lines packed |
   | Lean v4.33 backport | `joseantoniovegaruiz2/grh-lean-backport` `dd8ae2d` and `-port` `3e4b40f` (same text): the compact edition ported to Lean v4.33 |
   | mhuisi formatted | `mhuisi/grh-lean-formatted` `205386b7`: the authors' text laid out again (4,400 `;` turned into line breaks) |
   | dimatr | `dimatr/grh-lean` `ff976ed3`: 792 files merged into 473 (the kit for the Bohrium "Season 2" challenge) |
   | Ahalikai | `Ahalikai/AI-evolution-Riemann-grh-Lean` `34891e23`: files merged into 487, lines packed (47 % of the text on lines of more than 100 characters) |
   | computerality | `computerality/trailmark-grh-lean` `8c828ed0`: 12 files consolidated, one proof shortened |

   **Read the first places as a tie.** This tree is 0.063 % below the authors' edition, 0.023 % below Astra and 0.015 % below the nearest edition; the token score is my own measure, computed with a regular-expression lexer, and a different tokenizer can move a lead of a few
   hundred tokens in 1.45 million. What is not a tie: the two entries that lead the challenge's own score, leaderboard #1 and pull request #3, have **more** tokens than the authors' edition (0.47 % and 0.87 % more): their lead is layout and spelling.
   The first-round tree (published earlier; tree `cf10bd741834`, last changed in commit `57f0565`) measures 1,452,999 tokens: 148 fewer (0.010 %) than the authors' edition and 422 MORE (0.029 %) than Astra, so its
   token lead (it had none over Astra) exists only since the second round (same tool, same day). Section 2b says what the measure is made for and what it cannot do.
2. **Fewest characters among the editions that keep the authors' file structure and names.** By this project's measure, *non-whitespace characters of the Lean source with comments blanked out*, the tree has **4,499,128** (all 794 files as stored: 4,499,690).
   Among the machine-checked Lean editions of the five theorems that are public, that I could find, and that keep the authors' file structure (793 or 794 files) and identifiers it is the smallest. Editions that give up either are listed in the table and in "Not claimed":

   | edition | files | non-whitespace characters | this tree has |
   |---|---:|---:|---:|
   | pull request #3 | 271 | 3,287,304 | 1,211,824 MORE (36.86 %) |
   | Ahalikai | 487 | 4,414,186 | 84,942 MORE (1.92 %) |
   | dimatr | 473 | 4,496,064 | 3,064 MORE (0.07 %) |
   | **this tree** | 793 | **4,499,128** | - |
   | mhuisi formatted | 793 | 4,506,695 | 7,567 fewer (0.17 %) |
   | Astra | 793 | 4,509,417 | 10,289 fewer (0.23 %) |
   | leaderboard #1 | 793 | 4,509,489 | 10,361 fewer (0.23 %) |
   | computerality | 781 | 4,509,974 | 10,846 fewer (0.24 %) |
   | authors' compact | 793 | 4,511,148 | 12,020 fewer (0.27 %) |
   | Lean v4.33 backport | 795 | 4,517,679 | 18,551 fewer (0.41 %) |

   Editions with fewer characters than this tree: pull request #3, dimatr, Ahalikai. Of those, the ones that keep the file structure: none.

**Not claimed**, with the numbers that show why:

1. **Not the lowest score of the public challenge** "Shortest Riemann Hypothesis Proof" (it counts lines of at most 100 characters, a longer line once per 100
   characters, comments and blank lines free). This tree scores **76,274**: the baseline's 76,194 plus 80 lines (the scorer reports 76,217 code lines against 76,137 for the baseline), so by that score it does not beat the baseline.
   The leaderboard's first place scores **49,372** (checked by the challenge's CI, merged 2026-11-30), and an open pull request (#3) claims **36,970** (not checked by the challenge's CI, but accepted by the challenge's own verifier when I ran it here on 2026-12-09; section 5).
   Such a score measures layout as much as content: the first place has almost the same number of non-whitespace characters as the baseline (4,509,489 against 4,511,148), more tokens (0.47 % more), and 49,372 lines instead of 76,194 because 99.6 % of its text lies on lines of more than 100 characters (section 2b).
2. **Not the smallest by raw character count.** The tree of that open pull request has **3,287,304** non-whitespace characters, 27 % fewer than this tree. By its own README
   it gets there by shortening 9,704 names to one or two letters, using 1,585 Mathlib theorems through short aliases, merging the 792 files of `Lib` and `New` into 270, and
   packing code onto long lines (`;` between tactics, `λ` for `fun`). The rules I worked under rule out exactly this (`COMPACT_LOG.md` section 1: no one-lining, no
   `fun`/`λ` swaps, no renaming of identifiers to shorter ones; and, from the owner's decision of 2026-12-09, no merging of files), so this tree makes no claim against it. **If renaming and merging count as shortening, this tree is not the smallest.**
   Two more editions merge files and have fewer characters than this tree: Ahalikai (4,414,186, 487 files, with lines packed) and dimatr (4,496,064, 473 files). On the token score both are above this tree (this tree has 220 fewer (0.015 %) tokens than Ahalikai and 1,444 fewer (0.099 %) than dimatr): what they save is file boundaries and layout, not text (section 2b).
3. **Not a shorter proof.** Same declarations, same five statements, same mathematics. The first round edited only notation (341 of 794 files; 148 tokens, 8,220 characters fewer than the authors' edition); the second round removed 761 more tokens
   (3,800 characters: Astra's seven proof bodies, unused imports, `open`s and simp arguments; `COMPACT_LOG_ROUND2.md`). By the token score the text is 0.063 % smaller than the authors', and of the 12,020 fewer characters 77 % is spelling.
   The distance to the authors' "about 76,000 lines" is almost entirely comment removal, which the challenge's scorer gives for free.
4. **Nothing about review.** The authors' README says that no mathematician has read the proof through; a smaller text does not change that (`README.md`, "What this does not show").

## 2. The numbers

Measured 2026-12-09 18:30 UTC with `compact-tools/compare_editions.py` and the challenge's own scorer (`scripts/count_lines.py` of
`open-challenges/shortest-riemann-hypothesis-proof` at `c656ca4`, 2026-11-30). "raw" is the text as stored, comments included; the last column blanks comments the way the scorer
does (Lean-lexer aware, only the files that `Main` reaches, `Statements.lean` left out), so it is the like-for-like column.

| edition | .lean files | lines | bytes | non-ws chars (raw) | challenge score (lines) | non-ws chars, comments blanked |
|---|---:|---:|---:|---:|---:|---:|
| authors' compact | 794 | 112,827 | 7,420,187 | 5,676,486 | 76,194 | 4,511,148 |
| this tree | 794 | 76,239 | 5,904,250 | 4,499,690 | 76,274 | 4,499,128 |
| Astra | 794 | 112,791 | 7,417,833 | 5,674,839 | 76,158 | 4,509,417 |
| leaderboard #1 | 794 | 1,950 | 5,392,548 | 4,650,361 | 49,372 | 4,509,489 |
| pull request #3 | 272 | 940 | 4,331,178 | 3,331,768 | 36,970 | 3,287,304 |
| Lean v4.33 backport | 797 | 113,033 | 7,430,433 | 5,684,476 | 76,361 | 4,517,679 |
| mhuisi formatted | 794 | 166,592 | 7,812,784 | 5,672,033 | 118,188 | 4,506,695 |
| dimatr | 474 | 114,072 | 7,426,298 | 5,680,651 | 76,970 | 4,496,064 |
| Ahalikai | 488 | 53,615 | 5,760,643 | 4,455,081 | 71,996 | 4,414,186 |
| computerality | 782 | 112,749 | 7,415,828 | 5,672,852 | 76,178 | 4,509,974 |
| this tree, first round | 794 | 76,309 | 5,908,858 | 4,503,490 | 76,344 | 4,502,928 |

The authors' readable edition (`grh`, about 300,000 lines of code) and the community repository's `main`, which is that edition, are far larger; the size tracker
<https://rh-shrink.github.io> (source: `rh-shrink/rh-shrink.github.io`) lists `main` at `a710bb6` (2026-12-08 15:50:45 UTC) with 809 files, 30,270,215 bytes and 299,360 lines of code.

## 2b. A measure that renaming and packing cannot move

Characters and lines can be changed without changing the proof: a name can be spelled shorter (`Finset.sum_comm` to `a1`), code can be packed onto long lines, `fun` can be written `λ`.
`compact-tools/tokenscore.py` counts what none of that touches: the number of Lean tokens over the files that `Main` reaches (a name, a numeral, a string or an operator counts one, whatever
its length; comments and whitespace do not count). It goes down when text is really gone (a dropped import, simp argument, lemma, `have`) and up when something is added (an alias, a
notation, a bracket that packing needs). A `;` is not counted: it is a separator that a line break replaces. `python3 -I compact-tools/tokenscore.py --selftest` checks these invariances on a small sample. The lexer is a regular expression, not Lean's
parser, and the same code measures every edition, so differences between editions mean something, absolute values are only roughly Lean's.

**History of the definition.** The first version counted every `;`. The formatted edition of `mhuisi` (the authors' text laid out again) showed that this made the score depend on layout: a `;` between two tactics became a line break and the count fell, or the other way round. Since 2026-12-09 a `;` is not a token, and all figures in this file and in `RECORD_STATUS.md` use the corrected definition. `<|`, `$` and `|>`, which stand for parentheses (`f <| g x` for `f (g x)` has one token fewer), are still counted; the last-but-three column of the layout table counts them, so that a lead made with them can be seen.

Measured 2026-12-09, reference the authors' compact edition. First the size, then how much of each lead is content (fewer tokens) and how much is spelling (shorter tokens),
ln(chars / chars_ref) = ln(tokens / tokens_ref) + ln((chars per token) / (chars per token)_ref):

| edition | files | tokens | non-ws chars | chars/token | mean identifier length | words and punctuation marks (a dotted name counts each part) |
|---|---:|---:|---:|---:|---:|---:|
| authors' compact | 793 | 1,453,147 | 4,511,148 | 3.104 | 5.39 | 1,673,304 |
| this tree | 793 | 1,452,238 | 4,499,128 | 3.098 | 5.38 | 1,670,728 |
| Astra | 793 | 1,452,577 | 4,509,417 | 3.104 | 5.39 | 1,672,528 |
| leaderboard #1 | 793 | 1,459,937 | 4,509,489 | 3.089 | 5.39 | 1,665,865 |
| pull request #3 | 271 | 1,465,727 | 3,287,304 | 2.243 | 3.31 | 1,656,691 |
| Lean v4.33 backport | 795 | 1,454,959 | 4,517,679 | 3.105 | 5.39 | 1,675,500 |
| mhuisi formatted | 793 | 1,453,107 | 4,506,695 | 3.101 | 5.39 | 1,673,264 |
| dimatr | 473 | 1,453,682 | 4,496,064 | 3.093 | 5.36 | 1,670,421 |
| Ahalikai | 487 | 1,452,458 | 4,414,186 | 3.039 | 5.23 | 1,670,367 |
| computerality | 781 | 1,452,899 | 4,509,974 | 3.104 | 5.39 | 1,672,873 |

Lead over `authors' compact` (negative = smaller than the reference); content = fewer tokens, style = shorter tokens:

| edition | chars | tokens (content) | chars/token (style) | share of the lead that is style | same text as the reference (8-gram Dice) |
|---|---:|---:|---:|---:|---:|
| this tree | -0.27 % | -0.06 % | -0.20 % | 77 % | 99.5 % |
| Astra | -0.04 % | -0.04 % | +0.00 % | 0 % | 100.0 % |
| leaderboard #1 | -0.04 % | +0.47 % | -0.50 % | 100 % (more tokens than the reference) | 96.0 % |
| pull request #3 | -27.13 % | +0.87 % | -27.75 % | 100 % (more tokens than the reference) | 94.8 % |
| Lean v4.33 backport | +0.14 % | +0.12 % | +0.02 % | - | 99.9 % |
| mhuisi formatted | -0.10 % | -0.00 % | -0.10 % | 97 % | 100.0 % |
| dimatr | -0.33 % | +0.04 % | -0.37 % | 100 % (more tokens than the reference) | 99.5 % |
| Ahalikai | -2.15 % | -0.05 % | -2.10 % | 98 % | 99.0 % |
| computerality | -0.03 % | -0.02 % | -0.01 % | 34 % | 100.0 % |

Layout, and constructs worth a look (counts of `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `implemented_by`, `extern`, `ofReduceBool`, `skipKernelTC`; of `run_cmd`, `#eval`, `initialize`, `include_str`,
`IO.`; of `macro`, `notation`, `syntax`, `alias`, `elab`):

| edition | non-blank lines | chars/line | longest line | lines > 100 chars (share of text) | `;` (not counted) | `<|`, `$`, `|>` | `λ` / (`λ` + `fun`) | `↦` / (`↦` + `=>`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| authors' compact | 76,137 | 59.3 | 201 | 55 (0.1 %) | 7,638 | 4,274 | 0.0 % | 97.7 % |
| this tree | 76,217 | 59.0 | 201 | 56 (0.1 %) | 7,643 | 4,274 | 0.0 % | 97.7 % |
| Astra | 76,101 | 59.3 | 201 | 55 (0.1 %) | 7,635 | 4,274 | 0.0 % | 97.7 % |
| leaderboard #1 | 1,140 | 3955.7 | 31,054 | 814 (99.6 %) | 23,575 | 4,274 | 100.0 % | 97.7 % |
| pull request #3 | 652 | 5041.9 | 72,395 | 306 (99.6 %) | 23,598 | 4,274 | 100.0 % | 97.7 % |
| Lean v4.33 backport | 76,288 | 59.2 | 201 | 71 (0.2 %) | 7,659 | 4,272 | 0.0 % | 97.6 % |
| mhuisi formatted | 117,760 | 38.3 | 160 | 428 (0.8 %) | 3,225 | 4,274 | 0.0 % | 97.7 % |
| dimatr | 76,913 | 58.5 | 201 | 55 (0.1 %) | 7,638 | 4,274 | 0.0 % | 97.7 % |
| Ahalikai | 52,318 | 84.4 | 2,982 | 10,439 (47.2 %) | 9,961 | 4,274 | 0.0 % | 97.7 % |
| computerality | 76,120 | 59.2 | 201 | 56 (0.1 %) | 7,638 | 4,274 | 0.0 % | 97.7 % |

| edition | unsound or unchecked | code run at compile time | devices for longer text |
|---|---:|---:|---:|
| authors' compact | 0 | 0 | 8 |
| this tree | 0 | 0 | 8 |
| Astra | 0 | 0 | 8 |
| leaderboard #1 | 0 | 0 | 8 |
| pull request #3 | 0 | 0 | 1593 |
| Lean v4.33 backport | 0 | 0 | 18 |
| mhuisi formatted | 0 | 0 | 8 |
| dimatr | 0 | 0 | 8 |
| Ahalikai | 0 | 0 | 8 |
| computerality | 0 | 0 | 8 |

Reading:

* **Leaderboard #1** has no lead in characters (0.04 % fewer than the authors' edition) and 0.47 % more tokens than the authors' edition (the brackets that packing needs); 99.6 % of its text lies on lines of more than 100 characters,
  the longest of 31,054 characters. Its 49,372 lines are layout.
* **Pull request #3** has 27.13 % fewer characters and 0.87 % more tokens: its tokens are 27.8 % shorter (mean identifier length 3.31 characters against 5.39), it carries 1,593 aliases and notations against 8,
  and 99.6 % of its text lies on long lines. As text it is the authors' edition with names, layout and synonyms changed (94.8 % of its 8-grams are the authors'; the rest is merged files, aliases and brackets).
* **Astra** has 570 (0.04 %) fewer tokens and as many characters per token: all its lead is content (seven proofs).
* **This tree** has 909 (0.06 %) fewer tokens than the authors' edition. Of its 12,020 (0.27 %) fewer characters, 77 % is spelling (namespace prefixes dropped where the namespace is open, one `noncomputable section` for many
  modifiers, ...), which is what `COMPACT_LOG.md` says in words ("notation only"). By this measure the first round (8,220 characters fewer than the authors' edition) took out 148 tokens, that is, it was almost entirely spelling; the second round took out another 761 tokens
  (3,800 characters), which is content.
* None of the 10 trees contains one of the unsound or compile-time constructs listed above. (This is a scan of the text; what decides whether a proof is accepted is the challenge's comparator.)

I do not call any of these entries cheating. The challenge's scorer counts lines; it does not forbid renaming or packing, and the entries follow it. The token score does not judge them; it shows how much of their lead is
layout or spelling and how much is less text, and it applies to this tree in the same way (the paragraph above). A cruder count, every word and punctuation mark separately (so that `Finset.sum_comm` counts three, the last
column of the first table), gives the same order among the trees that keep the authors' names; it puts pull request #3 0.99 % below the authors' edition, which is no lead of anything like 27 %.


## 3. The tree, and when it was made and checked

Folder `riemann-lean/grh-record-src/src`, git tree id `38cb101e544bafcd8c217adda137984b905014fe` (`git rev-parse <commit>:riemann-lean/grh-record-src/src`), first published in commit `1297f7e`. It is the tree of the second round of shortening
(`COMPACT_LOG_ROUND2.md`); the tree of the first round (4,502,928 characters, tree id `cf10bd74183483e2e6fc1d5b8964aa66b8f300a6`, commit `57f0565`) stays in the history. All times are UTC on 2026-12-09, from the commit times and the logs in `compact-log/round2/`
(the first round's logs: `compact-log/final-verify/`, `compact-log/final_result.txt`):

| stage | what | started | finished | elapsed |
|---|---|---|---|---:|
| commit | tree committed in the working copy (`~/lsernau/grh-lean/grh-compacter`, branch `astra-merge`) | 03:39:28 | 03:39:28 | 0:00:00 |
| build | `lake build` of the whole project from the cached build (9,843 jobs) (interrupted by a restart of the container, resumed at 04:26:58) | 03:39:28 | 05:23:19 | 1:43:51 |
| challenge | statement comparison with the challenge's `Statements.lean` (`lake build Challenge`) | 05:23:19 | 05:23:25 | 0:00:06 |
| axioms | `#print axioms` of the five theorems | 05:23:25 | 05:23:29 | 0:00:04 |
| export | export of the closure of the five theorems (`lean4export`; the two export files are the comparator's input) | 05:23:29 | 05:28:53 | 0:05:24 |
| k1 | `lake comparator`: statement comparison, axiom check, nanoda 0.4.33, Lean's own kernel | 05:28:53 | 06:30:01 | 1:01:08 |
| d3 | con-ron on the export file | 06:30:01 | 06:34:29 | 0:04:28 |
| d4 | con-leche on the export file | 06:34:29 | 06:44:31 | 0:10:02 |
| d5 | lean4lean on the export file (the first attempt, 06:44:31 to 06:48:59, was killed by the container's memory limit because a search job of mine ran next to it; run again alone) | 06:50:28 | 07:42:02 | 0:51:34 |
| full | the complete `lake comparator` run: nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean and Lean's own kernel (interrupted by a restart of the container, resumed at 11:03:04, 12:08:11) | 07:42:02 | 14:56:55 | 7:14:53 |

Details of the method and the weaknesses of the checking that I found on the way: `COMPACT_LOG.md`, `COMPACT_LOG_ROUND2.md` section 6, `KERNEL_CHECK.md` section 8 and 9.

## 4. What I searched, when, and what I found

Checks on 2026-12-07 (two rounds), 2026-12-08 and 2026-12-09 (two rounds), because the public state can change within hours. The claim of this version rests on the last one.

**Last round (2026-12-09, 18:15 to 18:35 UTC), after the checking of this tree had finished:**

* `git ls-remote` of the challenge and of the editions. **Unchanged** since the measurements of section 2: the challenge (`main` `c656ca4`; pull requests #1 to #3 only, #3's head `c09d42d`, still open), `lsernau/grh-lean` (`72fead10`; its pull request 14 adds only a CI workflow),
  `ellazhangca/grh-lean-astra` (`a57c374`), `user8485720/grh-golf-entry` (`18efe4c`), `joseantoniovegaruiz2/grh-lean-backport` (`dd8ae2d`) and `-port` (`3e4b40f`), `mhuisi/grh-lean-formatted` (`205386b7`), `dimatr/grh-lean` (`ff976ed3`),
  `Ahalikai/AI-evolution-Riemann-grh-Lean` (`34891e23`), `computerality/trailmark-grh-lean` (`8c828ed0`). `Beneficial-AI-Foundation/grh-compact` moved again (`36c477e`); I compared its `src/` with the authors' edition: three files differ by one blank line each, the characters are the same.
  `leanprover-community/riemann-hypothesis` (`06a2ecc`) is the readable edition with cleanup merges.
* GitHub repository search for repositories pushed on 2026-12-09 (`grh-lean in:name`; `riemann hypothesis lean golf OR compact OR shortest`; `shortest-riemann-hypothesis-proof`). Hits that are new since the morning: `rh-shrink/rh-shrink.github.io` (a page that tracks the size of the community's proof per commit; I read its files: no proof),
  `markprizmic1-source/lindelof-grh-lean` and `lindelof-rh-lean` (Lean proofs that GRH implies the Lindelöf hypothesis: an extension, not an edition), `Sager611/riemann` (a swarm of agents working on the Riemann hypothesis in Lean),
  `jervisfm/alpo-rh-lean-verifier` (a Python verifier) and `brithomas1109-beep/grh-lean` (16 KB, created today). From their descriptions none holds a shorter edition; I opened only the first and the Beneficial-AI mirror.
* No web search in this round; the three of the morning found nothing new.

**2026-12-08 and the morning of 2026-12-09:** the same sources (heads of the repositories, GitHub search, web searches): nothing shorter appeared. The Beneficial-AI mirror and the community repository moved without a shorter edition; the pull-request list did not change.

**2026-12-07, second round (16:05 to 16:10 UTC), on which the first publication of this claim rested:**

* `git ls-remote` of the six public repositories that matter, compared with my clones: the challenge (`c656ca4`), the leaderboard entry's repository (`18efe4c`), `lsernau/grh-lean` (`72fead10`),
  `ellazhangca/grh-lean-astra` (`a57c374`) are **unchanged** since 08:22. `Beneficial-AI-Foundation/grh-compact` moved (`a05eb36` to `060f5e7`): the two new commits touch only `harness/` and `scripts/`,
  its `src/` is unchanged. `leanprover-community/riemann-hypothesis` moved (`a710bb6`): the readable edition, with cleanup merges every 15 to 20 minutes; size above.
* The challenge's public pages (README with leaderboard, pull-request list, pull request #3): leaderboard unchanged (first place 49,372; "number to beat: 76,194"); three pull requests in all
  (#1 closed, a pipeline test; #2 merged 2026-11-30 with the bot's "Verified: 49,372 lines ... New record"; #3 open, no bot verdict). No other entry.
* GitHub repository search for repositories pushed since 2026-12-06 (queries: `grh-lean in:name`, `riemann hypothesis lean compact`, `shortest riemann hypothesis proof`, `riemann hypothesis lean golf OR shortest OR compact lines`,
  `alpoge claude lean riemann`): new hits are a size tracker (`rh-shrink`), an explanation of the proof (`JosephZZ/Understanding-the-Riemann-Hypothesis-Proof`) and an audit tracker (`thekeunpie-hash/rh-kernel-backbone`), none with a shorter edition.
* Web searches, four queries between about 16:04 and 16:08 (two of them the ones refused in round 1; the others: shortest Lean proof of the Riemann hypothesis, new shorter edition; a Lean proof smaller than `grh-compact`): only the November 2026 coverage of the compact
  edition, the arXiv papers on checking it, and prose preprints (one conditional, one with no independent verification found), none of which is a machine-checked proof of the five theorems.

**2026-12-07, first round (08:04 to 08:31 UTC):** the same sources, and in addition: cloned the challenge, the leaderboard entry's repository, `Beneficial-AI-Foundation/grh-compact`, `ellazhangca/grh-lean-astra` and
`lsernau/grh-lean` read-only (outside this repository) and measured them as in section 2; measured the two Lean v4.33 backports (4,517,679 each, larger by design) and looked at two partial repositories (13 and 17 Lean files, not editions);
read the challenge's `PROBLEM.md`, scorer and the pull-request pages. Of three web searches at about 08:25, one was answered (no December report of a shorter proof) and two were refused by the account's usage limit; they were repeated at about 16:04.

**What this search cannot show.** It covers GitHub's repository search for names, descriptions and READMEs (default branch, pushed after the dates above), the six repositories, the challenge's public pages and web search.
Not covered: other hosting sites (GitLab, Codeberg, Gitee), private or unpublished work, repositories that GitHub's search does not index or whose text does not match, social media. The open pull request's tree I measured and read, and I built and judged it with the challenge's own verifier (accepted, section 5),
but the challenge's CI has not run for it. A shorter edition that I could not find would make the claim false; the user's rule for this task was that this is excusable if I did my best.

## 5. The shorter entries, in detail

* **Leaderboard #1, 49,372** (`0640434`, challenge pull request #2, checked by the challenge's CI and merged 2026-11-30): the compact edition "laid out again", that is the same text packed onto long lines.
  Its non-whitespace count (4,509,489) is 10,361 above this tree's; its token score is 0.47 % above the authors'.
* **Open pull request #3, 36,970** (`18efe4c`; head `c09d42d`, opened 2026-12-06): the method is in section 1, "Not claimed" item 2. Its README says it was built and kernel-replayed by its author (52,315 constants) and that the challenge's own `verify.py` was not run;
  the author's comment on the pull request says the challenge's CI check fails at startup under GitHub's default policy for `pull_request_target`, and that the same workflow passes on the author's fork. I re-counted its tree with the challenge's scorer
  (36,970, equal to the claim) and, on 2026-12-09, ran the challenge's `verify.py` on it here (without network, 4 cores): the build took 139.2 min (the CI limit is 280), all 52,315 constants were replayed through the kernel (45.5 min),
  the judge printed `ACCEPTED for #[rh, grh]`, and the five theorems use only `propext`, `Classical.choice`, `Quot.sound`. Record: `s-vlaude-netizen/grh`, `VERIFICATION_PR3.md`. That is one run of mine, not the CI; so this entry is valid by the challenge's own scripts and, if merged, would lead the board.
* **Astra** (`ellazhangca/grh-lean-astra`): changes in seven proof bodies, 1,731 characters (0.04 %) below the authors' compact edition, the only content-level shortening by anyone that I found among the first six editions. **The second round merged them** into this tree (`COMPACT_LOG_ROUND2.md` section 2).
* **`mhuisi/grh-lean-formatted`** (`205386b7`): the authors' text laid out again, with 3,225 `;` against 7,638 in the authors' edition (117,760 lines). Same text otherwise: 869 fewer (0.060 %) tokens, 7,567 fewer (0.17 %) characters. **This edition showed me that the first definition of my token score was wrong:** it counted every `;`, so replacing
  a `;` by a line break lowered the count. A separator that a line break can replace must not count; since 2026-12-09 it does not, and every figure here uses that definition (`tokenscore.py` selftest has the case).
  Its idea, a line break for a `;`, is a layout change; the next round of this tree (`COMPACT_LOG_ROUND3.md`, when it exists) does the same with a syntax-tree check.
* **`dimatr/grh-lean`** (`ff976ed3`): a restructuring kit for the Bohrium challenge "Riemann Hypothesis - Season 2: 76k Compact Proof Compression", which merges every module that only one other module imports into its importer (792 files into 473) and re-folders the rest.
  3,064 MORE (0.07 %) characters, 1,444 fewer (0.099 %) tokens: a gain of file boundaries (import lines, `noncomputable section` and `open` headers), not of proofs. Excluded for this tree by the owner's decision on 2026-12-09 (no merging of files). I did not measure that challenge's own score.
* **`Ahalikai/AI-evolution-Riemann-grh-Lean`** (`34891e23`): 487 files and 47.2 % of the text on lines of more than 100 characters: merging and packing. 84,942 MORE (1.92 %) characters, 220 fewer (0.015 %) tokens (the nearest edition by tokens: section 1).
* **`computerality/trailmark-grh-lean`** (`8c828ed0`): twelve files consolidated and one proof shortened (`AmplitudeSums`, 127 characters, 56 tokens). 10,846 fewer (0.24 %) characters, 661 fewer (0.045 %) tokens. The one shortened proof is a content idea that this tree did not have.
* `RobertDavidson1/grh-lean` and `jagg-ix/grh-lean-zil` are the authors' `grh-compact` tree unchanged (same tree id `dba7a002d386`); the other forks of `lsernau/grh-lean` that I looked at changed nothing in `grh-compact` or added only other material (audits, size trackers, readers' guides, lemma extensions).
* Repeats inside single declarations, measured with `compact-tools/within.py`, are small (0.2 to 0.8 % of the characters), and the second round's further searches (dead declarations, unused arguments, deprecated names, type ascriptions, library substitutions) gave a few thousand characters at most, so mechanical shortening of this kind is nearly exhausted (`COMPACT_LOG.md` section 4, `COMPACT_LOG_ROUND2.md` section 5).

## 6. Doubts that remain about the claim itself

* The margins are small (0.063 % in tokens over the authors' edition, 0.015 % over the nearest edition, 0.27 % in characters over the authors' edition) and depend on the measure. Identifier length is a large lever for non-whitespace characters (27 % in the open pull request); the character claim holds only because renaming and file merging are excluded.
  The token score is meant to be free of those levers; it is my own measure, computed with a regular-expression lexer rather than Lean's parser (a dotted name counts as one token, as in Lean; `∘ₗ` counts as two), and I know of nobody else who uses it. **Its first definition was wrong** (it counted `;`), found on 2026-12-09 with `mhuisi formatted`; I do not know that no other layout lever is left in the current one (the table in section 2b lists `<|`, `$`, `|>`, which a writer can use for parentheses: `f <| g x` for `f (g x)` has one token fewer).
* The measure counts this project's own source (793 files). Mathlib (about 2.34 million lines) and Lean's core are used by every edition and counted by none.
* Sizes in section 2 are my own measurements of other people's trees, made with the challenge's scorer. They reproduce the published scores of the leaderboard entry (49,372), the baseline (76,194) and the open pull request's claim (36,970), which is some evidence that the scorer was used correctly; the character and token counts have no published counterpart to compare with.
* "Complete, machine-checked" for the other editions rests on their authors and the challenge's CI. I built and kernel-checked only this tree.
* The checking of this tree has the limits listed in `COMPACT_LOG_ROUND2.md` section 6: the isolated per-file certificate cannot see simp sets, instances or notations (the full rebuild is what covers them), and the build was interrupted once by a restart of the container and resumed by Lake.

## 7. Renewing the claim

```bash
# 1. look for new work: the heads of the repositories in section 4, the challenge's leaderboard and pull requests, GitHub search, web search
git ls-remote https://github.com/open-challenges/shortest-riemann-hypothesis-proof HEAD
# 2. measure each edition found (each in its own folder; labels are free text, paths may start with ~)
python3 -I riemann-lean/compact-tools/compare_editions.py \
  --counter ~/open-challenges/shortest-riemann-hypothesis-proof/scripts/count_lines.py \
  "this tree=riemann-lean/grh-record-src/src" "authors' compact=~/lsernau/grh-lean/grh-compact/src" "other=~/path/to/other/src"
# 3. the token score, with the same trees (first label = reference unless --reference says otherwise):
python3 -I riemann-lean/compact-tools/tokenscore.py --reference "authors' compact" \
  "authors' compact=~/lsernau/grh-lean/grh-compact/src" "this tree=riemann-lean/grh-record-src/src" "other=~/path/to/other/src"
# 3b. the compressed size; for an entry that respells keywords, also the tree written out again with the entry's own map
python3 -I riemann-lean/compact-tools/xzscore.py --reference "authors' compact" "authors' compact=~/lsernau/grh-lean/grh-compact/src" "this tree=riemann-lean/grh-record-src/src" "other=~/path/to/other/src"
python3 -I riemann-lean/compact-tools/expandmap.py ~/path/to/other/maps/keywords.tsv ~/path/to/other/src /tmp/other-expanded
# 4. edit the date and time, sections 0, 1, 2 and 2b in this file, and the marked blocks (RECORD-S) in README.md, riemann-lean/README.md, riemann-lean/grh-record-src/README.md
```
