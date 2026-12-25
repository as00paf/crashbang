// The course line of a mountain with bends (CB-19), on the entity Course: where "down the run" is, for everyone who asks.
// A mountain without this script is straight: down is -Z and the side is x, as every script assumes until it is told a line.
// `line1`, `line2`, ... hold the middle of the run every few metres, top first: "x:y:z;x:y:z;..." (in pieces, because an export dies on
// one long property; Tools/course.py writes it from the same table
// as the snow). A place on the mountain is then two numbers: how far down the run it is and how far to the right of its middle.
// Events in: course.ask (whoever starts later than this script).
// Events out: course.line (Map: at = (Vector3f) -> FloatArray(metres down, metres right of the middle, the way down there x, z),
//   spot = (metres down, metres right) -> Vector3f on the line's height, edge = metres from the middle to the walls).
//   at() takes the nearest leg: two legs of a switchback must lie further apart than a run is wide.
// @param line1: String =
// @param halfWidth: Float = 22.0

import kotlin.math.sqrt

var xs = FloatArray(0)
var ys = FloatArray(0)
var zs = FloatArray(0)
var ds = FloatArray(0)           // metres down at each point
var tx = FloatArray(0)           // the way down at each point
var tz = FloatArray(0)

fun read(text: String) {
    val p = text.split(";").map { q -> q.split(":").map { it.toFloat() } }.filter { it.size == 3 }
    val n = p.size
    xs = FloatArray(n) { p[it][0] }; ys = FloatArray(n) { p[it][1] }; zs = FloatArray(n) { p[it][2] }
    ds = FloatArray(n); tx = FloatArray(n); tz = FloatArray(n)
    for (i in 1 until n) ds[i] = ds[i - 1] + sqrt((xs[i] - xs[i - 1]) * (xs[i] - xs[i - 1]) + (zs[i] - zs[i - 1]) * (zs[i] - zs[i - 1]))
    for (i in 0 until n) {
        val a = maxOf(i - 1, 0)
        val b = minOf(i + 1, n - 1)
        val l = sqrt((xs[b] - xs[a]) * (xs[b] - xs[a]) + (zs[b] - zs[a]) * (zs[b] - zs[a]))
        tx[i] = (xs[b] - xs[a]) / l
        tz[i] = (zs[b] - zs[a]) / l
    }
}

// The way down `k` of the way from point i to the next.
fun heading(i: Int, k: Float): Pair<Float, Float> {
    val j = k.coerceIn(0f, 1f)
    val x = tx[i] + (tx[i + 1] - tx[i]) * j
    val z = tz[i] + (tz[i + 1] - tz[i]) * j
    val l = sqrt(x * x + z * z)
    return Pair(x / l, z / l)
}

fun at(p: Vector3f): FloatArray {
    var best = 0
    var bestK = 0f
    var bestD = Float.MAX_VALUE
    for (i in 0 until xs.size - 1) {
        val ex = xs[i + 1] - xs[i]
        val ez = zs[i + 1] - zs[i]
        var k = ((p.x - xs[i]) * ex + (p.z - zs[i]) * ez) / (ex * ex + ez * ez)
        // Before the start and past the end the line goes on straight.
        if (k < 0f && i > 0) k = 0f
        if (k > 1f && i < xs.size - 2) k = 1f
        val dx = p.x - xs[i] - ex * k
        val dz = p.z - zs[i] - ez * k
        val d = dx * dx + dz * dz
        if (d < bestD) { bestD = d; best = i; bestK = k }
    }
    val (fx, fz) = heading(best, bestK)
    val dx = p.x - xs[best] - (xs[best + 1] - xs[best]) * bestK
    val dz = p.z - zs[best] - (zs[best + 1] - zs[best]) * bestK
    val side = if (dx * -fz + dz * fx >= 0f) sqrt(bestD) else -sqrt(bestD)
    return floatArrayOf(ds[best] + (ds[best + 1] - ds[best]) * bestK, side, fx, fz)
}

fun spot(down: Float, side: Float): Vector3f {
    var i = ds.binarySearch(down)
    if (i < 0) i = -i - 2
    i = i.coerceIn(0, ds.size - 2)
    val k = (down - ds[i]) / (ds[i + 1] - ds[i])
    val (fx, fz) = heading(i, k)
    return Vector3f(xs[i] + (xs[i + 1] - xs[i]) * k - fz * side, ys[i] + (ys[i + 1] - ys[i]) * k.coerceIn(0f, 1f),
        zs[i] + (zs[i + 1] - zs[i]) * k + fx * side)
}

onCreate { ctx ->
    read(generateSequence(1) { it + 1 }.map { ctx.properties["line$it"] }.takeWhile { !it.isNullOrEmpty() }.joinToString(";"))
    if (xs.size < 2) { ctx.log.error("Course: no line"); return@onCreate }
    val where: (Vector3f) -> FloatArray = { at(it) }
    val place: (Float, Float) -> Vector3f = { down, side -> spot(down, side) }
    val told = mapOf("at" to where, "spot" to place, "edge" to (ctx.properties["halfWidth"]?.toFloatOrNull() ?: 22f))
    ctx.events.on("course.ask") { _ -> ctx.events.emit("course.line", told) }
    ctx.events.emit("course.line", told)
    ctx.log.info("Course: %.0f m, ${xs.size} points".format(ds.last()))
}
