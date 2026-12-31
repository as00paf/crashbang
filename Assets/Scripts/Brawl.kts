// The brawl between racers (CB-3): kicks, tackles and steals.
// - Kick (cb.kick): hits the nearest racer beside the kicker (within `kickReach` m sideways, `kickAlong` m ahead or
//   behind). The target wobbles and slows; a kick on a racer already wobbling knocks it off. `kickCooldown` s.
// - Tackle (cb.tackle): a lunge at the nearest racer ahead or beside within `tackleReach` m. Within `stealReach`:
//   (ahead, or beside up to 2.5 m behind) a steal (below); farther: both fall; nobody in reach: the tackler falls. `tackleCooldown` s.
// - Steal (CB-8): the riders change GTs. The thief leaps onto the seat of the target's GT and rides on with it, at its
//   speed; the target falls in the snow and runs to a free GT, such as the one the thief left (GtController.kts). Also by a
//   landing (below). Both riders of a duo go. An AI racer (gt.tackle with ai) only
//   lunges when it can steal, now and then (`aiStealChance` per try, one steal per `aiStealCooldown` s at most, none in
//   the first `aiStealFrom` s). A rider thrown off is left alone for `stolenGrace` s, and any rider for `backGrace` s after
//   getting on a GT again.
// - Landing (CB-11): a player who comes down from a jump (or off a ramp) onto the GT of a racer who wobbled during the
//   flight steals it; onto an empty GT, takes it (gt.steal with take) at the speed they came with. Only the landing
//   counts, within `landSide` and `landAlong` m of the GT's middle. The GT they leave drops in behind.
// - A rider on foot (CB-10) who reaches the empty GT of another racer changes GTs with them: gt.steal with take, nobody falls.
//   Riders.kts draws the riders: their leap, fall and run.
//   How: a racer entity (Player, Racer_n, Net_n) is a rider and the body under them: input, camera, lives, crew and race
//   record stay with it. The GT that stays where it was is the look on that body (the parts in `sledParts`): a steal
//   moves the bodies to each other's place (GtController.kts) and hangs each GT's parts under its new rider. Every GT
//   has the same physics, so this is the same as moving the riders. GtLooks.kts holds on to its own GT's parts.
// Online (NetRace.kts): only this player's attacks are judged here, on what this player sees; the outcome goes through
// net.act, the host decides, and gt.kicked, gt.knock and gt.steal then happen in every game.
// Ahead and beside go by the course line (Course.kts, CB-19).
// Events in: course.line, gt.kick, gt.tackle, gt.flying (Map racer/air), snowball.hit, gt.kicked, gt.steal, gt.knocked_off, gt.reset,
//   race.state, race.racer_finished.
// Events out: gt.kicked (Map target/attacker), gt.knock (Map target/by), gt.steal (Map thief/target/to/from/take[/leap]: to and
//   from are poses x,y,z, turn x,y,z, speed x,y,z; take: the target's rider was off it already;
//   leap: a landing, x,y,z where the thief was), gt.stolen (Map
//   thief/target/take, once the riders changed GTs),
//   brawl.result (Map attacker/kind/result/target: kick hit|miss, tackle steal|both|miss, land steal),
//   race.message (player only).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param kickReach: Float = 3.2
// @param kickAlong: Float = 2.8
// @param kickCooldown: Float = 1.5
// @param tackleReach: Float = 7.0
// @param stealReach: Float = 4.5
// @param tackleCooldown: Float = 3.0
// @param landSide: Float = 1.6
// @param landAlong: Float = 2.4
// @param aiKickChance: Float = 0.25
// @param aiKickCooldown: Float = 4.0
// @param aiStealChance: Float = 0.06
// @param aiStealCooldown: Float = 15.0
// @param aiStealFrom: Float = 8.0
// @param stolenGrace: Float = 3.0
// @param backGrace: Float = 1.5

import org.joml.Quaternionf
import kotlin.math.abs
import kotlin.math.sqrt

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

val racers = ArrayList<ScriptEntity>()
var playerName = "Player"
val cooldown = HashMap<String, Float>()     // attacker -> time when it may attack again
val wobbleUntil = HashMap<String, Float>()
val knocked = HashSet<String>()
val done = HashSet<String>()                // racers past the finish: out of the brawl
var now = 0f
var raceFrom = 0f                          // when the racing began
val stolenAt = HashMap<String, Float>()     // racer -> when it was thrown off by a steal

// This race's own dice (CB-13): ctx.random rolls the same numbers every time a scene opens, so the rivals would do the same in every
// race. RaceManager.kts counts the races in the profile; a test starts without one, so it always sees the first race.
var dice: ScriptRandomStream? = null
fun dice(ctx: ScriptContext) = dice ?: ctx.random.stream("race ${(ctx.saves.data["races"] as? Number)?.toInt() ?: 0} ${ctx.entity.name}").also { dice = it }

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

