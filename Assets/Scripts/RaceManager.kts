// Runs a downhill race (any mountain): countdown, gates, penalties, positions, finish and the player's result.
// Racers are entities named in `racers`; gates are Gate_1..n (by name), the finish line is Finish.
// Events out: race.state ("countdown", "racing"), race.countdown (3, 2, 1, 0 = GO),
//   race.checkpoint (Map racer/gate/x/y/z), race.gate (Map racer/gate/missed), race.racer_finished (racer),
//   race.hud (Map time/gate/gates/position/racers, every frame until the result; from the finish on the time is the total),
//   race.message (string key, player only),
//   race.finished (Map timeMs/time/position/racers/penalties/penaltySeconds/bonusSeconds/medal/podium: the names of the first three, player only,
//   once the other racers finished or maxWait seconds after the player).
// Time Trial (ctx.saves.data["mode"] == "timetrial"): the player races alone; the other racers are switched off.
// Online (NetRace.kts): the racers are the match's crews, GO comes at the shared match time "go", this player's own finish
// is measured here and sent to the host ("race.result" ride/missed/extra), and the shared "results" (host) say when the
// others finished and with what total. Everyone is told to wait until "go" is known.
// A racer on foot (CB-10) passes gates and the finish where they run; their empty GT does not.
// Position (CB-22): always by total time, penalties in, on the HUD as in the result; a racer still riding counts with the rest
// of the run at `pace`, the same for everyone, so 5 s of penalty weigh as much as 5 s behind.
// Bends (CB-19): how far down someone is goes by the course line (Course.kts); beside the run nobody passes a gate or the finish.
// Events in: course.line, gt.on_foot, gt.seated, gt.knocked_off, gt.reset_manual, gt.big_jump, racer.gone (racer names), net.shared.
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param countdown: Float = 3.0
// @param gateHalfWidth: Float = 6.5
// @param missPenalty: Float = 5.0
// @param resetPenalty: Float = 3.0
// @param jumpBonus: Float = 0.5
// @param gold: Float = 31.0
// @param silver: Float = 35.0
// @param bronze: Float = 45.0
// @param maxWait: Float = 10.0
// @param pace: Float = 18.0

import kotlin.math.abs
import kotlin.math.max

// The course line (Course.kts, CB-19): how far down the run a place is, how far right of its middle, and the way down there (x, z).
// Without one the run goes straight down -Z.
var bends = false
var edge = 0f                  // further from the middle than this is off the run
var way: (Vector3f) -> FloatArray = { floatArrayOf(-it.z, it.x, 0f, -1f) }
@Suppress("UNCHECKED_CAST")
fun watchLine(ctx: ScriptContext) {
    ctx.events.on("course.line") { m ->
        val map = m as? Map<*, *> ?: return@on
        bends = true
        way = map["at"] as (Vector3f) -> FloatArray
        edge = (map["edge"] as Number).toFloat() + 3f
    }
    ctx.events.emit("course.ask", null)
}

class Racer(val entity: ScriptEntity) {
    var nextGate = 0
    var missed = 0
    var resets = 0
    var jumps = 0
    var finishTime = -1f
    var total = -1f            // online: the total the host published
}

var state = "countdown"
var countdownLeft = 3f
var lastCount = 4
var raceTime = 0f
val racers = ArrayList<Racer>()
val gates = ArrayList<ScriptEntity>()
var finish: ScriptEntity? = null
var waitTime = 0f
var playerName = "Player"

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

// Who races. Online (NetRace.kts) the match's crews ride Net_1..n and this player's GT is the one of their crew.
fun crews(ctx: ScriptContext) = if (!ctx.net.isOnline) null else
    ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>)?.map { it as List<*> }
fun racerNames(ctx: ScriptContext) = crews(ctx)?.indices?.map { "Net_${it + 1}" }
    ?: (ctx.properties["racers"] ?: "Player").split(",").map { it.trim() }
fun myName(ctx: ScriptContext): String {
    val i = crews(ctx)?.indexOfFirst { c -> c.any { (it as? Number)?.toInt() == ctx.net.localPlayer.id } } ?: -1
    return if (i >= 0) "Net_${i + 1}" else ctx.properties["player"] ?: "Player"
}
var online = false
var waitingShown = false
fun matchGo(ctx: ScriptContext) = (ctx.net.shared["go"] as? Number)?.toDouble()
fun racer(name: Any?) = racers.firstOrNull { it.entity.name == name }

