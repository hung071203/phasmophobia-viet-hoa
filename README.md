# Phasmophobia Vietnamese localisation tool

Works on `Phasmophobia_Data\resources.assets` of the game at
`D:\Games\Phasmophobia v0.19.0.0 Online`.

## Findings

- UI text lives in the TextAsset `localisation` (path_id 3672) in `resources.assets`.
- It is a CSV: 2433 keys, one column per language.
- Language slots are fixed by the enum `LocalisationSystem.<lang>` (IL2CPP dump, `tools/il2cpp/dump.cs`):
  English=0 ... Catalan=26 (column `ca`), LATAMSpanish=27 (column `mx`). There is no Vietnamese slot.
- Decision: the **Catalan slot (`ca`) is replaced by Vietnamese**.

## Pipeline

1. `extract.py` writes the localisation asset to `extracted/localisation.bin`.
2. `gen_batches.py` writes English batches to `batches/` (translation source).
3. Translations live in `translations/vi_00.tsv` ... `vi_06.tsv` (`ID<TAB>Vietnamese`, `\n` = newline).
4. `build_csv.py` maps translations to the `ca` column by ID (k-th occurrence to k-th row, since some keys are repeated), checks that newline counts match the source, verifies that no other column changed, and writes `out/localisation_vi.csv`.
5. `repack.py out/localisation_vi.csv` writes `out/resources.assets`.
6. `install.ps1` backs up the original and copies `out/resources.assets` into the game. `install.ps1 -Restore` puts the original back. **Not run yet.**

## Status

- All 2433 strings translated and applied. 0 newline mismatches. 0 unexpected cell changes.
- Round-trip check on `out/resources.assets`: Vietnamese text reads back correctly from the `ca` column.

## Known limits / not verified

- **Font**: Vietnamese glyphs (ơ ư đ ạ ế ụ ...) must exist in the TextMeshPro font used by this language. Not verified: the font assets could not be parsed (IL2CPP build, no typetree). Check in game. If boxes appear, the font must be replaced.
- **Language name in menu**: the name shown for this slot is likely hard-coded in code, so it may still read "Catalan". Not verified.
- **Voice recognition**: the Catalan speech model is tied to this slot. Vietnamese voice input is not supported (no Vietnamese speech model). Voice phrase texts are translated but will not be recognised.
- **Poems in Alan Wake doll puzzle** (`AlanWake_DollPuzzle_Poem1-3`) are kept in English to keep the puzzle clues intact.
- Game updates will overwrite `resources.assets`; re-run `repack.py` after an update.
- This copy uses an OnlineFix / fake app id setup. Editing game files may cause online issues.
