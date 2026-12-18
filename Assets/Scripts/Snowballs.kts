// Snowballs: each throw spawns a ball (a dynamic sphere) at the thrower's hand; a ball that touches a racer hits it,
// and is removed on its first contact or after `lifetime` seconds.
// Racers carry up to `maxAmmo` balls and refill by riding through a powder pile (Powder_1..n).
// Events in: snowball.throw (Map thrower[, ai]), physics.collision (engine).
// Events out: snowball.hit (Map target/thrower), snowball.ammo (Map racer/count), race.message (player refill).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3
// @param player: String = Player
// @param maxAmmo: Int = 3
// @param speed: Float = 28.0
// @param aiRange: Float = 25.0
// @param aimRange: Float = 45.0
// @param lifetime: Float = 2.5
// @param size: Float = 0.4
// @param mass: Float = 0.3
// @param gravityScale: Float = 0.6
// @param powderRadius: Float = 4.5

import kotlin.math.abs
import kotlin.math.sqrt

class Ball(val entity: ScriptEntity, val thrower: String) {
    var age = 0f
    var done = false
}

val balls = ArrayList<Ball>()
val racers = ArrayList<ScriptEntity>()
val powder = ArrayList<ScriptEntity>()
val ammo = HashMap<String, Int>()
var playerName = "Player"

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun maxAmmo(ctx: ScriptContext) = ctx.properties["maxAmmo"]?.toIntOrNull() ?: 3

fun remove(ctx: ScriptContext, b: Ball) {
    if (b.done) return
    b.done = true
    ctx.scene.destroy(b.entity)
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
    val e = ctx.scene.spawnPrimitive("sphere", start, null, "dynamic") ?: return
    val size = prop(ctx, "size", 0.4f)
    e.name = "Snowball"
    e.transform.scale.set(size, size, size)
    e.getComponent(ScriptMaterial::class)?.color = Vector4f(1f, 1f, 1f, 1f)
    val body = e.getComponent(ScriptRigidBody::class)
    if (body != null) {
        body.mass = prop(ctx, "mass", 0.3f)
        body.linearVelocity = Vector3f(tv.x + dir.x, tv.y + dir.y + 1.5f, tv.z + dir.z)
    }
    balls.add(Ball(e, throwerName))
    setAmmo(ctx, throwerName, left - 1)
    ctx.log.info("Snowballs: $throwerName throws at ${target?.name ?: "nothing"}")
}

onCreate { ctx ->
    playerName = ctx.properties["player"] ?: "Player"
    for (name in (ctx.properties["racers"] ?: "Player").split(",")) {
        if (ctx.saves.data["mode"] == "timetrial" && name.trim() != (ctx.properties["player"] ?: "Player")) continue
        ctx.scene.find(name.trim())?.let { racers.add(it); setAmmo(ctx, it.name, maxAmmo(ctx)) }
    }
    var i = 1
    while (true) {
        powder.add(ctx.scene.find("Powder_$i") ?: break); i++
    }
    ctx.log.info("Snowballs: ${racers.size} racers, ${powder.size} powder piles")
    ctx.events.on("snowball.throw") { m ->
        val map = m as? Map<*, *> ?: return@on
        throwBall(ctx, map["thrower"] as? String ?: return@on, map["ai"] == true)
    }
    // A ball's first contact: a racer other than the thrower is hit; anything else just stops the ball.
    ctx.events.on("physics.collision") { m ->
        val hit = m as? ScriptCollision ?: return@on
        val b = balls.firstOrNull { it.entity.id == hit.self.id && !it.done } ?: return@on
        val other = hit.other
        if (other.name == b.thrower) return@on
        if (racers.any { it.id == other.id }) {
            ctx.events.emit("snowball.hit", mapOf("target" to other.name, "thrower" to b.thrower))
            ctx.log.info("Snowballs: ${b.thrower} hits ${other.name}")
        }
        remove(ctx, b)
    }
}

onFixedUpdate { ctx, dt ->
    // Snowballs fall slower than rocks: gravity is scaled by `gravityScale` (no body field for it from scripts).
    val lift = -ctx.physics.gravity.y * (1f - prop(ctx, "gravityScale", 0.6f)) * dt
    for (b in balls) {
        if (b.done) continue
        b.age += dt
        if (b.age > prop(ctx, "lifetime", 2.5f)) { remove(ctx, b); continue }
        if (b.age > dt * 1.5f) b.entity.getComponent(ScriptRigidBody::class)?.let {
            val v = it.linearVelocity
            it.linearVelocity = Vector3f(v.x, v.y + lift, v.z)
        }
    }
    balls.removeAll { it.done }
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
