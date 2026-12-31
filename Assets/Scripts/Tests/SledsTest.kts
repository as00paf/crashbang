// TEST Sleds (Test_Sleds, a copy of Title on its Garage page; CB-15): the player's GT shows exactly the parts of each of the five sleds in turn, and of a sled of mixed parts (one key a
// slot); Paint and Runners colour what they should. TEST SledsGarage: the Garage's Sled button sets the whole sled, the Parts page (CB-35)
// changes one part of it, without the rider in the way, and says how many stars it needs; what is locked is not kept.
// Input: Scenarios/sleds.jsonl (Paint pressed at frame 50: Blue, which is kept; Sled twice from frame 90: Shark; the Parts page at 165, its steering pressed at 185: Retro; Back at 215 and 235).

val common = setOf("Strut", "Brake")
val skis = setOf("RunnerL", "RunnerR", "Ski")
val sleds = listOf(
    setOf("Steer", "Body", "Frame") + skis,
    setOf("Rocket_Steer", "Rocket_Seat", "Rocket_Nose", "Rocket_Trim", "Rocket_Frame") + skis,
    setOf("Shark_Steer", "Shark_Seat", "Shark_Nose", "Shark_Fin", "Frame") + skis,
    setOf("Retro_Steer", "Retro_Bar", "Retro_Seat", "Retro_Pads", "Frame", "Retro_RunnerL", "Retro_RunnerR", "Retro_Ski"),
    setOf("Comet_Steer", "Comet_Grips", "Comet_Seat", "Comet_Pads", "Comet_Frame", "Comet_RunnerL", "Comet_RunnerR", "Comet_Ski"))
// Retro's steering, Comet's seat, Rocket's nose, Classic skis, Comet's frame, though the shape says Shark.
val mixed = mapOf("shape" to 2, "steering" to 3, "seat" to 4, "nose" to 1, "skis" to 0, "frame" to 4)
val mixedParts = setOf("Retro_Steer", "Retro_Bar", "Comet_Seat", "Comet_Pads", "Rocket_Nose", "Rocket_Trim", "Comet_Frame") + skis
val riders = listOf("Rider", "Gunner", "Looks", "Grips", "Groove", "SkiGroove")
val fails = ArrayList<String>()
var frame = 0

fun gt(ctx: ScriptContext) = ctx.scene.find("Player")!!
fun shown(ctx: ScriptContext) = gt(ctx).children.filter { c -> c.active && riders.none { c.name.startsWith(it) } }.map { it.name }.toSet()
fun wear(ctx: ScriptContext, looks: Map<String, Any?>) { ctx.saves.data["looks"] = HashMap(looks); ctx.events.emit("looks.changed", "test") }
fun expect(ctx: ScriptContext, what: String, parts: Set<String>) {
    val has = shown(ctx)
    if (has != parts + common) fails.add("$what shows ${has - parts - common} too many, lacks ${parts + common - has}")
}
fun colour(ctx: ScriptContext, part: String, want: Vector4f) {
    val c = gt(ctx).children.first { it.name == part }.getComponent(ScriptMaterial::class)?.color
    if (c == null || c.distance(want) > 0.02f) fails.add("$part is $c, want $want")
}

onCreate { ctx ->
    ctx.log.info("TEST Sleds: started")
    ctx.events.on("title.page") { m -> if ((m as? Map<*, *>)?.get("page") == "Main") left(ctx) }
}

onUpdate { ctx, _ ->
    frame++
    val i = frame / 5 - 1
    if (frame < 40) {
        if (frame % 5 == 0 && i < 5) wear(ctx, mapOf("shape" to i, "paint" to 7, "trim" to 2))
        if (frame % 5 == 3 && i in 0..4) expect(ctx, "sled $i", sleds[i])
        if (frame == 28) for ((parts, c) in listOf(listOf("Comet_Seat", "Comet_Pads") to Vector4f(0.5f, 0.36f, 0.82f, 1f), listOf("Comet_Ski", "Comet_RunnerL", "Comet_Steer") to Vector4f(0.86f, 0.2f, 0.18f, 1f)))
            for (p in parts) colour(ctx, p, c)
        if (frame == 30) wear(ctx, mixed)
        if (frame == 33) expect(ctx, "the mixed sled", mixedParts)
        return@onUpdate
    }
    if (frame == 40) {
        if (fails.isEmpty()) ctx.log.info("TEST Sleds: PASS five sleds and a mixed one, purple") else fails.forEach { ctx.log.error("TEST Sleds: FAIL $it") }
        fails.clear()
        wear(ctx, mapOf("paint" to 0))
    }
    if (frame == 140) expect(ctx, "Sled pressed twice", sleds[2])
    if (frame == 205) {
        expect(ctx, "Steering pressed on the Shark", sleds[2] - "Shark_Steer" + setOf("Retro_Steer", "Retro_Bar"))
        if (gt(ctx).children.first { it.name == "Rider" }.visible) fails.add("the rider hides the parts")
        val lock = ctx.scene.find("GarageLockText")?.getComponent(ScriptUiText::class)
        if (lock?.visible != true || lock.args != listOf("@shape.retro", "6")) fails.add("the lock text says ${lock?.args}")
        if (ctx.scene.find("ShapeLabel")?.getComponent(ScriptUiText::class)?.args != listOf("@shape.mixed")) fails.add("the Sled row should say it is a mix")
    }
    if (frame == 228 && !gt(ctx).children.first { it.name == "Rider" }.visible) fails.add("the rider should be back")
}

fun left(ctx: ScriptContext) {
    val l = ctx.saves.data["looks"] as? Map<*, *>
    val kept = listOf("shape", "steering", "seat", "nose", "skis", "frame").map { l?.get(it) }
    if (frame < 230) fails.add("left the Garage at frame $frame")
    if (kept.any { it != 0 } || l?.get("paint") != 1) fails.add("without stars the Garage keeps $l")
    if (fails.isEmpty()) ctx.log.info("TEST SledsGarage: PASS the Shark with another steering shown, not kept") else fails.forEach { ctx.log.error("TEST SledsGarage: FAIL $it") }
}
