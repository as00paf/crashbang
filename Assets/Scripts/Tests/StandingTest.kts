// Last One Standing (CB-12), in two test copies of LastStanding, one `part` each:
// solo (Test_Standing): nobody touches the controls but for one jump (FeelTest).
// - TEST StandingSteal: Racer_1 takes the player's GT: the bodies change riders, only the player falls, the camera is on the
//   player, in the snow.
// - TEST StandingOff: every racer that fell is on a GT again within 5 s or out at 5.0 s; the player, who does not
//   run, is out then, for that reason, and the hint counted the seconds down.
// - TEST StandingFoot: AI riders who fell got back on by themselves in time and rode on.
// - TEST Standing: the results: out, the place left by the racers in play, time and metres, the corner counts those still in play. No place is given twice.
// duo (Test_StandingDuo): pad 1 pilots and holds "run down", pad 2 is the gunner.
// - TEST StandingDuo: both are on the GT, the gunner's pad throws; thrown off, the pilot's pad runs the two of them back on
//   within 5 s and they are still in play.
// - TEST StandingWin: when the avalanche has taken all the others, they are the last ones standing, first of six.
// @param part: String = solo
// @param slot: String = standing_test

import kotlin.math.abs

val outs = ArrayList<Map<*, *>>()
var result: Map<*, *>? = null
var resultAt = -1f
var checked = false
var racing = false
var t = 0f                                  // since GO
var duo = false

val fell = ArrayList<String>()
val offAt = HashMap<String, Float>()
var backOn = 0
var slowest = 0f                            // the longest anyone was off and came back
val wrong = ArrayList<String>()
val counted = HashSet<String>()             // the seconds the hint showed

var bodies = listOf<Int>()
var stealAt = -1f                           // the steal this test asks for
var tryAt = 14f
var stealChecked = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun body(ctx: ScriptContext, racer: String) = ctx.scene.findAll("Body").first { it.parent?.name == racer }.id
fun tell(ctx: ScriptContext, name: String, ok: Boolean, what: String) =
    if (ok) ctx.log.info("TEST $name: PASS $what") else ctx.log.error("TEST $name: FAIL $what")

fun steal(ctx: ScriptContext) {
    if (stealChecked || t < 14f) return
    if (stealAt < 0f) {                                     // until it works: an AI's kick makes it wait
        if (t >= tryAt) {
            tryAt = t + 0.4f
            val p = ctx.scene.find("Player")!!
            val r = ctx.scene.find("Racer_1")!!.getComponent(ScriptRigidBody::class)!!
            val at = p.transform.position
            r.teleport(Vector3f(at.x + 2.3f, at.y + 0.2f, at.z), Vector3f(0f, 180f, 0f))
            r.linearVelocity = Vector3f(p.getComponent(ScriptRigidBody::class)!!.linearVelocity)
            bodies = listOf(body(ctx, "Player"), body(ctx, "Racer_1"))
            fell.clear()
        } else ctx.events.emit("gt.tackle", mapOf("attacker" to "Racer_1"))
    } else if (t > stealAt + 0.7f) {
        stealChecked = true
        val now = listOf(body(ctx, "Player"), body(ctx, "Racer_1"))
        val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
        tell(ctx, "StandingSteal", now == bodies.reversed() && fell.count { it == "Player" } == 1 && "Racer_1" !in fell && cam == "Feet",
            "bodies $bodies then $now, fell $fell, camera on $cam")
    }
}

// The duo's ride: `step` counts what was done.
var step = 0
var thrown = 0
var duoOff = -1f
fun duoRide(ctx: ScriptContext) {
    when (step) {
        0 -> if (t > 12f && "Player" !in offAt) { step = 1; ctx.events.emit("gt.knock", mapOf("target" to "Player", "by" to "Player")) }
        1 -> if (duoOff >= 0f) {
            step = 2
            val gunner = ctx.scene.findAll("Gunner").any { it.active && it.parent?.name == "Player" }
            tell(ctx, "StandingDuo", duoOff > 1.4f && duoOff < 5f && gunner && thrown > 0 && outs.none { it["racer"] == "Player" },
                "back on after %.2f s, gunner on board $gunner, $thrown throws by pad 2".format(duoOff))
        }
        2 -> if (t > 22f) { step = 3; for (i in 1..5) ctx.events.emit("avalanche.caught", "Racer_$i") }
    }
}

