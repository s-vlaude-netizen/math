# Record status of `grh-record-src/`, with date and time

**Status as of 2026-12-08, 16:10 UTC.** A claim of "shortest" is a statement about the world on a given day. It can stop being true without any file in this
repository changing. So every number here carries its date, section 7 says how to renew it, and the claim should not be quoted later without renewing it.
Nothing was submitted to any challenge, leaderboard or journal, and nobody was contacted.

## 1. What is claimed, and what is not

**Claimed.** By this project's measure, *non-whitespace characters of the Lean source with comments blanked out*, the folder `riemann-lean/grh-record-src/src` has
**4,502,928** (793 files; the 794th, `Statements.lean`, is supplied by the challenge and not counted; all 794 files as stored: 4,503,490). Of the complete,
machine-checked Lean editions of the five theorems that are public, that I could find, and that keep the authors' file structure and identifiers, it is the smallest:

| compared with | its count | this tree has |
|---|---:|---:|
| the authors' compact edition (`lsernau/grh-lean` `72fead10`, folder `grh-compact`; the challenge's baseline) | 4,511,148 | 8,220 fewer (0.18 %) |
| the Astra compact edition (`ellazhangca/grh-lean-astra` `a57c374`) | 4,509,417 | 6,489 fewer (0.14 %) |
| the challenge's leaderboard #1 (`user8485720/grh-golf-entry` `0640434`, merged 2026-11-30) | 4,509,489 | 6,561 fewer (0.15 %) |

**Not claimed**, with the numbers that show why:

1. **Not the lowest score of the public challenge** "Shortest Riemann Hypothesis Proof" (it counts lines of at most 100 characters, a longer line once per 100
   characters, comments and blank lines free). This tree scores **76,344**: the baseline's 76,194 plus 150 added `noncomputable section` lines (the scorer reports 76,287
   code lines against 76,137, and the same 56 lines over 100 characters), so by that score it does not even beat the baseline. The leaderboard's first place scores
   **49,372** (checked by the challenge's CI, merged 2026-11-30), and an open pull request (#3) claims **36,970** (not checked by the challenge's CI; section 5).
   Such a score measures layout as much as content: the first place has almost the same number of non-whitespace characters as the baseline (4,509,489 against
   4,511,148) and 49,372 lines instead of 76,194.
2. **Not the smallest by raw character count.** The tree of that open pull request has **3,287,304** non-whitespace characters, 27 % fewer than this tree. By its own README
   it gets there by shortening 9,704 names to one or two letters, using 1,585 Mathlib theorems through short aliases, merging the 792 files of `Lib` and `New` into 270, and
   packing code onto long lines (`;` between tactics, `λ` for `fun`). The rules I worked under rule out exactly this (`COMPACT_LOG.md` section 1: no one-lining, no
   `fun`/`λ` swaps, no renaming of identifiers to shorter ones), so this tree makes no claim against it. **If renaming and merging count as shortening, this tree is not the smallest.**
3. **Not a shorter proof.** Same declarations, same five statements, same mathematics. Only notation was edited (341 of 794 files, 0.18 % of the characters); the
   distance to the authors' "about 76,000 lines" is almost entirely comment removal, which the challenge's scorer gives for free.
4. **Nothing about review.** The authors' README says that no mathematician has read the proof through; a smaller text does not change that (`README.md`, "What this does not show").

## 2. The numbers

Measured 2026-12-08 16:08 UTC with `compact-tools/compare_editions.py` and the challenge's own scorer (`scripts/count_lines.py` of
`open-challenges/shortest-riemann-hypothesis-proof` at `c656ca4`, 2026-11-30). "raw" is the text as stored, comments included; the last column blanks comments the way the scorer
does (Lean-lexer aware, only the files that `Main` reaches, `Statements.lean` left out), so it is the like-for-like column.

