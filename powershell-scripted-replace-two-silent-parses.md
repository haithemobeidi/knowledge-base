---
stack: [powershell, windows, scripting, tooling]
kind: gotcha
last_verified: 2026-12-22
---

# A scripted find-and-replace in PowerShell: two parses that fail without an error, and the check that catches both

**One-liner:** In an array literal the comma binds tighter than `+`, so `@('a', 'b' + "`n" + 'c')` is not two elements; and a helper function with a short name loses to a built-in alias of the same name. Neither raises an error. After any scripted replace, count the strings you expected to write; a syntax check proves nothing.

*Playmoir, 2026-12-22, editing a mock's JavaScript from a PowerShell command. Both happened in the same session.*

## 1. The comma binds tighter than the plus

A replace table written as pairs:

```powershell
$pairs = @(
  'const left = 1;', 'const left = 1;' + "`n" + 'const receipt = 2;' + "`n" + 'const own = 3;'
)
```

reads as "find, replacement". PowerShell parses it as `('const left = 1;', 'const left = 1;') + "`n" + 'const receipt = 2;' + …`: the comma operator builds the two-element array first, then `+` appends more **elements**. The replacement actually used was the second element alone, so the script wrote the first fragment and silently dropped the two lines that were meant to follow it.

`node --check` passed: the file was valid JavaScript with two definitions missing. The calls to them were only undefined at run time, in a branch a quick look did not reach.

**Fix:** wrap every concatenated element in its own parentheses, `('a' + "`n" + 'b')`, or build the multi-line string in a here-string first and put the variable in the table. Better: for a multi-line replacement, use the editor's replace (or a script that asserts its anchor exists and that the result contains the new text), not a table of string pairs.

## 2. An alias beats a function of the same name

```powershell
function R($file, $a, $b) { … }   # a short helper
R 'screens/x.js' 'old' 'new'
```

ran `Invoke-History`: `r` is a built-in alias, and command lookup resolves aliases before functions. Nothing was replaced and nothing was reported. The same waits behind `rd`, `rm`, `del`, `ri`, `sc`, `mv`, `cp`, `gc`, `sl`, `h`, `ls`, `ps`, `kill` and more (`Get-Alias` lists them).

**Fix:** give every helper a Verb-Noun name (`Swap-Text`, `Read-Doc`), in one-off commands as much as in script files.

## 3. The check

Both failures have the same cure, and a syntax check is not it:

- **Report every replacement.** Have the helper print `ok` or `MISS` per pair, testing `.Contains($old)` before replacing. A silent no-op is then visible in the output.
- **Count what should now be there.** After the write, count the occurrences of each new string in the file and compare with what was intended.
- **Run the thing**, or the check that exercises the edited branch. A parse proves the file is a program, not that it is the one meant.

## Related

- [[powershell-args-parameter-silently-empty]]: a parameter named `$args` is the same family, a name PowerShell already owns.
- [[powershell-51-utf8-no-bom-string-breakage]]: the other trap that errors nowhere near its cause.
- [[vite-serves-a-half-written-file-after-rapid-scripted-writes]]: what a dev server does with files a script writes quickly.
