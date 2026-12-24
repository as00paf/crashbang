// The endless slope of Last One Standing (CB-12): 60 m chunks made ahead of the riders and removed behind them.
// What chunk n looks like (its pitch, the way through, trees, rocks, logs, kickers, powder) comes from the seed and n only, so
//   every game of an online match, which got the seed in shared "match", builds the same slope. The numbers come from
//   the script's own generator: ctx.random is one stream for the whole game, which each game draws from differently.
// Chunk 0 (the start, `first`) is in the scene. Every other one is a Slope_Slab prefab and the prefabs that stand on it
//   (Assets/Prefabs/Slope, made by Tools/course.py).
// A chunk is there while someone who counts is near: from `ahead` m before to `behind` m past whom the camera follows and this
//   player's GT, `rivalAhead` and `rivalBehind` for the other racers of an offline round. So the number of pieces does not grow.
// Pieces are used again: a spawn costs up to 10 ms, a stutter. One nobody needs is switched off and kept; the next of its kind
//   is moved while it is off (a static body only follows then) and switched on, a frame or more later: off and on within one
//   frame leaves its body where it was. `reserve` chunks' worth is made at the start.
// Racers who are out and whose ground is gone are parked, as the online GTs nobody rides.
// The way through: one x per chunk edge, straight in between. Nothing that throws a rider off stands within `clear` m of it, and
//   AI racers ride along it (GtController.kts).
// Events in: race.racer_finished, racer.gone (out: their ground may go).
// Events out: slope.chunk (Map index/z0/y0/z1/y1/x: the way through at its lower end/powder: list of x, z; every chunk once, in
//   order, long before anyone is there), slope.live (Map chunks/pieces/made: what is there now, and how many pieces were ever spawned, when it changed).
// @param seed: Int = 0
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param first: String = Seg_00
// @param edge: String = 240:0
// @param halfWidth: Float = 22.0
// @param ahead: Float = 330.0
// @param behind: Float = 80.0
// @param rivalAhead: Float = 130.0
// @param rivalBehind: Float = 50.0
// @param reserve: Int = 14
// @param clear: Float = 4.5

import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

val LENGTH = 60f
// The Slope entity's properties prefab... name the same files (Tools/course.py): an export packs only prefabs a scene names.
val SLAB = "Assets/Prefabs/Slope/Slope_Slab.prefab"
val TREE = "Assets/Prefabs/Slope/Slope_Tree.prefab"
val ROCK = "Assets/Prefabs/Slope/Slope_Rock.prefab"
val LOGS = "Assets/Prefabs/Slope/Slope_Logs.prefab"
val KICKER = "Assets/Prefabs/Slope/Slope_Kicker.prefab"
val POWDER = "Assets/Prefabs/Slope/Slope_Powder.prefab"

// SplitMix64: the same numbers on every computer.
class Rnd(var s: Long) {
    fun next(): Long {
        s += -0x61c8864680b583ebL
        var z = s
        z = (z xor (z ushr 30)) * -0x40a7b892e31b1a47L
        z = (z xor (z ushr 27)) * -0x6b2fb644ecceee15L
        return z xor (z ushr 31)
    }
    fun unit() = (next() ushr 40).toFloat() / 16777216f
    fun range(a: Float, b: Float) = a + (b - a) * unit()
    fun chance(p: Float) = unit() < p
}

class Piece(val prefab: String, val at: Vector3f, val turn: Vector3f, val scale: Vector3f? = null, val obstacle: Boolean = false)
class Chunk(val index: Int, val z0: Float, val y0: Float, val z1: Float, val y1: Float, val pitch: Float, val x: Float,
            val pieces: List<Piece>, val powder: List<List<Float>>)

val chunks = ArrayList<Chunk>()                          // all of them: a few numbers each, their pieces only while there
class Placed(val prefab: String, val entity: ScriptEntity)
val live = HashMap<Int, ArrayList<Placed>>()
class Spare(val entity: ScriptEntity, val since: Int)
val spare = HashMap<String, ArrayDeque<Spare>>()                // switched off, since which frame
var frame = 0
class Wanted(val chunk: Int, val piece: Piece)
val queue = ArrayDeque<Wanted>()
var seed = 0L
var told = 0
var lookIn = 0f
var made = 0
val racers = ArrayList<ScriptEntity>()
val outs = HashSet<String>()
val parked = HashSet<String>()
var camera: ScriptEntity? = null
var obstacles: ScriptEntity? = null
var course: ScriptEntity? = null

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun match(ctx: ScriptContext) = if (ctx.net.isOnline) ctx.net.shared["match"] as? Map<*, *> else null

