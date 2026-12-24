// The brawl between racers (CB-3): kicks, tackles and steals.
// - Kick (cb.kick): hits the nearest racer beside the kicker (within `kickReach` m sideways, `kickAlong` m ahead or
//   behind). The target wobbles and slows; a kick on a racer already wobbling knocks it off. `kickCooldown` s.
// - Tackle (cb.tackle): a lunge at the nearest racer ahead or beside within `tackleReach` m. Within `stealReach`:
//   (ahead, or beside up to 2.5 m behind) a steal (below); farther: both fall; nobody in reach: the tackler falls. `tackleCooldown` s.
// - Steal (CB-8): the riders change GTs. The thief leaps onto the seat of the target's GT and rides on with it, at its
//   speed; the target falls in the snow, then gets on the GT the thief left (GtController.kts). Also by a hop (cb.jump)
//   next to a racer who is wobbling or knocked off. Both riders of a duo go. An AI racer (gt.tackle with ai) only
//   lunges when it can steal, now and then (`aiStealChance` per try, one steal per `aiStealCooldown` s at most, none in
//   the first `aiStealFrom` s). A rider thrown off is left alone for `stolenGrace` s.
//   How: a racer entity (Player, Racer_n, Net_n) is a rider and the body under them: input, camera, lives, crew and race
//   record stay with it. The GT that stays where it was is the look on that body (the parts in `sledParts`): a steal
//   moves the bodies to each other's place (GtController.kts) and hangs each GT's parts under its new rider. Every GT
//   has the same physics, so this is the same as moving the riders. GtLooks.kts holds on to its own GT's parts.
// Online (NetRace.kts): only this player's attacks are judged here, on what this player sees; the outcome goes through
// net.act, the host decides, and gt.kicked, gt.knock and gt.steal then happen in every game.
// Events in: gt.crouch (Map racer/amount), gt.kick, gt.tackle, gt.hop (Map attacker[, ai]), snowball.hit, gt.kicked, gt.steal, gt.knocked_off, gt.reset,
//   race.state, race.racer_finished.
// Events out: gt.kicked (Map target/attacker), gt.knock (Map target/by), gt.steal (Map thief/target/to/from: to and
//   from are poses x,y,z, turn x,y,z, speed x,y,z), gt.stolen (Map thief/target, once the riders changed GTs),
//   brawl.result (Map attacker/kind/result/target: kick hit|miss, tackle steal|both|miss, hop steal),
//   race.message (player only).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3
// @param player: String = Player
// @param kickReach: Float = 3.2
// @param kickAlong: Float = 2.8
// @param kickCooldown: Float = 1.5
// @param tackleReach: Float = 7.0
// @param stealReach: Float = 4.5
// @param tackleCooldown: Float = 3.0
// @param hopStealReach: Float = 3.5
// @param aiKickChance: Float = 0.35
// @param aiKickCooldown: Float = 4.0
// @param aiStealChance: Float = 0.12
// @param aiStealCooldown: Float = 12.0
// @param aiStealFrom: Float = 8.0
// @param stolenGrace: Float = 3.0
// @param leapSeconds: Float = 0.45

import org.joml.Quaternionf
import kotlin.math.abs
import kotlin.math.sqrt

val racers = ArrayList<ScriptEntity>()
var playerName = "Player"
val cooldown = HashMap<String, Float>()     // attacker -> time when it may attack again
val wobbleUntil = HashMap<String, Float>()
val knocked = HashSet<String>()
val done = HashSet<String>()                // racers past the finish: out of the brawl
var now = 0f
var raceFrom = 0f                          // when the racing began
val stolenAt = HashMap<String, Float>()     // racer -> when it was thrown off by a steal

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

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

// What an attack does: at once offline; online the host decides and tells every game.
fun act(ctx: ScriptContext, event: String, data: Map<String, Any?>) {
    if (ctx.net.isOnline) ctx.events.emit("net.act", mapOf("event" to event, "data" to data))
    else ctx.events.emit(event, data)
}

