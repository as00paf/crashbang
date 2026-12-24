// Test (Test_Jump, input Scenarios/jump.jsonl): the rules of the jump, on an even slab that ends in a steeper one.
// A tap hops; holding the button first jumps much further; neither earns the time bonus on even snow; a held jump let go
// just before the steeper slab goes furthest and earns it, once. Logs "TEST Jump: PASS" or FAIL lines.
// @param seconds: Float = 13.8

class Flight(val power: Float) { var air = 0f; var bonus = 0 }
val flights = ArrayList<Flight>()
var done = false

onCreate { ctx ->
    ctx.log.info("TEST Jump: started")
    ctx.events.on("gt.hop") { m -> flights.add(Flight(((m as Map<*, *>)["power"] as Number).toFloat())) }
    ctx.events.on("gt.landed") { m -> flights.lastOrNull()?.let { if (it.air == 0f) it.air = ((m as Map<*, *>)["air"] as Number).toFloat() } }
    ctx.events.on("gt.big_jump") { flights.lastOrNull()?.let { it.bonus++ } }
}

onUpdate { ctx, _ ->
    if (done || ctx.time.elapsed < (ctx.properties["seconds"]?.toFloatOrNull() ?: 13.8f)) return@onUpdate
    done = true
    val told = flights.joinToString { "power %.1f air %.2f bonus ${it.bonus}".format(it.power, it.air) }
    val ok = flights.size == 3 && flights[0].let { it.power < 0.1f && it.air < 0.85f && it.bonus == 0 } &&
        flights[1].let { it.power > 0.9f && it.air > flights[0].air * 1.6f && it.bonus == 0 } &&
        flights[2].let { it.power > 0.9f && it.air > flights[1].air * 1.2f && it.bonus == 1 }
    if (ok) ctx.log.info("TEST Jump: PASS $told") else ctx.log.error("TEST Jump: FAIL want a hop, a long jump, a longer one with the bonus: $told")
}
