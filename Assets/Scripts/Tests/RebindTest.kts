// TEST Rebind (CB-18), with real keys, which Tools/rebind_test.sh presses: in the real game, twice.
// part menu (Test_Rebind, a copy of Title): Options > Controls > Jump, Escape (nothing changes, the page stays), Jump again, W (refused:
//   it is Tuck), Jump again, T.
//   Then T is the jump action and Space is not. The game closes with the new key.
// part jump (Test_RebindJump: the GT on a slope, the game started again): the key is still T; Space does nothing, T makes the GT
//   jump. Puts the default keys back.
// Logs TEST Rebind: PASS menu | cancelled | refused | rebound | used | kept | jumped.
// @param part: String = menu

val seen = HashSet<String>()
var page = ""
var hops = 0
var sinceSpace = -1f
var over = false

fun pass(ctx: ScriptContext, what: String) { if (seen.add(what)) ctx.log.info("TEST Rebind: PASS $what") }
fun jumpKeys(ctx: ScriptContext) = ctx.controls.action("cb.jump")!!.bindings.map { it.code }

onCreate { ctx ->
    val menu = ctx.properties["part"] != "jump"
    val keys = jumpKeys(ctx)
    if (menu && keys != listOf("key.space", "pad.a")) ctx.log.error("TEST Rebind: FAIL starts with $keys: run it again")
    if (!menu) if (keys == listOf("key.t", "pad.a")) pass(ctx, "kept") else ctx.log.error("TEST Rebind: FAIL $keys after the restart")
    ctx.events.on("title.page") { m ->
        page = (m as Map<*, *>)["page"].toString()
        if (page == "Controls") pass(ctx, "menu")
    }
    ctx.events.on("controls.answer") { m ->
        val said = (m as Map<*, *>)["message"].toString()
        if (said == "cancelled" && jumpKeys(ctx) == listOf("key.space", "pad.a")) seen.add("escape")
        else if (said == "used" && jumpKeys(ctx) == listOf("key.space", "pad.a") &&
            ctx.controls.action("cb.tuck")!!.bindings.first().code == "key.w") pass(ctx, "refused")
        else if (said == "done" && jumpKeys(ctx) == listOf("key.t", "pad.a")) {
            if ("escape" in seen && page == "Controls") pass(ctx, "cancelled")       // Escape did not close the page too
            pass(ctx, "rebound")
        } else ctx.log.error("TEST Rebind: FAIL $said, jump is ${jumpKeys(ctx)}")
    }
    ctx.events.on("gt.hop") { _ -> hops++ }
}

onUpdate { ctx, _ ->
    val jump = ctx.input.wasActionPressed("cb.jump")
    val space = ctx.input.isKeyDown(32)
    val t = ctx.input.isKeyDown(84)
    if (space) seen.add("space")
    if (t) seen.add("t")                    // the GT jumps when the key is let go
    if (space && !t && jump) ctx.log.error("TEST Rebind: FAIL Space still jumps")
    if (ctx.properties["part"] != "jump") {
        if ("rebound" in seen && "space" in seen && jump && t) pass(ctx, "used")
    } else if (!over) {
        if ("space" in seen && "t" !in seen && hops > 0) ctx.log.error("TEST Rebind: FAIL Space made the GT jump")
        if ("space" in seen && "t" in seen && hops > 0) pass(ctx, "jumped")
        if (ctx.time.elapsed > 7f) {
            over = true
            ctx.controls.resetAll()
        }
    }
}
