// An online race (CB-6), on the entity NetRace of each race scene. Offline it only parks the pool of online GTs.
// The match comes from the lobby (Online.kts): ctx.net.shared["match"] {mode, mountain, crews}; crew i rides Net_<i+1>.
// - Start: the offline GTs are parked away, the crews' GTs take the grid, the camera follows this player's. Once every player loaded the scene the host writes "go", the match time of GO.
// - Who decides what: each player's own game rides their GT and judges what happens to it (obstacles,
//   gates, falls, the avalanche, the finish). An attack counts as the attacker saw it: their game claims it, the host
//   checks the claim (it is that player's GT, the target is near enough, not too often) and tells everyone.
//   Scripts send through net.act (Map event/data); the host's answer is the event itself, on every game.
// - Poses: a GT's pilot is the first player of its crew who is still here. Their game sends its pose to the host 20 times
//   a second, the host passes every pose on, and the other games move that GT along them a little behind (interpolated;
//   a jump of more than 8 m is not slid through). A pose names the GT its rider sits on: after a steal (gt.steal, in the
//   same order on every game) both GTs go on from the places the thief saw, and poses sent before the steal are dropped. While its rider is off it (CB-10), a pose also
//   says where they are on foot: the other games tell it on as gt.on_foot, and gt.seated when it stops. The engine's own replication (NetworkIdentity) is not used: in the
//   exported game it does not start for a scene loaded with ctx.net.loadScene (reported, CB-6).
// - Results: each game sends its own player's time ("race.result"); the host checks it against its own clock and what
//   it saw, and writes shared "results": a list of [crew, ms, missed gates], best first.
// - A player who leaves: their GT goes away (racer.gone). The host leaves or the connection drops: back to the title
//   screen with a message (net.notice).
// - The pause menu does not pause an online race; its Restart row is hidden.
// The panel OnlineResults (standings, back to the lobby (host), leave) replaces the results panel, on the same modal canvas (Hud.kts).
// Events in: course.line, net.*, net.act, results.shown, ui.clicked, game.pause_requested, and the player's own GT states (below).
// Events out: gt.on_foot, gt.seated (the other games' riders), racer.gone (GT name), the relayed events, race.message (Map key/args).
// @param offline: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param pool: Int = 8
// @param grid: String =
// @param lobbyScene: String = Title

import kotlin.math.abs

// What a GT's own game already did to it: the others are told.
val states = listOf("gt.knocked_off", "gt.reset", "gt.reset_manual", "gt.big_jump", "avalanche.caught", "standing.late", "snowball.thrown", "gt.landed")
// Who a state is about: a name, or a map with one.
fun actor(data: Any?) = (data as? Map<*, *>)?.let { it["thrower"] ?: it["racer"] } ?: data
// Attacks: they happen when the host says so. event -> the key naming who does it, the reach in m, seconds between two.
// The reach allows for the delay: at 30 m/s and 0.3 s each way, two GTs side by side on one screen are 18 m apart here.
class Rule(val actor: String, val reach: Float, val every: Float)
val attacks = mapOf("snowball.hit" to Rule("thrower", 90f, 0.05f), "gt.kicked" to Rule("attacker", 30f, 0.8f),
    "gt.knock" to Rule("by", 35f, 0f), "gt.steal" to Rule("thief", 35f, 0.5f))

// The course line (Course.kts, CB-19): how far down the run a place is, how far right of its middle, and the way down there (x, z).
// Without one the run goes straight down -Z.
var bends = false
var way: (Vector3f) -> FloatArray = { floatArrayOf(-it.z, it.x, 0f, -1f) }
@Suppress("UNCHECKED_CAST")
fun watchLine(ctx: ScriptContext) {
    ctx.events.on("course.line") { m ->
        val map = m as? Map<*, *> ?: return@on
        bends = true
        way = map["at"] as (Vector3f) -> FloatArray
    }
    ctx.events.emit("course.ask", null)
}

