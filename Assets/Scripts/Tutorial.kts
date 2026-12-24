// Bunny Hill tutorial (CB-3): one lesson at a time, each a prompt on screen and something to do: steer through
// gate 1, tuck, brake, hop, hit the dummy GT with a snowball, kick it, tackle it (a steal), then finish. While the
// lesson needs it, the dummy rides ahead of or beside the player (gt.pace). The race (RaceManager), the results
// panel (Hud) and the unlock of Bluebird Bowl (Progress: bunny -> bluebird) work as in any race.
// Events in: race.state, race.gate, gt.hop, snowball.throw, snowball.hit, brawl.result, race.racer_finished.
// Events out: tutorial.step (Map step/index/count), gt.pace (Map racer/target/dx/dz, or target "" to stop),
//   race.message (tut.nice).
// @param player: String = Player
// @param dummy: String = Racer_1
// @param holdSeconds: Float = 1.0

val steps = listOf("steer", "tuck", "brake", "jump", "throw", "kick", "tackle", "finish")
var index = -1
var held = 0f
var racing = false
var finished = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun step() = if (index in steps.indices) steps[index] else ""

fun pace(ctx: ScriptContext, dx: Float, dz: Float, on: Boolean) {
    ctx.events.emit("gt.pace", mapOf("racer" to (ctx.properties["dummy"] ?: "Racer_1"),
        "target" to if (on) (ctx.properties["player"] ?: "Player") else "", "dx" to dx, "dz" to dz))
}

// The other prompts name their keys with {action:<id>}; that one calls the whole stick "Left Stick Right" (CB-18).
fun steering(ctx: ScriptContext): List<String> {
    val all = ctx.controls.action("cb.steer")?.bindings ?: listOf()
    fun key(sign: Int) = all.firstOrNull { it.device != "gamepad" && it.scale * sign > 0f }?.name ?: "-"
    val right = all.any { it.device == "gamepad" && it.code.startsWith("axis.right") }
    return listOf(key(-1), key(1), if (right) "@tut.right_stick" else "@tut.left_stick")
}

fun show(ctx: ScriptContext) {
    val s = step()
    text(ctx, "TutorialText")?.let { it.key = "tut.$s"; it.args = if (s == "steer") steering(ctx) else listOf(); it.visible = s.isNotEmpty() }
    text(ctx, "StepText")?.let {
        it.args = listOf((index + 1).toString(), steps.size.toString())
        it.visible = s.isNotEmpty()
    }
    when (s) {
        "throw" -> pace(ctx, 0f, -14f, true)
        "kick" -> pace(ctx, 2.6f, 0f, true)
        "tackle" -> pace(ctx, 2.6f, -1.5f, true)
        else -> pace(ctx, 0f, 0f, false)
    }
    ctx.events.emit("tutorial.step", mapOf("step" to s, "index" to index, "count" to steps.size))
    ctx.log.info("Tutorial: lesson ${index + 1} of ${steps.size}: $s")
}

fun next(ctx: ScriptContext, from: String) {
    if (step() != from) return
    if (index >= 0) ctx.events.emit("race.message", "tut.nice")
    index++
    held = 0f
    show(ctx)
}

onCreate { ctx ->
    val player = ctx.properties["player"] ?: "Player"
    ctx.saves.data["mode"] = "solo"
    text(ctx, "TutorialText")?.visible = false
    text(ctx, "StepText")?.visible = false
    ctx.events.on("race.state") { s ->
        racing = s == "racing"
        if (racing && index < 0) { index = 0; show(ctx) }
    }
    ctx.events.on("race.gate") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["racer"] == player && map["gate"] == 1) next(ctx, "steer")
    }
    ctx.events.on("gt.hop") { m -> if ((m as? Map<*, *>)?.get("attacker") == player) next(ctx, "jump") }
    ctx.events.on("snowball.hit") { m -> if ((m as? Map<*, *>)?.get("thrower") == player) next(ctx, "throw") }
    ctx.events.on("brawl.result") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["attacker"] != player) return@on
        if (map["kind"] == "kick" && map["result"] == "hit") next(ctx, "kick")
        if (map["kind"] == "tackle" && map["result"] == "steal") next(ctx, "tackle")
    }
    ctx.events.on("race.racer_finished") { r ->
        if (r != player) return@on
        finished = true
        ctx.saves.data["tutorial"] = "done"
        index = steps.size
        text(ctx, "TutorialText")?.visible = false
        text(ctx, "StepText")?.visible = false
        pace(ctx, 0f, 0f, false)
        ctx.log.info("Tutorial: finished")
    }
}

onUpdate { ctx, dt ->
    if (!racing || finished) return@onUpdate
    // Hold lessons: tuck or brake held for `holdSeconds` in all.
    val action = when (step()) { "tuck" -> "cb.tuck"; "brake" -> "cb.brake"; else -> null } ?: return@onUpdate
    if (ctx.input.isActionDown(action)) held += dt
    if (held >= (ctx.properties["holdSeconds"]?.toFloatOrNull() ?: 1f)) next(ctx, step())
}