val lastSeen = HashMap<String, Pair<Float, Vector3f>>()
val speeds = HashMap<String, Vector3f>()             // online: another player's GT reports no velocity here
fun pose(ctx: ScriptContext, e: ScriptEntity): List<Float> {
    val p = e.transform.position
    val r = e.transform.rotation
    val v = if (rides(ctx, e.name)) e.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f() else speeds[e.name] ?: Vector3f()
    return listOf(p.x, p.y, p.z, r.x, r.y, r.z, v.x, v.y, v.z)
}
fun racer(name: Any?) = racers.firstOrNull { it.name == name && it.name !in done }
fun targets(attacker: ScriptEntity) = racers.filter { it.name != attacker.name && it.name !in done && now >= (stolenAt[it.name] ?: -99f) }

// The parts that are the GT; every other part of a racer is its riders.
val sledParts = setOf("Body", "Nose", "RunnerL", "RunnerR")
val sledShapes = listOf("Rocket_", "Shark_", "Retro_")
fun isSled(e: ScriptEntity) = e.name in sledParts || sledShapes.any { e.name.startsWith(it) }

fun changeGts(a: ScriptEntity, b: ScriptEntity) {
    val ofA = a.children.filter { isSled(it) }
    val ofB = b.children.filter { isSled(it) }
    for (p in ofA) p.setParent(b, false)
    for (p in ofB) p.setParent(a, false)
}

// Riders on their way between two GTs, drawn beside the GT they will sit on. `from` is where they were, from there (world).
class Seat(val part: ScriptEntity, val at: Vector3f, val turn: Quaternionf)
class Move(val racer: ScriptEntity, val from: Vector3f, val fall: Boolean) { var t = 0f }
val seats = HashMap<String, List<Seat>>()
val moves = HashMap<String, Move>()
val pivot = Vector3f(0f, 0.6f, -0.2f)

fun smooth(v: Float): Float { val k = v.coerceIn(0f, 1f); return k * k * (3f - 2f * k) }

// True once the rider sits.
fun drawMove(ctx: ScriptContext, m: Move): Boolean {
    val way: Float                       // 1 = still at the old seat, 0 = on the GT
    val lift: Float
    val tilt: Float
    val over: Boolean
    var push = 0f                        // m off the old seat, on the side away from the other GT
    if (!m.fall) {                       // the leap
        val k = m.t / prop(ctx, "leapSeconds", 0.45f)
        way = 1f - smooth(k)
        lift = 4f * k.coerceIn(0f, 1f) * (1f - k.coerceIn(0f, 1f)) * 1.1f
        tilt = 0f
        over = k >= 1f
    } else {                             // off the far side, in the snow, up again and onto the other GT within 2 s
        way = 1f - smooth((m.t - 1.1f) / 0.8f)
        push = 1.7f * smooth(m.t / 0.45f)
        val fly = (m.t / 0.45f).coerceIn(0f, 1f)
        val down = smooth((m.t - 0.1f) / 0.35f) * (1f - smooth((m.t - 1f) / 0.3f))
        val hop = ((m.t - 1.6f) / 0.35f).coerceIn(0f, 1f)
        lift = -0.5f * down + 4f * hop * (1f - hop) * 0.5f + 4f * fly * (1f - fly) * 0.6f
        tilt = -85f * down
        over = m.t >= 1.95f
    }
    val side = if (m.from.x >= 0f) push else -push
    val off = Vector3f((m.from.x + side) * way, m.from.y * way + lift, (m.from.z + push * 0.5f) * way)
    val toLocal = Quaternionf(m.racer.transform.orientation).conjugate()
    toLocal.transform(off)
    val turn = Quaternionf().rotateX(Math.toRadians(tilt.toDouble()).toFloat())
    for (s in seats[m.racer.name] ?: listOf()) {
        val p = Vector3f(s.at)
        var q = s.turn
        if (!over) {
            turn.transform(p.sub(pivot)).add(pivot).add(off)
            q = Quaternionf(turn).mul(s.turn)
        }
        s.part.transform.position.set(p)
        s.part.transform.setOrientation(q)
    }
    return over
}

