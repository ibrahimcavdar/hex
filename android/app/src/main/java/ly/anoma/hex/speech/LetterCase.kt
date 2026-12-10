package ly.anoma.hex.speech

import java.util.Locale

/** Letter case for a language: Turkish's own for "tr", else the root locale's. Turkish has two i's, each with its
 * own capital (i and İ, ı and I), where root rules capitalize i as I, lowercase I as i and İ as i plus U+0307. */
internal object LetterCase {
    private val turkishLocale: Locale = Locale.forLanguageTag("tr")

    fun turkish(language: String?) =
        language?.substringBefore('-')?.substringBefore('_')?.lowercase(Locale.ROOT) == "tr"

    /** The locale whole words are cased in. */
    fun locale(language: String?): Locale = if (turkish(language)) turkishLocale else Locale.ROOT

    /** [c]'s capital: Turkish i takes İ (ı already takes I). */
    fun upper(c: Char, language: String?): Char = if (c == 'i' && turkish(language)) 'İ' else c.uppercaseChar()

    /** [c]'s small letter: Turkish I takes ı (İ already takes i). */
    fun lower(c: Char, language: String?): Char = if (c == 'I' && turkish(language)) 'ı' else c.lowercaseChar()

    fun upper(s: String, language: String?): String = s.uppercase(locale(language))

    fun lower(s: String, language: String?): String = s.lowercase(locale(language))

    /** [s] with its first letter a capital: "istanbul" is "İstanbul" in Turkish, "Istanbul" elsewhere. */
    fun capitalized(s: String, language: String?): String = s.replaceFirstChar { it.uppercase(locale(language)) }

    /** Whether [a] and [b] are the same letters whatever their case. Kotlin's ignoreCase calls ı, i, I and İ one
     * letter, so Turkish compares its own lowercase: "sınır" and "sinir" are two words. */
    fun same(a: String, b: String, language: String?): Boolean =
        if (turkish(language)) lower(a, language) == lower(b, language) else a.equals(b, ignoreCase = true)

    /** Whether [s] starts with [prefix] whatever their case. */
    fun startsWith(s: String, prefix: String, language: String?): Boolean =
        if (turkish(language)) lower(s, language).startsWith(lower(prefix, language)) else s.startsWith(prefix, ignoreCase = true)
}
