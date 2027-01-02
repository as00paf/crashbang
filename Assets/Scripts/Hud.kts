// The race HUD: time, gate, position, snowballs, the countdown and short messages; the results panel `resultsDelay`
// seconds after the player's finish (time, position, gate penalties, medal, a mountain unlocked), with Race again
// (focused) and Title screen. They are on a modal canvas of their own, `ResultsCanvas`, so the left stick moves the highlight too
// (CB-29); this canvas, the HUD, is not modal: there the stick steers. In doubles (ctx.saves.data["mode"] == "doubles") it shows the players' roles and warns
// when a player's gamepad is unplugged.
// Last One Standing (mode "standing"): how far down the slope (and how far behind the avalanche is) instead of gates, racers still in play instead of the position, the
// results show how long the player lasted.
// Online (CB-6): the player's GT is their crew's; the results panel stays hidden, NetRace.kts shows the standings instead.
// Time Trial: no position; the ghost's best time is shown at the start, "New best: ghost saved" after the finish.
// race.message is a string key, or Map key/args.
// Off the GT (CB-10): once the player is up in the snow, a hint to run to a GT stays until they sit on one.
// Events in: gt.on_foot, gt.seated, ghost.info, ghost.saved, race.hud, race.countdown, race.message, race.racer_finished, race.finished, snowball.ammo,
//   progress.updated, ui.clicked. Events out: music.leave (seconds), results.shown (the online board beside the panel shows with it, CB-4).
// @param player: String = Player
// @param messageSeconds: Float = 2.0
// @param resultsDelay: Float = 3.0
// @param titleScene: String = Title

var goTo = ""                         // the scene to open once the music is out; "again": this one
var goIn = 0f
var countdownHide = 0f
var messageHide = 0f
var resultsIn = -1f
var offFor = -1f                      // seconds since the player fell off, -1 on a GT

var doubles = false
var standing = false
var padLost = -1
var outLeft = -1                      // Last One Standing: whole seconds left to get on a GT, -1 on one
val medalColors = mapOf(
    "gold" to Vector4f(1f, 0.78f, 0.17f, 1f),
    "silver" to Vector4f(0.75f, 0.8f, 0.85f, 1f),
    "bronze" to Vector4f(0.85f, 0.55f, 0.3f, 1f),
    "none" to Vector4f(1f, 1f, 1f, 0.7f))

val runHints = listOf("hud.run", "hud.run_standing")
fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)

// Survival.kts sets the mode too (a scene run on its own never went through the Title), so look again when it matters.
fun syncMode(ctx: ScriptContext) {
    val match = if (ctx.net.isOnline) ctx.net.shared["match"] as? Map<*, *> else null
    if (standing || (if (match != null) match["mode"] == "trial" else ctx.saves.data["mode"] != "standing")) return
    standing = true
    text(ctx, "PositionText")?.key = "hud.alive"
    text(ctx, "GateText")?.key = "hud.slope"
}

fun showResults(ctx: ScriptContext) {
    if (ctx.net.isOnline) {
        text(ctx, "CountdownText")?.visible = false
        text(ctx, "MessageText")?.visible = false
        ctx.events.emit("results.shown", ctx.saves.data["result"])
        return
    }
    val r = ctx.saves.data["result"] as? Map<*, *>
    fun v(key: String) = r?.get(key)?.toString() ?: "-"
    text(ctx, "ResultTime")?.let { it.key = if (standing) "results.lasted" else "results.time"; it.args = listOf(v("time")) }
    text(ctx, "ResultPosition")?.args = listOf(v("position"), v("racers"))
    val seconds = (r?.get("penaltySeconds") as? Number)?.let { Math.round(it.toFloat()).toString() } ?: "0"
    text(ctx, "ResultPenalties")?.args = listOf(v("penalties"), seconds)
    val medal = r?.get("medal")?.toString() ?: "none"
    if (standing) text(ctx, "ResultsTitle")?.key = "results.${v("outcome")}"
    if (standing) text(ctx, "ResultPenalties")?.let { it.key = "results.distance"; it.args = listOf(v("distance")) }
    text(ctx, "ResultMedal")?.visible = !standing
    text(ctx, "ResultMedal")?.let {
        it.key = "results.medal_$medal"
        it.color = medalColors[medal] ?: medalColors.getValue("none")
    }
    text(ctx, "CountdownText")?.visible = false
    text(ctx, "MessageText")?.visible = false
    ui(ctx, "ResultsCanvas")?.visible = true
    ui(ctx, "ResultsPanel")?.visible = true
    ui(ctx, "RetryButton")?.focus()
    ctx.events.emit("results.shown", r)
    ctx.log.info("Hud: results ${v("time")} position ${v("position")} of ${v("racers")}, medal $medal")
}

