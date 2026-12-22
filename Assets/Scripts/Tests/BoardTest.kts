// TEST BoardTitle: Title > Leaderboards (Test_Board: a copy of Title whose Leaderboard.kts has source = fake, never the
// live service) shows Bluebird Bowl's top 10, best first, labelled Local; Next (>) shows Greyrock Gulch.
// Input: board-title.jsonl (down x2 to Leaderboards, confirm; confirm again on the focused Next button).

val loaded = ArrayList<String>()
var checked = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)

onCreate { ctx ->
    ctx.events.on("board.loaded") { m ->
        val map = m as? Map<*, *> ?: return@on
        val board = map["board"].toString()
        loaded.add(board)
        val rows = (1..10).mapNotNull { text(ctx, "BoardRow$it") }.filter { it.visible }
        val first = rows.firstOrNull()?.args ?: listOf()
        val panel = ctx.scene.find("BoardPanel")?.getComponent(ScriptUiElement::class)
        val ok = panel?.visible == true && rows.size == 10 && first.getOrNull(0) == "1" &&
            first.getOrNull(1) == "Ada" && first.getOrNull(2) == "0:41.25" &&
            text(ctx, "BoardSource")?.key == "board.local" && map["online"] == false
        if (ok) ctx.log.info("TEST BoardTitle: PASS $board shown, 10 rows, first $first")
        else ctx.log.error("TEST BoardTitle: FAIL $board panel ${panel?.visible}, ${rows.size} rows, first $first, source ${text(ctx, "BoardSource")?.key}")
    }
}

onUpdate { ctx, _ ->
    if (!checked && loaded.isNotEmpty() && ctx.time.elapsed > 5f) {
        checked = true
        val mountain = text(ctx, "BoardMountain")?.args?.firstOrNull()
        if (loaded == listOf("bluebird.time", "greyrock.time") && mountain == "@mountain.greyrock")
            ctx.log.info("TEST BoardTitle: PASS next mountain: $mountain")
        else ctx.log.error("TEST BoardTitle: FAIL boards loaded $loaded, shown $mountain")
    }
}