// The parts that are the GT, with the grips its rider holds; the riders (Riders.kts), the looks and the grooves stay with the racer.
val sledParts = setOf("Body", "Frame", "RunnerL", "RunnerR", "Ski", "Strut", "Steer", "Brake", "Grips")
val sledShapes = listOf("Rocket_", "Shark_", "Retro_", "Comet_")          // hidden ones too: GtLooks.kts may show them later
fun isSled(e: ScriptEntity) = e.name in sledParts || sledShapes.any { e.name.startsWith(it) }

fun changeGts(a: ScriptEntity, b: ScriptEntity) {
    val ofA = a.children.filter { isSled(it) }
    val ofB = b.children.filter { isSled(it) }
    for (p in ofA) p.setParent(b, false)
    for (p in ofB) p.setParent(a, false)
}

// A steal that happened (online: that the host allowed), on every game. The riders are drawn by Riders.kts.
fun stolen(ctx: ScriptContext, m: Map<*, *>) {
    val thief = racers.firstOrNull { it.name == m["thief"] } ?: return
    val target = racers.firstOrNull { it.name == m["target"] } ?: return
    if (((m["to"] as? List<*>)?.size ?: 0) < 9 || ((m["from"] as? List<*>)?.size ?: 0) < 9) return
    val take = m["take"] == true
    changeGts(thief, target)
    knocked.remove(thief.name)
    wobbleUntil.remove(thief.name)
    if (take) stolenAt[thief.name] = now + prop(ctx, "backGrace", 1.5f)
    else stolenAt[target.name] = now + prop(ctx, "stolenGrace", 3f)
    message(ctx, thief.name, if (take) "hud.took" else "hud.steal")
    message(ctx, target.name, if (take) "hud.taken" else "hud.stolen")
    ctx.log.info("Brawl: ${thief.name} rides the GT of ${target.name} now")
    ctx.events.emit("gt.stolen", mapOf("thief" to thief.name, "target" to target.name, "take" to take))
}

fun message(ctx: ScriptContext, who: String, key: String) {
    if (who == playerName) ctx.events.emit("race.message", key)
}

fun result(ctx: ScriptContext, attacker: String, kind: String, res: String, target: String?) {
    ctx.events.emit("brawl.result", mapOf("attacker" to attacker, "kind" to kind, "result" to res,
        "target" to (target ?: "")))
    ctx.log.info("Brawl: $attacker $kind -> $res${if (target != null) " ($target)" else ""}")
}

// Where `other` is from `self`: along = how far ahead down the run, side = how far beside.
fun along(self: ScriptEntity, other: ScriptEntity): Float {
    val a = self.transform.position
    val b = other.transform.position
    val w = way(a)
    return (b.x - a.x) * w[2] + (b.z - a.z) * w[3]
}
fun side(self: ScriptEntity, other: ScriptEntity): Float {
    val a = self.transform.position
    val b = other.transform.position
    val w = way(a)
    return abs((b.x - a.x) * -w[3] + (b.z - a.z) * w[2])
}
fun dist(self: ScriptEntity, other: ScriptEntity): Float {
    val a = self.transform.position
    val b = other.transform.position
    return sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z))
}

fun ready(ctx: ScriptContext, who: String) = now >= (cooldown[who] ?: 0f)

// The thief lands on the target's GT; the target is thrown off and gets the thief's (`stolen`, GtController.kts).
fun steal(ctx: ScriptContext, thief: ScriptEntity, target: ScriptEntity) =
    act(ctx, "gt.steal", mapOf("thief" to thief.name, "target" to target.name,
        "to" to pose(ctx, target), "from" to pose(ctx, thief), "take" to (target.name in knocked)))

