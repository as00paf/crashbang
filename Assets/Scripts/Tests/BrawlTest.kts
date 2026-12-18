// Test (Test_Brawl): the player rides beside Racer_1; the input timeline kicks twice (the second kick lands while
// Racer_1 still wobbles: knocked off), then tackles once Racer_1 is back beside (a steal: the player takes its
// place) and once with nobody in reach (a miss: the player falls). Logs "TEST Brawl: PASS" or FAIL lines.
// Events in: brawl.result, gt.knocked_off, gt.stolen.
// @param seconds: Float = 14.8

val results = ArrayList<String>()
val knocked = ArrayList<String>()
var t = 0f
var done = false

onCreate { ctx ->
    ctx.events.on("brawl.result") { m ->
        val map = m as Map<*, *>
        if (map["attacker"] == "Player") results.add("${map["kind"]} ${map["result"]}")
    }
    ctx.events.on("gt.knocked_off") { n -> knocked.add(n.toString()) }
    ctx.events.on("gt.stolen") { m ->
        val map = m as Map<*, *>
        val p = ctx.scene.find("Player")!!.transform.position
        val r = ctx.scene.find("Racer_1")!!.transform.position
        if (map["thief"] == "Player") ctx.log.info("BrawlTest: steal, Player at z %.1f, Racer_1 thrown off at z %.1f".format(p.z, r.z))
    }
}

onUpdate { ctx, dt ->
    t += dt
    if (done || t < (ctx.properties["seconds"]?.toFloatOrNull() ?: 14.8f)) return@onUpdate
    done = true
    ctx.log.info("BrawlTest: results $results, knocked off $knocked")
    val fails = ArrayList<String>()
    if (results.count { it == "kick hit" } < 2) fails.add("two kicks should hit")
    if ("Racer_1" !in knocked) fails.add("the second kick (Racer_1 wobbling) should knock Racer_1 off")
    if ("tackle steal" !in results) fails.add("a tackle beside Racer_1 should steal")
    if ("tackle miss" !in results) fails.add("a tackle with nobody in reach should miss")
    if ("Player" !in knocked) fails.add("a missed tackle should knock the player off")
    if (fails.isEmpty()) ctx.log.info("TEST Brawl: PASS") else fails.forEach { ctx.log.error("TEST Brawl: FAIL $it") }
}