var online = false
var crews: List<List<Int>> = listOf()
var mode = "trial"
var mine = -1                         // this player's crew
var relaying = false                  // an event from the network, not to send back
val lastAct = HashMap<String, Float>()
val lastSteal = HashMap<String, Float>()
val gone = HashSet<Int>()
val off = HashSet<String>()            // GTs whose rider is off
val feet = HashMap<String, List<Float>>()       // where those riders are: x, y, z, facing
val names = HashMap<Int, String>()    // crew -> its riders, kept for when they are gone
var t = 0f
var ready = false
var shown = false
var goIn = -1f                        // seconds until the menu opens: the music fades out first
var goAll = false

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun lobbyScene(ctx: ScriptContext) = ctx.properties["lobbyScene"]?.takeIf { it.isNotEmpty() } ?: "Title"
fun gtName(crew: Int) = "Net_${crew + 1}"
fun gt(ctx: ScriptContext, crew: Int) = ctx.scene.find(gtName(crew))
fun crewOf(id: Int) = crews.indexOfFirst { id in it }
fun crewNamed(name: Any?) = (name?.toString()?.removePrefix("Net_")?.toIntOrNull() ?: 0) - 1
fun num(v: Any?) = (v as? Number)?.toFloat() ?: 0f
fun netName(ctx: ScriptContext, id: Int) =
    (ctx.net.player(id)?.data?.get("name")?.toString() ?: "Player ${id + 1}").take(16)
fun crewName(ctx: ScriptContext, crew: Int): String {
    val here = crews.getOrNull(crew)?.filter { ctx.net.player(it) != null } ?: listOf()
    if (here.isNotEmpty()) names[crew] = here.joinToString(" + ") { netName(ctx, it) }
    return names[crew] ?: "-"
}

