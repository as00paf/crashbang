// Off the GT (CB-10), in Test_OnFoot: a slab with a gate and a finish, the player, two AI racers, the race manager.
// Which checks: `part`.
// own (Scenarios/on-foot-own.jsonl): knocked off, the player does not get back on without running; the empty GT stops; the
//   camera follows the rider; no snowball leaves an empty GT. With a rock right in front of the GT they run to it and ride on,
//   for no penalty. Knocked off again, cb.reset brings them back at the last gate, once, on their own GT. Last, the empty GT
//   slides over the finish: that does not count, the rider running over it does.
// other (Scenarios/on-foot-other.jsonl): the player and Racer_1 are off, the player's GT far away: the player runs to
//   Racer_1's GT and rides it; Racer_1, by itself, gets on a GT too; nobody falls a second time. Then Racer_2's GT lies far
//   from it and the player's empty one close by: the AI takes that one, and the player, whose GT it was, still can go on.
// Logs "TEST OnFoot <part>: PASS" or FAIL lines.
// @param part: String = own

val fails = ArrayList<String>()
val falls = ArrayList<String>()
val manual = ArrayList<String>()
val taken = ArrayList<String>()
val finished = ArrayList<String>()
val feet = HashMap<String, Vector3f>()
val bodies = HashMap<String, Int>()             // whose Body part it was at the start
var gate = Vector3f()
var step = 0
var since = 0f
var at = 0f
var thrown = 0
var done = false

fun e(ctx: ScriptContext, n: String) = ctx.scene.find(n)!!
fun rb(ctx: ScriptContext, n: String) = e(ctx, n).getComponent(ScriptRigidBody::class)!!
fun z(ctx: ScriptContext, n: String) = e(ctx, n).transform.position.z
fun sled(ctx: ScriptContext, n: String): String? {
    val id = e(ctx, n).children.firstOrNull { it.name == "Body" }?.id
    return bodies.entries.firstOrNull { it.value == id }?.key
}
fun knock(ctx: ScriptContext, n: String) = ctx.events.emit("gt.knock", mapOf("target" to n, "by" to n))
fun put(ctx: ScriptContext, n: String, x: Float, z: Float, v: Float) {
    val y = ctx.physics.raycastHit(Vector3f(x, 60f, z), Vector3f(x, -200f, z))!!.point.y
    rb(ctx, n).teleport(Vector3f(x, y + 0.5f, z), Vector3f(0f, 180f, 0f))
    rb(ctx, n).linearVelocity = Vector3f(0f, 0f, -v)
}
fun want(ok: Boolean, why: String) { if (!ok) fails.add(why) }
fun next(ctx: ScriptContext) { step++; since = 0f; ctx.log.info("OnFootTest: step $step, player at z %.1f".format(z(ctx, "Player"))) }

onCreate { ctx ->
    for (n in listOf("Player", "Racer_1", "Racer_2")) bodies[n] = e(ctx, n).children.first { it.name == "Body" }.id
    ctx.events.on("gt.knocked_off") { n -> falls.add(n.toString()) }
    ctx.events.on("gt.reset_manual") { n -> manual.add(n.toString()) }
    ctx.events.on("race.racer_finished") { n -> finished.add(n.toString()) }
    ctx.events.on("race.checkpoint") { m -> (m as Map<*, *>).let { if (it["racer"] == "Player") gate = Vector3f(it["x"] as Float, it["y"] as Float, it["z"] as Float) } }
    ctx.events.on("gt.stolen") { m -> (m as Map<*, *>).let { taken.add("${it["thief"]} ${it["target"]} ${it["take"]}") } }
    ctx.events.on("snowball.ammo") { m -> if ((m as Map<*, *>)["racer"] == "Player" && step > 0) thrown++ }
    ctx.events.on("gt.on_foot") { m ->
        val map = m as Map<*, *>
        val p = (map["at"] as List<*>).map { (it as Number).toFloat() }
        feet[map["racer"].toString()] = Vector3f(p[0], p[1], p[2])
    }
    ctx.events.on("gt.seated") { m -> feet.remove((m as Map<*, *>)["racer"].toString()) }
    ctx.events.on("race.state") { s -> if (s == "racing") next(ctx) }
}

