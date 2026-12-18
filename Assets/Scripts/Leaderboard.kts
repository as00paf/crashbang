// A mountain's online top 10 (CB-4): rank, player name and time, "Online" or "Local" (the engine's local board answers
// when the Skate online service does not), the player's own row in yellow.
// Lives on a board panel (`BoardPanel` in Title, `BoardPanel` beside the results panel in each race scene) whose
// texts are BoardMountain, BoardSource, BoardStatus, BoardEmpty and BoardRow1..10.
// - Race scene (`mountain` set): on race.finished it submits the player's total time (ms, penalties included) to
//   `<mountain>.time`, then loads the top 10; the panel shows with the results (results.shown from Hud.kts).
//   Not in the tutorial (no Leaderboard entity in BunnyHill).
// - Title (`mountain` empty): board.open shows the first mountain; PrevBoardButton / NextBoardButton cycle the five
//   mountains; NameInput (Enter) sets the player's name on the boards (ctx.leaderboards.setName).
// `source = fake` answers from an in-memory board in this script instead of ctx.leaderboards: for the game tests,
// which must never reach the live service.
// Events in: race.finished, results.shown, board.open, ui.clicked, ui.text_submitted.
// Events out: board.loaded (Map board/online/count/rank), board.submitted (Map board/ok/online/rank/improved),
//   board.named (Boolean).
// @param mountain: String =
// @param count: Int = 10
// @param source: String = service

val mountains = listOf("bluebird", "greyrock", "yellowpine", "frostbite", "crashbang")
val mountainNames = mapOf("bluebird" to "Bluebird Bowl", "greyrock" to "Greyrock Gulch",
    "yellowpine" to "Yellowpine Pass", "frostbite" to "Frostbite Falls", "crashbang" to "Mount CrashBang")
val modes = mapOf("solo" to 0, "timetrial" to 1, "doubles" to 2)
val me = Vector4f(1f, 0.78f, 0.17f, 1f)
val others = Vector4f(1f, 1f, 1f, 1f)
var shown = 0          // Title: index of the mountain shown
var request = 0        // drops the answer of a board the player already left

// The test double: one board per mountain, seeded with rivals; the player's best is kept like the service does.
class Row(val name: String, val score: Int, val isMe: Boolean)
val fake = HashMap<String, ArrayList<Row>>()
var fakeName = "Player"
fun fakeBoard(board: String) = fake.getOrPut(board) {
    arrayListOf(Row("Ada", 41250, false), Row("Bjorn", 44800, false), Row("Chloe", 47020, false),
        Row("Dmitri", 52990, false), Row("Emi", 55310, false), Row("Farid", 58000, false),
        Row("Gus", 61440, false), Row("Hana", 66000, false), Row("Ivo", 71230, false), Row("Jun", 80500, false),
        Row("Kai", 95000, false))
}

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun fakeMode(ctx: ScriptContext) = ctx.properties["source"] == "fake"
fun count(ctx: ScriptContext) = ctx.properties["count"]?.toIntOrNull() ?: 10

