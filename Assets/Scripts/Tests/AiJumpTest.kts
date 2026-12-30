// Test (Test_AiJump): AI racers jump by themselves, off a kicker and off a lip and nowhere else (CB-13). Racer_1 meets only the lip where
// the slab gets steeper, Racer_2 a kicker first, Racer_3 has aiJumpChance 0 and only rides over the lip. The first jump of
// each must be held (not a tap), begin near an edge and earn its rider the bonus for a big jump. What Racer_2 does after the kicker is only
// told: it may land too close to the lip to hold a jump, and then taps (4 of 17 dice, CB-28). Logs "TEST AiJump: PASS" or a FAIL line.
// @param seconds: Float = 16.0

class Jump(val racer: String, val z: Float, val power: Float)
val jumps = ArrayList<Jump>()
val bonus = HashMap<String, Int>()
var done = false

onCreate { ctx ->
    ctx.log.info("TEST AiJump: started")
    ctx.events.on("gt.hop") { m ->
        val map = m as Map<*, *>
        val who = map["attacker"].toString()
        jumps.add(Jump(who, ctx.scene.find(who)!!.transform.position.z, (map["power"] as Number).toFloat()))
    }
    ctx.events.on("gt.big_jump") { n -> bonus.merge(n.toString(), 1, Int::plus) }
}

onUpdate { ctx, _ ->
    if (done || ctx.time.elapsed < (ctx.properties["seconds"]?.toFloatOrNull() ?: 16f)) return@onUpdate
    done = true
    val kicker = ctx.scene.find("Kicker_1")!!.transform.position
    val at = "%.0f".format(ctx.scene.find("Racer_3")!!.transform.position.z)
    val told = jumps.joinToString { "${it.racer} z %.1f power %.2f".format(it.z, it.power) } + ", bonuses $bonus, Racer_3 at z $at"
    // The lip is at z -118, the kicker's edge at about -75.5; a GT covers up to 3 m in the 0.1 s before the edge.
    fun near(j: Jump, z: Float) = j.z < z + 4.5f && j.z > z - 2f && j.power > 0.3f
    val first = jumps.filter { it.racer == "Racer_1" }
    val second = jumps.filter { it.racer == "Racer_2" }
    val ok = first.size == 1 && near(first[0], -118.2f) && second.isNotEmpty() && near(second[0], -75.5f) &&
        jumps.none { it.racer == "Racer_3" } && ctx.scene.find("Racer_3")!!.transform.position.z < -130f && (bonus["Racer_1"] ?: 0) == 1 && (bonus["Racer_2"] ?: 0) >= 1
    if (ok) ctx.log.info("TEST AiJump: PASS $told") else ctx.log.error("TEST AiJump: FAIL $told (kicker $kicker)")
}