fun make(ctx: ScriptContext): Chunk {
    val i = chunks.size
    val before = chunks[i - 1]
    val r = Rnd(seed * 1000003L + i)
    // Steep, then gentle: where it gets steeper is a lip to jump from.
    val steep = r.unit()
    val pitch = when {
        before.pitch >= 17f || i == 1 -> r.range(10f, 13f)
        steep < 0.25f -> r.range(18f, 22f)
        steep < 0.55f -> r.range(9f, 12f)
        else -> r.range(12f, 16f)
    }
    val a = Math.toRadians(pitch.toDouble()).toFloat()
    val half = prop(ctx, "halfWidth", 22f)
    val x = (before.x + r.range(-10f, 10f)).coerceIn(-12f, 12f)
    fun way(d: Float) = before.x + (x - before.x) * d / LENGTH
    fun at(px: Float, d: Float, up: Float) = Vector3f(px, before.y1 - d * sin(a) + up, before.z1 - d * cos(a))
    val pieces = ArrayList<Piece>()
    pieces.add(Piece(SLAB, at(0f, LENGTH / 2f, 0f), Vector3f(-pitch, 0f, 0f)))
    // More and more in the way, up to 2 km down.
    val n = 3 + min(i / 8, 4) + (if (r.chance(0.5f)) 1 else 0)
    for (k in 0 until n) {
        val d = (k + r.range(0.15f, 0.85f)) * LENGTH / n
        val tree = r.chance(0.6f)
        val size = r.range(1f, 1.6f)
        val spin = r.range(0f, 180f)
        var px = r.range(-half + 2.5f, half - 2.5f)
        val clear = prop(ctx, "clear", 4.5f)
        if (abs(px - way(d)) < clear) px = way(d) + (if (px < way(d)) -clear else clear)
        pieces.add(if (tree) Piece(TREE, at(px, d, 0f), Vector3f(0f, spin, 0f), null, true)
            else Piece(ROCK, at(px, d, size * 0.2f), Vector3f(0f, spin, 0f), Vector3f(size * 1.3f, size * 0.8f, size), true))
    }
    if (i > 3 && r.chance(0.2f)) {
        val d = r.range(10f, 50f)
        val left = way(d) > 0f
        pieces.add(Piece(LOGS, at(way(d) + r.range(7.5f, 9f) * (if (left) -1f else 1f), d, 0f), Vector3f(), null, true))
    }
    // A kicker, sunk in the snow so that its upper edge meets it (as course.py's): never where it gets steep below.
    if (i > 1 && pitch <= 14f && r.chance(0.35f)) {
        val tilt = Math.toRadians(16.0).toFloat()
        val d = LENGTH / 2f + 0.5f * sin(tilt) + 3.5f * cos(tilt)
        val up = -0.05f - (0.5f * cos(tilt) - 3.5f * sin(tilt))
        val px = way(LENGTH / 2f) + r.range(-5f, 5f)
        pieces.add(Piece(KICKER, at(px, d, 0f).add(0f, up * cos(a), -up * sin(a)), Vector3f(16f - pitch, 0f, 0f)))
    }
    val powder = ArrayList<List<Float>>()
    if (r.chance(0.4f)) {
        val d = r.range(10f, 50f)
        val p = at((way(d) + r.range(-6f, 6f)).coerceIn(-half + 4f, half - 4f), d, 0f)
        pieces.add(Piece(POWDER, p, Vector3f()))
        powder.add(listOf(p.x, p.z))
    }
    return Chunk(i, before.z1, before.y1, before.z1 - LENGTH * cos(a), before.y1 - LENGTH * sin(a), pitch, x, pieces, powder).also { chunks.add(it) }
}

fun chunkAt(z: Float): Int {
    var lo = 0
    var hi = chunks.size - 1
    while (lo < hi) {
        val mid = (lo + hi) / 2
        if (chunks[mid].z1 > z) lo = mid + 1 else hi = mid
    }
    return lo
}

fun spawn(ctx: ScriptContext, prefab: String, at: Vector3f, obstacle: Boolean): ScriptEntity? {
    made++
    return ctx.scene.spawn(prefab, at, if (obstacle) obstacles else course)
}

fun put(ctx: ScriptContext, w: Wanted) {
    val here = live[w.chunk] ?: return                  // gone again before its turn
    val p = w.piece
    val old = spare[p.prefab]?.let { if (it.isNotEmpty() && it.first().since < frame - 1) it.removeFirst().entity else null }
    val e = old ?: spawn(ctx, p.prefab, p.at, p.obstacle) ?: return
    e.transform.position.set(p.at)
    e.transform.rotation.set(p.turn)
    p.scale?.let { e.transform.scale.set(it) }
    if (old != null) e.active = true
    here.add(Placed(p.prefab, e))
}

fun take(p: Placed) {
    p.entity.active = false
    spare.getOrPut(p.prefab) { ArrayDeque() }.addLast(Spare(p.entity, frame))
}

// What `reserve` chunks need on average, kept above the start until its turn.
fun stock(ctx: ScriptContext) {
    val n = prop(ctx, "reserve", 14f)
    for ((prefab, each) in listOf(SLAB to 1f, TREE to 3.5f, ROCK to 2.5f, LOGS to 0.3f, KICKER to 0.3f, POWDER to 0.5f))
        for (i in 0 until (n * each).toInt())
            spawn(ctx, prefab, Vector3f(0f, 300f, 600f), prefab in listOf(TREE, ROCK, LOGS))?.let { take(Placed(prefab, it)) }
}

