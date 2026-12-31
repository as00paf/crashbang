// TEST Doubles: in doubles mode the player GT takes its steering from player 1's gamepad and its throws from player 2's;
// the keyboard and player 1's throw button do nothing. Input: Scenarios/doubles.jsonl (keyboard steers left and
// throws at frame 40, pad 1 steers right from frame 10 and presses throw at frame 120, pad 2 throws at frame 90).
// TEST Looks: the chosen looks (red paint, rocket body, black helmet, horns, cape) and the gunner show on the GT.
// TEST Grips (CB-16): the grips are on the rocket's yoke, the gunner sits behind the pilot. Tools/riders_test.py measures the hands.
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
    if (done || ctx.time.elapsed < (ctx.properties["checkAt"]?.toFloatOrNull() ?: 3.5f)) return@onUpdate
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
    val worn = shows("Viking_HornL") && shows("Cape_Cloth") && shows("HairHat") && !shows("Hat") && !shows("Crown_Band") && !shows("Scarf_Ring") && !shows("Pack_Bag")
    val helmet = part(ctx, "Helmet", "Rider")?.getComponent(ScriptMaterial::class)?.color
    val black = helmet != null && helmet.x < 0.12f
    if (red && rocket && gunner && worn && black) ctx.log.info("TEST Looks: PASS red paint, rocket body, gunner on board, black helmet, horns and cape")
    else ctx.log.error("TEST Looks: FAIL body colour $body (want red), rocket $rocket, gunner $gunner, helmet $helmet (want black), horns and cape only $worn")
    val grip = part(ctx, "GripL", "Grips")?.transform?.position
    val behind = (part(ctx, "Rider")?.transform?.position?.z ?: 0f) - (part(ctx, "Gunner")?.transform?.position?.z ?: 0f)
    val yoke = grip != null && near(grip.y, 0.341f) && part(ctx, "Rocket", "Grips") != null
    if (yoke && behind in 0.55f..0.62f) ctx.log.info("TEST Grips: PASS") else ctx.log.error("TEST Grips: FAIL the left grip at $grip, the gunner %.2f m behind".format(behind))
}
