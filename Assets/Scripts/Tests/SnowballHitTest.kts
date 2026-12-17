// TEST SnowballHit: a snowball thrown by Thrower at a parked Target, 12 m ahead (-Z), hits it.
// @param throwAt: Float = 0.5
// @param timeout: Float = 4.0

var thrown = false
var done = false

onCreate { ctx ->
    ctx.log.info("TEST SnowballHit: started")
    ctx.events.on("snowball.hit") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (done) return@on
        done = true
        if (map["target"] == "Target" && map["thrower"] == "Thrower") ctx.log.info("TEST SnowballHit: PASS Target hit")
        else ctx.log.error("TEST SnowballHit: FAIL wrong hit $map")
    }
}

onUpdate { ctx, dt ->
    if (!thrown && ctx.time.elapsed > (ctx.properties["throwAt"]?.toFloatOrNull() ?: 0.5f)) {
        thrown = true
        ctx.events.emit("snowball.throw", mapOf("thrower" to "Thrower"))
    }
    if (!done && ctx.time.elapsed > (ctx.properties["timeout"]?.toFloatOrNull() ?: 4f)) {
        done = true
        ctx.log.error("TEST SnowballHit: FAIL no hit within the timeout")
    }
}
