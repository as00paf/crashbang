// TEST Progress: a top-3 finish on Bluebird Bowl unlocks Greyrock Gulch and keeps the medal, and the save slot
// brings both back after the game's values are cleared (as when the game starts again). A 4th place unlocks nothing.

var step = 0

fun unlocked(ctx: ScriptContext) = (ctx.saves.data["unlocked"] as? List<*>) ?: listOf<Any?>()

onCreate { ctx ->
    ctx.log.info("TEST Progress: started")
    ctx.saves.data["progress"] = null
    ctx.saves.data["unlocked"] = null
}

onUpdate { ctx, dt ->
    step++
    when (step) {
        2 -> ctx.events.emit("race.finished", mapOf("timeMs" to 50000, "position" to 4, "medal" to "none"))
        3 -> if ("greyrock" in unlocked(ctx)) ctx.log.error("TEST Progress: FAIL 4th place unlocked Greyrock")
             else ctx.events.emit("race.finished", mapOf("timeMs" to 37000, "position" to 2, "medal" to "silver"))
        4 -> {
            ctx.saves.data["progress"] = null
            ctx.saves.data["unlocked"] = null
            if (!ctx.saves.load("profile")) ctx.log.error("TEST Progress: FAIL no profile slot")
        }
        6 -> {
            val bb = (ctx.saves.data["progress"] as? Map<*, *>)?.get("bluebird") as? Map<*, *>
            val ok = "greyrock" in unlocked(ctx) && bb?.get("medal") == "silver" &&
                (bb["bestMs"] as? Number)?.toLong() == 37000L
            if (ok) ctx.log.info("TEST Progress: PASS Greyrock unlocked, silver and best 0:37 kept in the slot")
            else ctx.log.error("TEST Progress: FAIL after load: unlocked ${unlocked(ctx)}, bluebird $bb")
        }
    }
}
