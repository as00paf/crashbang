// Last One Standing (CB-3, CB-12): the endless slope (Slope.kts), a pack of racers and an avalanche chasing them, faster and
// faster (Avalanche.kts). Out: caught by the avalanche, or knocked off and not back on a GT, one's own or another, within
// `offLimit` seconds. The last racer in play wins. The player's score is how long they lasted.
// A racer all by themselves (one name in `racers`: tests) has nobody to outlast and rides until they are out.
// Plays the racer manager's part for the scene (entity RaceManager): countdown, checkpoints (where a racer who fell off the
// run, or presses reset on their GT, is put back: a little way up the slope), eliminations, the results.
// Online (NetRace.kts): the racers are the match's crews. Each rider's own game counts their seconds off the GT and says
//   standing.late; the host decides who is out from that, the avalanche and who left (and by itself `hostGrace` s later, for a
//   game that does not say) and publishes shared "standing": a row [crew, status, ms, place] per crew (status IN, OUT or
//   WON) and shared "results" for the standings panel; every game, the host's too, shows what is published. A player who is
//   out watches the riders still in play (throw: the next one) until the round is over; then all get their results.
// Events in: gt.on_foot, gt.seated, gt.knocked_off, gt.reset, avalanche.caught, racer.gone, standing.late (online: too long off;
//   racer names), net.shared.
// Events out: race.state, race.countdown, race.hud (Map time/gate = metres down the slope/gates = metres to the avalanche, -1
//   before it comes/position = racers in play/racers/left = seconds left to get on a GT, -1 on one),
//   race.checkpoint (Map racer/x/y/z), race.racer_finished (a racer that is out or has won),
//   race.message (player only), standing.out (Map racer/reason/place/after s), race.finished (Map timeMs/time/position/racers/distance/
//   penalties/penaltySeconds/bonusSeconds/medal/outcome "winner"|"out", player only).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param countdown: Float = 3.0
// @param offLimit: Float = 5.0
// @param hostGrace: Float = 1.5
// @param checkpointEvery: Float = 40.0
// @param halfWidth: Float = 22.0

import kotlin.math.abs
import kotlin.math.max

val IN = 0
val OUT = 1
val WON = 2

class Racer(val entity: ScriptEntity) {
    var out = false
    var offAt = -1f                  // the race time they fell off, -1 on a GT
    var told = false                 // online: said it was too long
    var lastCheckpointZ = 1e9f
    var time = 0f
    var place = 0
    var won = false
}

val racers = ArrayList<Racer>()
var startZ = 0f
var state = "countdown"
var countdownLeft = 3f
var lastCount = 4
var raceTime = 0f
var playerName = "Player"
var ended = false
var online = false
var avalanche: ScriptEntity? = null
var watching: String? = null         // online, once out: the GT the camera follows

// Who races. Online (NetRace.kts) the match's crews ride Net_1..n and this player's GT is the one of their crew.
fun crews(ctx: ScriptContext) = if (!ctx.net.isOnline) null else
    ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>)?.map { it as List<*> }
fun racerNames(ctx: ScriptContext) = crews(ctx)?.indices?.map { "Net_${it + 1}" }
    ?: (ctx.properties["racers"] ?: "Player").split(",").map { it.trim() }
fun myName(ctx: ScriptContext): String {
    val i = crews(ctx)?.indexOfFirst { c -> c.any { (it as? Number)?.toInt() == ctx.net.localPlayer.id } } ?: -1
    return if (i >= 0) "Net_${i + 1}" else ctx.properties["player"] ?: "Player"
}
// Whether this game rides that GT: online the first player of its crew who is still here does.
fun rides(ctx: ScriptContext, name: String): Boolean {
    val crew = (crews(ctx) ?: return true).getOrNull((name.removePrefix("Net_").toIntOrNull() ?: 0) - 1) ?: return false
    return (crew.firstOrNull { ctx.net.player((it as Number).toInt()) != null } as? Number)?.toInt() == ctx.net.localPlayer.id
}
fun matchGo(ctx: ScriptContext) = (ctx.net.shared["go"] as? Number)?.toDouble()

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

