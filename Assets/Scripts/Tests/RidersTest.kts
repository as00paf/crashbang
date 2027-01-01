// The riders (CB-16) in Test_Riders, a race on Bluebird Bowl with six riders: every move plays when the game does what it is for, and in a steal the grips change riders with
// the steering. Where the hands really are a script cannot see: Tools/riders_test.py measures them on this same ride. The player steers itself; the script has the rest done.
// The entity ShotCamera rides along beside whoever moves (`shows`), for the pictures (docs/testing/CB-16.md).
// Then they ride on over the finish: who crosses it cheers, and with the results the first three go on and the others sit.
// The scene is entered twice (ctx.saves.data["test.riders"]): a GT still has one rider. The second time the player is Marc in a cape, which lifts at speed (CB-45), and the rivals Ben, Phil, Alex, Mel and Tina.
// TEST Riders: PASS, or FAIL lines.
// @param seconds: Float = 30.0
// @param mostSeconds: Float = 100.0

import org.joml.Quaternionf

var t = -1f
var frames = 0
var done = false
var marked = false              // the marks in the hands are switched on, for Tools/riders_test.py
val fails = ArrayList<String>()
val seen = HashMap<String, LinkedHashSet<String>>()          // racer -> the states its pilot was in
val feet = HashMap<String, Vector3f>()
var step = 0
val kids = listOf("Alex", "Mel", "Tina", "Dave", "Gab", "Fred", "Coco", "Marc", "Ben", "Phil")
val me = 7
val racers = listOf("Player") + (1..5).map { "Racer_$it" }
val over = HashMap<String, Float>()                          // who is over the line, since when
val cheered = HashSet<String>()
var podium: List<String>? = null
var movesDone = false
var podiumAt = 0f

fun rider(ctx: ScriptContext, n: String) = child(ctx.scene.find(n), "Rider")
fun state(ctx: ScriptContext, n: String) = rider(ctx, n)?.getComponent(ScriptAnimator::class)?.state
// The player's kid, then each rival another one; what they wear; no sunglasses in a race.
fun cast(ctx: ScriptContext) {
    val who = racers.map { n -> kids.filter { child(rider(ctx, n), it) != null } }
    if (who != (0..5).map { listOf(kids[(me + it) % kids.size]) }) fails.add("who rides: $who")
    for (n in racers) {
        val on = ctx.scene.find(n)?.children?.map { it.name }?.filter { it == "Rider" || it == "Gunner" }
        if (on != listOf("Rider")) fails.add("$n carries $on")
        val r = rider(ctx, n)
        val kid = kids.firstOrNull { child(r, it) != null }
        val shows = r?.children?.filter { it.active }?.map { it.name }?.toSet()?.minus(setOf(kid, "HandL", "HandR")) ?: setOf<String?>()
        var want = when (kid) { "Alex" -> setOf("Hat", "HairHat", "Lenses"); "Tina" -> setOf("Hair", "Band"); "Marc" -> setOf("Hair", "Muffs"); "Ben" -> setOf("Hat", "HairHat", "Phones"); "Fred", "Coco", "Phil" -> setOf("Hat", "HairHat"); else -> setOf("Hat", "HairHat", "Goggles") }
        if (n == "Player") want = want + "CapeClasp"
        if (shows != want) fails.add("$n ($kid) wears $shows, not $want")
    }
}

