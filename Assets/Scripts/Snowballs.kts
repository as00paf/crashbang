// Snowballs: each throw spawns a ball (a dynamic sphere) at the thrower's hand; a ball that touches a racer hits it,
// and is removed on its first contact or after `lifetime` seconds.
// Racers carry up to `maxAmmo` balls and refill by riding through a powder pile (Powder_1..n).
// Online (NetRace.kts): this game throws and judges its own player's balls ("snowball.hit" goes through net.act, the host
// decides); the others' balls (snowball.thrown, Map thrower/by (player id)/ball: start x,y,z and speed x,y,z) are only shown.
// A rider off their GT (CB-10) does not throw, and nobody aims at an empty GT.
// On the endless slope the piles come with its chunks (slope.chunk, Slope.kts).
// Who is ahead goes by the course line (Course.kts, CB-19).
// Events in: course.line, slope.chunk (Map powder: list of x, z), gt.knocked_off, gt.reset, snowball.throw (Map thrower[, ai]), physics.collision (engine).
// Events out: snowball.burst (Map x/y/z/racer: Boolean; every ball that hit something, Snow.kts), snowball.hit (Map target/thrower), snowball.ammo (Map racer/count), race.message (player refill), snowball.windup (Map racer/side: the arm swings back, Riders.kts).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param maxAmmo: Int = 3
// @param speed: Float = 28.0
// @param aiRange: Float = 25.0
// @param aiPlayerFirst: Float = 0.5
// @param aimRange: Float = 45.0
// @param lifetime: Float = 2.5
// @param size: Float = 0.4
// @param mass: Float = 0.3
// @param gravityScale: Float = 0.6
// @param powderRadius: Float = 4.5
// @param windUp: Float = 0.14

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

class Ball(val entity: ScriptEntity, val thrower: String, val counts: Boolean) {
    var age = 0f
    var done = false
}

val balls = ArrayList<Ball>()
val racers = ArrayList<ScriptEntity>()
val powder = ArrayList<Vector3f>()
val off = HashSet<String>()          // racers off their GTs
val ammo = HashMap<String, Int>()
var playerName = "Player"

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

// Speeds from the last quarter second of positions: another player's GT reports no velocity here.
val seen = HashMap<String, ArrayList<Pair<Float, Vector3f>>>()
var now = 0f
fun velocity(ctx: ScriptContext, e: ScriptEntity): Vector3f {
    if (rides(ctx, e.name)) return e.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f()
    val s = seen[e.name] ?: return Vector3f()
    val dt = s.last().first - s.first().first
    if (dt < 0.05f) return Vector3f()
    val a = s.first().second
    val b = s.last().second
    return Vector3f((b.x - a.x) / dt, (b.y - a.y) / dt, (b.z - a.z) / dt)
}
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

// The racer to aim at: the nearest one ahead of the thrower down the run within range; AIs prefer the player now and then
// (`aiPlayerFirst`: five of them would hit nobody else).
fun pickTarget(ctx: ScriptContext, thrower: ScriptEntity, range: Float, preferPlayer: Boolean): ScriptEntity? {
    val p = thrower.transform.position
    val w = way(p)
    var best: ScriptEntity? = null
    var bestScore = Float.MAX_VALUE
    for (r in racers) {
        if (r.name == thrower.name || r.name in off) continue
        val q = r.transform.position
        val ahead = (q.x - p.x) * w[2] + (q.z - p.z) * w[3]
        val aside = abs((q.x - p.x) * -w[3] + (q.z - p.z) * w[2])
        if (ahead < 1f || ahead > range || aside > ahead * 0.8f + 3f) continue
        var score = ahead + aside
        if (preferPlayer && r.name == playerName) score -= 1000f
        if (score < bestScore) { bestScore = score; best = r }
    }
    return best
}

// The arm swings back first (Riders.kts), `windUp` s; then the ball leaves the hand, on the side its target is.
class Windup(val thrower: ScriptEntity, val target: ScriptEntity?) { var t = 0f }
val windups = ArrayList<Windup>()