// Where a racer is: on foot (CB-10) the rider, not the empty GT.
val feet = HashMap<String, Vector3f>()
fun place(e: ScriptEntity) = feet[e.name] ?: e.transform.position
fun watchFeet(ctx: ScriptContext) {
    ctx.events.on("gt.on_foot") { m ->
        val p = ((m as? Map<*, *>)?.get("at") as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (p.size >= 3) feet.getOrPut(m["racer"].toString()) { Vector3f() }.set(p[0], p[1], p[2])
    }
    ctx.events.on("gt.seated") { m -> feet.remove((m as? Map<*, *>)?.get("racer").toString()) }
}
fun racer(name: Any?) = racers.firstOrNull { it.entity.name == name }
fun inPlay() = racers.filter { !it.out && !it.won }
fun alive() = racers.count { !it.out }

fun distance(r: Racer) = max(startZ - place(r.entity).z, 0f).toInt()

// Off the GT and on one again (its own or another).
fun watchSeats(ctx: ScriptContext) {
    ctx.events.on("gt.knocked_off") { n -> racer(n)?.let {
        if (it.offAt >= 0f || state != "racing" || it.out || it.won) return@let
        it.offAt = raceTime
        if (n == playerName) ctx.events.emit("race.message", "hud.knocked_off")
    } }
    ctx.events.on("gt.reset") { n -> racer(n)?.let { it.offAt = -1f; it.told = false } }
}
fun offFor(r: Racer) = if (r.offAt < 0f) 0f else raceTime - r.offAt
fun tooLong(ctx: ScriptContext, r: Racer) = offFor(r) > prop(ctx, "offLimit", 5f)

fun formatTime(t: Float): String {
    val cs = Math.round(max(t, 0f) * 1000f) / 10            // cut like every other time on screen (CB-22)
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

fun finishFor(ctx: ScriptContext, r: Racer, outcome: String, position: Int) {
    r.time = raceTime
    ctx.events.emit("race.racer_finished", r.entity.name)
    if (r.entity.name != playerName || ended) return
    hud(ctx)                             // the last one: it stays on screen, with them counted out
    ended = true
    ctx.events.emit("race.finished", mapOf(
        "timeMs" to Math.round(raceTime * 1000f), "time" to formatTime(raceTime), "position" to position,
        "racers" to racers.size, "distance" to distance(r), "penalties" to 0, "penaltySeconds" to 0, "bonusSeconds" to 0,
        "medal" to "none", "outcome" to outcome))
    ctx.log.info("Survival: player $outcome after ${formatTime(raceTime)}, place $position of ${racers.size}")
}

fun eliminate(ctx: ScriptContext, r: Racer, reason: String) {
    if (r.out || r.won || state != "racing") return
    r.out = true
    val place = alive() + 1          // racers still not out, then this one
    ctx.log.info("Survival: ${r.entity.name} is out ($reason) after ${formatTime(raceTime)}, ${distance(r)} m, place $place of ${racers.size}")
    ctx.events.emit("standing.out", mapOf("racer" to r.entity.name, "reason" to reason, "place" to place, "after" to offFor(r)))
    if (r.entity.name == playerName) ctx.events.emit("race.message", "hud.out")
    finishFor(ctx, r, "out", place)
    // The one who is left has won, also when the avalanche would reach them in this very frame.
    val last = inPlay().singleOrNull() ?: return
    last.won = true
    ctx.log.info("Survival: ${last.entity.name} is the last one standing after ${formatTime(raceTime)}, ${distance(last)} m")
    finishFor(ctx, last, "winner", 1)
}

// Online, on the host: who is out, and who has won.
fun publish(ctx: ScriptContext) {
    val play = inPlay()
    if (play.size == 1 && racers.size > 1) {
        val r = play[0]
        r.won = true
        r.time = raceTime
        r.place = 1
    }
    ctx.net.shared["standing"] = racers.map { r ->
        listOf(crewOf(r), if (r.won) WON else if (r.out) OUT else IN, Math.round(r.time * 1000f), r.place)
    }
    ctx.net.shared["results"] = racers.filter { it.out || it.won }.sortedBy { it.place }
        .map { listOf(crewOf(it), Math.round(it.time * 1000f), it.place) }
    show(ctx)
}
fun crewOf(r: Racer) = r.entity.name.removePrefix("Net_").toInt() - 1

fun hostOut(ctx: ScriptContext, r: Racer, reason: String) {
    if (r.out || r.won) return
    r.out = true
    r.time = max(raceTime, 0f)
    r.place = alive() + 1
    ctx.log.info("Survival: ${r.entity.name} is out ($reason, off for %.1f s) after ${formatTime(r.time)}, ${distance(r)} m, place ${r.place} of ${racers.size}".format(offFor(r)))
    publish(ctx)
}

fun name(ctx: ScriptContext, gt: String): String {
    val crew = crews(ctx)?.getOrNull(gt.removePrefix("Net_").toInt() - 1) ?: return gt
    return crew.mapNotNull { ctx.net.player((it as Number).toInt()) }
        .joinToString(" + ") { (it.data["name"]?.toString() ?: "Player ${it.id + 1}").take(16) }
}

fun watch(ctx: ScriptContext) {
    val play = inPlay().map { it.entity.name }
    if (play.isEmpty()) return
    val next = play[(play.indexOf(watching) + 1) % play.size]
    watching = next
    ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target = ctx.scene.find(next)
    ctx.events.emit("race.message", mapOf("key" to "hud.watching", "args" to listOf(name(ctx, next))))
}

val told = HashSet<String>()
val lasted = HashMap<String, Int>()          // how far down they were when it ended for them

// Online, on every game: shows what the host published.
fun show(ctx: ScriptContext) {
    for (row in (ctx.net.shared["standing"] as? List<*>) ?: return) {
        val v = (row as? List<*>)?.map { (it as? Number)?.toInt() ?: 0 } ?: continue
        if (v.size < 4) continue
        val r = racer("Net_${v[0] + 1}") ?: continue
        r.out = v[1] == OUT
        r.won = v[1] == WON
        r.time = v[2] / 1000f
        r.place = v[3]
        if ((r.out || r.won) && told.add(r.entity.name)) {
            if (r.entity.name == playerName && r.out) ctx.events.emit("race.message", "hud.out")
            lasted[r.entity.name] = distance(r)
            ctx.events.emit("race.racer_finished", r.entity.name)
            if (r.out) ctx.events.emit("standing.out", mapOf("racer" to r.entity.name, "reason" to "", "place" to r.place, "after" to offFor(r)))
        }
    }
    val me = racer(playerName) ?: return
    if (inPlay().isEmpty()) {
        if (ended) return
        ended = true
        val outcome = if (me.won) "winner" else "out"
        ctx.events.emit("race.finished", mapOf(
            "timeMs" to Math.round(me.time * 1000f), "time" to formatTime(me.time), "position" to me.place,
            "racers" to racers.size, "distance" to (lasted[playerName] ?: 0), "penalties" to 0, "penaltySeconds" to 0, "bonusSeconds" to 0,
            "medal" to "none", "outcome" to outcome))
        ctx.log.info("Survival: round over, player $outcome after ${formatTime(me.time)}, place ${me.place} of ${racers.size}")
    } else if (me.out && inPlay().none { it.entity.name == watching }) watch(ctx)
}

fun hud(ctx: ScriptContext) {
    val player = racer(playerName)
    if (player == null || ended) return
    val shown = racer(watching) ?: player
    val snow = avalanche ?: ctx.scene.find("Avalanche")?.also { avalanche = it }
    val gap = if (snow?.visible == true) max(snow.transform.position.z - 8f - place(shown.entity).z, 0f).toInt() else -1
    ctx.events.emit("race.hud", mapOf("time" to formatTime(raceTime), "gate" to distance(shown), "gates" to gap,
        "position" to alive(), "racers" to racers.size,
        "left" to if (player.offAt < 0f || player.out) -1 else kotlin.math.ceil(max(prop(ctx, "offLimit", 5f) - offFor(player), 0f)).toInt()))
}

onCreate { ctx ->
    online = crews(ctx) != null
    watchFeet(ctx)
    playerName = myName(ctx)
    if (!online) ctx.saves.data["mode"] = "standing"
    for (name in racerNames(ctx)) {
        val e = ctx.scene.find(name)
        if (e == null) ctx.log.warn("Survival: no racer named $name") else racers.add(Racer(e))
    }
    countdownLeft = prop(ctx, "countdown", 3f)
    ctx.log.info("Survival: ${racers.size} racers, out after ${prop(ctx, "offLimit", 5f)} s off a GT")
    ctx.events.emit("race.state", "countdown")
    watchSeats(ctx)
    if (online) {
        ctx.events.on("net.shared") { m -> if ((m as? Map<*, *>)?.get("key") == "standing" && !ctx.net.isHost) show(ctx) }
        if (!ctx.net.isHost) return@onCreate
        ctx.events.on("standing.late") { n -> racer(n)?.let { if (state == "racing") hostOut(ctx, it, "off a GT") } }
        ctx.events.on("avalanche.caught") { n -> racer(n)?.let { hostOut(ctx, it, "avalanche") } }
        ctx.events.on("racer.gone") { n -> racer(n)?.let { hostOut(ctx, it, "left") } }
        return@onCreate
    }
    ctx.events.on("avalanche.caught") { n -> racer(n)?.let { eliminate(ctx, it, "avalanche") } }
}

onUpdate { ctx, dt ->
    if (state == "countdown") {
        if (lastCount == 4) hud(ctx)
        if (online) {
            val go = matchGo(ctx)
            if (go == null) {
                if (lastCount == 4) { lastCount = 5; ctx.events.emit("race.message", "hud.waiting") }
                return@onUpdate
            }
            countdownLeft = (go - ctx.net.time).toFloat()
        } else countdownLeft -= dt
        val n = kotlin.math.ceil(countdownLeft.toDouble()).toInt()
        if (n < lastCount && n > 0) { lastCount = n; ctx.events.emit("race.countdown", n) }
        if (countdownLeft <= 0f) {
            state = "racing"
            startZ = racers.minOfOrNull { it.entity.transform.position.z } ?: 0f          // online NetRace.kts put them there meanwhile
            ctx.events.emit("race.countdown", 0)
            ctx.events.emit("race.state", "racing")
        }
        return@onUpdate
    }
    raceTime = if (online) (ctx.net.time - (matchGo(ctx) ?: 0.0)).toFloat() else raceTime + dt
    val every = prop(ctx, "checkpointEvery", 40f)
    val edge = prop(ctx, "halfWidth", 22f) - 1.5f
    for (r in racers) {
        if (r.out || r.won) continue
        val p = place(r.entity)
        // Not from in the air beside the run, nor where they lie in front of what threw them off.
        if (p.z < r.lastCheckpointZ - every && r.offAt < 0f && abs(p.x) < edge) {
            r.lastCheckpointZ = p.z
            ctx.events.emit("race.checkpoint", mapOf("racer" to r.entity.name, "x" to p.x, "y" to p.y, "z" to p.z))
        }
        if (!tooLong(ctx, r)) continue
        if (!online) eliminate(ctx, r, "off a GT")
        else if (rides(ctx, r.entity.name)) {
            if (!r.told) { r.told = true; ctx.events.emit("standing.late", r.entity.name) }
        } else if (ctx.net.isHost && offFor(r) > prop(ctx, "offLimit", 5f) + prop(ctx, "hostGrace", 1.5f)) hostOut(ctx, r, "off a GT, and their game did not say so")
    }
    if (online && watching != null && !ended && ctx.input.wasActionPressed("cb.throw")) watch(ctx)
    hud(ctx)
}