// What happens when (seconds after GO).
class Act(val at: Float, val go: (ScriptContext) -> Unit)
fun beside(ctx: ScriptContext) {          // Racer_1 to the right of the player, as fast
    val p = ctx.scene.find("Player")!!
    val r = ctx.scene.find("Racer_1")!!.getComponent(ScriptRigidBody::class)!!
    r.teleport(Vector3f(-1.9f, 0.1f, 0f).rotate(Quaternionf(p.transform.orientation)).add(p.transform.position), Vector3f(p.transform.rotation))
    r.linearVelocity = Vector3f(p.getComponent(ScriptRigidBody::class)!!.linearVelocity)
}
// The other rivals fall back: a kick and a tackle take the closest one.
fun alone(ctx: ScriptContext) { for (i in 2..5) ctx.scene.find("Racer_$i")?.getComponent(ScriptRigidBody::class)?.let { it.linearVelocity = Vector3f(it.linearVelocity).mul(0.2f) } }
val acts = listOf(
    Act(2f) { cast(it) },
    Act(3f) { holds(it, mapOf("Player" to "Classic", "Racer_1" to "Shark", "Racer_2" to "Retro", "Racer_3" to "Comet", "Racer_4" to "Rocket", "Racer_5" to "Classic")) },
    Act(4f) { it.events.emit("snowball.throw", mapOf("thrower" to "Player")) },
    Act(5f) { c -> child(child(rider(c, "Player"), "CapeClasp"), "Cape")?.transform?.rotation?.x.let { if (it == null || it !in 5f..30f) fails.add("the cape at speed: $it degrees") else c.log.info("RidersTest: cape $it degrees at ${c.scene.find("Player")?.getComponent(ScriptRigidBody::class)?.linearVelocity?.length()} m/s") } },
    Act(5.5f) { it.events.emit("snowball.windup", mapOf("racer" to "Player", "side" to "left")) },
    Act(6f) { alone(it) },
    Act(6.9f) { beside(it) },
    Act(7f) { it.events.emit("gt.kick", mapOf("attacker" to "Player")) },
    Act(9.2f) { beside(it) },
    Act(9.5f) { it.events.emit("gt.kicked", mapOf("attacker" to "Racer_1", "target" to "Player")) },
    Act(11f) { alone(it) },
    Act(11.9f) { beside(it) },
    Act(12f) { it.events.emit("gt.tackle", mapOf("attacker" to "Player")) },
    Act(13f) { holds(it, mapOf("Player" to "Shark", "Racer_1" to "Classic")) },
    Act(18f) { it.events.emit("gt.knock", mapOf("target" to "Player", "by" to "Player")) })

fun child(e: ScriptEntity?, name: String) = e?.children?.firstOrNull { it.name == name }

val bars = listOf("Classic", "Rocket", "Shark", "Retro", "Comet")
fun holds(ctx: ScriptContext, want: Map<String, String>) {
    for ((n, bar) in want) child(ctx.scene.find(n), "Grips")?.children?.map { it.name }.let { if (it == null || it.filter { g -> g in bars } != listOf(bar) || "GripL" !in it || "GripR" !in it) fails.add("$n should hold the $bar's bar: $it") }
}

onCreate { ctx ->
    ctx.log.info("TEST Riders: started")
    ctx.events.on("race.state") { s -> if (s == "racing") t = 0f }
    ctx.events.on("gt.on_foot") { m ->
        val p = ((m as Map<*, *>)["at"] as List<*>).map { (it as Number).toFloat() }
        feet.getOrPut(m["racer"].toString()) { Vector3f() }.set(p[0], p[1], p[2])
    }
    ctx.events.on("race.racer_finished") { n -> over[n.toString()] = t }
    ctx.events.on("race.finished") { m -> podium = ((m as Map<*, *>)["podium"] as? List<*>)?.map { it.toString() } ?: listOf(); podiumAt = t }
    ctx.events.on("gt.seated") { m -> feet.remove((m as Map<*, *>)["racer"].toString()) }
}

