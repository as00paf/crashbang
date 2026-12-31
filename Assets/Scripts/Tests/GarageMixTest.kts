// TEST GarageMix (Test_GarageMix, a copy of Title on its Garage page, with the slot mix_test; CB-35): with the stars for everything, the keys of
// Scenarios/garage-mix.scenario.json put a sled together on the Parts page: Retro's steering, the Comet's seat, the Rocket's nose, Retro's skis, the Comet's frame. The GT shows it at once.
// TEST GarageMixSaved: Back saves it; with the session's values forgotten, as after a start of the game, the profile brings the same sled back.
// The scene opens twice (ctx.saves.data["test.mix"]): to give the stars, to be played; back on the first page it looks.
// @param checkAt: Int = 280

val want = mapOf("steering" to 3, "seat" to 4, "nose" to 1, "skis" to 3, "frame" to 4)
val shows = setOf("Strut", "Brake", "Retro_Steer", "Retro_Bar", "Comet_Seat", "Comet_Pads", "Rocket_Nose", "Rocket_Trim", "Retro_RunnerL", "Retro_RunnerR", "Retro_Ski", "Comet_Frame")
val sledPart = Regex("(Body|Frame|RunnerL|RunnerR|Ski|Strut|Steer|Brake|(Rocket|Shark|Retro|Comet)_.*)")
var frame = 0
var back = false

fun check(ctx: ScriptContext, test: String) {
    val has = ctx.scene.find("Player")!!.children.filter { it.active && sledPart.matches(it.name) }.map { it.name }.toSet()
    val looks = ctx.saves.data["looks"] as? Map<*, *>
    if (has == shows && want.all { (k, v) -> looks?.get(k) == v }) ctx.log.info("TEST $test: PASS")
    else ctx.log.error("TEST $test: FAIL too many ${has - shows}, missing ${shows - has}, looks $looks")
}

onCreate { ctx ->
    ctx.events.on("title.page") { m -> if ((m as? Map<*, *>)?.get("page") == "Main") { back = true; frame = 0 } }
}

onUpdate { ctx, _ ->
    frame++
    val visit = (ctx.saves.data["test.mix"] as? Number)?.toInt() ?: 0
    if (visit == 0 && frame == 3) {
        ctx.saves.data["progress"] = HashMap(listOf("bluebird", "greyrock", "yellowpine", "frostbite", "crashbang").associateWith { hashMapOf<String, Any?>("medal" to "gold") })
        ctx.saves.data["test.mix"] = 1
        ctx.scene.load("Test_GarageMix")
    }
    if (visit == 1 && frame == ctx.properties["checkAt"]!!.toInt()) {
        check(ctx, "GarageMix")
        ctx.saves.data["test.mix"] = 2                 // Back saves this too
    }
    if (visit != 2 || !back || frame > 8) return@onUpdate
    if (frame == 3) {
        for (key in listOf("progress", "looks")) ctx.saves.data[key] = null
        ctx.events.emit("looks.changed", "test")
    }
    if (frame == 5) {
        if (ctx.scene.find("Player")!!.children.first { it.name == "Rocket_Nose" }.active) ctx.log.error("TEST GarageMixSaved: FAIL the looks were not forgotten")
        if (!ctx.saves.load("mix_test")) ctx.log.error("TEST GarageMixSaved: FAIL no saved profile")
        ctx.events.emit("looks.changed", "test")
    }
    if (frame == 8) { check(ctx, "GarageMixSaved"); ctx.saves.delete("mix_test") }
}