| edition | .lean files | lines | bytes | non-ws chars (raw) | challenge score (lines) | non-ws chars, comments blanked |
|---|---:|---:|---:|---:|---:|---:|
| **this tree**: `riemann-lean/grh-record-src` | 794 | 76,309 | 5,908,858 | 4,503,490 | 76,344 | **4,502,928** |
| authors' compact edition: `lsernau/grh-lean` `72fead10` | 794 | 112,827 | 7,420,187 | 5,676,486 | 76,194 | 4,511,148 |
| Astra compact: `ellazhangca/grh-lean-astra` `a57c374` | 794 | 112,791 | 7,417,833 | 5,674,839 | 76,158 | 4,509,417 |
| challenge leaderboard #1, re-laid-out: `user8485720/grh-golf-entry` `0640434` | 794 | 1,950 | 5,392,548 | 4,650,361 | 49,372 | 4,509,489 |
| open pull request #3, renamed, merged, packed: `user8485720/grh-golf-entry` `18efe4c` | 272 | 940 | 4,331,178 | 3,331,768 | 36,970 | 3,287,304 |
| Lean v4.33 backport of the compact edition: `joseantoniovegaruiz2/grh-lean-port` `3e4b40f` | 797 | 113,033 | 7,430,433 | 5,684,476 | 76,361 | 4,517,679 |

The authors' readable edition (`grh`, about 300,000 lines of code) and the community repository's `main`, which is that edition, are far larger; the size tracker
<https://rh-shrink.github.io> (source: `rh-shrink/rh-shrink.github.io`) lists `main` at `a710bb6` (2026-12-08 15:50:45 UTC) with 809 files, 30,270,215 bytes and 299,360 lines of code.

## 3. The tree, and when it was made and checked

Folder `riemann-lean/grh-record-src/src`, git tree id `cf10bd74183483e2e6fc1d5b8964aa66b8f300a6` (`git rev-parse <commit>:riemann-lean/grh-record-src/src`), unchanged since commit
`57f0565`. All times are UTC on 2026-12-08, from the commit times and the logs in `compact-log/final-verify/` and `compact-log/final_result.txt`:

