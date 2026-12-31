// TEST Doubles: in doubles mode the player GT takes its steering from player 1's gamepad and its throws from player 2's;
// the keyboard and player 1's throw button do nothing. Input: Scenarios/doubles.jsonl (keyboard steers left and
// throws at frame 40, pad 1 steers right from frame 10 and presses throw at frame 120, pad 2 throws at frame 90).
// TEST Looks: the chosen looks (red paint, rocket body, black helmet, horns, cape) and the gunner show on the GT.
// TEST Room: neither rider overlaps the other or the steering wheel.
// @param checkAt: Float = 3.5

var done = false
var started = false
val throws = ArrayList<Float>()

fun near(a: Float, b: Float) = kotlin.math.abs(a - b) < 0.02f
fun part(ctx: ScriptContext, name: String) = ctx.scene.findAll(name).firstOrNull { it.parent?.name == "Player" }

onCreate { ctx ->
    ctx.log.info("TEST Doubles: started")
    ctx.saves.data["mode"] = "doubles"
    ctx.saves.data["looks"] = hashMapOf<String, Any?>("paint" to 2, "trim" to 0, "jacket" to 3, "shape" to 1, "helmet" to 6, "hat" to 2, "gear" to 3)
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
    fun shows(name: String) = part(ctx, name)?.active == true
    val worn = shows("Viking_HornL") && shows("Cape_Cloth") && !shows("Beanie_Pom") && !shows("Crown_Band") && !shows("Scarf_Ring") && !shows("Pack_Bag")
    val helmet = part(ctx, "Helmet")?.getComponent(ScriptMaterial::class)?.color
    val black = helmet != null && helmet.x < 0.12f
    if (red && rocket && gunner && worn && black) ctx.log.info("TEST Looks: PASS red paint, rocket body, gunner on board, black helmet, horns and cape")
    else ctx.log.error("TEST Looks: FAIL body colour $body (want red), rocket $rocket, gunner $gunner, helmet $helmet (want black), horns and cape only $worn")
    // Room on the seat (CB-15): the pilot clears the steering wheel (its rim reaches 0.473 m behind the steering axis) and the gunner, front to back.
    val pilot = part(ctx, "Rider")?.transform
    val copilot = part(ctx, "Gunner")?.transform
    val wheel = part(ctx, "Steer")?.transform
    if (pilot == null || copilot == null || wheel == null) { ctx.log.error("TEST Room: FAIL a part is missing"); return@onUpdate }
    val behind = (pilot.position.z - pilot.scale.z) - (copilot.position.z + copilot.scale.z)
    val before = (wheel.position.z - 0.473f) - (pilot.position.z + pilot.scale.z)
    val what = "%.2f m between pilot and gunner, %.2f m between pilot and wheel".format(behind, before)
    if (behind > 0.02f && before > 0.02f) ctx.log.info("TEST Room: PASS $what") else ctx.log.error("TEST Room: FAIL $what (want more than 0.02)")
}