onCreate { ctx ->
    duo = ctx.properties["part"] == "duo"
    if (duo && ctx.saves.data["duo"] != true) {              // as Play > Last One Standing > Duo does, before the scene starts
        ctx.saves.data["mode"] = "standing"
        ctx.saves.data["duo"] = true
        ctx.scene.restart()
        return@onCreate
    }
    ctx.events.on("race.state") { s -> if (s == "racing") racing = true }
    ctx.events.on("snowball.ammo") { m -> if (racing && (m as Map<*, *>)["racer"] == "Player" && (m["count"] as Number).toInt() < 3) thrown++ }
    ctx.events.on("gt.knocked_off") { n -> fell.add(n.toString()); offAt.putIfAbsent(n.toString(), t) }
    ctx.events.on("gt.reset") { n ->
        val since = offAt.remove(n.toString())
        if (since != null && outs.none { it["racer"] == n }) {
            if (n == "Player" && step == 1) duoOff = t - since
            if (t - since > 0.1f) { if (n != "Player") backOn++; slowest = maxOf(slowest, t - since) }
        }
    }
    ctx.events.on("gt.stolen") { m ->
        if (stealAt < 0f && t > 14f && (m as Map<*, *>)["thief"] == "Racer_1" && m["target"] == "Player") stealAt = t
    }
    ctx.events.on("standing.out") { m ->
        val o = m as Map<*, *>
        outs.add(o)
        val after = (o["after"] as Number).toFloat()
        if (o["reason"] == "off a GT" && abs(after - 5f) > 0.1f) wrong.add("${o["racer"]} out after $after s off")
        if (o["racer"] == "Player" && !duo) tell(ctx, "StandingOff", o["reason"] == "off a GT" && counted.containsAll(listOf("3", "2", "1")) && wrong.isEmpty(),
            "the player out (${o["reason"]}) %.2f s after the fall, the hint counted $counted, wrong $wrong".format(after))
    }
    ctx.events.on("race.finished") { m -> result = m as? Map<*, *>; resultAt = t }
}

onUpdate { ctx, dt ->
    if (!racing) return@onUpdate
    t += dt
    if (duo) duoRide(ctx) else steal(ctx)
    text(ctx, "MessageText")?.let { if (it.visible && it.key == "hud.run_standing") counted.add(it.args.firstOrNull().toString()) }
    for ((n, since) in offAt) if (t - since > 5.2f && outs.none { it["racer"] == n } && result == null) wrong.add("$n off for ${t - since} s and still in play")
    val r = result
    if (checked || r == null || t < resultAt + 4f) return@onUpdate
    // Give the AI racers of the solo round time to fall and get up.
    if (!duo && t < 75f && backOn < 2) return@onUpdate
    checked = true
    val places = outs.map { it["place"] }
    val shown = ctx.scene.find("ResultsPanel")?.getComponent(ScriptUiElement::class)?.visible == true
    val title = text(ctx, "ResultsTitle")?.key
    val distance = text(ctx, "ResultPenalties")
    val panel = shown && text(ctx, "ResultTime")?.key == "results.lasted" && distance?.key == "results.distance" && distance.visible &&
        (distance.args.firstOrNull()?.toIntOrNull() ?: 0) > 20 && text(ctx, "PositionText")?.key == "hud.alive" &&
        text(ctx, "PositionText")?.args?.firstOrNull()?.toString() == (if (r["outcome"] == "winner") 1 else (r["position"] as Number).toInt() - 1).toString()
    if (duo) {
        tell(ctx, "StandingWin", r["outcome"] == "winner" && r["position"] == 1 && places.toSet() == (2..6).toSet() && panel && title == "results.winner" && wrong.isEmpty(),
            "$r, others out $places, panel $shown $title, wrong $wrong")
        return@onUpdate
    }
    tell(ctx, "StandingFoot", backOn > 0 && slowest < 5f && wrong.isEmpty(), "$backOn times back on a GT, %.2f s at most, wrong $wrong".format(slowest))
    val mine = outs.firstOrNull { it["racer"] == "Player" }
    tell(ctx, "Standing", r["outcome"] == "out" && mine?.get("place") == r["position"] && places.toSet().size == places.size && panel && title == "results.out" &&
        text(ctx, "GateText")?.key in listOf("hud.slope", "hud.slope_avalanche"), "$r, out $places, panel $shown $title, metres ${distance?.args}")
}