// How riders sit (gt.crouch): low and forward in a tuck or before a jump, up and back when braking.
val crouch = HashMap<String, Float>()
val crouchTo = HashMap<String, Float>()
fun drawCrouch(racer: String, dt: Float) {
    val to = crouchTo[racer] ?: return
    val c = crouch[racer] ?: 0f
    if (c == to || racer in moves) return
    val next = if (kotlin.math.abs(to - c) < 0.02f) to else c + (to - c) * minOf(12f * dt, 1f)
    crouch[racer] = next
    for (s in seats[racer] ?: return) {
        val high = (s.at.y - 0.2f).coerceIn(0f, 1f)             // the seat stays, the head moves most
        s.part.transform.position.set(Vector3f(s.at.x, s.at.y - 0.4f * high * maxOf(next, 0f), s.at.z + 0.45f * high * next))
    }
}

fun startMove(ctx: ScriptContext, racer: ScriptEntity, from: Vector3f, fall: Boolean) {
    crouch[racer.name] = 0f                  // drawMove puts every part on its seat
    val m = Move(racer, from, fall)
    moves[racer.name] = m
    drawMove(ctx, m)
}

// A steal that happened (online: that the host allowed), on every game.
fun stolen(ctx: ScriptContext, m: Map<*, *>) {
    val thief = racers.firstOrNull { it.name == m["thief"] } ?: return
    val target = racers.firstOrNull { it.name == m["target"] } ?: return
    val to = (m["to"] as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return
    val from = (m["from"] as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return
    if (to.size < 9 || from.size < 9) return
    changeGts(thief, target)
    startMove(ctx, thief, Vector3f(from[0] - to[0], from[1] - to[1], from[2] - to[2]), false)
    startMove(ctx, target, Vector3f(to[0] - from[0], to[1] - from[1], to[2] - from[2]), true)
    knocked.remove(thief.name)
    wobbleUntil.remove(thief.name)
    stolenAt[target.name] = now + prop(ctx, "stolenGrace", 3f)
    message(ctx, thief.name, "hud.steal")
    message(ctx, target.name, "hud.stolen")
    ctx.log.info("Brawl: ${thief.name} rides the GT of ${target.name} now")
    ctx.events.emit("gt.stolen", mapOf("thief" to thief.name, "target" to target.name))
}

fun message(ctx: ScriptContext, who: String, key: String) {
    if (who == playerName) ctx.events.emit("race.message", key)
}

fun result(ctx: ScriptContext, attacker: String, kind: String, res: String, target: String?) {
    ctx.events.emit("brawl.result", mapOf("attacker" to attacker, "kind" to kind, "result" to res,
        "target" to (target ?: "")))
    ctx.log.info("Brawl: $attacker $kind -> $res${if (target != null) " ($target)" else ""}")
}

// World offsets of `other` from `self`: along = how far ahead down the run (the run goes -Z), side = |dx|.
fun along(self: ScriptEntity, other: ScriptEntity) = self.transform.position.z - other.transform.position.z
fun side(self: ScriptEntity, other: ScriptEntity) = abs(other.transform.position.x - self.transform.position.x)
fun dist(self: ScriptEntity, other: ScriptEntity): Float {
    val a = self.transform.position
    val b = other.transform.position
    return sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z))
}

fun ready(ctx: ScriptContext, who: String) = now >= (cooldown[who] ?: 0f)

// The thief lands on the target's GT; the target is thrown off and gets the thief's (`stolen`, GtController.kts).
fun steal(ctx: ScriptContext, thief: ScriptEntity, target: ScriptEntity) =
    act(ctx, "gt.steal", mapOf("thief" to thief.name, "target" to target.name,
        "to" to pose(ctx, target), "from" to pose(ctx, thief)))

