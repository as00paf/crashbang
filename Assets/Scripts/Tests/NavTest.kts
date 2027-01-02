// TEST Nav (CB-29): every move of the highlight in a menu, whatever moved it:
//   TEST Nav: PASS <button> > <button>        also: page <page> (Title.kts), typed <text> (the on-screen keyboard)
// TEST PauseSounds (CB-17): PASS <kind>, for every blip Sounds.kts plays while the game is paused.
// The scenarios nav-*-stick press the left stick and nav-*-dpad the D-pad, and list the same moves (Tools/nav_scenarios.py writes them).
// On Test_Menus (a copy of Bluebird) it also opens what a race ends with, without riding there: with `finish` above 0 the race is over
// after that many seconds. Online the host first makes a match of everyone and loads the scene again, as the lobby does.
// Events in: ui.focus_changed, ui.text_submitted, title.page, sound.played. Events out: race.finished.
// @param finish: Float = 0.0

var t = 0f
var over = false
var matched = false

fun name(e: ScriptEntity?) = e?.name ?: "-"

onCreate { ctx ->
    ctx.events.on("ui.focus_changed") { e ->
        val move = e as ScriptUiFocusChange
        ctx.log.info("TEST Nav: PASS ${name(move.from)} > ${name(move.to)}")
    }
    ctx.events.on("ui.text_submitted") { e -> ctx.log.info("TEST Nav: PASS typed ${(e as ScriptUiTextSubmit).text}") }
    ctx.events.on("sound.played") { m -> if (ctx.game.paused) ctx.log.info("TEST PauseSounds: PASS ${(m as Map<*, *>)["kind"]}") }
    ctx.events.on("title.page") { m -> ctx.log.info("TEST Nav: PASS page ${(m as? Map<*, *>)?.get("page")}") }
}

onUpdate { ctx, dt ->
    val finish = ctx.properties["finish"]?.toFloatOrNull() ?: 0f
    if (finish <= 0f || over) return@onUpdate
    t += dt
    if (ctx.net.isOnline && ctx.net.shared["match"] == null) {
        if (ctx.net.isHost && !matched && ctx.net.players.size > 1 && t > 1f) {
            matched = true
            ctx.net.shared["match"] = mapOf("mode" to "trial", "mountain" to "bluebird", "crews" to ctx.net.players.map { listOf(it.id) }, "seed" to 1)
            ctx.net.loadScene("Test_Menus")
        }
        return@onUpdate
    }
    if (t < finish) return@onUpdate
    over = true
    ctx.events.emit("race.finished", mapOf("time" to "0:31.00", "timeMs" to 31000, "position" to 1, "racers" to 6, "medal" to "none",
        "penalties" to 0, "penaltySeconds" to 0f))
}