fun go(ctx: ScriptContext, scene: String) {
    if (goTo.isNotEmpty()) return
    if (ctx.game.paused) { ctx.scene.load(scene); return }        // from the pause menu: no onUpdate counts down; the engine fades the song out
    goTo = scene
    goIn = 0.4f
    if (scene != "again") ctx.events.emit("music.leave", goIn)           // the same race: its song goes on
}
fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

// This player's GT: online the one of their crew (NetRace.kts).
fun myName(ctx: ScriptContext): String {
    val crews = if (ctx.net.isOnline) (ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*> else null
    val i = crews?.indexOfFirst { c -> (c as List<*>).any { (it as? Number)?.toInt() == ctx.net.localPlayer.id } } ?: -1
    return if (i >= 0) "Net_${i + 1}" else ctx.properties["player"] ?: "Player"
}

fun show(ctx: ScriptContext, name: String, key: String, args: List<String>) {
    val t = text(ctx, name) ?: return
    t.key = key
    t.args = args
    t.visible = true
}

// Online duos: this player's job on their GT: "pilot", "gunner", or "" when they ride alone.
var role = ""
fun showRole(ctx: ScriptContext) {
    if (!ctx.net.isOnline) return
    val crews = ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>)?.map { c -> (c as List<*>).map { (it as Number).toInt() } }
    val here = crews?.firstOrNull { ctx.net.localPlayer.id in it }?.filter { ctx.net.player(it) != null } ?: return
    val now = if (here.size < 2) "" else if (here[0] == ctx.net.localPlayer.id) "pilot" else "gunner"
    if (now == role) return
    if (now.isEmpty()) show(ctx, "MessageText", "hud.duo_alone", listOf())
    messageHide = 4f
    role = now
    text(ctx, "RolesText")?.let { it.visible = now.isNotEmpty(); if (now.isNotEmpty()) it.key = "hud.role_$now" }
}

onCreate { ctx ->
    val player = myName(ctx)
    val mode = ctx.saves.data["mode"]
    doubles = !ctx.net.isOnline && (mode == "doubles" || (mode == "standing" && ctx.saves.data["duo"] == true))
    syncMode(ctx)
    ui(ctx, "RolesText")?.visible = doubles
    ui(ctx, "ResultsCanvas")?.visible = false
    ui(ctx, "ResultsPanel")?.visible = false
    text(ctx, "ResultUnlock")?.visible = false
    text(ctx, "CountdownText")?.visible = false
    text(ctx, "MessageText")?.visible = false
    show(ctx, "SnowballText", "hud.snowballs", listOf("3"))
    show(ctx, "TimeText", "hud.time", listOf("0:00.00"))
    val trial = ctx.saves.data["mode"] == "timetrial" && !ctx.net.isOnline
    if (trial) ui(ctx, "PositionText")?.visible = false
    ctx.events.on("ghost.info") { m ->
        val map = m as? Map<*, *> ?: return@on
        val best = (map["bestMs"] as? Number)?.toLong() ?: -1L
        if (map["has"] == true && best >= 0) {
            val cs = best / 10
            show(ctx, "MessageText", "hud.ghost", listOf("%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)))
        } else show(ctx, "MessageText", "hud.no_ghost", listOf())
        messageHide = 4f
    }
    ctx.events.on("ghost.saved") { _ ->
        text(ctx, "ResultUnlock")?.let { it.key = "results.ghost_saved"; it.visible = true }
    }
    ctx.events.on("race.hud") { m ->
        syncMode(ctx)
        val map = m as? Map<*, *> ?: return@on
        text(ctx, "TimeText")?.args = listOf(map["time"].toString())
        val gates = (map["gates"] as Number).toInt()
        val gate = if (standing) (map["gate"] as Number).toInt() else minOf((map["gate"] as Number).toInt() + 1, gates)
        outLeft = (map["left"] as? Number)?.toInt() ?: -1
        if (standing) text(ctx, "GateText")?.key = if (gates < 0) "hud.slope" else "hud.slope_avalanche"
        text(ctx, "GateText")?.args = if (standing) listOf(gate.toString(), maxOf(gates, 0).toString()) else listOf(gate.toString(), gates.toString())
        if (!trial) text(ctx, "PositionText")?.args = listOf(map["position"].toString(), map["racers"].toString())
    }
    ctx.events.on("gt.on_foot") { m -> if (offFor < 0f && (m as? Map<*, *>)?.get("racer") == player) offFor = 0f }
    ctx.events.on("gt.seated") { m ->
        if ((m as? Map<*, *>)?.get("racer") != player) return@on
        offFor = -1f
        if (text(ctx, "MessageText")?.key in runHints) { text(ctx, "MessageText")?.visible = false; messageHide = 0f }
    }
    ctx.events.on("race.racer_finished") { r -> if (r == player) offFor = -1f }
    ctx.events.on("snowball.ammo") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["racer"] == player) text(ctx, "SnowballText")?.args = listOf(map["count"].toString())
    }
    ctx.events.on("race.countdown") { n ->
        val count = (n as Number).toInt()
        if (count > 0) show(ctx, "CountdownText", "hud.countdown", listOf(count.toString()))
        else show(ctx, "CountdownText", "hud.go", listOf())
        countdownHide = 1f
    }
    ctx.events.on("race.message") { key ->
        val map = key as? Map<*, *>                  // a key, or Map key/args
        val args = (map?.get("args") as? List<*>)?.map { it.toString() } ?: listOf()
        // Why the player fell says more than that they fell.
        if (key == "hud.knocked_off" && messageHide > 0f && text(ctx, "MessageText")?.key in listOf("hud.stolen", "hud.taken", "hud.tackled", "hud.tackle_both", "hud.tackle_miss")) return@on
        // The seconds left to get on a GT come before anything but the end.
        if (standing && offFor > 1.5f && key != "hud.out") return@on
        show(ctx, "MessageText", (map?.get("key") ?: key).toString(), args)
        messageHide = prop(ctx, "messageSeconds", 2f)
    }
    ctx.events.on("race.racer_finished") { r ->
        if (r != player || standing) return@on
        show(ctx, "CountdownText", "results.title", listOf())
        countdownHide = 0f
    }
    ctx.events.on("race.finished") { m ->
        syncMode(ctx)
        val map = m as? Map<*, *> ?: return@on
        ctx.saves.data["result"] = HashMap(map.mapKeys { it.key.toString() })
        val banner = if (standing) "results.${map["outcome"]}" else "results.title"
        show(ctx, "CountdownText", banner, listOf())
        show(ctx, "MessageText", if (standing) "results.lasted" else "results.time", listOf(map["time"].toString()))
        text(ctx, "TimeText")?.args = listOf(map["time"].toString())
        if (!standing && !trial) text(ctx, "PositionText")?.args = listOf(map["position"].toString(), map["racers"].toString())
        countdownHide = 0f
        messageHide = 0f
        resultsIn = prop(ctx, "resultsDelay", 3f)
    }
    ctx.events.on("progress.updated") { m ->
        val map = m as? Map<*, *> ?: return@on
        val id = map["unlocked"]?.toString() ?: ""
        val t = text(ctx, "ResultUnlock") ?: return@on
        if (id.isNotEmpty()) {
            t.key = "results.unlocked"
            t.args = listOf("@mountain.$id")
            t.visible = true
        } else if (map["best"] == true) {
            t.key = "results.best"
            t.visible = true
        }
    }
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "RetryButton" -> go(ctx, "again")
            "MenuButton", "PauseTitleButton" -> if (!ctx.net.isOnline) go(ctx, ctx.properties["titleScene"] ?: "Title")
        }
    }
}