fun kick(ctx: ScriptContext, attacker: ScriptEntity, ai: Boolean) {
    if (attacker.name in knocked || !ready(ctx, attacker.name)) return
    val reach = prop(ctx, "kickReach", 3.2f)
    val target = targets(attacker).filter {
        it.name !in knocked && abs(along(attacker, it)) < prop(ctx, "kickAlong", 2.8f) &&
            side(attacker, it) < reach
    }.minByOrNull { dist(attacker, it) }
    if (ai) {
        // AIs only kick when someone is beside them, and not every time.
        if (target == null || !ctx.random.chance(prop(ctx, "aiKickChance", 0.35f))) {
            cooldown[attacker.name] = now + 0.5f
            return
        }
        cooldown[attacker.name] = now + prop(ctx, "aiKickCooldown", 4f)
    } else cooldown[attacker.name] = now + prop(ctx, "kickCooldown", 1.5f)
    if (target == null) {
        result(ctx, attacker.name, "kick", "miss", null)
        return
    }
    act(ctx, "gt.kicked", mapOf("target" to target.name, "attacker" to attacker.name))
    message(ctx, attacker.name, "hud.kick_hit")
    if (!ctx.net.isOnline) message(ctx, target.name, "hud.kicked")
    result(ctx, attacker.name, "kick", "hit", target.name)
}

// An AI racer lunges only at a GT it can take, and not every time.
fun aiTackle(ctx: ScriptContext, attacker: ScriptEntity) {
    if (attacker.name in knocked || !ready(ctx, "steal ${attacker.name}") || now < raceFrom + prop(ctx, "aiStealFrom", 8f)) return
    val target = targets(attacker).filter {
        along(attacker, it) > -2.5f && dist(attacker, it) <= prop(ctx, "stealReach", 4.5f)
    }.minByOrNull { dist(attacker, it) } ?: return
    if (!ctx.random.chance(prop(ctx, "aiStealChance", 0.12f))) return
    cooldown["steal ${attacker.name}"] = now + prop(ctx, "aiStealCooldown", 12f)
    steal(ctx, attacker, target)
    result(ctx, attacker.name, "tackle", "steal", target.name)
}

fun tackle(ctx: ScriptContext, attacker: ScriptEntity) {
    if (attacker.name in knocked || !ready(ctx, attacker.name)) return
    cooldown[attacker.name] = now + prop(ctx, "tackleCooldown", 3f)
    val reach = prop(ctx, "tackleReach", 7f)
    val target = targets(attacker).filter {
        along(attacker, it) > -2.5f && dist(attacker, it) < reach
    }.minByOrNull { dist(attacker, it) }
    when {
        target == null -> {
            act(ctx, "gt.knock", mapOf("target" to attacker.name, "by" to attacker.name))
            message(ctx, attacker.name, "hud.tackle_miss")
            result(ctx, attacker.name, "tackle", "miss", null)
        }
        dist(attacker, target) <= prop(ctx, "stealReach", 4.5f) -> {
            steal(ctx, attacker, target)
            result(ctx, attacker.name, "tackle", "steal", target.name)
        }
        else -> {
            act(ctx, "gt.knock", mapOf("target" to attacker.name, "by" to attacker.name))
            act(ctx, "gt.knock", mapOf("target" to target.name, "by" to attacker.name))
            message(ctx, attacker.name, "hud.tackle_both")
            if (!ctx.net.isOnline) message(ctx, target.name, "hud.tackled")
            result(ctx, attacker.name, "tackle", "both", target.name)
        }
    }
}

