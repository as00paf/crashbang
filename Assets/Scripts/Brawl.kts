// The brawl between racers (CB-3): kicks, tackles and steals.
// - Kick (cb.kick): hits the nearest racer beside the kicker (within `kickReach` m sideways, `kickAlong` m ahead or
//   behind). The target wobbles and slows; a kick on a racer already wobbling knocks it off. `kickCooldown` s.
// - Tackle (cb.tackle): a lunge at the nearest racer ahead or beside within `tackleReach` m. Within `stealReach`:
//   (ahead, or beside up to 2.5 m behind) a steal (below); farther: both fall; nobody in reach: the tackler falls. `tackleCooldown` s.
// - Steal: the thief takes the target's place on the run and its speed (lands in its seat); the target is thrown
//   off where the thief was. Also by a hop (cb.jump) next to a racer who is wobbling or knocked off.
//   (A steal swaps the places, not the GT entities: every racer keeps its own GT, looks and race record.)
// Online (NetRace.kts): only this player's attacks are judged here, on what this player sees; the outcome goes through
// net.act, the host decides, and gt.kicked, gt.knock and gt.steal (Map thief/target/to/from: each a pose x,y,z, turn
// x,y,z, speed x,y,z) then happen in every game.
// Events in: gt.kick, gt.tackle, gt.hop (Map attacker[, ai]), snowball.hit, gt.kicked, gt.knocked_off, gt.reset,
//   race.racer_finished.
// Events out: gt.kicked (Map target/attacker), gt.knock (Map target/by), gt.stolen (Map thief/target),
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

import kotlin.math.abs
import kotlin.math.sqrt

val racers = ArrayList<ScriptEntity>()
var playerName = "Player"
val cooldown = HashMap<String, Float>()     // attacker -> time when it may attack again
val wobbleUntil = HashMap<String, Float>()
val knocked = HashSet<String>()
val done = HashSet<String>()                // racers past the finish: out of the brawl
var now = 0f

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
fun targets(attacker: ScriptEntity) = racers.filter { it.name != attacker.name && it.name !in done }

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

// The thief lands on the target's GT spot with its speed; the target is thrown off where the thief was.
fun steal(ctx: ScriptContext, thief: ScriptEntity, target: ScriptEntity) {
    if (ctx.net.isOnline) {
        act(ctx, "gt.steal", mapOf("thief" to thief.name, "target" to target.name,
            "to" to pose(ctx, target), "from" to pose(ctx, thief)))
        message(ctx, thief.name, "hud.steal")
        return
    }
    val tb = thief.getComponent(ScriptRigidBody::class) ?: return
    val ob = target.getComponent(ScriptRigidBody::class) ?: return
    val tp = Vector3f(thief.transform.position)
    val tr = Vector3f(thief.transform.rotation)
    val tv = Vector3f(tb.linearVelocity)
    val op = Vector3f(target.transform.position)
    val or = Vector3f(target.transform.rotation)
    val ov = Vector3f(ob.linearVelocity)
    tb.teleport(Vector3f(op.x, op.y + 0.1f, op.z), or)
    tb.linearVelocity = ov
    ob.teleport(Vector3f(tp.x, tp.y + 0.1f, tp.z), tr)
    ob.linearVelocity = Vector3f(tv.x * 0.5f, tv.y, tv.z * 0.5f)
    knocked.remove(thief.name)
    ctx.events.emit("gt.stolen", mapOf("thief" to thief.name, "target" to target.name))
    ctx.events.emit("gt.knock", mapOf("target" to target.name, "by" to thief.name))
    message(ctx, thief.name, "hud.steal")
    message(ctx, target.name, "hud.stolen")
}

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
    ctx.log.info("Brawl: ${racers.size} racers")
    fun attacker(m: Any?) = racer((m as? Map<*, *>)?.get("attacker"))
    ctx.events.on("gt.kick") { m -> attacker(m)?.let { kick(ctx, it, (m as Map<*, *>)["ai"] == true) } }
    ctx.events.on("gt.tackle") { m -> attacker(m)?.let { tackle(ctx, it) } }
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
    ctx.events.on("gt.steal") { m -> message(ctx, (m as? Map<*, *>)?.get("target").toString(), "hud.stolen") }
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
