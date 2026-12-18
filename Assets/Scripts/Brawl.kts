// The brawl between racers (CB-3): kicks, tackles and steals.
// - Kick (cb.kick): hits the nearest racer beside the kicker (within `kickReach` m sideways, `kickAlong` m ahead or
//   behind). The target wobbles and slows; a kick on a racer already wobbling knocks it off. `kickCooldown` s.
// - Tackle (cb.tackle): a lunge at the nearest racer ahead or beside within `tackleReach` m. Within `stealReach`:
//   (ahead, or beside up to 2.5 m behind) a steal (below); farther: both fall; nobody in reach: the tackler falls. `tackleCooldown` s.
// - Steal: the thief takes the target's place on the run and its speed (lands in its seat); the target is thrown
//   off where the thief was. Also by a hop (cb.jump) next to a racer who is wobbling or knocked off.
//   (A steal swaps the places, not the GT entities: every racer keeps its own GT, looks and race record.)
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
    ctx.events.emit("gt.kicked", mapOf("target" to target.name, "attacker" to attacker.name))
    message(ctx, attacker.name, "hud.kick_hit")
    message(ctx, target.name, "hud.kicked")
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
            ctx.events.emit("gt.knock", mapOf("target" to attacker.name, "by" to attacker.name))
            message(ctx, attacker.name, "hud.tackle_miss")
            result(ctx, attacker.name, "tackle", "miss", null)
        }
        dist(attacker, target) <= prop(ctx, "stealReach", 4.5f) -> {
            steal(ctx, attacker, target)
            result(ctx, attacker.name, "tackle", "steal", target.name)
        }
        else -> {
            ctx.events.emit("gt.knock", mapOf("target" to attacker.name, "by" to attacker.name))
            ctx.events.emit("gt.knock", mapOf("target" to target.name, "by" to attacker.name))
            message(ctx, attacker.name, "hud.tackle_both")
            message(ctx, target.name, "hud.tackled")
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
    playerName = ctx.properties["player"] ?: "Player"
    for (name in (ctx.properties["racers"] ?: "Player").split(",")) {
        if (ctx.saves.data["mode"] == "timetrial" && name.trim() != (ctx.properties["player"] ?: "Player")) continue
        val e = ctx.scene.find(name.trim())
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
}

onUpdate { _, dt -> now += dt }
