// Last One Standing (CB-3): an endless-feeling slope, a pack of racers and an avalanche chasing them (Avalanche.kts).
// Out: caught by the avalanche, or knocked off `lives` times. Last racer in play wins; reaching the finish line at the
// bottom of the slope is surviving it. The player's score is how long they lasted.
// Plays the racer manager's part for the scene (entity RaceManager): countdown, checkpoints so a knock-off puts a racer
// back a little way up the slope, eliminations, the results.
// Online (NetRace.kts): the racers are the match's crews. The host counts lives and outs from the events every game sends
//   and publishes shared "standing": a row [crew, lives, status, ms, place] per crew (status IN, OUT, SAFE or WON) and
//   shared "results" for the standings panel; every game, the host's too, shows what is published. A player who is out
//   watches the riders still in play (throw: the next one) until the round is over; then all get their results.
// Events in: gt.on_foot, gt.seated, gt.knocked_off, avalanche.caught, racer.gone, standing.safe (online: got down; racer names), net.shared.
// Events out: race.state, race.countdown, race.hud (Map time/gate = lives left/gates = lives/position = racers in
//   play/racers), race.checkpoint (Map racer/gate/x/y/z), race.racer_finished (a racer that is out or safe),
//   race.message (player only), standing.out (Map racer/reason/place), race.finished (Map timeMs/time/position/racers/
//   penalties/penaltySeconds/bonusSeconds/medal/outcome "winner"|"survived"|"out", player only).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param countdown: Float = 3.0
// @param lives: Int = 3
// @param checkpointEvery: Float = 40.0
// @param resultsWait: Float = 1.5

import kotlin.math.max

val IN = 0
val OUT = 1
val SAFE = 2
val WON = 3

class Racer(val entity: ScriptEntity) {
    var lives = 3
    var out = false
    var safe = false
    var lastCheckpointZ = 1e9f
    var time = 0f
    var place = 0
    var won = false
}

val racers = ArrayList<Racer>()
var finish: ScriptEntity? = null
var state = "countdown"
var countdownLeft = 3f
var lastCount = 4
var raceTime = 0f
var playerName = "Player"
var ended = false
var endIn = -1f
var safeCount = 0
var online = false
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
fun inPlay() = racers.filter { !it.out && !it.safe }
fun alive() = racers.count { !it.out }

