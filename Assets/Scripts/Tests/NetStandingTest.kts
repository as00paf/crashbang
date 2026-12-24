// TEST NetStanding (Test_NetStanding: a copy of LastStanding whose online GTs ride by themselves): on every game
// - NetWatch: once this player is out while others ride, the camera follows a GT still in play;
// - NetSlope (CB-12): this game built the same slope as the host: the first 10 chunks, their pieces' places in the sums (slope.chunk);
// - NetLate (CB-12): the rider of Net_2 is thrown off and never gets near a GT (this test moves theirs away): every game sees
//   them out 5 s later, not before, by their own game's word;
// - NetFinish: when the round is over every crew has a place of its own, the panel shows, and
//   the list is the same on every game (Tools/net_test.py compares them).
// - NetDuoSteal (duos): the pilot of Net_1 rides up beside Net_2 and their gunner, from their own game, steals its GT: on
//   every game both riders of both duos sit on the GT the steals say;
// - NetDuo (duos): the gunner threw from this player's GT and both players saw it, a gunner sits on every GT.
// Events in: snowball.thrown, race.racer_finished, results.shown.

val gone = HashSet<String>()
var watchIn = -1f
var watched = false
var shown = false
var checked = false

fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun crews(ctx: ScriptContext) = ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>) ?: listOf<Any?>()
fun me(ctx: ScriptContext) = "Net_" + (crews(ctx).indexOfFirst { c -> (c as List<*>).any { (it as Number).toInt() == ctx.net.localPlayer.id } } + 1)

var gunned = 0              // duos: the gunner's throws from this player's GT, as this game saw them

// The slope as numbers: the same on every game.
var slope = 17L
var chunks = 0
var slopeTold = false
fun sameSlope(ctx: ScriptContext) {
    if (slopeTold || chunks < 10) return
    val host = (ctx.net.shared["test.slope"] as? String)
    if (host == null) { if (ctx.net.isHost) ctx.net.shared["test.slope"] = "$slope"; return }
    slopeTold = true
    if (host == "$slope") ctx.log.info("TEST NetSlope: PASS seed ${(ctx.net.shared["match"] as Map<*, *>)["seed"]}, 10 chunks $slope")
    else ctx.log.error("TEST NetSlope: FAIL the host's 10 chunks are $host, here $slope")
}

// Net_2 thrown off for good.
var raceT = 0f
var lateFell = -1f
var lateOut = -1f
var lateTold = false
fun late(ctx: ScriptContext) {
    val e = ctx.scene.find("Net_2") ?: return
    val crew = (crews(ctx).getOrNull(1) as? List<*>)?.map { (it as Number).toInt() } ?: return
    val pilot = crew.firstOrNull { ctx.net.player(it) != null } == ctx.net.localPlayer.id
    if (pilot && raceT > 30f && lateFell < 0f && "Net_2" !in gone) ctx.events.emit("gt.knock", mapOf("target" to "Net_2", "by" to "Net_2"))
    if (pilot && lateFell >= 0f && lateOut < 0f) {
        // Back up the run, further than anyone runs in 5 s; the snow there is still there.
        val z = e.transform.position.z + 45f
        val y = e.transform.position.y
        if (away == null) away = ctx.physics.raycastHit(Vector3f(0f, y + 60f, z), Vector3f(0f, y - 60f, z))?.let { Vector3f(0f, it.point.y + 0.4f, z) }
        away?.let { p -> e.getComponent(ScriptRigidBody::class)?.let { it.teleport(p, Vector3f(0f, 180f, 0f)); it.linearVelocity = Vector3f() } }
    }
    if (lateOut < 0f || lateTold) return
    lateTold = true
    val s = lateOut - lateFell
    if (s > 4.4f && s < 6.2f) ctx.log.info("TEST NetLate: PASS Net_2 out %.2f s after the fall, as seen here".format(s))
    else ctx.log.error("TEST NetLate: FAIL Net_2 out %.2f s after the fall, as seen here".format(s))
}
var away: Vector3f? = null

onCreate { ctx ->
    ctx.events.on("slope.chunk") { m ->
        if (chunks >= 10) return@on
        chunks++
        val map = m as Map<*, *>
        for (k in listOf("z1", "y1", "x")) slope = slope * 31 + Math.round((map[k] as Number).toFloat() * 100f)
        for (p in map["powder"] as List<*>) for (v in p as List<*>) slope = slope * 31 + Math.round((v as Number).toFloat() * 100f)
    }
    ctx.events.on("gt.knocked_off") { n -> if (n == "Net_2" && raceT > 30f && lateFell < 0f) lateFell = raceT }
    ctx.events.on("race.racer_finished") { n -> if (n == "Net_2" && lateFell >= 0f && lateOut < 0f) lateOut = raceT }
    ctx.events.on("race.state") { s -> racing = s == "racing" }
    ctx.events.on("gt.stolen") { m ->
        val thief = (m as Map<*, *>)["thief"].toString()
        val target = m["target"].toString()
        steals.add("$thief takes $target")
        if (sled.isNotEmpty()) sled[thief] = sled.getValue(target).also { sled[target] = sled.getValue(thief) }
        stealCheckIn = 1f
    }
    ctx.events.on("snowball.thrown") { m ->
        val map = m as? Map<*, *> ?: return@on
        val crew = crews(ctx).getOrNull(me(ctx).removePrefix("Net_").toInt() - 1) as? List<*>
        if (map["thrower"] == me(ctx) && crew?.size == 2 && (map["by"] as Number).toInt() == (crew[1] as Number).toInt()) gunned++
    }
    ctx.events.on("race.racer_finished") { n -> gone.add(n.toString()); if (n == me(ctx)) watchIn = 0.5f }
    ctx.events.on("results.shown") { shown = true }
}