// The camera: from the GT's middle, in its own turn, and what it looks at. (until, racer, x, y, z)
class Show(val until: Float, val who: String, val x: Float, val y: Float, val z: Float)
val shows = listOf(Show(6.5f, "Player", 1.2f, 1.3f, 3.4f), Show(12.7f, "Player", 0.3f, 2.2f, 5f), Show(17f, "Player", 3.2f, 1.6f, 2.2f), Show(99f, "Player", 3.6f, 1.6f, 1.8f))
val eye = Vector3f()
fun show(ctx: ScriptContext) {
    val s = shows.first { t < it.until }
    val gt = ctx.scene.find(s.who) ?: return
    val at = Vector3f(feet[s.who]?.let { Vector3f(it).add(0f, 0.4f, 0f) } ?: gt.transform.position)
    val f = Quaternionf(gt.transform.orientation).transform(Vector3f(0f, 0f, 1f))
    val yaw = if (s.who in feet) Math.PI.toFloat() else kotlin.math.atan2(f.x, f.z)
    eye.set(s.x, s.y, s.z).rotateY(yaw).add(at)
    val d = Vector3f(at).add(0f, 0.35f, 0f).sub(eye)
    ctx.scene.find("ShotCamera")!!.transform.let {
        it.position.set(eye)
        it.rotation.set(Math.toDegrees(-kotlin.math.atan2(d.y, kotlin.math.sqrt(d.x * d.x + d.z * d.z)).toDouble()).toFloat(), Math.toDegrees(kotlin.math.atan2(d.x, -d.z).toDouble()).toFloat(), 0f)
    }
}

onUpdate { ctx, dt ->
    if (ctx.saves.data["test.riders"] != true) {
        if (++frames == 5) { ctx.saves.data["test.riders"] = true; ctx.saves.data["looks"] = mapOf("kid" to me, "gear" to 3); ctx.log.info("RidersTest: again"); ctx.scene.restart() }
        return@onUpdate
    }
    if (!marked) child(ctx.scene.find("Racer_5"), "Rider")?.let {
        marked = true
        for (n in listOf("Player") + (1..5).map { i -> "Racer_$i" }) for (h in listOf("HandL", "HandR")) child(child(ctx.scene.find(n), "Rider"), h)?.active = true
    }
    if (t < 0f || done) return@onUpdate
    t += dt
    while (step < acts.size && acts[step].at <= t) acts[step++].go(ctx)
    for (n in listOf("Player", "Racer_1")) child(ctx.scene.find(n), "Rider")?.getComponent(ScriptAnimator::class)?.state?.let { if (seen.getOrPut(n) { LinkedHashSet() }.add(it)) ctx.log.info("RidersTest: $n $it at %.2f".format(t)) }
    show(ctx)
    for (n in over.keys) if (state(ctx, n) == "cheer" && cheered.add(n)) ctx.log.info("RidersTest: $n cheers at %.2f".format(t))
    if (!movesDone && t >= (ctx.properties["seconds"]?.toFloatOrNull() ?: 30f)) { movesDone = true; moves() }
    if (!movesDone || (t < (ctx.properties["mostSeconds"]?.toFloatOrNull() ?: 100f) && (podium == null || t < podiumAt + 6.5f))) return@onUpdate
    done = true
    val p = podium
    if (p == null) fails.add("no results")
    else {
        if (p.size != 3) fails.add("the podium: $p")
        for ((n, at) in over) {
            if (n !in cheered) fails.add("$n did not cheer over the line (${state(ctx, n)})")
            if (t - at > 6f && (state(ctx, n) == "cheer") != (n in p)) fails.add("$n is ${state(ctx, n)} with the results, the podium is $p")
        }
        if (over.size < 4) fails.add("only ${over.keys} finished")
    }
    if (fails.isEmpty()) ctx.log.info("TEST Riders: PASS every move, the grips change riders, six kids, the cheer; podium $p") else fails.forEach { ctx.log.error("TEST Riders: FAIL $it") }
}

fun moves() {
    val mine = seen["Player"] ?: setOf<String>()
    for (s in listOf("riding", "throw_left", "throw_right", "tackle", "land", "fall", "on_foot")) if (s !in mine) fails.add("the player never did $s: $mine")
    if (mine.none { it.startsWith("kick_") } || mine.none { it.startsWith("hit_") }) fails.add("no kick or no hit: $mine")
    val theirs = seen["Racer_1"] ?: setOf<String>()
    if (theirs.none { it.startsWith("kick_") } || theirs.none { it.startsWith("hit_") } || "fall" !in theirs) fails.add("Racer_1 was not kicked or thrown off: $theirs")
}