fun formatTime(t: Float): String {
    val cs = Math.round(max(t, 0f) * 1000f) / 10            // cut like every other time on screen (CB-22)
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

fun finishFor(ctx: ScriptContext, r: Racer, outcome: String, position: Int) {
    r.time = raceTime
    ctx.events.emit("race.racer_finished", r.entity.name)
    if (r.entity.name != playerName || ended) return
    ended = true
    ctx.events.emit("race.finished", mapOf(
        "timeMs" to Math.round(raceTime * 1000f), "time" to formatTime(raceTime), "position" to position,
        "racers" to racers.size, "penalties" to 0, "penaltySeconds" to 0, "bonusSeconds" to 0,
        "medal" to "none", "outcome" to outcome))
    ctx.log.info("Survival: player $outcome after ${formatTime(raceTime)}, place $position of ${racers.size}")
}

fun eliminate(ctx: ScriptContext, r: Racer, reason: String) {
    if (r.out || r.safe) return
    r.out = true
    val place = alive() + 1          // racers still not out, then this one
    ctx.log.info("Survival: ${r.entity.name} is out ($reason) after ${formatTime(raceTime)}, place $place of ${racers.size}")
    ctx.events.emit("standing.out", mapOf("racer" to r.entity.name, "reason" to reason, "place" to place))
    if (r.entity.name == playerName) ctx.events.emit("race.message", "hud.out")
    finishFor(ctx, r, "out", place)
}

fun checkEnd(ctx: ScriptContext) {
    if (ended) return
    val play = inPlay()
    val player = racer(playerName) ?: return
    // The player is the last one in play: they win (or are first of those who got down).
    if (!player.out && !player.safe && play.size == 1) {
        finishFor(ctx, player, if (safeCount == 0) "winner" else "survived", 1 + safeCount)
    }
}

// Online, on the host: a crew's life lost, out, or down the slope.
fun publish(ctx: ScriptContext) {
    val play = inPlay()
    if (play.size == 1 && racers.size > 1) {          // the last one in play wins, or is behind those who got down
        val r = play[0]
        r.won = safeCount == 0
        r.safe = true
        r.time = raceTime
        r.place = ++safeCount
    }
    ctx.net.shared["standing"] = racers.map { r ->
        listOf(crewOf(r), r.lives, if (r.won) WON else if (r.safe) SAFE else if (r.out) OUT else IN, Math.round(r.time * 1000f), r.place)
    }
    ctx.net.shared["results"] = racers.filter { it.out || it.safe }.sortedBy { it.place }
        .map { listOf(crewOf(it), Math.round(it.time * 1000f), it.place) }
    show(ctx)
}
fun crewOf(r: Racer) = r.entity.name.removePrefix("Net_").toInt() - 1

fun hostOut(ctx: ScriptContext, r: Racer, reason: String) {
    if (r.out || r.safe) return
    r.out = true
    r.time = max(raceTime, 0f)
    r.place = alive() + 1
    ctx.log.info("Survival: ${r.entity.name} is out ($reason) after ${formatTime(r.time)}, place ${r.place} of ${racers.size}")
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

var sentSafe = false
val told = HashSet<String>()
var myLives = -1

// Online, on every game: shows what the host published.
fun show(ctx: ScriptContext) {
    for (row in (ctx.net.shared["standing"] as? List<*>) ?: return) {
        val v = (row as? List<*>)?.map { (it as? Number)?.toInt() ?: 0 } ?: continue
        if (v.size < 5) continue
        val r = racer("Net_${v[0] + 1}") ?: continue
        val mine = r.entity.name == playerName
        r.lives = v[1]
        r.out = v[2] == OUT
        r.safe = v[2] == SAFE || v[2] == WON
        r.won = v[2] == WON
        r.time = v[3] / 1000f
        r.place = v[4]
        if (mine && myLives > r.lives && r.lives > 0) ctx.events.emit("race.message", "hud.knocked_off")
        if (mine) myLives = r.lives
        if ((r.out || r.safe) && told.add(r.entity.name)) {
            ctx.events.emit("race.racer_finished", r.entity.name)
            if (r.out) ctx.events.emit("standing.out", mapOf("racer" to r.entity.name, "reason" to "", "place" to r.place))
        }
    }
    val me = racer(playerName) ?: return
    if (inPlay().isEmpty()) {
        if (ended) return
        ended = true
        val outcome = if (me.won) "winner" else if (me.safe) "survived" else "out"
        ctx.events.emit("race.finished", mapOf(
            "timeMs" to Math.round(me.time * 1000f), "time" to formatTime(me.time), "position" to me.place,
            "racers" to racers.size, "penalties" to 0, "penaltySeconds" to 0, "bonusSeconds" to 0,
            "medal" to "none", "outcome" to outcome))
        ctx.log.info("Survival: round over, player $outcome after ${formatTime(me.time)}, place ${me.place} of ${racers.size}")
    } else if ((me.out || me.safe) && inPlay().none { it.entity.name == watching }) watch(ctx)
}

onCreate { ctx ->
    online = crews(ctx) != null
    watchFeet(ctx)
    playerName = myName(ctx)
    if (!online) ctx.saves.data["mode"] = "standing"
    val lives = ctx.properties["lives"]?.toIntOrNull() ?: 3
    for (name in racerNames(ctx)) {
        val e = ctx.scene.find(name)
        if (e == null) ctx.log.warn("Survival: no racer named $name") else racers.add(Racer(e).also { it.lives = lives })
    }
    finish = ctx.scene.find("Finish")
    countdownLeft = prop(ctx, "countdown", 3f)
    ctx.log.info("Survival: ${racers.size} racers, $lives lives each")
    ctx.events.emit("race.state", "countdown")
    if (online) {
        myLives = lives
        ctx.events.on("net.shared") { m -> if ((m as? Map<*, *>)?.get("key") == "standing" && !ctx.net.isHost) show(ctx) }
        if (!ctx.net.isHost) return@onCreate
        ctx.events.on("gt.knocked_off") { n ->
            val r = racer(n)?.takeIf { !it.out && !it.safe && state == "racing" } ?: return@on
            r.lives--
            ctx.log.info("Survival: $n knocked off, ${r.lives} lives left")
            if (r.lives <= 0) hostOut(ctx, r, "knocked off") else publish(ctx)
        }
        ctx.events.on("avalanche.caught") { n -> racer(n)?.let { hostOut(ctx, it, "avalanche") } }
        ctx.events.on("racer.gone") { n -> racer(n)?.let { hostOut(ctx, it, "left") } }
        ctx.events.on("standing.safe") { n ->
            val r = racer(n)?.takeIf { !it.out && !it.safe } ?: return@on
            r.safe = true
            r.time = raceTime
            r.place = ++safeCount
            ctx.log.info("Survival: $n got down the slope in ${formatTime(raceTime)}")
            publish(ctx)
        }
        return@onCreate
    }
    ctx.events.on("gt.knocked_off") { n ->
        val r = racer(n) ?: return@on
        if (r.out || r.safe || state != "racing") return@on
        r.lives--
        ctx.log.info("Survival: $n knocked off, ${r.lives} lives left")
        if (r.lives <= 0) eliminate(ctx, r, "knocked off") else if (n == playerName) ctx.events.emit("race.message", "hud.knocked_off")
    }
    ctx.events.on("avalanche.caught") { n ->
        val r = racer(n) ?: return@on
        eliminate(ctx, r, "avalanche")
    }
}

onUpdate { ctx, dt ->
    if (state == "countdown") {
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
            ctx.events.emit("race.countdown", 0)
            ctx.events.emit("race.state", "racing")
        }
        return@onUpdate
    }
    raceTime = if (online) (ctx.net.time - (matchGo(ctx) ?: 0.0)).toFloat() else raceTime + dt
    val every = prop(ctx, "checkpointEvery", 40f)
    for (r in racers) {
        if (r.out || r.safe) continue
        val p = place(r.entity)
        if (p.z < r.lastCheckpointZ - every) {
            r.lastCheckpointZ = p.z
            ctx.events.emit("race.checkpoint", mapOf("racer" to r.entity.name, "gate" to 0, "x" to p.x, "y" to p.y, "z" to p.z))
        }
        val f = finish
        if (online) {               // each game says when its own GT got down; the host decides
            if (f != null && p.z < f.transform.position.z && r.entity.name == playerName && !sentSafe) {
                sentSafe = true
                ctx.events.emit("standing.safe", playerName)
            }
        } else if (f != null && p.z < f.transform.position.z) {
            r.safe = true
            val place = 1 + safeCount
            safeCount++
            ctx.log.info("Survival: ${r.entity.name} got down the slope in ${formatTime(raceTime)}")
            finishFor(ctx, r, "survived", place)
        }
    }
    if (!online) checkEnd(ctx)
    else if (watching != null && !ended && ctx.input.wasActionPressed("cb.throw")) watch(ctx)
    val player = racer(playerName)
    if (player != null && !ended) {
        ctx.events.emit("race.hud", mapOf("time" to formatTime(raceTime), "gate" to player.lives,
            "gates" to (ctx.properties["lives"]?.toIntOrNull() ?: 3), "position" to alive(), "racers" to racers.size))
    }
}