var racing = false
var tryIn = 10f
var stealCheckIn = -1f
var stealTold = false
val steals = ArrayList<String>()
val sled = HashMap<String, Int>()           // GT -> the id of the Body its riders should sit on
fun parts(ctx: ScriptContext, gt: String, name: String) = ctx.scene.findAll(name).filter { it.parent?.name == gt }

fun duoSteal(ctx: ScriptContext, dt: Float) {
    if (!racing || crews(ctx).any { (it as List<*>).size != 2 }) return
    if (sled.isEmpty()) for (i in crews(ctx).indices) sled["Net_${i + 1}"] = parts(ctx, "Net_${i + 1}", "Body").single().id
    val seat = (crews(ctx)[0] as List<*>).map { (it as Number).toInt() }.indexOf(ctx.net.localPlayer.id)
    val me = ctx.scene.find("Net_1")!!
    val other = ctx.scene.find("Net_2")!!
    tryIn -= dt
    if (seat >= 0 && tryIn <= 0f && steals.none { it.startsWith("Net_1 ") }) {
        val p = other.transform.position
        if (seat == 1 && me.transform.position.distance(p) < 4f) ctx.events.emit("gt.tackle", mapOf("attacker" to "Net_1"))
        if (seat == 0) {
            tryIn = 2f
            val body = me.getComponent(ScriptRigidBody::class)!!
            body.teleport(Vector3f(p.x + (if (p.x > 0f) -2.4f else 2.4f), p.y + 0.2f, p.z), Vector3f(0f, 180f, 0f))
            body.linearVelocity = Vector3f(other.getComponent(ScriptRigidBody::class)!!.linearVelocity)
        }
    }
    if (stealCheckIn <= 0f || stealTold) return
    stealCheckIn -= dt
    if (stealCheckIn > 0f || steals.none { it.startsWith("Net_1 ") }) return
    stealTold = true
    val wrong = sled.keys.filter { n -> parts(ctx, n, "Body").map { it.id } != listOf(sled[n]) || parts(ctx, n, "Gunner").none { it.active } || parts(ctx, n, "Rider").size != 1 }
    if (wrong.isEmpty()) ctx.log.info("TEST NetDuoSteal: PASS $steals")
    else ctx.log.error("TEST NetDuoSteal: FAIL after $steals: wrong $wrong")
}

var t = 0f
var thrown = false

onUpdate { ctx, dt ->
    if (!ctx.net.isOnline) return@onUpdate
    t += dt
    if (racing) raceT += dt
    sameSlope(ctx)
    late(ctx)
    duoSteal(ctx, dt)
    // A riding-by-itself gunner throws only at someone close ahead: one throw for sure.
    if (!thrown && t > 12f) {
        thrown = true
        val crew = crews(ctx).getOrNull(me(ctx).removePrefix("Net_").toInt() - 1) as? List<*>
        if (crew?.size == 2 && (crew[1] as Number).toInt() == ctx.net.localPlayer.id) ctx.events.emit("snowball.throw", mapOf("thrower" to me(ctx)))
    }
    if (watchIn > 0f) {
        watchIn -= dt
        val riding = crews(ctx).indices.map { "Net_${it + 1}" }.filter { it !in gone }
        if (watchIn <= 0f && !watched && riding.isNotEmpty()) {
            watched = true
            val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
            if (cam in riding) ctx.log.info("TEST NetWatch: PASS ${me(ctx)} is out and watches $cam")
            else ctx.log.error("TEST NetWatch: FAIL ${me(ctx)} is out, camera on $cam, riding $riding")
        }
    }
    if (checked || !shown) return@onUpdate
    checked = true
    val duos = crews(ctx).all { (it as List<*>).size == 2 }
    if (duos) {
        val board = ctx.scene.findAll("Gunner").count { it.active }
        if (gunned > 0 && board == crews(ctx).size) ctx.log.info("TEST NetDuo: PASS $gunned throws by the gunner of ${me(ctx)}, $board gunners on board")
        else ctx.log.error("TEST NetDuo: FAIL $gunned throws by the gunner of ${me(ctx)}, $board gunners on board")
    }
    val rows = ((ctx.net.shared["standing"] as? List<*>) ?: listOf<Any?>()).map { r -> (r as List<*>).map { (it as Number).toInt() } }
    val n = crews(ctx).size
    val last = ctx.scene.find("StandingRow$n")?.getComponent(ScriptUiText::class)
    val ok = rows.size == n && rows.map { it[3] }.toSet() == (1..n).toSet() && rows.all { it[1] != 0 } &&
        rows.count { it[1] == 2 } == 1 && rows.first { it[1] == 2 }[3] == 1 && ui(ctx, "OnlineResults")?.visible == true && last?.visible == true && last.args[0] == "$n"
    if (ok) ctx.log.info("TEST NetFinish: PASS $rows, last row ${last?.args}")
    else ctx.log.error("TEST NetFinish: FAIL $rows, last row ${last?.args}")
}