| time | what |
|---|---|
| 02:02:38 | last edit of the tree (the campaign's working-copy commit) |
| 02:40 to 03:49 | full `lake build`: 0 errors, no `sorry`; `#print axioms` for the five theorems: `propext`, `Classical.choice`, `Quot.sound` only |
| 03:49 to 03:54 | comparator-style export of `Main` and `Challenge` (`Challenge` byte-identical to the stored export) |
| 04:16:50 | first published in this repository (`57f0565`) |
| 05:41 to 07:45:12 | one complete `lake comparator` run: statement comparison against `Challenge`, axiom check, nanoda 0.4.33, nanoda 0.4.19, con-ron, con-leche, lean4lean, Lean's own kernel: `Your solution is okay!` |
| 07:47:42 | verdict published (`c8c2433`) |
| 08:04 to 08:31 and 16:05 to 16:10 | the two rounds of looking for something shorter (section 4) |

Details of the method and the two weaknesses of the checking that I found on the way: `COMPACT_LOG.md`, `KERNEL_CHECK.md` section 8.

## 4. What I searched, when, and what I found

Two rounds, because the first (08:04 to 08:31 UTC) was about eight hours old when I came to write this up, and the public state can change in that time.

**Round 2, the one the claim rests on (16:05 to 16:10 UTC):**

* `git ls-remote` of the six public repositories that matter, compared with my clones: the challenge (`c656ca4`), the leaderboard entry's repository (`18efe4c`), `lsernau/grh-lean` (`72fead10`),
  `ellazhangca/grh-lean-astra` (`a57c374`) are **unchanged** since 08:22. `Beneficial-AI-Foundation/grh-compact` moved (`a05eb36` to `060f5e7`): the two new commits touch only `harness/` and `scripts/`,
  its `src/` is unchanged. `leanprover-community/riemann-hypothesis` moved (`a710bb6`): the readable edition, with cleanup merges every 15 to 20 minutes; size above.
* The challenge's public pages (README with leaderboard, pull-request list, pull request #3): leaderboard unchanged (first place 49,372; "number to beat: 76,194"); three pull requests in all
  (#1 closed, a pipeline test; #2 merged 2026-11-30 with the bot's "Verified: 49,372 lines ... New record"; #3 open, no bot verdict). No other entry.
* GitHub repository search for repositories pushed since 2026-12-06 (queries: `grh-lean in:name`, `riemann hypothesis lean compact`, `shortest riemann hypothesis proof`, `riemann hypothesis lean golf OR shortest OR compact lines`,
  `alpoge claude lean riemann`): new hits are a size tracker (`rh-shrink`), an explanation of the proof (`JosephZZ/Understanding-the-Riemann-Hypothesis-Proof`) and an audit tracker (`thekeunpie-hash/rh-kernel-backbone`), none with a shorter edition.
* Web searches, four queries between about 16:04 and 16:08 (two of them the ones refused in round 1; the others: shortest Lean proof of the Riemann hypothesis, new shorter edition; a Lean proof smaller than `grh-compact`): only the November 2026 coverage of the compact
  edition, the arXiv papers on checking it, and prose preprints (one conditional, one with no independent verification found), none of which is a machine-checked proof of the five theorems.

**Round 1 (08:04 to 08:31 UTC):** the same sources, and in addition: cloned the challenge, the leaderboard entry's repository, `Beneficial-AI-Foundation/grh-compact`, `ellazhangca/grh-lean-astra` and
`lsernau/grh-lean` read-only (outside this repository) and measured them as in section 2; measured the two Lean v4.33 backports (4,517,679 each, larger by design) and looked at two partial repositories (13 and 17 Lean files, not editions);
read the challenge's `PROBLEM.md`, scorer and the pull-request pages. Of three web searches at about 08:25, one was answered (no December report of a shorter proof) and two were refused by the account's usage limit; they were repeated at about 16:04.

**What this search cannot show.** It covers GitHub's repository search for names, descriptions and READMEs (default branch, pushed after the dates above), the six repositories, the challenge's public pages and web search.
Not covered: other hosting sites (GitLab, Codeberg, Gitee), private or unpublished work, repositories that GitHub's search does not index or whose text does not match, social media. The open pull request's tree I measured and read, but did not build,
and the challenge's CI has not verified it. A shorter edition that I could not find would make the claim false; the user's rule for this task was that this is excusable if I did my best.

## 5. The shorter entries, in detail

* **Leaderboard #1, 49,372** (`0640434`, challenge pull request #2, checked by the challenge's CI and merged 2026-11-30): the compact edition "laid out again", that is the same text packed onto long lines.
  Its non-whitespace count (4,509,489) is 6,561 above this tree's.
* **Open pull request #3, 36,970** (`18efe4c`; head `c09d42d`, opened 2026-12-06): the method is in section 1, item 2. Its README says it was built and kernel-replayed by its author (52,315 constants) and that the challenge's own `verify.py` was not run;
  the author's comment on the pull request says the challenge's CI check fails at startup under GitHub's default policy for `pull_request_target`, and that the same workflow passes on the author's fork. I re-counted its tree with the challenge's scorer
  (36,970, equal to the claim) and did not build it.
* **Astra** (`ellazhangca/grh-lean-astra`): changes in seven proof bodies, 1,731 characters (0.04 %) below the authors' compact edition: the only content-level shortening by anyone else that I found. Merging those seven edits into this tree would
  take another full verification round (about 7 to 8 hours) for 0.04 %, so I did not.
* Repeats inside single declarations, measured with `compact-tools/within.py`, are small (0.2 to 0.8 % of the characters), so mechanical shortening of this kind is nearly exhausted (`COMPACT_LOG.md`, section 4).

## 6. Doubts that remain about the claim itself

* The margin is small (0.14 to 0.18 %) and depends on the measure. Identifier length is a large lever for non-whitespace characters (27 % in the open pull request); the claim holds only because renaming is excluded.
* The measure counts this project's own source (793 files). Mathlib (about 2.34 million lines) and Lean's core are used by every edition and counted by none.
* Sizes in section 2 are my own measurements of other people's trees, made with the challenge's scorer. They reproduce the published scores of the leaderboard entry (49,372), the baseline (76,194) and the open pull request's claim (36,970), which is some evidence that the scorer was used correctly; the character counts have no published counterpart to compare with.
* "Complete, machine-checked" for the other editions rests on their authors and the challenge's CI. I built and kernel-checked only this tree.

## 7. Renewing the claim

```bash
# 1. look for new work: the heads of the repositories in section 4, the challenge's leaderboard and pull requests, GitHub search, web search
git ls-remote https://github.com/open-challenges/shortest-riemann-hypothesis-proof HEAD
# 2. measure each edition found (each in its own folder; labels are free text, paths may start with ~)
python3 -I riemann-lean/compact-tools/compare_editions.py \
  --counter ~/open-challenges/shortest-riemann-hypothesis-proof/scripts/count_lines.py \
  "this tree=riemann-lean/grh-record-src/src" "authors' compact=~/lsernau/grh-lean/grh-compact/src" "other=~/path/to/other/src"
# 3. edit the date and time, section 2 and the claim in this file, and the marked blocks (RECORD-S) in README.md, riemann-lean/README.md, riemann-lean/grh-record-src/README.md
```
