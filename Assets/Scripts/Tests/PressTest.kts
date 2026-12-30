// Test (Test_Presses, scenarios presses-120 and presses-30): every press of an attack button and of reset counts exactly once, riding and on foot,
// also when a frame has no physics step (120 frames a second) or two (30). Logs "TEST Presses: PASS" or FAIL lines.
// The input presses throw, kick, tackle and reset twice each, on frames of either parity; the rider is thrown off at `fall`, then reset twice more.
// @param fall: Float = 3.0
// @param seconds: Float = 8.0

val told = linkedMapOf("snowball.throw" to 0, "gt.kick" to 0, "gt.tackle" to 0, "gt.reset_manual" to 0)
var onFoot = 0             // resets while off the GT
var off = false
var fallen = 0
var steps = 0
var frames = 0
var done = false

onCreate { ctx ->
    for (e in told.keys) ctx.events.on(e) { told[e] = told.getValue(e) + 1; if (e == "gt.reset_manual" && off) onFoot++ }
    ctx.events.on("gt.knocked_off") { off = true }
    ctx.events.on("gt.reset") { off = false }
}

onFixedUpdate { _, _ -> steps++ }

onUpdate { ctx, _ ->
    frames++
    val t = ctx.time.elapsed
    val fall = ctx.properties["fall"]?.toFloatOrNull() ?: 3f
    if (fallen < 2 && t > fall + 2f * fallen) {           // off the GT, twice
        fallen++
        ctx.events.emit("gt.knock", mapOf("target" to "Player", "by" to "Player"))
    }
    if (done || t < (ctx.properties["seconds"]?.toFloatOrNull() ?: 8f)) return@onUpdate
    done = true
    val say = "$told, $onFoot resets on foot, $steps steps in $frames frames"
    if (told["snowball.throw"] == 2 && told["gt.kick"] == 2 && told["gt.tackle"] == 2 && told["gt.reset_manual"] == 4 && onFoot == 2)
        ctx.log.info("TEST Presses: PASS $say")
    else ctx.log.error("TEST Presses: FAIL want each attack twice, four resets, two of them on foot: $say")
}