// Whole milliseconds cut to hundredths, as the best time and the leaderboard show the saved ones.
fun millis(t: Float) = Math.round(t * 1000f)
fun formatTime(t: Float): String {
    val cs = max(millis(t), 0) / 10
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

fun totalTime(ctx: ScriptContext, r: Racer): Float = if (r.total >= 0f) r.total else
    r.finishTime + r.missed * prop(ctx, "missPenalty", 5f) + r.resets * prop(ctx, "resetPenalty", 3f) -
        r.jumps * prop(ctx, "jumpBonus", 0.5f)

fun message(ctx: ScriptContext, r: Racer, key: String) {
    if (r.entity.name == playerName) ctx.events.emit("race.message", key)
}

// The total time a racer has or, still on the course, is heading for.
fun estimate(ctx: ScriptContext, r: Racer): Float {
    if (r.finishTime >= 0f) return totalTime(ctx, r)
    val f = finish ?: return Float.MAX_VALUE
    val left = max(way(f.transform.position)[0] - way(place(r.entity))[0], 0f)
    return raceTime + left / prop(ctx, "pace", 18f) + r.missed * prop(ctx, "missPenalty", 5f) +
        r.resets * prop(ctx, "resetPenalty", 3f) - r.jumps * prop(ctx, "jumpBonus", 0.5f)
}
fun position(ctx: ScriptContext, r: Racer) = racers.sortedBy { estimate(ctx, it) }.indexOf(r) + 1

fun publishResult(ctx: ScriptContext) {
    val r = racer(playerName) ?: return
    val total = totalTime(ctx, r)
    val position = position(ctx, r)
    val medal = when {
        total <= prop(ctx, "gold", 31f) -> "gold"
        total <= prop(ctx, "silver", 35f) -> "silver"
        total <= prop(ctx, "bronze", 45f) -> "bronze"
        else -> "none"
    }
    val penalty = r.missed * prop(ctx, "missPenalty", 5f) + r.resets * prop(ctx, "resetPenalty", 3f)
    ctx.events.emit("race.finished", mapOf(
        "timeMs" to millis(total), "time" to formatTime(total),
        "position" to position, "racers" to racers.size, "penalties" to r.missed,
        "penaltySeconds" to penalty, "bonusSeconds" to r.jumps * prop(ctx, "jumpBonus", 0.5f),
        "medal" to medal, "podium" to racers.sortedBy { estimate(ctx, it) }.take(3).map { it.entity.name }))
    ctx.log.info("RaceManager: race finished, player ${formatTime(total)} position $position " +
        "of ${racers.size}, missed gates ${r.missed}, medal $medal")
}

onCreate { ctx ->
    online = crews(ctx) != null
    watchFeet(ctx)
    watchLine(ctx)
    playerName = myName(ctx)
    val trial = ctx.saves.data["mode"] == "timetrial" && !online
    for (name in racerNames(ctx)) {
        val e = ctx.scene.find(name)
        if (e == null) ctx.log.warn("RaceManager: no racer named $name")
        else if (trial && e.name != playerName) {
            // Away from the run first: the engine keeps simulating a disabled entity's body (CB-6).
            e.getComponent(ScriptRigidBody::class)?.let {
                it.gravityScale = 0f
                it.teleport(Vector3f(400f + 6f * racers.size + 20f * name.last().code, -300f, 0f), null)
            }
            e.active = false
        }
        else racers.add(Racer(e))
    }
    var i = 1
    while (true) {
        gates.add(ctx.scene.find("Gate_$i") ?: break); i++
    }
    finish = ctx.scene.find("Finish")
    // Another race, other dice for the rivals (`dice` in GtController.kts).
    ctx.saves.data["races"] = ((ctx.saves.data["races"] as? Number)?.toInt() ?: 0) + 1
    if (finish == null) ctx.log.error("RaceManager: no Finish entity")
    countdownLeft = prop(ctx, "countdown", 3f)
    ctx.log.info("RaceManager: ${racers.size} racers, ${gates.size} gates")
    ctx.events.emit("race.state", "countdown")
    ctx.events.on("gt.knocked_off") { n ->
        ctx.log.info("RaceManager: $n knocked off")
        racer(n)?.let { message(ctx, it, "hud.knocked_off") }
    }
    ctx.events.on("gt.reset_manual") { n ->
        racer(n)?.let { if (it.finishTime < 0f) { it.resets++; message(ctx, it, "hud.reset") } }
    }
    ctx.events.on("racer.gone") { n -> racers.removeAll { it.entity.name == n } }
    if (online) ctx.events.on("net.shared") { m ->
        if ((m as? Map<*, *>)?.get("key") != "results") return@on
        for (row in (ctx.net.shared["results"] as? List<*>) ?: listOf<Any?>()) {
            val v = (row as? List<*>)?.map { (it as? Number)?.toInt() ?: 0 } ?: continue
            val r = racer("Net_${v[0] + 1}") ?: continue
            if (r.total >= 0f) continue
            r.total = v[1] / 1000f
            r.missed = v[2]
            if (r.finishTime < 0f) {
                r.finishTime = raceTime
                r.nextGate = gates.size
                ctx.events.emit("race.racer_finished", r.entity.name)
            }
        }
    }
    ctx.events.on("gt.big_jump") { n ->
        racer(n)?.let { if (it.finishTime < 0f) { it.jumps++; message(ctx, it, "hud.big_air") } }
    }
}

onUpdate { ctx, dt ->
    when (state) {
        "countdown" -> {
            racer(playerName)?.let { player ->
                ctx.events.emit("race.hud", mapOf("time" to formatTime(0f), "gate" to 0, "gates" to gates.size,
                    "position" to racers.indexOf(player) + 1, "racers" to racers.size))
            }
            if (online) {
                val go = matchGo(ctx)
                if (go == null) {
                    if (!waitingShown) { waitingShown = true; ctx.events.emit("race.message", "hud.waiting") }
                    return@onUpdate
                }
                countdownLeft = (go - ctx.net.time).toFloat()
            } else countdownLeft -= kotlin.math.min(dt, 0.1f)          // the first frames count the opening of the scene: the countdown is whole all the same (CB-44)
            val n = kotlin.math.ceil(countdownLeft.toDouble()).toInt()
            if (n < lastCount && n > 0) { lastCount = n; ctx.events.emit("race.countdown", n) }
            if (countdownLeft <= 0f) {
                state = "racing"
                ctx.events.emit("race.countdown", 0)
                ctx.events.emit("race.state", "racing")
            }
        }
        "racing", "waiting", "results" -> {
            raceTime = matchGo(ctx)?.takeIf { online }?.let { (ctx.net.time - it).toFloat() } ?: (raceTime + dt)
            for (r in racers) {
                if (r.finishTime >= 0f) continue
                val p = place(r.entity)
                val here = way(p)
                if (bends && abs(here[1]) > edge) continue
                // Gates are passed (or missed) when the racer goes below their line.
                while (r.nextGate < gates.size && here[0] > way(gates[r.nextGate].transform.position)[0]) {
                    val g = gates[r.nextGate].transform.position
                    val missed = abs(here[1] - way(g)[1]) > prop(ctx, "gateHalfWidth", 6.5f)
                    if (missed) {
                        r.missed++
                        message(ctx, r, "hud.missed_gate")
                        ctx.log.info("RaceManager: ${r.entity.name} missed Gate_${r.nextGate + 1} at x %.1f (gate x %.1f)".format(here[1], way(g)[1]))
                    }
                    r.nextGate++
                    ctx.events.emit("race.gate", mapOf("racer" to r.entity.name, "gate" to r.nextGate, "missed" to missed))
                    ctx.events.emit("race.checkpoint", mapOf("racer" to r.entity.name, "gate" to r.nextGate,
                        "x" to g.x, "y" to g.y, "z" to g.z))
                }
                val f = finish ?: continue
                if (here[0] > way(f.transform.position)[0] && (!online || r.entity.name == playerName)) {
                    r.finishTime = raceTime
                    r.nextGate = gates.size
                    ctx.events.emit("race.racer_finished", r.entity.name)
                    ctx.log.info("RaceManager: ${r.entity.name} finished in ${formatTime(totalTime(ctx, r))} (ride ${formatTime(r.finishTime)}, missed ${r.missed}, resets ${r.resets}, jumps ${r.jumps})")
                    if (online) ctx.events.emit("race.result", mapOf("ride" to r.finishTime, "missed" to r.missed,
                        "extra" to r.resets * prop(ctx, "resetPenalty", 3f) - r.jumps * prop(ctx, "jumpBonus", 0.5f)))
                    if (r.entity.name == playerName) {
                        state = "waiting"
                        waitTime = 0f
                    }
                }
            }
            // After the player's finish, wait for the others (up to maxWait) so the position compares total times.
            if (state == "waiting") {
                waitTime += dt
                if (racers.all { it.finishTime >= 0f } || waitTime >= prop(ctx, "maxWait", 10f)) {
                    state = "results"
                    publishResult(ctx)
                }
            }
            val player = racer(playerName)
            // The result is final, but online the others' times still come in.
            if (player != null && (state != "results" || online)) {
                val time = if (player.finishTime >= 0f) totalTime(ctx, player) else raceTime
                ctx.events.emit("race.hud", mapOf("time" to formatTime(time), "gate" to player.nextGate,
                    "gates" to gates.size, "position" to position(ctx, player), "racers" to racers.size))
            }
        }
    }
}
