package ly.anoma.hex.typing

import java.io.File
import ly.anoma.hex.keyboard.KeyboardLetters
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Replays benchmark/typing/turkish_check.py's sentences through Turkish's typing model as the keyboard types them,
 * for that script to score. It runs only when HEX_TR_REPLAY names the input and output files ("IN:OUT"); an
 * ordinary test run skips it. Each input line is the keys typed, spaces included, then optionally a tab and one
 * "x,y" tap per key on the 402 pt plane below; without taps every key is hit on its centre. */
class TurkishReplayTest {
    private val grid = KeyGrid(buildMap {
        for ((row, letters) in KeyboardLetters.rows("tr").withIndex()) for ((i, c) in letters.withIndex())
            put(c, KeyPoint(201 + (i - (letters.length - 1) / 2.0) * 33.0, 66.5 + 56 * row))
    }, 33.0, 56.0, KeyRect(64.76, 212.0, 303.1, 257.0))

    @Test fun replay() {
        val files = System.getenv("HEX_TR_REPLAY")?.split(':')
        assumeTrue(files?.size == 2)
        val word = TypingWord(SpatialDecoder(TypingModel.file(File("src/main/assets/typing/tr.hextm"), "tr")), true)
        val out = StringBuilder()
        for (line in File(files!![0]).readLines()) {
            val parts = line.split('\t')
            val keys = parts[0]
            val taps = parts.getOrNull(1)?.split(' ')?.map { it.split(',').let { p -> KeyPoint(p[0].toDouble(), p[1].toDouble()) } }
            var before = ""
            var open = false
            fun end() {
                if (!open) return
                open = false
                val fix = word.finish(' ')
                val now = before
                before = (if (fix == null) now else now.dropLast(fix.original.length) + fix.replacement) + " "
            }
            for ((i, c) in keys.withIndex()) {
                if (c == ' ') { end(); continue }
                if (!open) { word.reset(before); open = true }
                val p = taps?.get(i) ?: grid.centres[LetterCase.lower(c, "tr")]
                when {
                    c == '\'' -> word.apostrophe("'")
                    p == null -> word.explicit(c.toString())
                    else -> word.letter(c.toString(), p.x, p.y, grid)
                }
                before += c
            }
            end()
            out.append(before.trimEnd()).append('\n')
        }
        File(files[1]).writeText(out.toString())
    }
}