fun windUp(ctx: ScriptContext, throwerName: String, ai: Boolean) {
    val thrower = racers.firstOrNull { it.name == throwerName } ?: return
    if ((ammo[throwerName] ?: 0) <= windups.count { it.thrower.name == throwerName } || throwerName in off) return
    val target = pickTarget(ctx, thrower, if (ai) prop(ctx, "aiRange", 25f) else prop(ctx, "aimRange", 45f),
        ai && dice(ctx).chance(prop(ctx, "aiPlayerFirst", 0.5f)))
    if (ai && target == null) return                   // AIs only throw at someone close ahead
    val at = target?.let { Vector3f(it.transform.position).sub(thrower.transform.position) } ?: Vector3f()
    val left = Quaternionf(thrower.transform.orientation).transform(Vector3f(1f, 0f, 0f))
    windups.add(Windup(thrower, target))
    ctx.events.emit("snowball.windup", mapOf("racer" to throwerName, "side" to if (at.dot(left) > 0.3f) "left" else "right"))
}

fun throwBall(ctx: ScriptContext, thrower: ScriptEntity, target: ScriptEntity?) {
    val throwerName = thrower.name
    val left = ammo[throwerName] ?: 0
    if (left <= 0 || throwerName in off) return         // knocked off meanwhile
    val tv = velocity(ctx, thrower)
    val p = thrower.transform.position
    val w = way(p)
    val start = Vector3f(p.x + w[2] * 1.8f, p.y + 1.4f, p.z + w[3] * 1.8f)
    val speed = prop(ctx, "speed", 28f)
    val dir: Vector3f
    if (target != null) {
        val q = target.transform.position
        val qv = velocity(ctx, target)
        val dist = sqrt((q.x - start.x) * (q.x - start.x) + (q.z - start.z) * (q.z - start.z))
        val t = dist / speed
        // Lead the target by its speed relative to the thrower over the flight time.
        dir = Vector3f(q.x + (qv.x - tv.x) * t - start.x, q.y + 0.6f + (qv.y - tv.y) * t - start.y,
            q.z + (qv.z - tv.z) * t - start.z)
    } else {
        val car = thrower.getComponent(ScriptVehicle::class)
        val f = car?.forward ?: Vector3f(w[2], 0f, w[3])
        dir = Vector3f(f.x, 0.05f, f.z)
    }
    dir.normalize().mul(speed)
    val v = Vector3f(tv.x + dir.x, tv.y + dir.y + 1.5f, tv.z + dir.z)
    if (!launch(ctx, throwerName, start, v, true)) return
    if (ctx.net.isOnline) ctx.events.emit("snowball.thrown", mapOf("thrower" to throwerName, "by" to ctx.net.localPlayer.id,
        "ball" to listOf(start.x, start.y, start.z, v.x, v.y, v.z)))
    setAmmo(ctx, throwerName, left - 1)
    ctx.log.info("Snowballs: $throwerName throws at ${target?.name ?: "nothing"}")
}

fun launch(ctx: ScriptContext, throwerName: String, start: Vector3f, v: Vector3f, counts: Boolean): Boolean {
    val e = ctx.scene.spawnPrimitive("sphere", start, null, "dynamic") ?: return false
    val size = prop(ctx, "size", 0.4f)
    e.name = "Snowball"
    e.transform.scale.set(size, size, size)
    e.getComponent(ScriptMaterial::class)?.color = Vector4f(1f, 1f, 1f, 1f)
    val body = e.getComponent(ScriptRigidBody::class)
    if (body != null) {
        body.mass = prop(ctx, "mass", 0.3f)
        body.linearVelocity = v
    }
    balls.add(Ball(e, throwerName, counts))
    return true
}

