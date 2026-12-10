package ly.anoma.hex.typing

import java.io.File
import ly.anoma.hex.keyboard.KeyboardLetters
import ly.anoma.hex.speech.LetterCase
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Türkçe's typing model (tr.hextm, tr.valid, tr.capitals) on Türkçe Q: what stays as typed, what gets its Turkish
 * letters, names and their suffixes, fixed misspellings, the strip and your own words, all in Turkish's case. */
class TurkishTypingTest {
    private val rows = KeyboardLetters.rows("tr")
    // Türkçe Q on the benchmark's 402 pt plane: twelve keys across, so a 33 pt pitch.
    private val grid = KeyGrid(buildMap {
        for ((row, letters) in rows.withIndex()) for ((i, c) in letters.withIndex())
            put(c, KeyPoint(201 + (i - (letters.length - 1) / 2.0) * 33.0, 66.5 + 56 * row))
    }, 33.0, 56.0, KeyRect(64.76, 212.0, 303.1, 257.0))
    private val model by lazy { TypingModel.file(File("src/main/assets/typing/tr.hextm"), "tr") }
    private fun word() = TypingWord(SpatialDecoder(model), true)

    /** Types [text] word by word on the key centres, each word ended with a space as the keyboard ends it. */
    private fun typed(text: String, w: TypingWord = word()): String {
        var before = ""
        for (token in text.split(' ')) {
            w.reset(before)
            for (c in token) {
                val p = grid.centres[LetterCase.lower(c, "tr")]
                when {
                    c == '\'' -> w.apostrophe("'")
                    p == null -> w.explicit(c.toString())
                    else -> w.letter(c.toString(), p.x, p.y, grid)
                }
            }
            val fix = w.finish(' ')
            val now = before + token
            before = (if (fix == null) now else now.dropLast(fix.original.length) + fix.replacement) + " "
        }
        return before.trimEnd()
    }

    @Test fun correctTurkishStaysAsTyped() {
        for (text in listOf("merhaba nasılsın", "bugün işe gidiyorum", "teşekkür ederim", "ben de seni seviyorum",
            "toplantı saat ikide başlıyor", "sinir sınır", "hala gelmedi", "oldu öldü", "naber kanka",
            "gelemeyeceklerdi", "Isparta ILIK İyi"))
            assertEquals(text, typed(text))
    }

    @Test fun lettersTypedOnTheirPlainKeysGetTheirTurkishLetters() {
        assertEquals("çok güzel bir gün", typed("cok guzel bir gun"))
        assertEquals("yarın görüşürüz", typed("yarin gorusuruz"))
        assertEquals("bu akşam sinemaya gidelim mi", typed("bu aksam sinemaya gidelim mi"))
        // ı has no accent to drop, but it is read from the i key too.
        assertEquals("kız kardeşim", typed("kiz kardesim"))
        assertEquals("merhaba nasılsın", typed("merhsba nssılsın"))
    }

    @Test fun namesTakeTurkishCapitalsAndKeepTheirSuffixes() {
        assertEquals("İbrahim eve geldi", typed("ibrahim eve geldi"))
        assertEquals("Ankara'da hava soğuk", typed("ankara'da hava soguk"))
        assertEquals("Türkiye'nin başkenti Ankara", typed("türkiye'nin başkenti ankara"))
        assertEquals("İstanbul'da yaşıyor", typed("istanbul'da yasiyor"))
        // An ordinary word before an apostrophe takes no capital.
        assertEquals("masa'da", typed("masa'da"))
        val off = word().also { it.addsCapitals = false }
        assertEquals("ibrahim ankara'da", typed("ibrahim ankara'da", off))
    }

    @Test fun commonMisspellingsAreNoWords() {
        assertEquals("herkes bir şey yalnız", typed("herkez birşey yanlız"))
        assertEquals("Her şey yolunda", typed("Herşey yolunda"))
        assertEquals("MAALESEF", typed("MALESEF"))
        val listed = File("../benchmark/typing/tr-misspellings.txt").readLines().filter { it.isNotBlank() && !it.startsWith('#') }
        for (wrong in listed) {
            assertEquals(wrong, -1, model.index(wrong))
            assertFalse(wrong, model.known(wrong))
        }
        // Every fixed misspelling is one of the listed ones, and puts in words the model has.
        for ((wrong, right) in turkishFixes) {
            assertTrue(wrong, wrong in listed)
            for (w in right.split(' ')) assertTrue("$wrong -> $right", model.index(w) >= 0)
        }
    }

    @Test fun theStripOffersTheOtherIAndTurkishStarters() {
        val w = word()
        w.reset("")
        for (c in "sinir") grid.centres.getValue(c).let { w.letter(c.toString(), it.x, it.y, grid) }
        // "sınır" and "sinir" are two words: neither hides the other from the strip.
        assertTrue(w.strip().any { it.text == "sınır" || it.text.startsWith("sinir") })
        assertEquals(listOf("Ben", "Bu", "Bir"), word().predictions(""))
        assertEquals(3, word().predictions("merhaba, ").size)
        assertEquals(3, word().predictions("zzqx ").size)
        // A capital typed with shift stays Turkish's in the strip: İ completes to İ…, never I….
        w.reset("")
        for (c in "İyi") grid.centres.getValue(LetterCase.lower(c, "tr")).let { w.letter(c.toString(), it.x, it.y, grid) }
        assertTrue(w.strip().drop(1).all { it.text.startsWith("İyi") })
    }

    @Test fun yourOwnWordsFollowTurkishCase() {
        val personal = PersonalWords(model, listOf("Işıltı", "İlkyazıcı"), mapOf("slm" to "selam"))
        assertTrue(personal.index("ışıltı") >= 0)
        assertTrue(personal.index("IŞILTI") >= 0)
        assertTrue(personal.index("ilkyazıcı") >= 0)
        assertEquals(-1, personal.index("isilti"))
        assertEquals("Selam", personal.shortcut("Slm"))
    }

    @Test fun swearWordsAndSlursStayOutOfTheStrip() {
        val w = TypingWord(SpatialDecoder(model), false)
        w.explicit("kahp")
        assertFalse("kahpe" in w.suggestions())
        w.suggestSwearWords = true
        assertTrue("kahpe" in w.suggestions())
    }
}
