# fontTools review rules: correctness, API and dependencies

The calibration in [SKILL.md](SKILL.md) governs every rule here. The module's existing style wins for naming and layout, only lines the change adds or modifies are in scope (plus untouched lines it makes wrong), and the accepted variations are never findings.

Each rule gives an ID, a default tier, the rule, **Grep** (a Perl-compatible regex for `grep -P` or `rg`, run over added lines; it finds candidates, never findings), **Not when** (exceptions), and **Source**. A source is a fonttools pull request where a maintainer asked for the rule in review or applied it in a follow-up commit (`#<n>`, `https://github.com/fonttools/fonttools/pull/<n>`), a `fonttools/fonttools` commit (`<hash>`), or a repository file (`repo: <path>`). To read the review comments behind a source, open the PR on GitHub, or rebuild the comment corpus with the scripts in `tools/` of the repository that ships this skill (see `tools/README.md` there).

A Tidy rule becomes Blocking only when step 7 of SKILL.md demonstrates a concrete failure from it.

[STYLE.md](STYLE.md) covers Python style and docs, [TESTS.md](TESTS.md) the tests, and [SUBMISSION.md](SUBMISSION.md) the PR itself.

## C. Correctness

### C-1 Fix the cause, not the symptom · Blocking
A guard added where the error surfaces is suspect: `if offset < 0`, `if g in d`, `try: … except: pass`, a `None` check, a clamp. Trace the bad value back to where it goes wrong, and fix it there. Examples from review:
- a negative-offset check papered over a 1999 bug where `Offset32` was unpacked signed (`">HHl"`). The fix was `">HHL"` on read and write, which made the guard dead code (#4151);
- `{g: d[g] for g in glyphs if g in d}` made one test pass and "could hide other bugs" (#3853);
- setting `width = None` and adding `getWidth()` changed the API. A lazily computed `width` property fixed the bug without that (#4260);
- an override that kept `self.data` turned the lazy `__getattr__` retry loop into infinite recursion (#4136).

A guard is right when the input is legitimately optional or untrusted (C-4). Say which one it is.
- Grep: `if .* (< 0|is None|not in)\b.*:\s*(return|continue)`; `except (Exception|\w+Error)?:\s*(pass|return|continue)`; `\bif \w+ in \w+\b` inside a comprehension; `min\(|max\(` clamps on decoded values
- Not when: the guard implements a spec rule ("ignore unknown operators", "treat a missing table as empty"); input validation at a trust boundary (C-4).
- Source: #4151, #3853, #4260, #4136, #3506

### C-2 Cover the siblings · Tidy
When the bug lives in one member of a family, check the others and fix them in the same PR, or name them in the description as a follow-up. Families that keep coming up in review:
- the other formats of a table or subtable (cmap formats, `SinglePos` 1/2, `PairPos` 1/2, `ClassDef`, `Coverage`), and the other table versions (COLRv0/COLRv1, `STAT` 1.0/1.1/1.2, `OS/2` versions);
- compile versus decompile, `toXML` versus `fromXML`, `struct.pack` versus `struct.unpack` of the same field (#4151);
- CFF versus CFF2 (`T2CharString` serves both, and the CFF2 spec requires ignoring unknown operators, #4410), `glyf` versus `CFF` outlines, `HVAR` versus `VVAR` (#3876);
- `splitCubicAtT` versus `splitQuadraticAtT`/`splitCubic`/`splitQuadratic` (#4194), pen versus point-pen variants, `RoundingPen` versus `RoundingPointPen`;
- library API versus CLI options, and the other CLI entry points that load and save fonts (`pyftsubset`, `fonttools ttLib`, `ttx`, `pyftmerge`), which often share an output-naming or flavor pattern;
- version pins that change together (`requirements.txt` and the matching `setup.py` extras, #4365);
- the HarfBuzz counterpart (`hb-subset` for subsetter behaviour) and the Rust counterparts (`fea-rs`/`fontc`, `norad` for designspace and UFO semantics). Mentioning these is a Nit (#4353, #4409, #4201).

"I figured we'd add the same treatment for COLRv0" (#4141) is the typical follow-up a maintainer makes. A review should find it first.
- Grep: the changed function's name with its family suffixes (`Format1|Format2`, `_v0|_v1`, `CFF2?`, `[HV]VAR`, `Cubic|Quadratic`, `PointPen|Pen`) in the same module
- Not when: the sibling can't have the bug (its data can't take the failing value). State why.
- Source: #4141, #4194, #4410, #4151, #4365, #3876, #4353

### C-3 Round trips stay exact and symmetric · Blocking
Every table survives `decompile → compile` and `toXML → fromXML` unchanged, and the change keeps the two directions in step: a field read one way is written the same way, and an attribute set in `decompile` is also set by `fromXML`, so a font loaded from `.ttx` works like one loaded from binary (#4388, `CharStrings.varStore` lost on XML import). Lazy loading (`lazy=True`, `ensureDecompiled`, `LazyList`/`LazyDict`) gives the same results as eager loading, and a table modified after a lazy load compiles correctly. Shared objects stay unshared where callers mutate in place. varLib's merger edits master tables in place, and decompiled tables give distinct objects even when offsets coincide. So a builder that returns cached or default objects needs a fresh copy (`deepcopy`, or a function that builds the defaults, #3997).
- Grep: `def (de)?compile|def (to|from)XML` touched on one side only; `struct\.(un)?pack\(` with formats that differ in case between read and write; module-level mutable defaults (`= \{|= \[|= Panose\(`) handed to callers
- Not when: the format is deliberately lossy and documented (for example glyph name normalisation on save).
- Source: #4151, #4388, #3997, #4136, #3868

### C-4 Untrusted fonts fail cleanly · Blocking
fontTools reads fonts from anywhere. Malformed input raises a clear exception (`TTLibError`, or the module's own error class: `FeatureLibError`, `DesignSpaceDocumentError`, `UFOLibError`, a `ValueError` with context) that names the table tag, glyph or offset. It doesn't produce `IndexError`, `struct.error`, `KeyError`, `RecursionError` or an unbounded allocation, and it doesn't silently return wrong data. A bare `assert` never validates input, because `python -O` removes it (#4147, #4151, #4209). Lengths and counts read from the font are checked against the data before slicing or allocating (#4151 header lengths, bac92b6c6 WOFF/WOFF2 decompression bounds). Names read from a font or a UFO never become filesystem paths unescaped (#4128 glyph names in `ttx -z extfile`, #4124 UFO `contents.plist` traversal). Escaping keeps distinct names distinct: `os.path.basename` maps `a/b` and `b` to the same file (#4128).
- Grep: `^\s*assert\b` in `Lib/` (outside tests and pure internal invariants); `struct\.unpack\(.*data\[` without a preceding length check; `os\.path\.join\(.*(glyphName|name)`; `open\(.*glyph`; `\[\w+ ?: ?\w+ ?\+ ?\w+\]` slices of input
- Not when: the assert checks an internal invariant that no input can reach. Say why it can't. Developer tools that don't take untrusted input still get cheap escaping (#4203). Values that no font or source file can produce (`1e300`, NaN or infinity passed directly to a geometry API) cap this rule at Tidy, unless they crash the interpreter (a segfault in compiled code, an unbounded recursion).
- Source: #4147, #4151, #4209, #4128, #4124, #4203, bac92b6c6

### C-5 The spec decides · Blocking
Behaviour follows the specification of the format: OpenType (learn.microsoft.com/typography/opentype/spec), Apple TrueType for AAT tables, the CFF and CFF2 specs, the OpenType Feature File spec (adobe-type-tools afdko docs), the UFO spec, the designspace format documented in `Doc/source/designspaceLib`, and the boring-expansion spec for the HarfBuzz extensions (`VARC`, beyond-64k). The PR cites the section for any behaviour it claims is required. Two failure modes are common:
- **Enforcing what the spec doesn't require**: "expected", "should" and "recommended" are not "must". fontTools doesn't reject fonts for violating recommendations ("We don't enforce these kinds of things unless necessary", #3617). A low-level API "should just do as told" (#3682).
- **Inventing behaviour**: claims that don't match the spec ("CFF2 has no width-blend", #4260) and unregistered tags presented as registered (lowercase axis tags are reserved for registered axes).

When the spec is silent, match HarfBuzz and say so.
- Grep: new `raise` on a value the spec calls "should"/"expected"; lowercase four-letter axis tags in new code or test data that aren't in the axis registry
- Not when: the check protects fontTools itself from a crash (C-4), as opposed to policing the font.
- Source: #4410, #4260, #3617, #3682, #3123

### C-6 Output changes are deliberate · Blocking when unintended
A change that alters `ttx` dumps, compiled table bytes, subsetter or instancer output, or the fonts built by `fontBuilder`/`varLib`/`feaLib` for inputs the PR isn't about is a regression until shown otherwise. Compare base and head outputs (step 6). An intended change goes under **Needs a maintainer decision**: maintainers decide output changes ("This changes the ttx output, so I defer to @anthrotype", #4398; "can cause some differences in generated fonts. Please advise.", #4452). Updated expected files in `Tests/**/data` are part of this: each changed expectation is explained (T-5). Downstream projects test against fontTools output, and ufo2ft's integration tests broke on one such change (#3024).
- Grep: modified `Tests/**/*.ttx`, `*.fea`, `*.expected` files; changed default values of keyword arguments or CLI options
- Not when: the old output was wrong per the spec and the PR says so.
- Source: #4398, #4452, #3849, #3024

### C-7 Public API stays compatible · Blocking
Public names (anything without a leading `_` in a module, documented in `Doc/`, or used by ufo2ft, fontmake, glyphsLib, nanoemoji, gftools and the like) keep their signature, return type and meaning. Don't change what a public function returns (`getGLIF()` returns `bytes`, and "*my* code will break if `getGLIF()` starts returning `str`", #3875). Don't change a comparison's semantics while "only adding types" (`type(self) != type(other)` to `isinstance`, #3826). Renames keep the old name as an alias. Deprecated parameters stay accepted and emit a warning through `fontTools.misc.loggingTools.deprecateArgument`/`deprecateFunction` or `DeprecationWarning`, rather than having their type or default changed (#3826). New helpers that exist only for the change are private (`_name`) and not advertised (#3853, #4119, #3885). New tunables that change library behaviour globally go through `fontTools.config` (`Config.register_option`) rather than module globals or environment variables.
- Grep: changed `def \w+\(` lines without a leading `_` in the name; changed `return` types in public functions; `isinstance\(self, type\(other\)\)`; new module-level `[A-Z_]+ = ` used as a switch; `os\.environ`
- Not when: the function was added in the same unreleased development cycle (check `git log` against the last `Release` commit).
- Source: #3875, #3826, #3853, #4119, #3885, repo: Lib/fontTools/config/__init__.py

### C-8 Laziness and caching stay correct · Blocking
`TTFont` loads tables lazily and caches glyph order, reverse glyph maps and glyph sets. Changes keep those caches coherent: no stale `_reversedGlyphOrderDict` after a glyph order change, no "virtual GID" (`glyph00123`) path that rebuilds a cache on every miss, and no `__getattr__` that can recurse. Don't call `TTFont.keys()` just to test membership, because it sorts and adds `GlyphOrder` (#3879). Use `tag in font`. Caches keyed by user input include every input that changes the result. A `VariationModel` cache keyed only by master locations ignores `avar` (#3043). Code that reads a table to change it loads what it needs first: the CFF/CFF2 converters and `reorderGlyphs` have shipped regressions from dropping the glyph order before reading charstrings (#4401, #4404, #4411).
- Grep: `\.keys\(\)` on a `TTFont`; `def __getattr__`; `_reversedGlyphOrderDict|glyphOrder\s*=`; `lru_cache|_cache\[`; `del font\[` before a read of dependent data
- Source: #3879, #4136, #3043, #4401, #4404, #4411

### C-9 Optional dependencies stay optional · Blocking
The core library depends on nothing outside the standard library. Extras (`lxml`, `fs`, `brotli`/`brotlicffi`, `zopfli`, `unicodedata2`, `scipy`, `munkres`, `sympy`, `uharfbuzz`, `skia-pathops`, `freetype-py`, `matplotlib`, `reportlab`, `cairo`, `ufoLib2`, `ufo2ft`, `glyphsLib`) are imported lazily or behind `try`/`except ImportError` with a fallback. For XML, use `fontTools.misc.etree`, which falls back to the stdlib ElementTree ("we don't want to unconditionally import lxml, it's an optional extra", #3875). For filesystems, use `fontTools.misc.filesystem`, which works without `fs` (#3885). A new dependency or extra is a maintainer decision (`setup.py` `extras_require`, `requirements.txt` pin). CI runs the tests without extras (the `py-cov-noextra` tox environment), so tests that need an extra skip cleanly (T-6).
- Grep: `^(import|from) (lxml|fs|brotli|brotlicffi|zopfli|unicodedata2|scipy|munkres|sympy|uharfbuzz|skia|pathops|freetype|matplotlib|reportlab|cairo|ufoLib2|ufo2ft|glyphsLib)\b` at module level in `Lib/`
- Not when: the module is itself only usable with the extra and is never imported by core code (for example `fontTools.varLib.plot`). Check with `grep -rn 'import <module>' Lib/fontTools`.
- Source: #3875, #3885, repo: tox.ini, repo: setup.py

### C-10 Hot paths keep their speed · Tidy (Blocking over ~2×)
Some code is performance-tuned and also compiled with Cython: `cu2qu`, `qu2cu`, `misc/bezierTools`, `pens/momentsPen`, `varLib/iup`, `varLib/avar/_mapping`, `feaLib/lexer`, and the numeric core of `ttLib/tables/_g_l_y_f.py` (`GlyphCoordinates`), `TupleVariation`, `varLib.models` and `otlLib` builders. In this code, don't replace loops with "more idiomatic" ones (`enumerate` over `range(len())` in `GlyphCoordinates`: "Maybe don't touch GlyphCoordinates methods", #3879). Keep `@cython.locals` declarations consistent with the values the code now assigns. A claimed speed-up comes with numbers measured the same way on base and head. Optimisations that trade output quality need the trade-off measured: shaping cost of extra subtables (#4359), shared Coverage tables lost (#4359), quadratic blow-ups (#4361). A regression of more than about 2× in output size, build time or memory on realistic input is Blocking: a single overlapping kern rule that collapses a whole block into one huge subtable is one (#4361). Outside hot paths, simplicity beats micro-optimisation ("I would choose simplicity of the code … over efficiency", #3997).
- Grep: changes inside functions decorated `@cython\.(locals|cfunc|inline|returns)`; `for i, \w+ in enumerate\(` replacing `range\(len`; new `sorted\(|\.index\(|in \w+list` inside loops over glyphs or rules
- Not when: the speed-up comes with a benchmark and leaves output byte-identical.
- Source: #3879, #4359, #4361, #3997

### C-11 Errors aren't swallowed · Tidy
Catch the narrowest exception that the code can raise and handle: `UnicodeError` covers both encode and decode errors (#4267). `TypeError` is "a bit too broad" as a control-flow signal, because unrelated bugs trigger it (#3506). A custom exception or sentinel is better there. Re-raise with `raise NewError(...) from e` so the cause is kept (#3286). Warnings and logging don't replace raising when the output would be wrong. Where a less precise answer is acceptable, prefer returning it to raising ("Wouldn't it be better to return a less precise answer than to raise an exception?", #4180). An approximate answer is acceptable. A fabricated one is not: a result that the input doesn't support (an intersection of curves that don't meet, a NaN point), or one that silently drops a real result. When no exact answer exists, choosing between approximating, raising and returning nothing is a maintainer decision.
- Grep: `except Exception\b`; `except \w+Error:\s*$` followed by `pass|return None|continue`; `raise \w+\(.*\)$` inside an `except` block without `from`
- Source: #4267, #3506, #3286, #4180

### C-12 In scope for fontTools · Blocking
fontTools supports fonts in use. Proprietary, undocumented or obsolete formats that ship as sidecar files don't belong in it: "We removed a lot of legacy-format support", and such a reader belongs in its own small repository (#4078). New font tables need a spec or a documented real-world use ("Can you provide more information about this table and what it is used for?", #4065). Adding a table module also means running `MetaTools/buildTableList.py` and committing its output (#4072). Sweeping refactors, typing campaigns and CI overhauls nobody asked for take maintainer review time that the project doesn't have (#4174, #4069). Small, runtime-neutral improvements are welcome.
- Grep: new files in `Lib/fontTools/ttLib/tables/` without a matching change to `Lib/fontTools/ttLib/tables/__init__.py`; diffs over ~500 lines of annotation-only or formatting-only changes
- Source: #4078, #4065, #4072, #4174, #4069
