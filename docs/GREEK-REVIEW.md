# Greek legibility review for v0.4

**Digital inspection complete. Native Modern Greek reader approval and physical inspection remain open.** The evidence below covers the two extended starters in Text and Display. It does not establish a minimum legible print size or polytonic support.

## Digital findings

The review used fresh builds, HarfBuzz and [Nibfire’s grayscale renderer](../src/nibfire/quality.py). The initial reference was commit `178ea3a`. Samples included both alphabets, all 20 accented forms, isolated pairs such as σ ς and γ ν, and words including Μαΐου, Άρης and Ύδρα. The [shared comparison](assets/scripts.png) shows all four cuts.

**High priority, corrected in the starter.** At 14 px, the original Mythic Uncial Text forms υ, ϋ, ύ and ΰ produced identical ink masks when a grayscale value below 128 counted as black. The same happened with Ι and Ϊ. Some distinctions also disappeared in Rillmark Text and Mythic Uncial Display. This stress test exposed faint accents that a monochrome conversion could discard. The original antialiased shapes still differed.

The [Greek vowel drawings](../src/nibfire/greek.py) now give the dots 112 units of full-width stroke, increase the horizontal run of lowercase tonos and widen the gap between dots, especially around a central tonos. The [regression test](../tests/test_greek.py) renders ΙΪΊ, ΥΫΎ, ιϊΐί and υϋΰύ at 14 and 18 px. It crops each binary mask to the ink and checks that each form in its group is distinct. All four cuts passed. Inspection at 32 and 64 px also checked how the new marks align over their bases. Existing saved projects keep their own drawings.

**Monochrome print simulation.** A 300 dpi raster of the 16 pt accent row also exposed contact between the tonos and uppercase upsilon in Mythic Uncial Display. The shared Mythic drawing now moves the accent on Ύ a further 45 design units left. This adjustment needs a physical check on the target printer.

**Spacing check.** For each cut, all 4,761 ordered pairs of the 69 Greek letters were shaped separately at 1,000 units per em. The table records the smallest horizontal gap between the first glyph’s right ink bound and the second glyph’s left ink bound after applying advances and offsets. A positive gap rules out touching ink for these pairs at design scale. It cannot establish comfortable reading rhythm. The vertical extrema cover these same 69 glyphs, excluding arbitrary combining sequences.

| Cut | Smallest gap | Lowest ink | Highest ink |
| --- | ---: | ---: | ---: |
| Mythic Uncial Text | 58 | −208 | 926 |
| Mythic Uncial Display | 120 | −218 | 934 |
| Rillmark Text | 60 | −215 | 926 |
| Rillmark Display | 28 | −233 | 926 |

Check Rillmark Display carefully in ΑΓ, ΑΤ, ΑΥ, ΓΑ and ΓΛ. Check the wider ΐ and ΰ in running text for uneven spacing. Review final sigma in complete words, particularly where a line break or punctuation follows it.

## Native reader session

Give a native Modern Greek reader the [four coded proof sheets](assets/greek-proof.pdf) without this guide or the family key. Preserve the sheet scale. A reviewer who has already seen the sample text should flag familiar lines. Repeated passages across cuts can make later readings easier.

1. Shuffle the sheets and record their order. Use the same lighting and viewing distance. Ask the reader to transcribe the first unseen lines, including accents and punctuation. Mark pauses or guesses separately from errors.
2. Use row 01 to identify confusable forms. Ask for the marks on each vowel in row 02. Have the reader compare rows 03 and 04 for differences in accents, alignment and spacing. In row 05 ask which pairs differ in stress or meaning.
3. Ask in Greek, “Ποια γράμματα ή σημάδια δυσκολευτήκατε να ξεχωρίσετε; Σε ποιο μέγεθος διαβάζετε άνετα; Θα αλλάζατε κάτι στα κενά ανάμεσα στα γράμματα;”
4. Record the smallest comfortable size for each cut and any line the reader had to reread. Repeat uncertain cases with unfamiliar words before attributing errors to the design. If a mark vanishes, merges or changes a reading, log the word, size and cut, correct the drawing and retest the affected proof.

Keep a separate record for each sheet. Include the PDF digest, review date, anonymous reader ID, language background, sheet code, order, printer, paper, measured scale bar, viewing conditions, exact transcriptions, reader comments and disposition. Record any changes and the retest result. Obtain consent before publishing reader comments.

**Decision pending.** A maintainer should review the transcriptions and physical observations before accepting a Greek reading-size recommendation. A digital pass cannot supply these observations.
