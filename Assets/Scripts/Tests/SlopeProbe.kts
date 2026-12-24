// TEST Slope (CB-12; Tools/slope_test.py puts it in Last One Standing or Test_Slope): measures a long ride. One SLOPE line per `every` metres
// of the player: the frames since the line before (mean, 1 in 100 and slowest, ms of real time), the memory in use after a
// collection, and how much of the slope is there. PASS once `metres` are ridden and
// - the frames of the second half were not slower than those of the first by more than half (both means),
// - no chunk lacked its snow when the player got within 100 m of it (a ray down where slope.chunk says it is), and
// - the memory did not grow by more than 40 MB from a quarter of the way on, and
// - there were never more than 300 pieces: what six riders far apart need (10 chunks around the player, 5 around each rival, 8
//   pieces each: 280). Were nothing removed, 4.5 km would be over 600.
// Also logs every racer that goes out.
// @param metres: Float = 4000
// @param every: Float = 500
// @param quit: Bool = false

val times = ArrayList<Float>()
class Row(val at: Int, val mean: Float, val mb: Float, val pieces: Int)
val rows = ArrayList<Row>()
var last = 0L
var startZ = 0f
var racing = false
var t = 0f
var live: Map<*, *> = mapOf<String, Any?>()
var most = 0
var done = false
var falls = 0
class Edge(val z: Float, val y: Float, val x: Float)
val edges = ArrayDeque<Edge>()
var holes = 0

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

fun used(): Float {
    val r = Runtime.getRuntime()
    System.gc()
    return (r.totalMemory() - r.freeMemory()) / 1048576f
}

onCreate { ctx ->
    startZ = ctx.scene.find("Player")!!.transform.position.z
    ctx.events.on("race.state") { s -> racing = s == "racing" }
    ctx.events.on("slope.live") { m -> live = m as Map<*, *>; most = maxOf(most, (live["pieces"] as Number).toInt()) }
    ctx.events.on("gt.knocked_off") { n -> if (n == "Player") falls++ }
    ctx.events.on("standing.out") { m -> ctx.log.info("SLOPE out %.1f s %s".format(t, m)) }
    ctx.events.on("slope.chunk") { m ->
        fun n(key: String) = ((m as Map<*, *>)[key] as Number).toFloat()
        edges.addLast(Edge((n("z0") + n("z1")) / 2f, (n("y0") + n("y1")) / 2f, n("x")))
    }
    ctx.log.info("TEST Slope: started")
}

onUpdate { ctx, dt ->
    if (!racing || done) return@onUpdate
    t += dt
    val now = System.nanoTime()
    if (last > 0L) times.add((now - last) / 1e6f)
    last = now
    val gone = startZ - ctx.scene.find("Player")!!.transform.position.z
    while (edges.isNotEmpty() && edges.first().z > startZ - gone - 100f) {
        val e = edges.removeFirst()
        if (e.z > startZ) continue
        // At the side, where no tree stands: every slab is there or not as a whole.
        val hit = ctx.physics.raycastHit(Vector3f(21.5f, e.y + 6f, e.z), Vector3f(21.5f, e.y - 6f, e.z))
        if (hit?.entity?.name == "Floor" && kotlin.math.abs(hit.point.y - e.y) < 0.2f) continue
        holes++
        ctx.log.error("TEST Slope: no snow at z %.0f: %s at %s".format(e.z, hit?.entity?.name, hit?.point))
    }
    if (gone < (rows.size + 1) * prop(ctx, "every", 500f)) return@onUpdate
    val sorted = times.sorted()
    val row = Row(gone.toInt(), sorted.average().toFloat(), used(), (live["pieces"] as? Number)?.toInt() ?: 0)
    rows.add(row)
    ctx.log.info("SLOPE %d m %.1f s speed %.1f m/s | frame ms mean %.2f p99 %.2f max %.2f | %.0f MB | chunks %s pieces %d made %s | falls %d"
        .format(row.at, t, gone / t, row.mean, sorted[sorted.size * 99 / 100], sorted.last(), row.mb, live["chunks"], row.pieces, live["made"], falls))
    times.clear()
    last = 0L                                   // not the collection just now
    if (gone < prop(ctx, "metres", 4000f)) return@onUpdate
    done = true
    val a = rows.take(rows.size / 2).map { it.mean }.average()
    val b = rows.drop(rows.size / 2).map { it.mean }.average()
    val from = rows[rows.size / 4]
    val ok = holes == 0 && b <= a * 1.5 && row.mb <= from.mb + 40f && most <= 300
    val what = "%d m in %.0f s, frame %.2f then %.2f ms, memory %.0f then %.0f MB, at most $most pieces of ${live["made"]} made".format(row.at, t, a, b, from.mb, row.mb)
    if (ok) ctx.log.info("TEST Slope: PASS $what") else ctx.log.error("TEST Slope: FAIL $what")
    if (ctx.properties["quit"] == "true") ctx.game.quit()
}
