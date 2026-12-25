// The player's progress on this mountain: best time and medal, and the next mountain unlocked by a top-3 finish.
// Kept in ctx.saves.data["progress"] (a map: mountain id -> {medal, bestMs}) and ctx.saves.data["unlocked"] (list of
// mountain ids; not in Time Trial or online), and written to the save slot `slot` after each race (Title loads it at start).
// Events in: race.finished (Map timeMs/position/medal...).
// Events out: progress.updated (Map mountain/medal/best/unlocked: the id of the mountain just unlocked, or "").
// @param mountain: String = bluebird
// @param next: String = greyrock
// `course` (CB-19): goes up when a mountain's run is rebuilt. A best time from another course no longer counts; the medal stays.
// @param course: Int = 1
// @param slot: String = profile

val medalRank = mapOf("none" to 0, "bronze" to 1, "silver" to 2, "gold" to 3)

@Suppress("UNCHECKED_CAST")
fun progressOf(ctx: ScriptContext): HashMap<String, Any?> {
    val p = ctx.saves.data["progress"] as? Map<String, Any?>
    return if (p == null) HashMap() else HashMap(p)
}

onCreate { ctx ->
    val mountain = ctx.properties["mountain"] ?: "bluebird"
    val course = ctx.properties["course"]?.toIntOrNull() ?: 1
    ctx.events.on("race.finished") { m ->
        val map = m as? Map<*, *> ?: return@on
        val progress = progressOf(ctx)
        @Suppress("UNCHECKED_CAST")
        val old = progress[mountain] as? Map<String, Any?> ?: mapOf()
        val medal = map["medal"]?.toString() ?: "none"
        val time = (map["timeMs"] as? Number)?.toLong() ?: Long.MAX_VALUE
        val oldBest = (old["bestMs"] as? Number)?.toLong()?.takeIf { ((old["course"] as? Number)?.toInt() ?: 1) == course } ?: Long.MAX_VALUE
        val oldMedal = old["medal"]?.toString() ?: "none"
        val best = time < oldBest
        progress[mountain] = hashMapOf<String, Any?>(
            "bestMs" to minOf(time, oldBest), "course" to course,
            "medal" to if ((medalRank[medal] ?: 0) > (medalRank[oldMedal] ?: 0)) medal else oldMedal)
        ctx.saves.data["progress"] = progress
        @Suppress("UNCHECKED_CAST")
        val unlocked = ArrayList((ctx.saves.data["unlocked"] as? List<String>) ?: listOf())
        var newly = ""
        val next = ctx.properties["next"] ?: ""
        val position = (map["position"] as? Number)?.toInt() ?: 99
        // Only a race against rivals unlocks (a Time Trial has no rivals: position 1 of 1).
        val trial = ctx.saves.data["mode"] == "timetrial" || ctx.net.isOnline       // online: too easy with two players
        if (!trial && next.isNotEmpty() && position <= 3 && next !in unlocked) {
            unlocked.add(next)
            newly = next
        }
        ctx.saves.data["unlocked"] = unlocked
        val slot = ctx.properties["slot"] ?: "profile"
        if (!ctx.saves.save(slot)) ctx.log.warn("Progress: could not write the save slot $slot")
        ctx.log.info("Progress: $mountain medal $medal (best ${progress[mountain]}), unlocked $unlocked" +
            if (newly.isNotEmpty()) ", new: $newly" else "")
        ctx.events.emit("progress.updated", mapOf("mountain" to mountain, "medal" to medal, "best" to best,
            "unlocked" to newly))
    }
}
