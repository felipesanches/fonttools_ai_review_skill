# fontTools review rules: tests

Read for every change that touches tests, and for every change to library code that should come with one. The legend, tiers and source notation are described at the top of [RULES.md](RULES.md). The calibration in [SKILL.md](SKILL.md) governs every rule.

fontTools tests run under `pytest` (`Tests/` and the doctests in `Lib/fontTools`, per `setup.cfg`), on CPython 3.11 to 3.15, PyPy, with and without the optional extras, and with Cython-compiled modules (`tox.ini`, `.github/workflows/test.yml`). Test modules mirror the library: `Lib/fontTools/<pkg>/<mod>.py` is tested by `Tests/<pkg>/<mod>_test.py`, and fixtures live in `Tests/<pkg>/data/`.

## T. Tests

### T-1 A fix comes with a test that fails without it · Tidy
A bug fix adds a regression test that fails on the base and passes with the change. Step 4 of SKILL.md checks this mechanically. Maintainers ask for this every time ("Plus a regression test for this case, thank you!", #4267; "Might warrant a test, if possible, since this was not caught earlier", #3518), and add one themselves when it's missing (#4096, #4147). A test that passes on the base proves nothing about the fix. Say so, and say what input would make it fail. Branches the change adds are covered too ("ideally we'd have specific tests to cover each of these if conditions", #3301). Codecov's patch report on the PR shows uncovered lines (#3395, #3518). This becomes Blocking when the PR's correctness claim can't be checked any other way. A change of default behaviour (a default feature list, option or output format) needs a test of the new default just as a fix does: when the subsetter started keeping `vhal`/`halt`/`chws`/`vchw` by default (5d6e1c750), a test with a NotoSansCJKjp subset followed half an hour later (7ca97d6d7).
- Check: the fails-without-the-fix run in step 4 of SKILL.md
- Not when: a pure refactor with byte-identical output (say how it was checked); documentation; CI or packaging changes.
- Source: #4267, #3518, #4096, #4147, #3301, #3395, 5d6e1c750, 7ca97d6d7

### T-2 Tests assert the behaviour · Tidy
Each assertion can fail if the behaviour breaks. Things that don't count:
- an assertion that restates a constant ("this assertion can never fail, skewY is hard-coded to 0.0", #4242);
- a test wrapped in `except Exception: return`, which passes against unpatched code (#4145). Catch the specific error, or use `pytest.raises(SpecificError, match=…)`;
- a check that something was removed, when the claim is that it was kept and remapped ("this doesn't show the names have actually been kept and remapped (they could have just been nuked)", #3853);
- a test that passes through the code without exercising the interesting branch (#3123).

A test of serialisation checks the round trip, not only the written form ("test that the string survives round-tripping", #3868). A test of an error checks the exception type and the message's key content.
- Grep: `except Exception`; `except:\s*$`; `assert \w+ == (0|0\.0|None|True|False)$` on values the code sets unconditionally; `pytest\.raises\(Exception\)`
- Source: #4242, #4145, #3853, #3123, #3868

### T-3 Tests are readable and focused · Nit
One behaviour per test function. A test that checks three things is three tests (#4116), or one `@pytest.mark.parametrize` (#4109). The input shows its intent: write out the data a test depends on rather than computing it (`chr(97 + index)` "hides the a -> b -> c chain the whole test depends on", #4439). Explain magic numbers ("remind the reader where those (300, 500) are coming from", #3179), and give unexplained indices and results names (#3123). Use the `tmp_path` fixture, not `tmpdir` (#3123). Don't take fixtures the test doesn't use (#3201). Match the test module's existing style (unittest classes or plain functions).
- Grep: `def test_\w+\(.*\btmpdir\b`; several unrelated `assert` groups in one test; `chr\(\d+ \+`; `\[0\]\[1\]` on results
- Source: #4116, #4109, #4439, #3179, #3123, #3201

### T-4 Build test fonts the easy way, and make them valid · Tidy
Use `fontTools.fontBuilder.FontBuilder` to make small test fonts instead of assembling tables by hand ("the setup of this dummy font can be made (much) more compact by using FontBuilder", #3868). Use `fontTools.ttLib.getTableClass(tag)` instead of importing table modules by path (#4065). Test fixtures are valid unless the test is about invalid input: a designspace whose conditions refer to axes it doesn't define "isn't a valid designspace" (#4439). In hand-edited `.ttx` fixtures, the `<!-- comment -->` annotations match the data (#3853). Fixtures are as small as the test allows: subset a real font down to the glyphs that trigger the bug ("subset it to a test", #3518). Don't add a large binary font when a `.ttx` or a FontBuilder call will do. Change the fixture rather than the library when only the test needs it ("probably better to adapt the test file instead of changing lib code just to make one single test pass", #3853).
- Grep: `newTable\(` repeated many times in one test; `importlib\.import_module\("fontTools\.ttLib\.tables\.`; new binary files in `Tests/**/data/` over ~50 KB
- Source: #3868, #4065, #4439, #3853, #3518

### T-5 Expected-output changes are explained · Tidy
Each changed expectation file (`Tests/**/data/*.ttx`, `*.expected`, `*.fea` outputs) is a behaviour change. The PR says why it changed and that the new output is right. An unexplained one gets "was this change intentional?" (#3849). Expectations are regenerated with the same code path the test uses, not edited by hand to match. A test edited to stop exercising a case (a deleted line in a test's input) is suspect: it may be hiding a new failure (#3849). Output changes beyond the PR's purpose are C-6.
- Grep: modified files under `Tests/**/data/`; deleted lines in test input strings
- Source: #3849, #4398

### T-6 Tests respect optional dependencies and platforms · Tidy
CI runs the suite without extras (`py-cov-noextra`) and on Windows and macOS. A test that needs an extra skips cleanly (`pytest.importorskip("uharfbuzz")`, or a `skipif` on the import), and one that needs `fs`, `lxml` or `brotli` doesn't fail when they are absent (#3885). File and path tests work on Windows: no hard-coded `/` separators in expected paths, no reliance on replacing an open file (#4392, #4457, #3885). Nothing writes outside `tmp_path`. Tests don't depend on dictionary or set order, or on test execution order, since CI runs `pytest-randomly`.
- Grep: `^(import|from) (uharfbuzz|lxml|fs|brotli|skia|pathops|freetype|scipy|ufoLib2|ufo2ft|glyphsLib)` at the top of a test module without `importorskip`; `"/tmp|os\.getcwd\(\)`; `open\(.*['"]w` outside `tmp_path`
- Source: #3885, #4392, #4457, repo: tox.ini
