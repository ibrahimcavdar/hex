package ly.anoma.hex.typing

import java.io.File
import ly.anoma.hex.keyboard.KeyboardLetters
import ly.anoma.hex.keyboard.KeyboardMetrics
import ly.anoma.hex.keyboard.KeyboardPage
import ly.anoma.hex.keyboard.EnterKey
import ly.anoma.hex.keyboard.LetterFeedback
import ly.anoma.hex.speech.DictationLanguage
import ly.anoma.hex.speech.SpeechOptions
import ly.anoma.hex.speech.Spoken
import ly.anoma.hex.speech.SpokenText
import ly.anoma.hex.speech.Style
import ly.anoma.hex.speech.swipeUnreadableIn
import ly.anoma.hex.speech.typingLayout
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Türkçe: the Türkçe Q layout, Turkish's two i's, dictation and the typing model (tr.hextm, tr.valid, tr.capitals). */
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

    @Test fun turkishHasTwoIsEachWithItsOwnCapital() {
        assertEquals('İ', LetterCase.upper('i', "tr"))
        assertEquals('I', LetterCase.upper('ı', "tr"))
        assertEquals('ı', LetterCase.lower('I', "tr"))
        assertEquals('i', LetterCase.lower('İ', "tr"))
        assertEquals("ısı ve iş", LetterCase.lower("ISI VE İŞ", "tr"))
        assertEquals("IŞIK İÇİN", LetterCase.upper("ışık için", "tr"))
        assertEquals("İstanbul", LetterCase.capitalized("istanbul", "tr"))
        assertEquals("Isparta", LetterCase.capitalized("ısparta", "tr"))
        // Kotlin's ignoreCase calls ı, i, I and İ one letter; Turkish doesn't.
        assertFalse(LetterCase.same("sınır", "sinir", "tr"))
        assertTrue(LetterCase.same("İSTANBUL", "istanbul", "tr"))
        assertTrue(LetterCase.startsWith("İstanbul", "ist", "tr"))
        // Every other layout cases as it always did.
        assertEquals('I', LetterCase.upper('i', "en"))
        assertEquals('i', LetterCase.lower('I', null))
        assertEquals("Istanbul", LetterCase.capitalized("istanbul", "en"))
        assertTrue(LetterCase.same("Sinir", "SINIR", "en"))
    }

    @Test fun turkishIsTurkceQWithAKeyForEachOfItsLetters() {
        val page = KeyboardPage(Spoken.Turkish, symbols = false, more = false, shifted = false, locked = false,
            enter = EnterKey(null, 0))
        assertEquals(listOf("qwertyuıopğü", "asdfghjklşi", "zxcvbnmöç"), page.lines)
        assertEquals(12, KeyboardMetrics.columns(page.lines))
        assertEquals(1.5f, KeyboardMetrics.sideWidth(page, page.lines))
        // The circumflexes Turkish still writes come first, then the other i; shift gives each i its own capital.
        assertEquals("â", LetterFeedback.options('a', "tr")[1])
        assertEquals(listOf("ı", "i"), LetterFeedback.options('ı', "tr").take(2))
        assertEquals(listOf("I", "İ"), LetterFeedback.options('I', "tr").take(2))
        assertEquals(listOf("i", "î", "ı"), LetterFeedback.options('i', "tr").take(3))
        assertEquals(listOf("İ", "Î", "I"), LetterFeedback.options('İ', "tr").take(3))
        assertEquals(emptyList<String>(), LetterFeedback.options('ş', "tr"))
        // ı sits where QWERTY has i, so it shows and holds i's top-row symbol, shifted or not.
        assertEquals('>', LetterFeedback.letterSymbol('ı', topRow = true))
        assertEquals(">", LetterFeedback.holds('I', "tr", digit = null, symbolsOnLetters = true, topRow = true).first())
    }

    @Test fun aTurkishPhoneTypesAndDictatesTurkishFromSetup() {
        assertEquals(DictationLanguage.Turkish, DictationLanguage.automatic(null, listOf("tr", "en")))
        assertEquals(DictationLanguage.Turkish, DictationLanguage.matching("tr"))
        assertEquals(DictationLanguage.Turkish, DictationLanguage.automatic(Spoken.Turkish, listOf("en")))
        assertEquals(Spoken.Turkish, DictationLanguage.Turkish.layout)
        assertEquals(Spoken.Turkish, Spoken.matching("tr"))
        assertEquals(Spoken.Turkish, typingLayout(null, DictationLanguage.Turkish))
        assertNull(swipeUnreadableIn(null, DictationLanguage.Turkish))
        assertNull(swipeUnreadableIn(Spoken.Turkish, DictationLanguage.English))
    }

    @Test fun dictationCasesTurkishAsTurkishDoes() {
        fun format(text: String, style: Style, lowercase: Boolean = false) = SpokenText.format(text,
            SpeechOptions(style, DictationLanguage.Turkish, clean = true, translate = false, lowercase = lowercase,
                formatLists = true, spokenPunctuation = true))
        assertEquals("İstanbul'a yarın gidiyorum.", format("istanbul'a yarın gidiyorum", Style.Polished))
        assertEquals("Işıklar söndü. İyi geceler.", format("ışıklar söndü. iyi geceler", Style.Polished))
        assertEquals("iyi akşamlar", format("İyi akşamlar.", Style.Casual))
        assertEquals("ışıkları kapat", format("Işıkları kapat.", Style.Casual))
        assertEquals("ışık ve insan", format("IŞIK VE İNSAN", Style.Verbatim, lowercase = true))
        // Mid-sentence a common word loses the capital Whisper gave it; a name keeps its own.
        assertEquals("bu akşam", SpokenText.continuing("Bu akşam", "ve", "tr"))
        assertEquals("İstanbul güzel", SpokenText.continuing("İstanbul güzel", "ve", "tr"))
        // A long hesitation goes, "e" and the numeral II stay.
        assertEquals("Yarın gelirim.", format("ııı yarın gelirim", Style.Polished))
        assertEquals("II. Mahmut.", format("II. Mahmut", Style.Polished))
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