onCreate { ctx ->
    playerName = myName(ctx)
    watchLine(ctx)
    for (name in racerNames(ctx)) {
        if (ctx.saves.data["mode"] == "timetrial" && !ctx.net.isOnline && name != playerName) continue
        ctx.scene.find(name)?.let { racers.add(it); setAmmo(ctx, it.name, maxAmmo(ctx)) }
    }
    var i = 1
    while (true) {
        powder.add(Vector3f(ctx.scene.find("Powder_$i")?.transform?.position ?: break)); i++
    }
    ctx.events.on("slope.chunk") { m ->
        for (p in (m as? Map<*, *>)?.get("powder") as? List<*> ?: return@on) (p as? List<*>)?.let { powder.add(Vector3f((it[0] as Number).toFloat(), 0f, (it[1] as Number).toFloat())) }
        while (powder.size > 60) powder.removeAt(0)                  // long behind everyone
    }
    ctx.log.info("Snowballs: ${racers.size} racers, ${powder.size} powder piles")
    ctx.events.on("snowball.throw") { m ->
        val map = m as? Map<*, *> ?: return@on
        windUp(ctx, map["thrower"] as? String ?: return@on, map["ai"] == true)
    }
    ctx.events.on("gt.knocked_off") { n -> off.add(n.toString()) }
    ctx.events.on("gt.reset") { n -> off.remove(n.toString()) }
    ctx.events.on("racer.gone") { n -> racers.removeAll { it.name == n } }
    if (ctx.net.isOnline) ctx.events.on("snowball.thrown") { m ->
        val map = m as? Map<*, *> ?: return@on
        if ((map["by"] as? Number)?.toInt() == ctx.net.localPlayer.id) return@on
        val left = ammo[map["thrower"].toString()] ?: 0         // a duo's pilot sees what their gunner has left
        setAmmo(ctx, map["thrower"].toString(), maxOf(left - 1, 0))
        val b = (map["ball"] as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (b.size == 6) launch(ctx, map["thrower"].toString(), Vector3f(b[0], b[1], b[2]), Vector3f(b[3], b[4], b[5]), false)
    }
    // A ball's first contact: a racer other than the thrower is hit; anything else just stops the ball.
    ctx.events.on("physics.collision") { m ->
        val hit = m as? ScriptCollision ?: return@on
        val b = balls.firstOrNull { it.entity.id == hit.self.id && !it.done } ?: return@on
        val other = hit.other
        if (other.name == b.thrower) return@on
        if (b.counts && other.name !in off && racers.any { it.id == other.id }) {
            val data = mapOf("target" to other.name, "thrower" to b.thrower)
            if (ctx.net.isOnline) ctx.events.emit("net.act", mapOf("event" to "snowball.hit", "data" to data))
            else ctx.events.emit("snowball.hit", data)
            ctx.log.info("Snowballs: ${b.thrower} hits ${other.name}")
        }
        val at = b.entity.transform.position
        ctx.events.emit("snowball.burst", mapOf("x" to at.x, "y" to at.y, "z" to at.z, "racer" to racers.any { it.id == other.id }))
        remove(ctx, b)
    }
}

onUpdate { ctx, dt ->
    if (!ctx.net.isOnline) return@onUpdate
    now += dt
    for (r in racers) {
        val s = seen.getOrPut(r.name) { ArrayList() }
        s.add(now to Vector3f(r.transform.position))
        while (s.size > 2 && now - s[1].first > 0.25f) s.removeAt(0)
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
    for (w in windups.toList()) {
        w.t += dt
        if (w.t >= prop(ctx, "windUp", 0.14f)) { windups.remove(w); throwBall(ctx, w.thrower, w.target) }
    }
    // Powder piles refill the racers riding through them.
    val pr = prop(ctx, "powderRadius", 4.5f)
    for (racer in racers) {
        if (racer.name in off) continue
        val q = racer.transform.position
        if (powder.any { abs(it.x - q.x) < pr && abs(it.z - q.z) < pr }) {
            if ((ammo[racer.name] ?: 0) < maxAmmo(ctx)) {
                setAmmo(ctx, racer.name, maxAmmo(ctx))
                if (racer.name == playerName) ctx.events.emit("race.message", "hud.refill")
            }
        }
    }
}