// A hop next to a racer who is wobbling or knocked off lands the hopper in its seat.
fun hop(ctx: ScriptContext, attacker: ScriptEntity) {
    if (attacker.name in knocked) return
    val reach = prop(ctx, "hopStealReach", 3.5f)
    val target = targets(attacker).filter {
        dist(attacker, it) < reach &&
            (it.name in knocked || (wobbleUntil[it.name] ?: 0f) > now) &&
            attacker.transform.position.y > it.transform.position.y - 0.3f
    }.minByOrNull { dist(attacker, it) } ?: return
    steal(ctx, attacker, target)
    result(ctx, attacker.name, "hop", "steal", target.name)
}

onCreate { ctx ->
    playerName = myName(ctx)
    for (name in racerNames(ctx)) {
        if (ctx.saves.data["mode"] == "timetrial" && !ctx.net.isOnline && name != playerName) continue
        val e = ctx.scene.find(name)
        if (e == null) ctx.log.warn("Brawl: no racer named $name") else racers.add(e)
    }
    for (r in racers) seats[r.name] = r.children.filter { !isSled(it) && it.name != "Looks" }
        .map { Seat(it, Vector3f(it.transform.position), Quaternionf(it.transform.orientation)) }
    ctx.log.info("Brawl: ${racers.size} racers")
    ctx.events.on("race.state") { s -> if (s == "racing") raceFrom = now }
    ctx.events.on("gt.crouch") { m -> (m as? Map<*, *>)?.let { crouchTo[it["racer"].toString()] = (it["amount"] as? Number)?.toFloat() ?: 0f } }
    ctx.events.on("gt.steal") { m -> (m as? Map<*, *>)?.let { stolen(ctx, it) } }
    fun attacker(m: Any?) = racer((m as? Map<*, *>)?.get("attacker"))
    ctx.events.on("gt.kick") { m -> attacker(m)?.let { kick(ctx, it, (m as Map<*, *>)["ai"] == true) } }
    ctx.events.on("gt.tackle") { m -> attacker(m)?.let { if ((m as Map<*, *>)["ai"] == true) aiTackle(ctx, it) else tackle(ctx, it) } }
    ctx.events.on("gt.hop") { m -> attacker(m)?.let { hop(ctx, it) } }
    ctx.events.on("snowball.hit") { m -> (m as? Map<*, *>)?.get("target")?.let { wobbleUntil[it.toString()] = now + 1f } }
    ctx.events.on("gt.kicked") { m -> (m as? Map<*, *>)?.get("target")?.let { wobbleUntil[it.toString()] = now + 1.6f } }
    ctx.events.on("gt.knocked_off") { n -> knocked.add(n.toString()) }
    ctx.events.on("gt.reset") { n -> knocked.remove(n.toString()) }
    ctx.events.on("race.racer_finished") { n -> done.add(n.toString()) }
    ctx.events.on("racer.gone") { n -> racers.removeAll { it.name == n } }
    if (!ctx.net.isOnline) return@onCreate
    // The victim's messages, once the host said so.
    ctx.events.on("gt.kicked") { m -> message(ctx, (m as? Map<*, *>)?.get("target").toString(), "hud.kicked") }
    ctx.events.on("gt.knock") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["by"] != map["target"]) message(ctx, map["target"].toString(), "hud.tackled")
    }
}

onUpdate { ctx, dt ->
    now += dt
    if (moves.isNotEmpty()) moves.values.toList().forEach { it.t += dt; if (drawMove(ctx, it)) moves.remove(it.racer.name) }
    for (r in racers) drawCrouch(r.name, dt)
    if (!ctx.net.isOnline) return@onUpdate
    for (r in racers) {
        val p = r.transform.position
        val old = lastSeen[r.name]
        if (old != null && now - old.first < 0.2f) continue
        if (old != null) (now - old.first).let { s ->
            speeds[r.name] = Vector3f((p.x - old.second.x) / s, (p.y - old.second.y) / s, (p.z - old.second.z) / s)
        }
        lastSeen[r.name] = now to Vector3f(p)
    }
}