fun formatTime(ms: Int): String {
    val cs = ms / 10
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

fun status(ctx: ScriptContext, key: String, args: List<String> = listOf()) {
    text(ctx, "BoardStatus")?.let { it.key = key; it.args = args; it.visible = true }
}

// Fills the rows, best first.
fun fill(ctx: ScriptContext, board: String, online: Boolean, rows: List<Row>) {
    text(ctx, "BoardSource")?.key = if (online) "board.online" else "board.local"
    val n = count(ctx)
    for (i in 1..10) {
        val t = text(ctx, "BoardRow$i") ?: continue
        val r = if (i <= n) rows.getOrNull(i - 1) else null
        t.visible = r != null
        if (r != null) {
            t.args = listOf(i.toString(), r.name, formatTime(r.score))
            t.color = if (r.isMe) me else others
        }
    }
    text(ctx, "BoardEmpty")?.visible = rows.isEmpty()
    val rank = rows.indexOfFirst { it.isMe } + 1
    ctx.log.info("Leaderboard: $board ${if (online) "online" else "local"}, ${rows.size} rows" +
        (if (rank > 0) ", me #$rank" else "") + rows.take(3).joinToString("") { " | ${it.name} ${formatTime(it.score)}" })
    ctx.events.emit("board.loaded", mapOf("board" to board, "online" to online, "count" to rows.size, "rank" to rank))
}

fun load(ctx: ScriptContext, mountain: String) {
    val board = "$mountain.time"
    val id = ++request
    text(ctx, "BoardMountain")?.args = listOf(mountainNames[mountain] ?: mountain)
    text(ctx, "BoardSource")?.key = "board.loading"
    text(ctx, "BoardEmpty")?.visible = false
    for (i in 1..10) text(ctx, "BoardRow$i")?.visible = false
    ctx.log.info("Leaderboard: loading $board (${if (fakeMode(ctx)) "fake" else "service"})")
    if (fakeMode(ctx)) {
        fill(ctx, board, false, fakeBoard(board).sortedBy { it.score }.take(count(ctx)))
        return
    }
    ctx.leaderboards.top(board, count(ctx)) { page ->
        if (id != request) return@top
        fill(ctx, board, page.online, page.entries.map { Row(it.name, it.score, it.isMe) })
    }
}

fun submitted(ctx: ScriptContext, board: String, ok: Boolean, online: Boolean, rank: Int, improved: Boolean) {
    when {
        !ok -> status(ctx, "board.refused")
        !online -> status(ctx, "board.saved_local")
        improved -> status(ctx, "board.rank_best", listOf(rank.toString()))
        else -> status(ctx, "board.rank", listOf(rank.toString()))
    }
    ctx.log.info("Leaderboard: submitted to $board: ok $ok, online $online, rank $rank, improved $improved")
    ctx.events.emit("board.submitted", mapOf("board" to board, "ok" to ok, "online" to online, "rank" to rank,
        "improved" to improved))
}

fun submit(ctx: ScriptContext, mountain: String, timeMs: Int, details: List<Int>) {
    val board = "$mountain.time"
    status(ctx, "board.sending")
    if (fakeMode(ctx)) {
        val rows = fakeBoard(board)
        val old = rows.firstOrNull { it.isMe }
        val improved = old == null || timeMs < old.score
        if (improved) {
            rows.remove(old)
            rows.add(Row(fakeName, timeMs, true))
        }
        val rank = rows.sortedBy { it.score }.indexOfFirst { it.isMe } + 1
        submitted(ctx, board, true, false, rank, improved)
        load(ctx, mountain)
        return
    }
    ctx.leaderboards.submit(board, timeMs, details) { r ->
        submitted(ctx, board, r.ok, r.online, r.rank, r.improved)
        load(ctx, mountain)
    }
}

fun showName(ctx: ScriptContext) {
    val name = if (fakeMode(ctx)) fakeName else ctx.leaderboards.name
    ctx.scene.find("NameInput")?.getComponent(ScriptUiTextInput::class)?.text = name
}

onCreate { ctx ->
    val mountain = ctx.properties["mountain"] ?: ""
    text(ctx, "BoardStatus")?.visible = false
    if (mountain.isNotEmpty()) {
        ui(ctx, "BoardPanel")?.visible = false
        text(ctx, "BoardMountain")?.args = listOf(mountainNames[mountain] ?: mountain)
        ctx.events.on("race.finished") { m ->
            val map = m as? Map<*, *> ?: return@on
            val ms = (map["timeMs"] as? Number)?.toInt() ?: return@on
            val missed = (map["penalties"] as? Number)?.toInt() ?: 0
            val mode = modes[ctx.saves.data["mode"]?.toString() ?: "solo"] ?: 0
            submit(ctx, mountain, ms, listOf(missed, mode))
        }
        ctx.events.on("results.shown") { _ -> ui(ctx, "BoardPanel")?.visible = true }
        return@onCreate
    }
    // Title: browse the five boards.
    showName(ctx)
    ctx.events.on("board.open") { _ ->
        text(ctx, "BoardStatus")?.visible = false
        showName(ctx)
        load(ctx, mountains[shown])
    }
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "PrevBoardButton" -> { shown = (shown + mountains.size - 1) % mountains.size; load(ctx, mountains[shown]) }
            "NextBoardButton" -> { shown = (shown + 1) % mountains.size; load(ctx, mountains[shown]) }
        }
    }
    ctx.events.on("ui.text_submitted") { e ->
        val name = (e as? ScriptUiTextSubmit)?.text?.trim() ?: return@on
        if (name.isEmpty()) return@on
        if (fakeMode(ctx)) {
            val ok = name.length in 3..16
            if (ok) fakeName = name
            status(ctx, if (ok) "board.name_saved" else "board.name_refused")
            ctx.events.emit("board.named", ok)
            return@on
        }
        ctx.leaderboards.setName(name) { ok ->
            status(ctx, if (ok) "board.name_saved" else "board.name_refused")
            if (ok) load(ctx, mountains[shown])
            else showName(ctx)
            ctx.log.info("Leaderboard: name '$name' ${if (ok) "saved" else "refused"}")
            ctx.events.emit("board.named", ok)
        }
    }
}
