// TEST Landing (Test_Landing, input Scenarios/landing.jsonl): taking a GT by jumping onto it (CB-11). At each of the
// player's jumps this test puts a racer in their way:
// 1. a hop 2.4 m beside a wobbling racer, and 2. one right beside a steady racer, change nothing;
// 3. a held jump that comes down on a wobbling racer steals: both ride on with the other's GT, only that racer falls;
// 4. a held jump that comes down on Racer_2's empty GT, a rock 4 m ahead of it, takes it: nobody falls, the player keeps
//    their speed and rides past the rock.
// Logs "TEST Landing: PASS" or FAIL lines.

val fails = ArrayList<String>()
val stolen = ArrayList<String>()
val falls = ArrayList<String>()
val bodies = HashMap<Int, String>()             // the id of a Body part -> whose it was at the start
var jumps = 0
var since = 0f
var checked = true
var speed = 0f                                  // at the jump
var kept = 0f                                   // just after the landing
var rock = 0f

fun e(ctx: ScriptContext, n: String) = ctx.scene.find(n)!!
fun rb(ctx: ScriptContext, n: String) = e(ctx, n).getComponent(ScriptRigidBody::class)!!
fun gtOf(ctx: ScriptContext, n: String) = bodies[e(ctx, n).children.first { it.name == "Body" }.id]
fun want(ok: Boolean, why: String) { if (!ok) fails.add("jump $jumps: $why") }
fun flat(v: Vector3f) = Vector3f(v.x, 0f, v.z).length()
fun kick(ctx: ScriptContext, n: String) = ctx.events.emit("gt.kicked", mapOf("target" to n, "attacker" to "nobody"))
// Beside the player, at the same speed.
fun beside(ctx: ScriptContext, n: String, dx: Float) {
    val p = e(ctx, "Player").transform.position
    val v = rb(ctx, "Player").linearVelocity
    rb(ctx, n).teleport(Vector3f(p.x + dx, p.y, p.z), Vector3f(0f, 180f, 0f))
    rb(ctx, n).linearVelocity = Vector3f(v.x, -flat(v) * 0.21f, v.z)
}

fun jumped(ctx: ScriptContext) {
    jumps++
    since = 0f
    checked = false
    val v = rb(ctx, "Player").linearVelocity
    speed = flat(v)
    when (jumps) {
        1 -> { beside(ctx, "Racer_1", 2.4f); kick(ctx, "Racer_1") }
        2 -> beside(ctx, "Racer_1", 1.3f)
        3 -> {
            beside(ctx, "Racer_1", 1.3f)
            // Its wobble carries it some 0.4 m away during the flight, just out of reach (`landSide` 1.6 m): it comes a little nearer instead.
            rb(ctx, "Racer_1").linearVelocity = rb(ctx, "Racer_1").linearVelocity.add(-0.4f, 0f, 0f)
            kick(ctx, "Racer_1")
        }
        4 -> {
            ctx.events.emit("gt.knock", mapOf("target" to "Racer_2", "by" to "Racer_2"))
            val p = e(ctx, "Player").transform.position
            fun ahead(d: Float) = Vector3f(p.x + v.x / speed * d, 0f, p.z + v.z / speed * d).also {
                it.y = ctx.physics.raycastHit(Vector3f(it.x, p.y + 5f, it.z), Vector3f(it.x, p.y - 60f, it.z))!!.point.y
            }
            val at = ahead(speed * 1.35f)
            rb(ctx, "Racer_2").teleport(at.add(0f, 0.45f, 0f), Vector3f(0f, 180f, 0f))
            rb(ctx, "Racer_2").linearVelocity = Vector3f()
            val r = ahead(speed * 1.35f + 4f)
            ctx.scene.spawnPrimitive("cube", r.add(0f, 0.4f, 0f), e(ctx, "Obstacles"), "static")
            rock = r.z
        }
    }
}

fun check(ctx: ScriptContext) {
    checked = true
    val mine = gtOf(ctx, "Player")
    when (jumps) {
        1, 2 -> want(stolen.isEmpty() && falls.isEmpty(), "no landing, no steal: $stolen, fell $falls")
        3 -> {
            want(stolen == listOf("Player Racer_1 false"), "steals $stolen")
            want(falls == listOf("Racer_1"), "fell $falls")
            want(mine == "Racer_1" && gtOf(ctx, "Racer_1") == "Player", "the player sits on the GT of $mine")
            want(flat(rb(ctx, "Player").linearVelocity) > speed * 0.7f, "rides on at ${flat(rb(ctx, "Player").linearVelocity)} m/s, jumped at $speed")
        }
        4 -> {
            want(stolen.lastOrNull() == "Player Racer_2 true" && stolen.size == 2, "takes $stolen")
            want(falls == listOf("Racer_1", "Racer_2"), "fell $falls")
            want(mine == "Racer_2" && gtOf(ctx, "Racer_2") == "Racer_1", "the player sits on the GT of $mine")
            want(kept > speed * 0.7f, "landed on the empty GT at $kept m/s, jumped at $speed")
            want(e(ctx, "Player").transform.position.z < rock - 5f, "should be past the rock at $rock: z ${e(ctx, "Player").transform.position.z}")
            if (fails.isEmpty()) ctx.log.info("TEST Landing: PASS $stolen, jumped at %.1f m/s, rode on at %.1f".format(speed, kept))
            else fails.forEach { ctx.log.error("TEST Landing: FAIL $it") }
        }
    }
}

onCreate { ctx ->
    for (n in listOf("Player", "Racer_1", "Racer_2")) bodies[e(ctx, n).children.first { it.name == "Body" }.id] = n
    ctx.events.on("gt.hop") { m -> if ((m as Map<*, *>)["attacker"] == "Player") jumped(ctx) }
    ctx.events.on("gt.knocked_off") { n -> falls.add(n.toString()) }
    ctx.events.on("gt.stolen") { m -> (m as Map<*, *>).let { stolen.add("${it["thief"]} ${it["target"]} ${it["take"]}"); kept = -1f } }
}

onUpdate { ctx, dt ->
    since += dt
    if (kept < 0f) kept = flat(rb(ctx, "Player").linearVelocity)
    if (!checked && since > (if (jumps < 3) 1.4f else 2.6f)) check(ctx)
}