onUpdate { ctx, dt ->
    if (goTo.isNotEmpty()) {
        goIn -= dt
        if (goIn <= 0f) { if (goTo == "again") ctx.scene.restart() else ctx.scene.load(goTo) }
    }
    showRole(ctx)
    if (countdownHide > 0f) {
        countdownHide -= dt
        if (countdownHide <= 0f) text(ctx, "CountdownText")?.visible = false
    }
    if (messageHide > 0f) {
        messageHide -= dt
        if (messageHide <= 0f) text(ctx, "MessageText")?.visible = false
    }
    if (offFor >= 0f && resultsIn < 0f) {
        offFor += dt
        val told = text(ctx, "MessageText")
        // After what threw them off was read.
        if (offFor > 1.5f && (messageHide <= 0f || told?.key == "hud.knocked_off") && !(told?.visible == true && told.key in runHints)) {
            show(ctx, "MessageText", if (standing) "hud.run_standing" else "hud.run", if (standing) listOf(maxOf(outLeft, 0).toString()) else listOf())
            messageHide = 0f
        }
        // The seconds left count down in the hint.
        if (standing && told?.visible == true && told.key == "hud.run_standing" && outLeft >= 0) told.args = listOf(outLeft.toString())
    }
    if (resultsIn > 0f) {
        resultsIn -= dt
        if (resultsIn <= 0f) showResults(ctx)
    }
    // Doubles: a player whose gamepad is unplugged gets a warning until it is back (their input is neutral).
    if (doubles) {
        val lost = (0..1).firstOrNull { !ctx.input.player(it).isConnected } ?: -1
        if (lost != padLost) {
            padLost = lost
            if (lost >= 0) show(ctx, "MessageText", "hud.pad_lost", listOf((lost + 1).toString()))
            else text(ctx, "MessageText")?.visible = false
            messageHide = if (lost >= 0) 0f else messageHide
        }
    }
}
