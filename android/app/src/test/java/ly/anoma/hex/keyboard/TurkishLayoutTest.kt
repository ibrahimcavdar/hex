package ly.anoma.hex.keyboard

import ly.anoma.hex.speech.DictationLanguage
import ly.anoma.hex.speech.Spoken
import ly.anoma.hex.speech.swipeUnreadableIn
import ly.anoma.hex.speech.typingLayout
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Türkçe Q as Gboard and the iPhone draw it: a key for each of Turkish's own letters, shift typing Turkish's
 * capitals (I for ı, İ for i), dictated as Whisper's "tr", and no typing model yet. */
class TurkishLayoutTest {
    private fun page(shifted: Boolean = false, symbols: Boolean = false) =
        KeyboardPage(Spoken.Turkish, symbols, more = false, shifted = shifted, locked = false, enter = EnterKey(null, 0))

    @Test fun turkishIsADictationLanguageWithItsOwnLayout() {
        assertEquals(Spoken.Turkish, DictationLanguage.Turkish.layout)
        assertEquals(Spoken.Turkish, Spoken.matching("tr"))
        assertEquals("Türkçe", Spoken.Turkish.label)
        assertTrue(Spoken.Turkish in Spoken.available())
        // A Turkish phone dictates and types Türkçe, and a pinned Türkçe layout dictates it too.
        assertEquals(DictationLanguage.Turkish, DictationLanguage.automatic(null, listOf("tr", "en")))
        assertEquals(DictationLanguage.Turkish, DictationLanguage.automatic(Spoken.Turkish, listOf("en")))
        // No typing model yet, dictated or pinned: its letters type as tapped, and swipes say so.
        assertEquals(null, typingLayout(null, DictationLanguage.Turkish))
        assertEquals(null, typingLayout(Spoken.Turkish, DictationLanguage.English))
        assertEquals("Türkçe", swipeUnreadableIn(null, DictationLanguage.Turkish))
        assertEquals("Türkçe", swipeUnreadableIn(Spoken.Turkish, DictationLanguage.English))
    }

    @Test fun turkceQHasAKeyForEachOfTurkishsLetters() {
        val keys = page()
        assertEquals("tr", keys.letterLayout)
        assertEquals(listOf("qwertyuıopğü", "asdfghjklşi", "zxcvbnmöç"), keys.lines)
        // Twelve keys across, and nine on row 3: shift and delete are a key and a half wide.
        assertEquals(12, KeyboardMetrics.columns(keys.lines))
        assertEquals(1.5f, KeyboardMetrics.sideWidth(keys, keys.lines))
        // Row 1's first ten keys hint their digits, ı where QWERTY has i; ğ and ü have none.
        assertEquals('8', keys.hint(0, keys.lines[0].indexOf('ı')))
        assertEquals(null, keys.hint(0, keys.lines[0].indexOf('ğ')))
    }

    @Test fun shiftTypesTurkishsOwnCapitals() {
        val shifted = page(shifted = true)
        assertEquals('I', shifted.cased('ı'))
        assertEquals('İ', shifted.cased('i'))
        assertEquals('Ş', shifted.cased('ş'))
        assertEquals('Ğ', shifted.cased('ğ'))
        assertEquals('ı', page().cased('ı'))
        // Symbols have no capitals, and every other layout's i is still I.
        assertEquals('1', page(shifted = true, symbols = true).cased('1'))
        val english = KeyboardPage(Spoken.English, symbols = false, more = false, shifted = true, locked = false, enter = EnterKey(null, 0))
        assertEquals('I', english.cased('i'))
    }

    @Test fun theCircumflexesAndTheOtherIAreHeld() {
        // The circumflexes Turkish still writes (kâr, millî, mahkûm) come right after the letter itself.
        assertEquals(listOf("a", "â"), LetterFeedback.options('a', "tr").take(2))
        assertEquals(listOf("u", "û"), LetterFeedback.options('u', "tr").take(2))
        assertEquals(listOf("i", "î", "ı"), LetterFeedback.options('i', "tr").take(3))
        assertEquals(listOf("ı", "i", "î"), LetterFeedback.options('ı', "tr").take(3))
        // Held under shift, each i keeps its own capital: the ı key's is I, and its second option is İ.
        assertEquals(listOf("I", "İ", "Î"), LetterFeedback.options('I', "tr").take(3))
        assertEquals(listOf("İ", "Î", "I"), LetterFeedback.options('İ', "tr").take(3))
        assertEquals(listOf("A", "Â"), LetterFeedback.options('A', "tr").take(2))
        // Turkish's own letters have keys, so they hold nothing.
        for (c in "ğüşöçĞÜŞÖÇ") assertEquals(emptyList<String>(), LetterFeedback.options(c, "tr"))
        // Row 1's digit stays first under the finger, on the shifted ı key too.
        assertEquals(listOf("8", "ı", "i"), LetterFeedback.holds('ı', "tr", '8').take(3))
        assertEquals(listOf("8", "I", "İ"), LetterFeedback.holds('I', "tr", '8').take(3))
        // With Labs › Keyboard › Symbols on letter keys and the number row, ı holds the symbol QWERTY's i has there.
        assertEquals(">", LetterFeedback.holds('ı', "tr", digit = null, symbolsOnLetters = true, topRow = true).first())
        assertEquals(">", LetterFeedback.holds('I', "tr", digit = null, symbolsOnLetters = true, topRow = true).first())
    }
}
