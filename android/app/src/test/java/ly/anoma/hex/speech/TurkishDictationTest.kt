package ly.anoma.hex.speech

import ly.anoma.hex.typing.LetterCase
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Türkçe as a dictation language: Whisper's "tr", written in Turkish's case, which has two i's (i and İ, ı and I). */
class TurkishDictationTest {
    private fun format(text: String, style: Style, lowercase: Boolean = false) = SpokenText.format(text,
        SpeechOptions(style, DictationLanguage.Turkish, clean = true, translate = false, lowercase = lowercase,
            formatLists = true, spokenPunctuation = true))

    @Test fun turkishIsADictationLanguage() {
        assertEquals(DictationLanguage.Turkish, DictationLanguage.matching("tr"))
        assertEquals("Türkçe", DictationLanguage.Turkish.label)
        // A Turkish phone used to fall back to English, and Whisper told "en" translates.
        assertEquals(DictationLanguage.Turkish, DictationLanguage.automatic(null, listOf("tr", "en")))
        assertEquals(DictationLanguage.Turkish, DictationLanguage.automatic(null, listOf("tr")))
        // No layout of its own yet: English's word list only stands in for the keys, and swipes say so.
        assertNull(DictationLanguage.Turkish.layout)
        assertNull(typingLayout(null, DictationLanguage.Turkish))
        assertEquals("Türkçe", swipeUnreadableIn(null, DictationLanguage.Turkish))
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
        // Every other language cases as it always did.
        assertEquals('I', LetterCase.upper('i', "en"))
        assertEquals('i', LetterCase.lower('I', null))
        assertEquals("Istanbul", LetterCase.capitalized("istanbul", "en"))
        assertEquals("STRASSE", LetterCase.upper("straße", "de"))
        assertTrue(LetterCase.same("Sinir", "SINIR", "en"))
    }

    @Test fun dictationCasesTurkishAsTurkishDoes() {
        assertEquals("İstanbul'a yarın gidiyorum.", format("istanbul'a yarın gidiyorum", Style.Polished))
        assertEquals("Işıklar söndü. İyi geceler.", format("ışıklar söndü. iyi geceler", Style.Polished))
        assertEquals("iyi akşamlar", format("İyi akşamlar.", Style.Casual))
        assertEquals("ışıkları kapat", format("Işıkları kapat.", Style.Casual))
        assertEquals("- İlk iş\n- Işıkları kapat", format("bullet point ilk iş bullet point ışıkları kapat", Style.Notes))
        // Settings › Dictation › Lowercase: the root rules would write "i̇nsan", an i and a combining dot.
        assertEquals("ışık ve insan", format("IŞIK VE İNSAN", Style.Verbatim, lowercase = true))
        assertEquals("Yarın sabah dokuzda toplantımız var", format("Yarın sabah dokuzda toplantımız var", Style.Verbatim))
    }

    @Test fun midSentenceACommonWordLosesWhispersCapital() {
        assertEquals("bu akşam", SpokenText.continuing("Bu akşam", "ve", "tr"))
        assertEquals("ışık söndü", SpokenText.continuingSentence("Işık söndü", { it == "ışık" }, "tr"))
        // A name keeps its capital, and a sentence's start keeps Whisper's.
        assertEquals("İstanbul güzel", SpokenText.continuing("İstanbul güzel", "ve", "tr"))
        assertEquals("Bu akşam", SpokenText.continuing("Bu akşam", "Geldim. ", "tr"))
    }

    @Test fun aLongHesitationIsTrimmedAndWordsStay() {
        assertEquals("Yarın gelirim.", format("ııı yarın gelirim", Style.Polished))
        assertEquals("Şey, yarın gelirim.", format("şey, hımm, yarın gelirim", Style.Polished))
        assertEquals("Yarın gelirim.", format("eee yarın gelirim", Style.Polished))
        // "e" and "ee" are words people say, and II is a numeral, not a hesitation.
        assertEquals("E sonra ne oldu.", format("e sonra ne oldu", Style.Polished))
        assertEquals("II. Mahmut.", format("II. Mahmut", Style.Polished))
    }
}