fun kick(ctx: ScriptContext, attacker: ScriptEntity, ai: Boolean) {
    if (attacker.name in knocked || !ready(ctx, attacker.name)) return
    val reach = prop(ctx, "kickReach", 3.2f)
    val target = targets(attacker).filter {
        it.name !in knocked && abs(along(attacker, it)) < prop(ctx, "kickAlong", 2.8f) &&
            side(attacker, it) < reach
    }.minByOrNull { dist(attacker, it) }
    if (ai) {
        // AIs only kick when someone is beside them, and not every time.
        if (target == null || !dice(ctx).chance(prop(ctx, "aiKickChance", 0.35f))) {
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
        it.name !in knocked && along(attacker, it) > -2.5f && dist(attacker, it) <= prop(ctx, "stealReach", 4.5f)
    }.minByOrNull { dist(attacker, it) } ?: return
    if (!dice(ctx).chance(prop(ctx, "aiStealChance", 0.12f))) return
    cooldown["steal ${attacker.name}"] = now + prop(ctx, "aiStealCooldown", 12f)
    steal(ctx, attacker, target)
    result(ctx, attacker.name, "tackle", "steal", target.name)
}

fun tackle(ctx: ScriptContext, attacker: ScriptEntity) {
    if (attacker.name in knocked || !ready(ctx, attacker.name)) return
    cooldown[attacker.name] = now + prop(ctx, "tackleCooldown", 3f)
    val reach = prop(ctx, "tackleReach", 7f)
    val target = targets(attacker).filter {
        along(attacker, it) > -2.5f && dist(attacker, it) < (if (it.name in knocked) prop(ctx, "stealReach", 4.5f) else reach)
    }.minByOrNull { dist(attacker, it) + if (it.name in knocked) 100f else 0f }          // an empty GT only when nobody rides close by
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

// One physics step of a player's flight, `air` s after it left the snow: whether they come down on a GT they can have.
fun land(ctx: ScriptContext, thief: ScriptEntity, air: Float) {
    if (thief.name in knocked || !ready(ctx, "land ${thief.name}")) return
    val v = thief.getComponent(ScriptRigidBody::class)?.linearVelocity ?: return
    val p = thief.transform.position
    for (target in targets(thief)) {
        val take = target.name in knocked
        if (!take && (wobbleUntil[target.name] ?: 0f) <= now - air) continue
        val d = Vector3f(p).sub(target.transform.position)
        if (d.length() > 4f) continue
        // Measured along the target GT, which lies as the snow does: up the slope is not above it.
        val turn = Quaternionf(target.transform.orientation)
        val up = turn.transform(Vector3f(0f, 1f, 0f))
        if (up.y < 0.5f) up.set(0f, 1f, 0f)                  // tipped over
        val high = d.dot(up)
        val aside = abs(d.dot(turn.transform(Vector3f(1f, 0f, 0f))))
        val ahead = abs(d.dot(turn.transform(Vector3f(0f, 0f, 1f))))
        if (high < 0.25f || high > 1.2f || v.dot(up) >= 0f) continue
        if (aside > prop(ctx, "landSide", 1.6f) || ahead > prop(ctx, "landAlong", 2.4f)) continue
        cooldown["land ${thief.name}"] = now + 0.6f         // online: until the host answers
        val to = pose(ctx, target).toMutableList()
        val from = pose(ctx, thief).toMutableList()
        // Along the snow: the way down is over.
        val flat = Vector3f(v).sub(Vector3f(up).mul(v.dot(up)))
        if (take) for (i in 0..5) to[3 + i] = if (i < 3) from[3 + i] else flat[i - 3]
        // Two GTs do not fit in one place: the thief's own drops in behind, where both came from.
        val back = if (flat.length() > 1f) flat.normalize(-2.4f) else way(p).let { Vector3f(it[2] * -2.4f, 0f, it[3] * -2.4f) }
        for (i in 0..2) from[i] = to[i] + back[i] + up[i] * 0.3f
        act(ctx, "gt.steal", mapOf("thief" to thief.name, "target" to target.name, "to" to to, "from" to from,
            "take" to take, "leap" to listOf(p.x, p.y, p.z)))
        result(ctx, thief.name, "land", "steal", target.name)
        return
    }
}

onCreate { ctx ->
    playerName = myName(ctx)
    watchLine(ctx)
    for (name in racerNames(ctx)) {
        if (ctx.saves.data["mode"] == "timetrial" && !ctx.net.isOnline && name != playerName) continue
        val e = ctx.scene.find(name)
        if (e == null) ctx.log.warn("Brawl: no racer named $name") else racers.add(e)
    }
    ctx.log.info("Brawl: ${racers.size} racers")
    ctx.events.on("race.state") { s -> if (s == "racing") raceFrom = now }
    ctx.events.on("gt.steal") { m -> (m as? Map<*, *>)?.let { stolen(ctx, it) } }
    fun attacker(m: Any?) = racer((m as? Map<*, *>)?.get("attacker"))
    ctx.events.on("gt.kick") { m -> attacker(m)?.let { kick(ctx, it, (m as Map<*, *>)["ai"] == true) } }
    ctx.events.on("gt.tackle") { m -> attacker(m)?.let { if ((m as Map<*, *>)["ai"] == true) aiTackle(ctx, it) else tackle(ctx, it) } }
    ctx.events.on("gt.flying") { m -> (m as? Map<*, *>)?.let { f -> racer(f["racer"])?.let { land(ctx, it, (f["air"] as Number).toFloat()) } } }
    ctx.events.on("snowball.hit") { m -> (m as? Map<*, *>)?.get("target")?.let { wobbleUntil[it.toString()] = now + 1f } }
    ctx.events.on("gt.kicked") { m -> (m as? Map<*, *>)?.get("target")?.let { wobbleUntil[it.toString()] = now + 1.6f } }
    ctx.events.on("gt.knocked_off") { n -> knocked.add(n.toString()) }
    ctx.events.on("gt.reset") { n ->
        if (knocked.remove(n.toString())) stolenAt[n.toString()] = maxOf(stolenAt[n.toString()] ?: 0f, now + prop(ctx, "backGrace", 1.5f))
    }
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