fun own(ctx: ScriptContext) {
    val me = "Player"
    when (step) {
        1 -> if (since > 3f) { knock(ctx, me); next(ctx) }                         // past the gate by now
        2 -> if (since > 4f) {
            want(me in feet, "nobody ran, but the player is back on the GT")
            val v = rb(ctx, me).linearVelocity
            want(Vector3f(v.x, 0f, v.z).length() < 0.5f, "the empty GT still slides after 4 s: $v")
            val cam = e(ctx, "Camera").getComponent(ScriptFollowCamera::class)?.target
            want(cam != null && feet[me] != null && cam.transform.position.distance(feet[me]!!) < 1.5f, "the camera should be on the rider, it is on ${cam?.name}")
            want(thrown == 0, "a snowball left an empty GT")
            val p = e(ctx, me).transform.position
            ctx.scene.spawnPrimitive("cube", Vector3f(p.x, p.y + 0.2f, p.z - 2.4f), e(ctx, "Obstacles"), "static")
            at = p.z
            next(ctx)
        }
        3 -> if (since > 6f) {                                                     // the input runs down from here
            want(me !in feet && sled(ctx, me) == me, "the player should be back on their own GT: on foot ${me in feet}, GT of ${sled(ctx, me)}")
            want(z(ctx, me) < at - 12f, "the rider should ride on past the rock: z %.1f, the GT was at %.1f".format(z(ctx, me), at))
            want(manual.isEmpty() && falls.size == 1, "running back is free: resets $manual, falls $falls")
            knock(ctx, me)
            next(ctx)
        }
        4 -> if (since > 3f) {                                                     // cb.reset at once, still lying
            want(manual == listOf(me), "one paid reset: $manual")
            want(me !in feet && z(ctx, me) < gate.z + 1f && z(ctx, me) > gate.z - 25f, "back on the GT from the last gate (z ${gate.z}): z ${z(ctx, me)}")
            put(ctx, me, 0f, z(ctx, "Finish") + 7f, 0f)
            next(ctx)
        }
        5 -> if (since > 0.25f) { knock(ctx, me); next(ctx) } else if (since > 0.05f) rb(ctx, me).linearVelocity = Vector3f(0f, 0f, -15f)
        6 -> {
            val line = z(ctx, "Finish")
            val rider = feet[me]
            if (me !in finished && rider != null && z(ctx, me) < line - 1f && rider.z > line) at = 1f       // the empty GT is over it
            if (me in finished) {
                want(at == 1f, "the empty GT should have slid over the finish first")
                want(rider != null && rider.z < line, "finished with the rider at $rider, the line at $line")
                end(ctx)
            } else if (since > 8f) { fails.add("the rider never finished: rider $rider, line $line, GT ${z(ctx, me)}"); end(ctx) }
        }
    }
}

fun other(ctx: ScriptContext) {
    when (step) {
        1 -> if (since > 2f) {
            put(ctx, "Racer_1", 12f, z(ctx, "Player") + 30f, 8f)                    // the player is much nearer to its GT
            next(ctx)
        }
        2 -> if (since > 0.1f) { knock(ctx, "Player"); knock(ctx, "Racer_1"); next(ctx) }
        3 -> if (since > 0.1f) {
            val p = feet.getValue("Player")
            put(ctx, "Player", -14f, p.z - 45f, 0f)
            put(ctx, "Racer_1", p.x + 1f, p.z - 12f, 0f)
            put(ctx, "Racer_2", 14f, p.z + 25f, 0f)
            next(ctx)
        }
        4 -> if (taken.isNotEmpty() || since > 8f) {                               // the input runs down
            val got = sled(ctx, "Player")
            want("Player Racer_1 true" in taken || "Racer_1 Player true" in taken, "nobody took a free GT: $taken")
            want(got == "Racer_1" || got == "Player", "the player's GT is of $got")
            next(ctx)
        }
        5 -> if (since > 12f) {
            want("Player Racer_1 true" in taken && sled(ctx, "Player") == "Racer_1" && sled(ctx, "Racer_1") == "Player", "the player should sit on Racer_1's GT: $taken")
            want("Player" !in feet && "Racer_1" !in feet, "both should ride again: on foot ${feet.keys}")
            want(falls.count { it == "Player" } == 1 && falls.count { it == "Racer_1" } == 1, "taking a free GT throws nobody off: $falls")
            want("Player" !in manual, "the player paid a reset")
            taken.clear()
            manual.clear()
            put(ctx, "Racer_2", 6f, z(ctx, "Racer_2"), 8f)
            knock(ctx, "Player"); knock(ctx, "Racer_2")
            next(ctx)
        }
        6 -> if (since > 0.1f) {
            val p = feet.getValue("Racer_2")
            put(ctx, "Racer_2", -16f, p.z - 35f, 0f)
            put(ctx, "Player", p.x, p.z - 7f, 0f)
            next(ctx)
        }
        7 -> if (since > 7f) {
            want(taken == listOf("Racer_2 Player true"), "Racer_2 should take the player's free GT: $taken")
            want("Racer_2" !in feet && sled(ctx, "Racer_2") == "Racer_1" && sled(ctx, "Player") == "Racer_2", "Racer_2 rides the GT of ${sled(ctx, "Racer_2")}, the player's is of ${sled(ctx, "Player")}")
            end(ctx)
        }
    }
}

fun end(ctx: ScriptContext) {
    done = true
    val part = ctx.properties["part"] ?: "own"
    if (fails.isEmpty()) ctx.log.info("TEST OnFoot $part: PASS") else fails.forEach { ctx.log.error("TEST OnFoot $part: FAIL $it") }
}

onUpdate { ctx, dt ->
    if (done || step == 0) return@onUpdate
    since += dt
    if (ctx.properties["part"] == "other") other(ctx) else own(ctx)
}
