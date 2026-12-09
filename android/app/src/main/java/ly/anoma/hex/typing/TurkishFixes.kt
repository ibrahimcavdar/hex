package ly.anoma.hex.typing

/** Turkish misspellings so common that the taps alone can't tell which word was meant ("yanlız" is one slip from
 * "yanlış" and from "yalnız"; people mean "yalnız"), and words Turkish writes apart that people run together
 * ("birşey", "herşey", "yada"). Space puts the fix in, as English's fixed typos are; each key is a line of
 * benchmark/typing/tr-misspellings.txt, so none is a word of the model. Written for Hex. */
internal val turkishFixes: Map<String, String> = mapOf(
    "herkez" to "herkes", "herkeze" to "herkese", "herkezi" to "herkesi", "herkezin" to "herkesin",
    "herkezle" to "herkesle", "herkezden" to "herkesten",
    "yanlız" to "yalnız", "yanlızca" to "yalnızca", "yanlızlık" to "yalnızlık", "yanlızım" to "yalnızım",
    "yalnış" to "yanlış", "yalnışlık" to "yanlışlık",
    "birşey" to "bir şey", "birşeyi" to "bir şeyi", "birşeye" to "bir şeye", "birşeyin" to "bir şeyin",
    "birşeyde" to "bir şeyde", "birşeyden" to "bir şeyden", "birşeyler" to "bir şeyler",
    "herşey" to "her şey", "herşeyi" to "her şeyi", "herşeye" to "her şeye", "herşeyin" to "her şeyin",
    "herşeyde" to "her şeyde", "herşeyden" to "her şeyden",
    "hiçbirşey" to "hiçbir şey", "hiçbirzaman" to "hiçbir zaman", "hiçkimse" to "hiç kimse",
    "şuan" to "şu an", "şuanda" to "şu anda", "şuanki" to "şu anki",
    "birgün" to "bir gün", "hergün" to "her gün", "herzaman" to "her zaman", "hertürlü" to "her türlü",
    "tabiki" to "tabii ki", "yada" to "ya da", "yinede" to "yine de", "pekçok" to "pek çok", "birdaha" to "bir daha",
    "birsürü" to "bir sürü", "birarada" to "bir arada", "biraraya" to "bir araya",
    "ozaman" to "o zaman", "okadar" to "o kadar", "bukadar" to "bu kadar", "nekadar" to "ne kadar",
    "değilmi" to "değil mi", "malesef" to "maalesef",
    "orjinal" to "orijinal", "orjinali" to "orijinali", "süpriz" to "sürpriz", "süprizi" to "sürprizi",
    "ünvan" to "unvan", "ünvanı" to "unvanı", "mahçup" to "mahcup", "eşşek" to "eşek", "klavuz" to "kılavuz",
    "klavuzu" to "kılavuzu", "sarmısak" to "sarımsak", "şöför" to "şoför", "şöförü" to "şoförü",
    "mütevazi" to "mütevazı", "entellektüel" to "entelektüel", "döküman" to "doküman", "dökümanı" to "dokümanı",
    "dökümanlar" to "dokümanlar", "insiyatif" to "inisiyatif", "egzos" to "egzoz", "traş" to "tıraş",
    "antreman" to "antrenman", "antremanı" to "antrenmanı", "aferim" to "aferin", "pantalon" to "pantolon",
    "sandöviç" to "sandviç", "şarz" to "şarj", "tenefüs" to "teneffüs", "ukela" to "ukala", "zerafet" to "zarafet",
    "labaratuvar" to "laboratuvar", "labaratuar" to "laboratuvar", "laboratuar" to "laboratuvar",
    "kareografi" to "koreografi", "proğram" to "program", "klüp" to "kulüp", "klübü" to "kulübü",
    "tastik" to "tasdik", "çünki" to "çünkü", "müdahele" to "müdahale", "müdahelesi" to "müdahalesi",
    "müsade" to "müsaade", "taktirde" to "takdirde", "yanısıra" to "yanı sıra",
    "hoşgeldin" to "hoş geldin", "hoşgeldiniz" to "hoş geldiniz", "hoşbulduk" to "hoş bulduk",
    "hoşçakal" to "hoşça kal", "hoşçakalın" to "hoşça kalın",
    "farketmez" to "fark etmez", "farkettim" to "fark ettim", "farketti" to "fark etti", "farketmek" to "fark etmek",
    "terketti" to "terk etti", "terketmek" to "terk etmek", "yoketmek" to "yok etmek", "yoketti" to "yok etti",
    "bağzı" to "bazı", "kavonoz" to "kavanoz", "espiri" to "espri", "espirili" to "esprili", "sezeryan" to "sezaryen",
    "sohpet" to "sohbet", "maydonoz" to "maydanoz", "kolanya" to "kolonya", "pastahane" to "pastane",
    "profösör" to "profesör", "muhattap" to "muhatap",
)
