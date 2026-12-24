// TEST Progress: the Cup opens the five mountains in order. First the wiring of the real scenes: from the tutorial on,
// each scene's Progress (properties mountain, next) opens the one after it, and the last opens nothing. Then the rule,
// on this scene's Progress (Bluebird Bowl): a 4th place unlocks nothing, a top-3 finish unlocks Greyrock Gulch and keeps
// the medal, and the save slot brings both back after the game's values are cleared (as when the game starts again).
// The scenes are read as files of the project folder: the test runs with `skate test .` or `skate run .` from there.

import java.io.File

var step = 0
var failed = false
val cup = listOf("BunnyHill" to "bunny", "Bluebird" to "bluebird", "Greyrock" to "greyrock", "Yellowpine" to "yellowpine",
    "Frostbite" to "frostbite", "CrashBang" to "crashbang")

fun unlocked(ctx: ScriptContext) = (ctx.saves.data["unlocked"] as? List<*>) ?: listOf<Any?>()

fun fail(ctx: ScriptContext, why: String) {
    failed = true
    ctx.log.error("TEST Progress: FAIL $why")
}

// A property of the scene's Progress entity, as saved in its file.
fun saved(scene: String, name: String): String? {
    val text = File("Scenes/$scene.scene").takeIf { it.isFile }?.readText() ?: return null
    val at = text.indexOf("\"name\": \"Progress\"").takeIf { it >= 0 } ?: return null
    val props = text.indexOf("\"properties\"", at).takeIf { it >= 0 } ?: return null
    return Regex("\"$name\"\\s*:\\s*\"([^\"]*)\"").find(text.substring(props, text.indexOf('}', props)))?.groupValues?.get(1)
}

fun checkChain(ctx: ScriptContext) {
    for ((i, c) in cup.withIndex()) {
        val (scene, id) = c
        val next = cup.getOrNull(i + 1)?.second ?: ""
        if (saved(scene, "mountain") != id) fail(ctx, "$scene: its Progress is for '${saved(scene, "mountain")}', not '$id'")
        if (saved(scene, "next") != next) fail(ctx, "$scene: a top-3 finish opens '${saved(scene, "next")}', not '$next'")
    }
}

onCreate { ctx ->
    ctx.log.info("TEST Progress: started")
    ctx.saves.data["progress"] = null
    ctx.saves.data["unlocked"] = null
    checkChain(ctx)
}

onUpdate { ctx, dt ->
    step++
    when (step) {
        2 -> ctx.events.emit("race.finished", mapOf("timeMs" to 50000, "position" to 4, "medal" to "none"))
        3 -> if ("greyrock" in unlocked(ctx)) fail(ctx, "4th place unlocked Greyrock")
             else ctx.events.emit("race.finished", mapOf("timeMs" to 37000, "position" to 2, "medal" to "silver"))
        4 -> {
            ctx.saves.data["progress"] = null
            ctx.saves.data["unlocked"] = null
            if (!ctx.saves.load("profile")) fail(ctx, "no profile slot")
        }
        6 -> {
            val bb = (ctx.saves.data["progress"] as? Map<*, *>)?.get("bluebird") as? Map<*, *>
            val ok = "greyrock" in unlocked(ctx) && bb?.get("medal") == "silver" &&
                (bb["bestMs"] as? Number)?.toLong() == 37000L
            if (!ok) fail(ctx, "after load: unlocked ${unlocked(ctx)}, bluebird $bb")
            else if (!failed) ctx.log.info("TEST Progress: PASS the five mountains open in order, silver and best 0:37 kept in the slot")
        }
    }
}