fun formatTime(ms: Int): String {
    val cs = ms / 10
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

// A GT nobody rides: far below the mountain, held by no gravity. Disabling it is not enough: the engine keeps simulating
// a disabled entity's body, which then slides down the run unseen and in everyone's way (reported).
fun park(e: ScriptEntity, i: Int) {
    e.getComponent(ScriptRigidBody::class)?.let {
        it.gravityScale = 0f
        it.teleport(Vector3f(400f + 6f * i, -300f, 0f), null)
    }
    e.active = false
}

// The start place of a crew: "x:y:z;..." in the property grid.
fun place(ctx: ScriptContext, crew: Int): Vector3f? {
    val p = ctx.properties["grid"]?.split(";")?.getOrNull(crew)?.split(":")?.mapNotNull { it.toFloatOrNull() } ?: return null
    return if (p.size == 3) Vector3f(p[0], p[1], p[2]) else null
}

fun toGrid(ctx: ScriptContext, crew: Int) {
    val body = gt(ctx, crew)?.getComponent(ScriptRigidBody::class) ?: return
    body.gravityScale = 1f
    place(ctx, crew)?.let { body.teleport(it, Vector3f(0f, 180f, 0f)) }
}

fun emit(ctx: ScriptContext, event: String, data: Any?) {
    relaying = true
    ctx.events.emit(event, data)
    relaying = false
}

// Host: whether a player's claim can be true.
fun allowed(ctx: ScriptContext, from: Int, event: String, data: Any?): Boolean {
    val crew = crewOf(from)
    if (crew < 0) return false
    if (event in states) return gtName(crew) == actor(data)
    val rule = attacks[event] ?: return false
    val map = data as? Map<*, *> ?: return false
    if (map[rule.actor] != gtName(crew)) return false
    val me = gt(ctx, crew) ?: return false
    val other = ctx.scene.find(map["target"].toString()) ?: return false
    val at = feet[gtName(crew)]?.takeIf { gtName(crew) in off }?.let { Vector3f(it[0], it[1], it[2]) } ?: me.transform.position
    if (at.distance(other.transform.position) > rule.reach) return false
    if (event == "gt.steal" && (map["take"] == true) != (map["target"] in off)) return false      // on or off it again meanwhile
    val key = "$from $event"
    if (t - (lastAct[key] ?: -9f) < rule.every) return false
    if (event == "gt.steal") {              // two riders lunging at one GT: the first one has it
        val both = listOf(gtName(crew), map["target"].toString())
        if (both.any { t - (lastSteal[it] ?: -9f) < 1f }) return false
        for (n in both) lastSteal[n] = t
    }
    lastAct[key] = t
    return true
}

// Host: a player's act, passed on. The player's own game already did a state, so it does not get it back.
fun relay(ctx: ScriptContext, from: Int, event: String, data: Any?) {
    if (!allowed(ctx, from, event, data)) {
        ctx.log.info("NetRace: refused $event from player $from")
        return
    }
    for (p in ctx.net.players) {
        if (event in states && p.id == from) continue
        if (p.isLocal) emit(ctx, event, data)
        else ctx.net.send("ev", mapOf("event" to event, "data" to data), p.id)
    }
}

fun act(ctx: ScriptContext, event: String, data: Any?) {
    if (ctx.net.isHost) relay(ctx, ctx.net.localPlayer.id, event, data)
    else ctx.net.send("act", mapOf("event" to event, "data" to data))
}

fun raceTime(ctx: ScriptContext): Float {
    val go = (ctx.net.shared["go"] as? Number)?.toDouble() ?: return -1f
    return (ctx.net.time - go).toFloat()
}

// Host: a finish. The player's own clock gives the time (no network delay in it) if it fits what the host sees.
fun takeResult(ctx: ScriptContext, from: Int, data: Any?) {
    val map = data as? Map<*, *> ?: return
    val crew = crewOf(from)
    val list = (ctx.net.shared["results"] as? List<*>) ?: listOf<Any?>()
    if (crew < 0 || list.any { num((it as? List<*>)?.get(0)).toInt() == crew }) return
    val now = raceTime(ctx)
    val finish = way(ctx.scene.find("Finish")?.transform?.position ?: return)[0]
    val down = way(gt(ctx, crew)?.transform?.position ?: return)[0]
    var ride = num(map["ride"])
    if (down < finish - 60f) { ctx.log.warn("NetRace: a finish from player $from who is ${finish - down} m from it: refused"); return }
    if (ride > now + 0.5f || ride < now - 3f) {
        ctx.log.warn("NetRace: player $from rode $ride s, the host's clock says $now: the host's counts")
        ride = now
    }
    val missed = num(map["missed"]).toInt().coerceIn(0, 50)
    val extra = num(map["extra"]).coerceAtLeast(-20f)           // resets, less the big jumps
    val ms = Math.round((ride + missed * 5f + extra) * 1000f)
    val next = (list + listOf(listOf(crew, ms, missed))).sortedBy { num((it as List<*>)[1]) }
    ctx.net.shared["results"] = next
    ctx.log.info("NetRace: ${gtName(crew)} finished in ${formatTime(ms)}, results $next")
}

// To the menu once the music is out; `all`: the host takes everyone along.
fun out(ctx: ScriptContext, all: Boolean) {
    // From the pause menu, which freezes the game once it is offline: now, or no onUpdate counts down.
    if (!all && (ctx.game.paused || ui(ctx, "PauseMenu")?.visible == true)) { ctx.scene.load(lobbyScene(ctx)); return }
    if (goIn >= 0f) { goAll = goAll && all; return }
    goIn = 0.4f
    goAll = all
    ctx.events.emit("music.leave", goIn)
}

fun leave(ctx: ScriptContext, notice: String?) {
    ctx.saves.data["net.notice"] = notice
    if (ctx.net.isOnline) ctx.net.leave()
    online = false
    out(ctx, false)
}

fun showStandings(ctx: ScriptContext) {
    if (!shown) return
    val results = (ctx.net.shared["results"] as? List<*>)?.mapNotNull { it as? List<*> } ?: listOf()
    val done = results.map { num(it[0]).toInt() }
    val standing = mode != "trial"                      // Last One Standing: [crew, ms, place], the ones in play first
    val finished = results.mapIndexed { i, it -> Triple(num(it[0]).toInt(), formatTime(num(it[1]).toInt()), if (standing) num(it[2]).toInt() else i + 1) }
    val others = crews.indices.filter { it !in done }.map { Triple(it, if (it in gone) "@online.left" else "@online.riding", 0) }
    val rows = if (standing) others + finished else finished + others
    for (i in 1..16) {
        val line = text(ctx, "StandingRow$i") ?: continue
        val r = rows.getOrNull(i - 1)
        line.visible = r != null
        if (r != null) {
            line.args = listOf(if (r.third > 0) r.third.toString() else "-", crewName(ctx, r.first), r.second)
            line.color = if (r.first == mine) Vector4f(1f, 0.78f, 0.17f, 1f) else Vector4f(1f, 1f, 1f, 1f)
        }
    }
    val over = rows.none { it.second == "@online.riding" }
    text(ctx, "StandingStatus")?.key = if (ctx.net.isHost) (if (over) "online.all_done" else "online.still_riding") else "online.host_decides"
}

// The pilot of a crew: its first player who is still here.
fun pilot(ctx: ScriptContext, crew: Int) = crews.getOrNull(crew)?.firstOrNull { ctx.net.player(it) != null }
fun rides(ctx: ScriptContext, crew: Int) = pilot(ctx, crew) == ctx.net.localPlayer.id

class Pose(val at: Double, val p: Vector3f, val r: Vector3f, val feet: List<Float>? = null)
class Track {
    val poses = ArrayList<Pose>()
    var lag = 0.08                    // how late the poses come, at the worst of late: seconds
}
val tracks = HashMap<Int, Track>()
var sendIn = 0f

fun round(v: Float) = Math.round(v * 100f) / 100f

// Which GT each crew sits on (its own until a steal).
val seat = HashMap<Int, Int>()
fun seatOf(crew: Int) = seat[crew] ?: crew

fun stolen(ctx: ScriptContext, m: Map<*, *>) {
    val thief = crewNamed(m["thief"])
    val target = crewNamed(m["target"])
    if (thief !in crews.indices || target !in crews.indices) return
    seat[thief] = seatOf(target).also { seat[target] = seatOf(thief) }
    for ((crew, key) in listOf(thief to "to", target to "from")) {
        fresh.remove(crew)
        if (rides(ctx, crew)) continue
        val p = (m[key] as? List<*>)?.map { num(it) }?.takeIf { it.size >= 9 } ?: continue
        val track = tracks.getOrPut(crew) { Track() }
        val at = ctx.net.time - track.lag - 0.05
        val k = if (key == "to") 0.1f else 0.05f          // the GT left behind slows down
        val r = Vector3f(p[3], p[4], p[5])
        track.poses.clear()
        // Thrown off: they fall where they sat. Already on foot: they stay there.
        val walk = if (key == "to") null else if (m["take"] == true) feet[gtName(crew)] else
            (m["to"] as? List<*>)?.map { num(it) }?.let { way(Vector3f(it[0], it[1], it[2])).let { w ->
                listOf(it[0], it[1] - 0.45f, it[2], Math.toDegrees(kotlin.math.atan2(w[2], w[3]).toDouble()).toFloat()) } }
        track.poses.add(Pose(at - 0.1, Vector3f(p[0] - p[6] * k, p[1] - p[7] * k, p[2] - p[8] * k), r, walk))
        track.poses.add(Pose(at, Vector3f(p[0], p[1], p[2]), r, walk))
        showRemote(ctx, crew)
    }
}

// This player's GT as [crew, match time, x, y, z, rx, ry, rz, the GT it sits on, and on foot the rider's x, y, z, facing].
fun myPose(ctx: ScriptContext): List<Any?>? {
    val e = gt(ctx, mine)?.takeIf { rides(ctx, mine) } ?: return null
    val p = e.transform.position
    val r = e.transform.rotation
    return listOf(mine, Math.round(ctx.net.time * 1000.0) / 1000.0, round(p.x), round(p.y), round(p.z), round(r.x), round(r.y), round(r.z), seatOf(mine)) +
        (feet[gtName(mine)]?.map { round(it) } ?: listOf())
}

fun takePose(ctx: ScriptContext, from: Int, m: Any?): Boolean {
    val v = (m as? List<*>)?.map { it as? Number ?: return false } ?: return false
    if (v.size != 9 && v.size != 13) return false
    val crew = v[0].toInt()
    if (v[8].toInt() != seatOf(crew)) return false                 // from before a steal
    if (from >= 0 && pilot(ctx, crew) != from) return false        // the host: only the GT's own pilot moves it
    if (crew !in crews.indices || rides(ctx, crew)) return false
    val track = tracks.getOrPut(crew) { Track() }
    val at = v[1].toDouble()
    if (track.poses.isNotEmpty() && at <= track.poses.last().at) return false
    track.poses.add(Pose(at, Vector3f(v[2].toFloat(), v[3].toFloat(), v[4].toFloat()), Vector3f(v[5].toFloat(), v[6].toFloat(), v[7].toFloat()),
        if (v.size == 13) v.drop(9).map { it.toFloat() } else null))
    while (track.poses.size > 40) track.poses.removeAt(0)
    track.lag = maxOf(track.lag * 0.995, (ctx.net.time - at).coerceIn(0.0, 0.6))
    return true
}

val fresh = HashMap<Int, List<*>>()                                // host: the poses to pass on

fun sendPoses(ctx: ScriptContext, dt: Float) {
    sendIn -= dt
    if (sendIn > 0f) return
    sendIn = (sendIn + 0.05f).coerceAtLeast(0f)
    val my = myPose(ctx)
    if (!ctx.net.isHost) { if (my != null) ctx.net.send("pose", my); return }
    if (my != null) fresh[mine] = my
    for (part in fresh.values.chunked(6)) ctx.net.send("poses", part)      // a message holds 1000 bytes
    fresh.clear()
}

fun angle(a: Float, b: Float, k: Float): Float {
    val d = ((b - a) % 360f + 540f) % 360f - 180f
    return a + d * k
}

// Another player's rider off their GT, between two poses.
fun showFeet(ctx: ScriptContext, crew: Int, a: Pose, b: Pose, k: Float) {
    val f = a.feet
    val g = b.feet
    val at = if (f != null && g != null) {
        val j = if (abs(f[0] - g[0]) + abs(f[2] - g[2]) > 8f) (if (k < 1f) 0f else 1f) else k.coerceAtMost(1.5f)
        listOf(f[0] + (g[0] - f[0]) * j, f[1] + (g[1] - f[1]) * j, f[2] + (g[2] - f[2]) * j, g[3])
    } else if (k < 1f) f else g
    val name = gtName(crew)
    if (at != null) ctx.events.emit("gt.on_foot", mapOf("racer" to name, "at" to at))
    else if (name in feet) ctx.events.emit("gt.seated", mapOf("racer" to name, "at" to listOf(b.p.x, b.p.y, b.p.z)))
}

fun showRemote(ctx: ScriptContext, crew: Int) {
    val track = tracks[crew] ?: return
    val body = gt(ctx, crew)?.getComponent(ScriptRigidBody::class) ?: return
    val t = ctx.net.time - track.lag - 0.05
    val i = track.poses.indexOfLast { it.at <= t }
    // Late poses: on along the last movement for a moment.
    val a = track.poses[if (i == track.poses.size - 1 && i > 0) i - 1 else maxOf(i, 0)]
    val b = track.poses.getOrNull(track.poses.indexOf(a) + 1) ?: a
    val far = a.p.distance(b.p) > 8f                               // back at a gate: no slide through the scenery
    val k = if (b.at <= a.at) 0f else ((t - a.at) / (b.at - a.at)).toFloat().coerceIn(0f, if (far) 1f else 4f)
    showFeet(ctx, crew, a, b, k)
    if (far) { val at = if (k < 1f) a else b; body.teleport(at.p, at.r); return }
    val p = Vector3f(a.p.x + (b.p.x - a.p.x) * k, a.p.y + (b.p.y - a.p.y) * k, a.p.z + (b.p.z - a.p.z) * k)
    body.teleport(p, Vector3f(angle(a.r.x, b.r.x, k), angle(a.r.y, b.r.y, k), angle(a.r.z, b.r.z, k)))
    // Its speed, for the bumps: this game's physics carries it to the next frame.
    val s = (b.at - a.at).toFloat()
    if (s > 0f) body.linearVelocity = Vector3f((b.p.x - a.p.x) / s, (b.p.y - a.p.y) / s, (b.p.z - a.p.z) / s)
}

// This game rides that GT (from the start, or since its pilot left): its own physics moves it.
val riding = HashSet<Int>()
fun move(ctx: ScriptContext, dt: Float) {
    for (i in crews.indices) {
        if (i in gone) continue
        if (!rides(ctx, i)) { gt(ctx, i)?.getComponent(ScriptRigidBody::class)?.gravityScale = 0f; showRemote(ctx, i) }
        else if (riding.add(i)) {
            gt(ctx, i)?.getComponent(ScriptRigidBody::class)?.gravityScale = 1f
            if (tracks.remove(i) != null) {
                ctx.log.info("NetRace: ${gtName(i)} is this player's to ride now")
                gt(ctx, i)?.transform?.position?.let { ctx.events.emit("gt.seated", mapOf("racer" to gtName(i), "at" to listOf(it.x, it.y, it.z))) }
                ctx.events.emit("gt.reset", gtName(i))          // knocked off when the pilot left: the rider sits again
            }
        }
    }
    sendPoses(ctx, dt)
}

onCreate { ctx ->
    val match = if (ctx.net.isOnline) ctx.net.shared["match"] as? Map<*, *> else null
    crews = (match?.get("crews") as? List<*>)?.map { c -> (c as List<*>).map { num(it).toInt() } } ?: listOf()
    mode = match?.get("mode")?.toString() ?: "trial"
    mine = crewOf(ctx.net.localPlayer.id)
    online = crews.isNotEmpty()
    ui(ctx, "OnlineResults")?.visible = false
    watchLine(ctx)
    val pool = ctx.properties["pool"]?.toIntOrNull() ?: 8
    for (i in crews.size until pool) gt(ctx, i)?.let { park(it, i) }
    if (!online) return@onCreate
    ctx.log.info("NetRace: ${if (ctx.net.isHost) "host" else "client"} ${ctx.net.localPlayer.id}, $mode, crews $crews, mine ${gtName(mine)}")
    (ctx.properties["offline"] ?: "").split(",").mapNotNull { ctx.scene.find(it.trim()) }.forEachIndexed { i, e -> park(e, pool + i) }
    for (i in crews.indices) gt(ctx, i)?.let { it.active = true; toGrid(ctx, i) }
    for (i in crews.indices) crewName(ctx, i)
    gt(ctx, mine)?.let { ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target = it }
    ui(ctx, "Restart")?.visible = false

    for (event in states) ctx.events.on(event) { data ->
        if (relaying || !online) return@on
        val who = actor(data)
        if (who == gtName(mine) && (rides(ctx, mine) || event == "snowball.thrown")) act(ctx, event, data)
    }
    ctx.events.on("gt.on_foot") { m ->
        val map = m as? Map<*, *> ?: return@on
        feet[map["racer"].toString()] = (map["at"] as? List<*>)?.map { num(it) } ?: return@on
    }
    ctx.events.on("gt.seated") { m -> feet.remove((m as? Map<*, *>)?.get("racer").toString()) }
    ctx.events.on("gt.knocked_off") { n -> off.add(n.toString()) }
    for (e in listOf("gt.reset", "racer.gone")) ctx.events.on(e) { n -> off.remove(n.toString()) }
    ctx.events.on("gt.steal") { m -> (m as? Map<*, *>)?.let { stolen(ctx, it) } }
    ctx.events.on("net.act") { m -> (m as? Map<*, *>)?.let { act(ctx, it["event"].toString(), it["data"]) } }
    ctx.events.on("race.result") { m ->
        if (ctx.net.isHost) takeResult(ctx, ctx.net.localPlayer.id, m) else ctx.net.send("result", m)
    }
    ctx.net.on("act") { from, m ->
        if (ctx.net.isHost) (m as? Map<*, *>)?.let { relay(ctx, from, it["event"].toString(), it["data"]) }
    }
    ctx.net.on("ev") { _, m -> (m as? Map<*, *>)?.let { emit(ctx, it["event"].toString(), it["data"]) } }
    ctx.net.on("pose") { from, m -> if (ctx.net.isHost && takePose(ctx, from, m)) fresh[crewOf(from)] = m as List<*> }
    ctx.net.on("poses") { _, m -> if (!ctx.net.isHost) (m as? List<*>)?.forEach { takePose(ctx, -1, it) } }
    ctx.net.on("result") { from, m -> if (ctx.net.isHost) takeResult(ctx, from, m) }

    ctx.events.on("net.sceneReady") { _ -> ready = true }
    ctx.events.on("net.shared") { _ -> showStandings(ctx) }
    ctx.events.on("net.playerLeft") { p ->
        val id = num((p as? Map<*, *>)?.get("id")).toInt()
        val crew = crewOf(id)
        if (crew < 0) return@on
        if (crews[crew].none { it != id && ctx.net.player(it) != null } && gone.add(crew)) {   // else the other one rides on
            ctx.log.info("NetRace: ${gtName(crew)} left")
            ctx.events.emit("race.message", mapOf("key" to "hud.player_left", "args" to listOf(names[crew] ?: "?")))
            ctx.events.emit("racer.gone", gtName(crew))
            gt(ctx, crew)?.let { park(it, crew) }
        }
        showStandings(ctx)
    }
    ctx.events.on("net.disconnected") { e ->
        val reason = (e as? Map<*, *>)?.get("reason")?.toString() ?: ""
        ctx.log.info("NetRace: disconnected: $reason")
        leave(ctx, if ("host left" in reason.lowercase()) "online.host_left" else "online.lost")
    }
    ctx.events.on("results.shown") { _ ->
        shown = true
        ui(ctx, "ResultsCanvas")?.visible = true
        ui(ctx, "OnlineResults")?.visible = true
        ui(ctx, "OnlineLobbyButton")?.interactable = ctx.net.isHost
        ctx.scene.find("OnlineLobbyButton")?.getComponent(ScriptUiButton::class)?.labelKey =
            if (ctx.net.isHost) "online.to_lobby" else "lobby.wait_host"
        ui(ctx, if (ctx.net.isHost) "OnlineLobbyButton" else "OnlineLeaveButton")?.focus()
        showStandings(ctx)
    }
    ctx.events.on("game.pause_requested") { _ -> if (online) ctx.game.paused = false }
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "OnlineLobbyButton" -> if (ctx.net.isHost) out(ctx, true)
            "OnlineLeaveButton", "PauseTitleButton" -> leave(ctx, null)
        }
    }
}

onUpdate { ctx, dt ->
    if (goIn >= 0f) {
        goIn -= dt
        if (goIn < 0f) { if (goAll && ctx.net.isHost) ctx.net.loadScene(lobbyScene(ctx)) else ctx.scene.load(lobbyScene(ctx)) }
    }
    if (!online) return@onUpdate
    t += dt
    move(ctx, dt)
    // GO: 4 s after every player loaded the scene (or 20 s after the host did: a slow one starts late).
    if (ctx.net.isHost && ctx.net.shared["go"] == null && (ready || t > 20f)) {
        ctx.net.shared["go"] = ctx.net.time + 4.0
        ctx.log.info("NetRace: every player is ready (${ready}), GO at ${"%.2f".format(ctx.net.time + 4.0)}")
    }
}
