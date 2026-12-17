// Snowballs: a pool of pre-placed balls (Snowball_01..n under this entity), parked on a hidden shelf when unused.
// Racers carry up to `maxAmmo` balls and refill by riding through a powder pile (Powder_1..n).
// Events in: snowball.throw (Map thrower[, ai]).
// Events out: snowball.hit (Map target/thrower), snowball.ammo (Map racer/count), race.message (player refill).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3
// @param player: String = Player
// @param maxAmmo: Int = 3
// @param speed: Float = 28.0
// @param aiRange: Float = 25.0
// @param aimRange: Float = 45.0
// @param lifetime: Float = 2.5
// @param hitRadius: Float = 0.7
// @param powderRadius: Float = 4.5
// @param shelf: String = 300,-39,0

import kotlin.math.abs
import kotlin.math.sqrt

class Ball(val entity: ScriptEntity, val slot: Int) {
    var live = false
    var age = 0f
    var thrower = ""
}

val balls = ArrayList<Ball>()
val racers = ArrayList<ScriptEntity>()
val powder = ArrayList<ScriptEntity>()
val ammo = HashMap<String, Int>()
var shelf = Vector3f(300f, -39f, 0f)
var playerName = "Player"

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun maxAmmo(ctx: ScriptContext) = ctx.properties["maxAmmo"]?.toIntOrNull() ?: 3

fun park(b: Ball) {
    b.live = false
    b.entity.getComponent(ScriptRigidBody::class)?.teleport(
        Vector3f(shelf.x + b.slot * 1.2f, shelf.y, shelf.z), Vector3f(0f, 0f, 0f))
}

fun setAmmo(ctx: ScriptContext, name: String, count: Int) {
    if (ammo[name] == count) return
    ammo[name] = count
    ctx.events.emit("snowball.ammo", mapOf("racer" to name, "count" to count))
}

// The racer to aim at: the nearest one ahead of the thrower (lower z) within range, preferring the player for AIs.
fun pickTarget(ctx: ScriptContext, thrower: ScriptEntity, range: Float, preferPlayer: Boolean): ScriptEntity? {
    val p = thrower.transform.position
    var best: ScriptEntity? = null
    var bestScore = Float.MAX_VALUE
    for (r in racers) {
        if (r.name == thrower.name) continue
        val q = r.transform.position
        val ahead = p.z - q.z
        if (ahead < 1f || ahead > range || abs(q.x - p.x) > ahead * 0.8f + 3f) continue
        var score = ahead + abs(q.x - p.x)
        if (preferPlayer && r.name == playerName) score -= 1000f
        if (score < bestScore) { bestScore = score; best = r }
    }
    return best
}

fun throwBall(ctx: ScriptContext, throwerName: String, ai: Boolean) {
    val thrower = racers.firstOrNull { it.name == throwerName } ?: return
    val left = ammo[throwerName] ?: 0
    if (left <= 0) return
    val target = pickTarget(ctx, thrower, if (ai) prop(ctx, "aiRange", 25f) else prop(ctx, "aimRange", 45f), ai)
    if (ai && target == null) return                   // AIs only throw at someone close ahead
    val ball = balls.firstOrNull { !it.live } ?: balls.minByOrNull { -it.age } ?: return
    val tb = thrower.getComponent(ScriptRigidBody::class)
    val tv = tb?.linearVelocity ?: Vector3f()
    val p = thrower.transform.position
    val start = Vector3f(p.x, p.y + 1.4f, p.z - 1.8f)
    val speed = prop(ctx, "speed", 28f)
    val dir: Vector3f
    if (target != null) {
        val q = target.transform.position
        val qv = target.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f()
        val dist = sqrt((q.x - start.x) * (q.x - start.x) + (q.z - start.z) * (q.z - start.z))
        val t = dist / speed
        // Lead the target by its speed relative to the thrower over the flight time.
        dir = Vector3f(q.x + (qv.x - tv.x) * t - start.x, q.y + 0.6f + (qv.y - tv.y) * t - start.y,
            q.z + (qv.z - tv.z) * t - start.z)
    } else {
        val car = thrower.getComponent(ScriptVehicle::class)
        val f = car?.forward ?: Vector3f(0f, 0f, -1f)
        dir = Vector3f(f.x, 0.05f, f.z)
    }
    dir.normalize().mul(speed)
    val body = ball.entity.getComponent(ScriptRigidBody::class) ?: return
    body.teleport(start, Vector3f(0f, 0f, 0f))
    body.linearVelocity = Vector3f(tv.x + dir.x, tv.y + dir.y + 1.5f, tv.z + dir.z)
    ball.live = true
    ball.age = 0f
    ball.thrower = throwerName
    setAmmo(ctx, throwerName, left - 1)
    ctx.log.info("Snowballs: $throwerName throws at ${target?.name ?: "nothing"}")
}

onCreate { ctx ->
    playerName = ctx.properties["player"] ?: "Player"
    (ctx.properties["shelf"] ?: "300,-39,0").split(",").map { it.trim().toFloat() }.let { shelf = Vector3f(it[0], it[1], it[2]) }
    var i = 1
    while (true) {
        val e = ctx.scene.find("Snowball_%02d".format(i)) ?: break
        balls.add(Ball(e, i)); i++
    }
    for (name in (ctx.properties["racers"] ?: "Player").split(",")) {
        ctx.scene.find(name.trim())?.let { racers.add(it); setAmmo(ctx, it.name, maxAmmo(ctx)) }
    }
    i = 1
    while (true) {
        powder.add(ctx.scene.find("Powder_$i") ?: break); i++
    }
    ctx.log.info("Snowballs: ${balls.size} balls, ${racers.size} racers, ${powder.size} powder piles")
    ctx.events.on("snowball.throw") { m ->
        val map = m as? Map<*, *> ?: return@on
        throwBall(ctx, map["thrower"] as? String ?: return@on, map["ai"] == true)
    }
}

var parkedOnce = false

onFixedUpdate { ctx, dt ->
    if (!parkedOnce) { parkedOnce = true; for (b in balls) park(b) }
    val r = prop(ctx, "hitRadius", 0.7f)
    for (b in balls) {
        if (!b.live) continue
        b.age += dt
        if (b.age > prop(ctx, "lifetime", 2.5f)) { park(b); continue }
        val p = b.entity.transform.position
        val hit = ctx.physics.overlapBox(Vector3f(p.x, p.y, p.z), Vector3f(r, r, r), 0f)
            .firstOrNull { e -> e.name != b.thrower && racers.any { it.name == e.name } }
        if (hit != null) {
            ctx.events.emit("snowball.hit", mapOf("target" to hit.name, "thrower" to b.thrower))
            ctx.log.info("Snowballs: ${b.thrower} hits ${hit.name}")
            park(b)
        }
    }
    // Powder piles refill the racers riding through them.
    val pr = prop(ctx, "powderRadius", 4.5f)
    for (racer in racers) {
        val q = racer.transform.position
        if (powder.any { abs(it.transform.position.x - q.x) < pr && abs(it.transform.position.z - q.z) < pr }) {
            if ((ammo[racer.name] ?: 0) < maxAmmo(ctx)) {
                setAmmo(ctx, racer.name, maxAmmo(ctx))
                if (racer.name == playerName) ctx.events.emit("race.message", "hud.refill")
            }
        }
    }
}
