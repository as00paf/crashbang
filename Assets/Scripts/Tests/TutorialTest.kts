// Test (Test_Tutorial, a copy of BunnyHill): with the tutorial input timeline, every lesson comes in order, the
// player finishes, and Progress unlocks Bluebird Bowl with the tutorial marked done.
// Logs "TEST Tutorial: PASS ..." or FAIL lines.
// Events in: tutorial.step, progress.updated.

val seen = ArrayList<String>()

onCreate { ctx ->
    ctx.events.on("tutorial.step") { m -> (m as? Map<*, *>)?.get("step")?.let { seen.add(it.toString()) } }
    ctx.events.on("progress.updated") { _ ->
        val want = listOf("steer", "tuck", "brake", "jump", "throw", "kick", "tackle", "finish")
        @Suppress("UNCHECKED_CAST")
        val unlocked = ctx.saves.data["unlocked"] as? List<String> ?: listOf()
        val fails = ArrayList<String>()
        if (seen != want) fails.add("lessons $seen, expected $want")
        if ("bluebird" !in unlocked) fails.add("Bluebird Bowl not unlocked ($unlocked)")
        if (ctx.saves.data["tutorial"] != "done") fails.add("tutorial not marked done")
        if (fails.isEmpty()) ctx.log.info("TEST Tutorial: PASS 8 lessons, Bluebird Bowl unlocked")
        else fails.forEach { ctx.log.error("TEST Tutorial: FAIL $it") }
    }
}
