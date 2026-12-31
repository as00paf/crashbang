// Test (Test_Brawl): the player rides beside Racer_1; the input timeline kicks twice (the second kick lands while
// Racer_1 still wobbles: knocked off), then tackles once this test put Racer_1 back beside (a steal: the player takes its
// GT and speed, Racer_1 falls and gets on the player's) and once with nobody in reach (a miss: the player falls). Logs "TEST Brawl: PASS" or FAIL lines.
// Events in: brawl.result, gt.knocked_off, gt.stolen.
// @param seconds: Float = 14.8

val results = ArrayList<String>()
val knocked = ArrayList<String>()
val fails = ArrayList<String>()
val before = HashMap<String, ScriptEntity>()     // "<racer>/<part>" as the ride started
val sled = listOf("Body", "Frame", "RunnerL", "RunnerR", "Ski", "Strut", "Steer", "Brake", "Grips")
val seat = Vector3f()
var stolenAt = -1f
var stolenZ = 0f
var beside = false
var sat = false
var back = false
fun child(ctx: ScriptContext, racer: String, name: String) = ctx.scene.findAll(name).filter { it.parent?.name == racer }
fun z(ctx: ScriptContext, name: String) = ctx.scene.find(name)!!.transform.position.z
var t = 0f
var done = false

onCreate { ctx ->
    ctx.events.on("brawl.result") { m ->
        val map = m as Map<*, *>
        if (map["attacker"] == "Player") results.add("${map["kind"]} ${map["result"]}")
    }
    ctx.events.on("gt.knocked_off") { n -> knocked.add(n.toString()) }
    ctx.events.on("gt.stolen") { m ->
        val map = m as Map<*, *>
        if (map["thief"] == "Player" && stolenAt < 0f) { stolenAt = t; stolenZ = minOf(z(ctx, "Player"), z(ctx, "Racer_1")) }
        val p = ctx.scene.find("Player")!!.transform.position
        val r = ctx.scene.find("Racer_1")!!.transform.position
        if (map["thief"] == "Player") ctx.log.info("BrawlTest: steal, Player at z %.1f, Racer_1 thrown off at z %.1f".format(p.z, r.z))
    }
}

onUpdate { ctx, dt ->
    t += dt
    if (before.isEmpty()) {                  // Riders.kts put the riders there
        for (r in listOf("Player", "Racer_1")) for (p in sled + "Rider") before["$r/$p"] = child(ctx, r, p).first()
        seat.set(before["Player/Rider"]!!.transform.position)
    }
    if (!beside && t > 10.6f) {              // just before the tackle of the input (frame 650)
        beside = true
        val p = ctx.scene.find("Player")!!
        val r = ctx.scene.find("Racer_1")!!.getComponent(ScriptRigidBody::class)!!
        r.teleport(Vector3f(p.transform.position).add(2.4f, 0.1f, 0f), Vector3f(0f, 180f, 0f))
        r.linearVelocity = Vector3f(p.getComponent(ScriptRigidBody::class)!!.linearVelocity)
    }
    if (!sat && stolenAt >= 0f && t > stolenAt + 0.8f) {
        sat = true
        for ((r, other) in listOf("Player" to "Racer_1", "Racer_1" to "Player")) {
            for (p in sled) if (child(ctx, r, p).map { it.id } != listOf(before["$other/$p"]!!.id)) fails.add("$r should sit on the $p of $other")
            if (child(ctx, r, "Rider").map { it.id } != listOf(before["$r/Rider"]!!.id)) fails.add("$r should keep its own rider")
        }
        val sits = before["Player/Rider"]!!.transform.position
        if (kotlin.math.abs(sits.y - seat.y) > 0.01f || kotlin.math.abs(sits.x) > 0.01f) fails.add("the thief should sit after the leap: $sits")
        if (before["Racer_1/Rider"]!!.transform.position.distance(seat) < 0.3f) fails.add("the thrown rider should be in the snow")
        if (z(ctx, "Player") > stolenZ) fails.add("the thief should ride on from the target's place")
    }
    if (!back && stolenAt >= 0f && t > stolenAt + 2.5f) {
        back = true
        if (before["Racer_1/Rider"]!!.transform.position.distance(seat) > 0.15f) fails.add("the thrown rider should sit again")      // or crouch in a tuck
        if (z(ctx, "Racer_1") > stolenZ + 5f) fails.add("the thrown rider should get on the GT left there, not go back up")
        val r = ctx.scene.find("Racer_1")!!            // out of reach, for the tackle that misses
        r.getComponent(ScriptRigidBody::class)!!.teleport(Vector3f(r.transform.position.x, 0.8f, 0f), null)
        ctx.log.info("BrawlTest: 2.5 s after the steal Player at z %.1f, Racer_1 at z %.1f".format(z(ctx, "Player"), z(ctx, "Racer_1")))
    }
    if (done || t < (ctx.properties["seconds"]?.toFloatOrNull() ?: 14.8f)) return@onUpdate
    done = true
    ctx.log.info("BrawlTest: results $results, knocked off $knocked")
    if (!back) fails.add("no steal")
    if (results.count { it == "kick hit" } < 2) fails.add("two kicks should hit")
    if ("Racer_1" !in knocked) fails.add("the second kick (Racer_1 wobbling) should knock Racer_1 off")
    if ("tackle steal" !in results) fails.add("a tackle beside Racer_1 should steal")
    if ("tackle miss" !in results) fails.add("a tackle with nobody in reach should miss")
    if ("Player" !in knocked) fails.add("a missed tackle should knock the player off")
    if (fails.isEmpty()) ctx.log.info("TEST Brawl: PASS") else fails.forEach { ctx.log.error("TEST Brawl: FAIL $it") }
}
