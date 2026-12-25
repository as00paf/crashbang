// Measures a whole race for its balance (Tools/balance_test.py adds it to a race for one run; never in a scene, CB-13): one
// "BALANCE {json}" line once every racer is past the finish, or at `timeout`. Per racer: ride time and total (penalties and bonuses
// in), missed gates, resets, jumps, bonuses, falls and what caused them; the attacks each one got; how near the player the rivals were.
// @param race: Int = 0
// @param timeout: Float = 92.0

class Tally {
    var ride = -1f; var missed = 0; var resets = 0; var hops = 0; var bonus = 0; var crashes = 0
    var thrown = 0; var ballsHit = 0; var kicksHit = 0; var steals = 0; var takes = 0; var landed = 0
    var balls = 0; var kicks = 0; var stolen = 0; var avalanche = 0; var falls = 0
    fun json() = "{\"ride\":%.2f,\"total\":%.2f,\"missed\":$missed,\"resets\":$resets,\"hops\":$hops,\"bonus\":$bonus,\"falls\":$falls,\"thrown\":$thrown,\"ballsHit\":$ballsHit,\"kicksHit\":$kicksHit,\"steals\":$steals,\"takes\":$takes,\"landed\":$landed,\"balls\":$balls,\"kicks\":$kicks,\"stolen\":$stolen,\"avalanche\":$avalanche}"
        .format(java.util.Locale.ROOT, ride, if (ride < 0f) -1f else ride + 5f * missed + 3f * resets - 0.5f * bonus)
}
var names = listOf<String>()
val all = LinkedHashMap<String, Tally>()
val ammo = HashMap<String, Int>()
val feet = HashMap<String, Vector3f>()
var racing = false
var t = 0f
var told = false
var steps = 0
var near = 0
var gapSum = 0f
var gaps = ArrayList<String>()
var nextGap = 5f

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

fun of(n: Any?) = all[n.toString()] ?: Tally()
fun z(ctx: ScriptContext, n: String) = -way(feet[n] ?: ctx.scene.find(n)!!.transform.position)[0]

onCreate { ctx ->
    watchLine(ctx)
    names = (listOf("Player") + (1..5).map { "Racer_$it" }).filter { ctx.scene.find(it) != null }
    for (n in names) all[n] = Tally()
    ctx.events.on("race.state") { s -> if (s == "racing") racing = true }
    ctx.events.on("race.gate") { m -> (m as Map<*, *>).let { if (it["missed"] == true) of(it["racer"]).missed++ } }
    ctx.events.on("race.racer_finished") { n -> of(n).ride = t }
    ctx.events.on("gt.reset_manual") { n -> of(n).resets++ }
    ctx.events.on("gt.big_jump") { n -> if (of(n).ride < 0f) of(n).bonus++ }
    ctx.events.on("gt.hop") { m -> of((m as Map<*, *>)["attacker"]).hops++ }
    ctx.events.on("gt.knocked_off") { n -> of(n).falls++ }
    ctx.events.on("avalanche.caught") { n -> of(n).avalanche++ }
    ctx.events.on("snowball.ammo") { m ->
        val who = (m as Map<*, *>)["racer"].toString()
        val n = (m["count"] as Number).toInt()
        if (n < (ammo[who] ?: 0)) of(who).thrown++
        ammo[who] = n
    }
    ctx.events.on("snowball.hit") { m -> (m as Map<*, *>).let { of(it["target"]).balls++; of(it["thrower"]).ballsHit++ } }
    ctx.events.on("gt.kicked") { m -> (m as Map<*, *>).let { of(it["target"]).kicks++; of(it["attacker"]).kicksHit++ } }
    ctx.events.on("gt.steal") { m -> (m as Map<*, *>).let {
        if (it["leap"] != null) of(it["thief"]).landed++
        if (it["take"] == true) of(it["thief"]).takes++ else { of(it["thief"]).steals++; of(it["target"]).stolen++ }
    } }
    ctx.events.on("gt.on_foot") { m -> (m as Map<*, *>).let { feet[it["racer"].toString()] = (it["at"] as List<*>).map { v -> (v as Number).toFloat() }.let { v -> Vector3f(v[0], v[1], v[2]) } } }
    ctx.events.on("gt.seated") { m -> feet.remove((m as Map<*, *>)["racer"].toString()) }
}

onFixedUpdate { ctx, dt ->
    if (!racing) ctx.saves.data["races"] = ctx.properties["race"]?.toIntOrNull() ?: 0        // whose dice the rivals roll
    if (!racing || told) return@onFixedUpdate
    t += dt
    if (of("Player").ride < 0f) {
        val me = z(ctx, "Player")
        val gap = names.drop(1).filter { of(it).ride < 0f }.minOfOrNull { kotlin.math.abs(z(ctx, it) - me) }
        steps++
        if (gap != null && gap < 25f) near++
        gapSum += minOf(gap ?: 100f, 100f)
        if (t >= nextGap) { nextGap += 5f; gaps.add(names.drop(1).map { me - z(ctx, it) }.sortedDescending().joinToString(",") { "%.0f".format(it) }) }
    }
    val out = t > (ctx.properties["timeout"]?.toFloatOrNull() ?: 92f)
    if (!out && all.values.any { it.ride < 0f }) return@onFixedUpdate
    told = true
    ctx.log.info("BALANCE {\"near\":%.2f,\"gap\":%.1f,\"gaps\":\"${gaps.joinToString(";")}\",\"racers\":{".format(java.util.Locale.ROOT, near.toFloat() / steps, gapSum / steps) +
        all.entries.joinToString(",") { (n, r) -> "\"$n\":${r.json()}" } + "}}")
}
