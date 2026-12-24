// TEST Standing: Last One Standing (Test_Standing: a copy of LastStanding). The idle player is put out (the
// avalanche or three knock-offs) and the race publishes its result: outcome "out", the position the racers still
// in play left for it, a time. Then the results panel shows "You are out!" and the HUD counted lives and racers in
// play. TEST StandingSteal: Racer_1 takes the player's GT: the player pays a life, the thief none, the camera is on
// the player, in the snow. TEST StandingFoot: riders who fell with lives left got on a GT again by themselves, the idle
// player did not, and the avalanche caught them on foot, not their GT. Racers go out one by one: no place is given twice.

val out = ArrayList<Map<*, *>>()
var result: Map<*, *>? = null
var resultAt = -1f
var checked = false

var bodies = listOf<Int>()
var stealAt = -1f                   // the steal this test asks for
var tryAt = 12f
var stealChecked = false
val fell = ArrayList<String>()
fun body(ctx: ScriptContext, racer: String) = ctx.scene.findAll("Body").first { it.parent?.name == racer }.id

fun steal(ctx: ScriptContext) {
    val e = ctx.time.elapsed
    if (stealChecked || e < 12f) return
    if (stealAt < 0f) {                                     // until it works: an AI's kick makes it wait
        if (e >= tryAt) {
            tryAt = e + 0.4f
            val p = ctx.scene.find("Player")!!
            val r = ctx.scene.find("Racer_1")!!.getComponent(ScriptRigidBody::class)!!
            val at = p.transform.position
            r.teleport(Vector3f(at.x + 2.3f, at.y + 0.2f, at.z), Vector3f(0f, 180f, 0f))
            r.linearVelocity = Vector3f(p.getComponent(ScriptRigidBody::class)!!.linearVelocity)
            bodies = listOf(body(ctx, "Player"), body(ctx, "Racer_1"))
            fell.clear()
        } else ctx.events.emit("gt.tackle", mapOf("attacker" to "Racer_1"))
    } else if (e > stealAt + 0.7f) {
        stealChecked = true
        val now = listOf(body(ctx, "Player"), body(ctx, "Racer_1"))
        val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
        if (now == bodies.reversed() && fell.count { it == "Player" } == 1 && "Racer_1" !in fell && cam == "Feet")
            ctx.log.info("TEST StandingSteal: PASS the GTs changed riders, only the player fell, lives ${text(ctx, "GateText")?.args}")
        else ctx.log.error("TEST StandingSteal: FAIL bodies $bodies then $now, fell $fell, camera on $cam")
    }
}

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)

var up = 0
val off = HashSet<String>()
var caughtOnFoot = false
var feetZ = 0f

onCreate { ctx ->
    ctx.events.on("gt.on_foot") { m -> if ((m as Map<*, *>)["racer"] == "Player") feetZ = ((m["at"] as List<*>)[2] as Number).toFloat() }
    ctx.events.on("gt.knocked_off") { n -> off.add(n.toString()) }
    ctx.events.on("gt.seated") { m -> if (off.remove((m as Map<*, *>)["racer"].toString())) up++ }
    ctx.events.on("avalanche.caught") { n ->
        val z = ctx.scene.find("Avalanche")!!.transform.position.z
        if (n == "Player") caughtOnFoot = "Player" in off && kotlin.math.abs(feetZ - z) < 9f
    }
    ctx.events.on("gt.knocked_off") { n -> fell.add(n.toString()) }
    ctx.events.on("gt.stolen") { m ->
        if (stealAt < 0f && ctx.time.elapsed > 12f && (m as Map<*, *>)["thief"] == "Racer_1" && m["target"] == "Player") stealAt = ctx.time.elapsed
    }
    ctx.events.on("standing.out") { m -> (m as? Map<*, *>)?.let { out.add(it) } }
    ctx.events.on("race.finished") { m -> result = m as? Map<*, *>; resultAt = ctx.time.elapsed }
}

onUpdate { ctx, _ ->
    steal(ctx)
    val r = result
    if (checked || r == null || ctx.time.elapsed < resultAt + 4f) return@onUpdate
    checked = true
    if (up > 0 && caughtOnFoot) ctx.log.info("TEST StandingFoot: PASS $up times back on a GT, the player caught on foot")
    else ctx.log.error("TEST StandingFoot: FAIL $up times back on a GT, player off ${"Player" in off}, caught there $caughtOnFoot")
    val places = out.map { it["place"] }
    val panel = ctx.scene.find("ResultsPanel")?.getComponent(ScriptUiElement::class)
    val position = (r["position"] as? Number)?.toInt() ?: -1
    val mine = out.firstOrNull { it["racer"] == "Player" }
    val ok = r["outcome"] == "out" && mine != null && mine["place"] == position && places.toSet().size == places.size &&
        panel?.visible == true && text(ctx, "ResultsTitle")?.key == "results.out" &&
        text(ctx, "ResultTime")?.key == "results.lasted" && text(ctx, "PositionText")?.key == "hud.alive" &&
        text(ctx, "GateText")?.key == "hud.lives"
    if (ok) ctx.log.info("TEST Standing: PASS player out in place $position, others out $places")
    else ctx.log.error("TEST Standing: FAIL result $r, out $out, panel ${panel?.visible}, title ${text(ctx, "ResultsTitle")?.key}")
}
