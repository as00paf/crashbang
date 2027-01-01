// The sound effects (CB-17), in Test_Sounds (Bluebird Bowl, the player steers itself): what happens in a race makes its sound, the runners are heard on the snow and not in the air,
// nothing comes more than a few times a second, and with Effects at 0 there is silence. Sounds.kts says what it plays (sound.played); what comes out of the speakers a script cannot hear.
// The timeline presses cb.throw and cb.jump; the brawl is sent by this script.

var racing = false
var t = 0f
var clock = 0f
var step = 0
var stepAt = 0f
var over = false
val heard = LinkedHashMap<String, ArrayList<Float>>()
val since = LinkedHashSet<String>()           // since the last step
val passed = LinkedHashSet<String>()
var player: ScriptEntity? = null
val need = listOf("count", "go", "throw", "burst", "land", "gate", "glide", "air", "kick", "ouch", "tackle", "whoa", "yahoo", "refill", "warning", "limit", "silence", "back")
var wheelsUp = 0f

fun ok(ctx: ScriptContext, what: String) { if (passed.add(what)) ctx.log.info("TEST Sounds: $what at %.1f s".format(t)) }
fun volume(ctx: ScriptContext, name: String) = ctx.scene.find("Sounds")!!.children.firstOrNull { it.name == name }?.getComponent(ScriptAudioSource::class)?.volume ?: -1f
fun next(ctx: ScriptContext, s: Int) { step = s; stepAt = t; since.clear() }
fun burst(ctx: ScriptContext) { val p = player!!.transform.position; ctx.events.emit("snowball.burst", mapOf("x" to p.x, "y" to p.y, "z" to p.z, "racer" to false)) }

onCreate { ctx ->
    ctx.log.info("TEST Sounds: started")
    player = ctx.scene.find("Player")
    ctx.events.on("race.state") { s -> if (s == "racing") racing = true }
    ctx.events.on("sound.played") { m ->
        val kind = (m as Map<*, *>)["kind"].toString()
        heard.getOrPut(kind) { ArrayList() }.add(clock)
        since.add(kind)
        ctx.log.info("SOUND %.2f $kind ${m["racer"] ?: "-"} %.2f".format(clock, m["volume"] as Float))
        if (kind in need) ok(ctx, kind)
        if (kind == "land_big") ok(ctx, "land")
    }
}

onUpdate { ctx, dt ->
    clock += dt
    if (!racing || over) return@onUpdate
    t += dt
    val wheels = player!!.getComponent(ScriptVehicle::class)!!.groundedWheels
    wheelsUp = if (wheels == 0) wheelsUp + dt else 0f
    if (t > 3f && wheels == 4 && volume(ctx, "glide") > 0.2f && volume(ctx, "wind") > 0.02f) ok(ctx, "glide")
    if ("glide" in passed && wheelsUp > 0.4f && volume(ctx, "glide") < 0.02f && volume(ctx, "rush") < 0.02f) ok(ctx, "air")
    when (step) {
        0 -> if (t > 13f) { ctx.events.emit("gt.kicked", mapOf("target" to "Player", "attacker" to "SoundsTest")); ctx.events.emit("race.message", "hud.refill"); ctx.events.emit("race.message", "hud.avalanche"); next(ctx, 1) }
        1 -> if (t > stepAt + 2f) { ctx.events.emit("gt.stolen", mapOf("thief" to "Player", "target" to "SoundsTest", "take" to false)); next(ctx, 2) }
        2 -> if (t > stepAt + 2f) { ctx.events.emit("gt.knock", mapOf("target" to "Player", "by" to "SoundsTest")); next(ctx, 3) }
        3 -> if (t > stepAt + 1.5f) { heard["burst"]?.clear(); next(ctx, 4) }
        4 -> if (t < stepAt + 1f) burst(ctx) else {
            val n = heard["burst"]?.size ?: 0
            if (n in 2..3) ok(ctx, "limit") else if ("limit" !in passed) ctx.log.error("TEST Sounds: FAIL, $n bursts in a second")
            ctx.saves.data["volume.effects"] = 0.0
            next(ctx, 5)
        }
        // Two frames for the scripts to see it.
        5 -> if (t > stepAt + 0.1f) { since.clear(); next(ctx, 6) }
        6 -> if (t < stepAt + 1f) { burst(ctx); ctx.events.emit("race.countdown", 1) } else {
            val loud = ctx.scene.find("Sounds")!!.children.filter { c -> c.getComponent(ScriptAudioSource::class)?.let { it.loops && it.volume > 0f } == true }.map { it.name }
            if (since.isEmpty() && loud.isEmpty()) ok(ctx, "silence") else ctx.log.error("TEST Sounds: FAIL, heard with Effects at 0: $since $loud")
            ctx.saves.data["volume.effects"] = 1.0
            next(ctx, 7)
        }
        7 -> if (t > stepAt + 0.3f) { next(ctx, 8); burst(ctx) }
        8 -> if ("burst" in since) { ok(ctx, "back"); next(ctx, 9) }
    }
    val left = need.filter { it !in passed }
    if (left.isNotEmpty() && t < 24f) return@onUpdate
    over = true
    // No kind more than six times in any second, the player's (4) and the rivals' (2 or 3) together.
    val often = heard.filterValues { v -> v.indices.any { i -> v.drop(i).count { it - v[i] < 1f } > 6 } }.keys
    if (left.isEmpty() && often.isEmpty()) ctx.log.info("TEST Sounds: PASS, ${heard.values.sumOf { it.size }} sounds of ${heard.size} kinds")
    else ctx.log.error("TEST Sounds: FAIL, not seen: $left, too often: $often")
}
