// Last One Standing (CB-3): an endless-feeling slope, a pack of racers and an avalanche chasing them (Avalanche.kts).
// Out: caught by the avalanche, or knocked off `lives` times. Last racer in play wins; reaching the finish line at the
// bottom of the slope is surviving it. The player's score is how long they lasted.
// Plays the racer manager's part for the scene (entity RaceManager): countdown, checkpoints so a knock-off puts a racer
// back a little way up the slope, eliminations, the results.
// Events in: gt.knocked_off, avalanche.caught (racer names).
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

class Racer(val entity: ScriptEntity) {
    var lives = 3
    var out = false
    var safe = false
    var lastCheckpointZ = 1e9f
    var time = 0f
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

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun racer(name: Any?) = racers.firstOrNull { it.entity.name == name }
fun inPlay() = racers.filter { !it.out && !it.safe }
fun alive() = racers.count { !it.out }

fun formatTime(t: Float): String {
    val cs = Math.round(max(t, 0f) * 100f)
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

onCreate { ctx ->
    playerName = ctx.properties["player"] ?: "Player"
    ctx.saves.data["mode"] = "standing"
    val lives = ctx.properties["lives"]?.toIntOrNull() ?: 3
    for (name in (ctx.properties["racers"] ?: "Player").split(",")) {
        val e = ctx.scene.find(name.trim())
        if (e == null) ctx.log.warn("Survival: no racer named $name") else racers.add(Racer(e).also { it.lives = lives })
    }
    finish = ctx.scene.find("Finish")
    countdownLeft = prop(ctx, "countdown", 3f)
    ctx.log.info("Survival: ${racers.size} racers, $lives lives each")
    ctx.events.emit("race.state", "countdown")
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
        countdownLeft -= dt
        val n = kotlin.math.ceil(countdownLeft.toDouble()).toInt()
        if (n < lastCount && n > 0) { lastCount = n; ctx.events.emit("race.countdown", n) }
        if (countdownLeft <= 0f) {
            state = "racing"
            ctx.events.emit("race.countdown", 0)
            ctx.events.emit("race.state", "racing")
        }
        return@onUpdate
    }
    raceTime += dt
    val every = prop(ctx, "checkpointEvery", 40f)
    for (r in racers) {
        if (r.out || r.safe) continue
        val p = r.entity.transform.position
        if (p.z < r.lastCheckpointZ - every) {
            r.lastCheckpointZ = p.z
            ctx.events.emit("race.checkpoint", mapOf("racer" to r.entity.name, "gate" to 0, "x" to p.x, "y" to p.y, "z" to p.z))
        }
        val f = finish
        if (f != null && p.z < f.transform.position.z) {
            r.safe = true
            val place = 1 + safeCount
            safeCount++
            ctx.log.info("Survival: ${r.entity.name} got down the slope in ${formatTime(raceTime)}")
            finishFor(ctx, r, "survived", place)
        }
    }
    checkEnd(ctx)
    val player = racer(playerName)
    if (player != null && !ended) {
        ctx.events.emit("race.hud", mapOf("time" to formatTime(raceTime), "gate" to player.lives,
            "gates" to (ctx.properties["lives"]?.toIntOrNull() ?: 3), "position" to alive(), "racers" to racers.size))
    }
}
