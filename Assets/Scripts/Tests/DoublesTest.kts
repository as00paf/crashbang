// TEST Doubles: in doubles mode the player GT takes its steering from player 1's gamepad and its throws from player 2's;
// the keyboard and player 1's throw button do nothing. Input: Scenarios/doubles.jsonl (keyboard steers left and
// throws at frame 40, pad 1 steers right from frame 10 and presses throw at frame 120, pad 2 throws at frame 90).
// TEST Looks: the chosen looks (red paint, rocket body, black helmet, horns, cape) and the gunner show on the GT.
// TEST Grips (CB-16): the grips are on the rocket's yoke, the gunner sits behind the pilot. Tools/riders_test.py measures the hands.
// TEST CrewKicks (CB-45): then the GT is kicked and rocks both riders, started in the same frame; the gunner's kick is the gunner's, the pilot rides on. At speed the pilot's cape hangs still before the gunner.
// @param checkAt: Float = 3.5

var done = false
var started = false
val throws = ArrayList<Float>()

fun near(a: Float, b: Float) = kotlin.math.abs(a - b) < 0.02f
fun part(ctx: ScriptContext, name: String, of: String = "Player") = ctx.scene.findAll(name).firstOrNull { it.parent?.name == of }

onCreate { ctx ->
    ctx.log.info("TEST Doubles: started")
    ctx.saves.data["mode"] = "doubles"
    ctx.saves.data["looks"] = hashMapOf<String, Any?>("paint" to 2, "trim" to 0, "shape" to 1, "helmet" to 6, "hat" to 2, "gear" to 3)
    ctx.events.on("snowball.ammo") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["racer"] == "Player" && (map["count"] as Number).toInt() < 3) throws.add(ctx.time.elapsed)
    }
}

onUpdate { ctx, dt ->
    if (!started) {
        started = true
        ctx.events.emit("looks.changed", "test")
        return@onUpdate
    }
    if (done) { kicks(ctx, dt); return@onUpdate }
    if (ctx.time.elapsed < (ctx.properties["checkAt"]?.toFloatOrNull() ?: 3.5f)) return@onUpdate
    done = true
    val x = ctx.scene.find("Player")?.transform?.position?.x ?: 0f
    // Frame 90 (1.5 s) is the gunner's throw; the keyboard's (frame 40) and the pilot's (frame 120) are ignored.
    val gunnerOnly = throws.size == 1 && throws[0] in 1.4f..1.8f
    if (x > 1f && gunnerOnly) ctx.log.info("TEST Doubles: PASS pilot steered right (x %.1f), one throw at %.2f s".format(x, throws[0]))
    else ctx.log.error("TEST Doubles: FAIL x %.1f (want > 1, pad 1 steers right), throws at $throws (want one near 1.5 s)".format(x))
    val body = part(ctx, "Rocket_Seat")?.getComponent(ScriptMaterial::class)?.color
    val red = body != null && near(body.x, 0.86f) && near(body.y, 0.2f) && near(body.z, 0.18f)
    val rocket = listOf("Rocket_Steer", "Rocket_Seat", "Rocket_Nose", "Rocket_Trim", "Rocket_Frame", "RunnerL", "Ski").all { part(ctx, it)?.active == true } &&
        listOf("Steer", "Body", "Frame", "Shark_Nose", "Retro_Bar", "Comet_Grips", "Comet_Ski").all { part(ctx, it)?.active == false }
    val gunner = part(ctx, "Gunner")?.active == true
    fun shows(name: String) = part(ctx, name, "Rider")?.active == true
    val worn = shows("Horns") && shows("CapeClasp") && shows("HairHat") && !shows("Hat") && !shows("Crown") && !shows("Scarf") && !shows("Pack")
    val helmet = part(ctx, "Helmet", "Rider")?.getComponent(ScriptMaterial::class)?.color
    val black = helmet != null && helmet.x < 0.12f
    if (red && rocket && gunner && worn && black) ctx.log.info("TEST Looks: PASS red paint, rocket body, gunner on board, black helmet, horns and cape")
    else ctx.log.error("TEST Looks: FAIL body colour $body (want red), rocket $rocket, gunner $gunner, helmet $helmet (want black), horns and cape only $worn")
    val grip = part(ctx, "GripL", "Grips")?.transform?.position
    val behind = (part(ctx, "Rider")?.transform?.position?.z ?: 0f) - (part(ctx, "Gunner")?.transform?.position?.z ?: 0f)
    val yoke = grip != null && near(grip.y, 0.341f) && part(ctx, "Rocket", "Grips") != null
    if (yoke && behind in 0.55f..0.62f) ctx.log.info("TEST Grips: PASS") else ctx.log.error("TEST Grips: FAIL the left grip at $grip, the gunner %.2f m behind".format(behind))
}

var t = 0f
var step = 0
var first: String? = null
fun kicks(ctx: ScriptContext, dt: Float) {
    t += dt
    fun state(who: String) = part(ctx, who)?.getComponent(ScriptAnimator::class)?.state ?: "nobody"
    if (step == 0) { step = 1; ctx.events.emit("gt.kicked", mapOf("attacker" to "Player", "target" to "Player")) }          // nobody else is here
    if (step == 1 && (state("Rider").startsWith("hit_") || state("Gunner").startsWith("copilot_hit_"))) { step = 2; first = "${state("Rider")} ${state("Gunner")}" }
    if (step < 3 && t > 2.5f) { step = 3; ctx.events.emit("brawl.result", mapOf("attacker" to "Player", "kind" to "kick", "result" to "miss")) }
    if (step == 3 && t > 2.8f) {
        step = 4
        val together = first == "hit_left copilot_hit_left" || first == "hit_right copilot_hit_right"
        val kick = state("Rider") == "riding" && state("Gunner") == "copilot_kick_right"
        val cape = part(ctx, "Cape", "CapeClasp")?.transform?.rotation?.x
        if (together && kick && cape == 0f) ctx.log.info("TEST CrewKicks: PASS") else ctx.log.error("TEST CrewKicks: FAIL kicked: $first, kicks: ${state("Rider")} ${state("Gunner")}, cape $cape")
    }
}
