package ly.anoma.hex.typing

import java.util.Locale

/** A language's upper and lower case. Turkish has two i's, each with a capital of its own: i and İ, ı and I. Every
 * other language cases as Unicode's root rules do, exactly as the calls these replace did, so only Turkish reads
 * differently: there "I" lowers to "ı" and "i" capitalises to "İ" ("istanbul" is "İstanbul", and the root rules'
 * lowercase of "İ" is "i" and a combining dot), and "sınır" and "sinir" are two words (Kotlin's ignoreCase calls
 * ı, i, I and İ one letter). */
internal object LetterCase {
    const val TURKISH = "tr"
    private val turkish = Locale.forLanguageTag(TURKISH)

    fun upper(c: Char, language: String?): Char =
        if (language == TURKISH) when (c) { 'i' -> 'İ'; 'ı' -> 'I'; else -> c.uppercaseChar() } else c.uppercaseChar()

    fun lower(c: Char, language: String?): Char =
        if (language == TURKISH) when (c) { 'I' -> 'ı'; 'İ' -> 'i'; else -> c.lowercaseChar() } else c.lowercaseChar()

    fun upper(s: String, language: String?): String =
        if (language == TURKISH) s.uppercase(turkish) else s.uppercase(Locale.ROOT)

    fun lower(s: String, language: String?): String =
        if (language == TURKISH) s.lowercase(turkish) else s.lowercase(Locale.ROOT)

    /** [s] with its first letter a capital: "istanbul" is "İstanbul" in Turkish, "Istanbul" elsewhere. */
    fun capitalized(s: String, language: String?): String =
        if (language == TURKISH) s.replaceFirstChar { upper(it, language).toString() }
        else s.replaceFirstChar { it.uppercase(Locale.ROOT) }

    /** Whether [a] and [b] are the same letters whatever their case. */
    fun same(a: String, b: String, language: String?): Boolean =
        if (language == TURKISH) lower(a, language) == lower(b, language) else a.equals(b, ignoreCase = true)

    /** Whether [s] starts with [prefix] whatever their case. */
    fun startsWith(s: String, prefix: String, language: String?): Boolean =
        if (language == TURKISH) lower(s, language).startsWith(lower(prefix, language)) else s.startsWith(prefix, ignoreCase = true)
}