// Who the slope is there for: where they are, how much they need before and behind them.
class Need(val z: Float, val ahead: Float, val behind: Float)
fun riders(ctx: ScriptContext): List<Need> {
    val ahead = prop(ctx, "ahead", 330f)
    val behind = prop(ctx, "behind", 80f)
    val out = ArrayList<Need>()
    camera?.getComponent(ScriptFollowCamera::class)?.target?.transform?.position?.let { out.add(Need(it.z, ahead, behind)) }
    racers.filter { it.name !in outs }.forEach { r ->
        val z = r.transform.position.z
        out.add(if (r === racers[0]) Need(z, ahead, behind) else Need(z, prop(ctx, "rivalAhead", 130f), prop(ctx, "rivalBehind", 50f)))
    }
    return out
}

fun look(ctx: ScriptContext, all: Boolean) {
    val needs = riders(ctx)
    if (needs.isEmpty()) return
    while (chunks.last().z1 > needs.minOf { it.z - it.ahead }) make(ctx)
    val need = HashSet<Int>()
    val keep = HashSet<Int>()
    for (n in needs) {
        for (i in chunkAt(n.z + n.behind)..chunkAt(n.z - n.ahead)) need.add(i)
        for (i in chunkAt(n.z + n.behind + LENGTH)..chunkAt(n.z - n.ahead)) keep.add(i)
    }
    var changed = false
    for (i in need.sorted()) if (i !in live) {
        live[i] = ArrayList()
        changed = true
        // The snow first, and at once when someone is about to be there.
        val slab = Wanted(i, chunks[i].pieces.first())
        if (all || needs.any { chunks[i].z0 > it.z - 90f }) put(ctx, slab) else queue.addLast(slab)
        for (p in chunks[i].pieces.drop(1)) queue.addLast(Wanted(i, p))
    }
    for (i in live.keys.filter { it !in keep }) {
        for (p in live.remove(i)!!) if (i > 0) take(p) else ctx.scene.destroy(p.entity)
        changed = true
    }
    if (all) while (queue.isNotEmpty()) put(ctx, queue.removeFirst())
    // The ones who are out lose the ground under them.
    for (r in racers) if (r.name in outs && r.name !in parked && chunkAt(r.transform.position.z) !in live) {
        parked.add(r.name)
        r.getComponent(ScriptRigidBody::class)?.let {
            it.gravityScale = 0f
            it.linearVelocity = Vector3f()
            it.teleport(Vector3f(400f + 6f * parked.size, r.transform.position.y, r.transform.position.z), null)
        }
        r.active = false
    }
    if (changed) ctx.events.emit("slope.live", mapOf("chunks" to live.size, "pieces" to live.values.sumOf { it.size }, "made" to made))
}

onCreate { ctx ->
    camera = ctx.scene.find("Camera")
    obstacles = ctx.scene.find("Obstacles")
    course = ctx.scene.find("Course")
    val match = match(ctx)
    val crews = match?.get("crews") as? List<*>
    val mine = crews?.indexOfFirst { c -> (c as List<*>).any { (it as? Number)?.toInt() == ctx.net.localPlayer.id } }
    val names = if (mine == null) (ctx.properties["racers"] ?: "Player").split(",").map { it.trim() } else listOf("Net_${mine + 1}")
    for (n in names) ctx.scene.find(n)?.let { racers.add(it) }
    seed = (match?.get("seed") as? Number)?.toLong() ?: ctx.properties["seed"]?.toLongOrNull()?.takeIf { it != 0L } ?: (System.nanoTime() / 1000L % 1000000000L)
    val (z, y) = (ctx.properties["edge"] ?: "240:0").split(":").map { it.toFloat() }
    chunks.add(Chunk(0, 1e9f, y, z, y, 10f, 0f, listOf(), listOf()))
    live[0] = arrayListOf()
    ctx.scene.find(ctx.properties["first"] ?: "Seg_00")?.let { live[0]!!.add(Placed("", it)) }
    ctx.events.on("race.racer_finished") { n -> outs.add(n.toString()) }
    ctx.events.on("racer.gone") { n -> outs.add(n.toString()) }
    stock(ctx)
    look(ctx, true)
    ctx.log.info("Slope: seed $seed, ${live.size} chunks and $made pieces at the start, ${racers.size} racers")
}

onUpdate { ctx, dt ->
    frame++
    lookIn -= dt
    if (lookIn <= 0f) { lookIn = 0.2f; look(ctx, false) }
    if (queue.isNotEmpty()) put(ctx, queue.removeFirst())
    while (told < chunks.size) {
        val c = chunks[told++]
        ctx.events.emit("slope.chunk", mapOf("index" to c.index, "z0" to c.z0, "y0" to c.y0, "z1" to c.z1, "y1" to c.y1, "x" to c.x, "powder" to c.powder))
    }
}
