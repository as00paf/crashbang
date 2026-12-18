// Title screen: Mountain Cup (one player), Doubles (pilot + gunner, one gamepad each), Garage, Quit; then the
// mountain list. A mountain is open once the one before it was finished in the top 3 (Progress.kts); each shows its
// best time and medal. Loads the save slot `slot` at start (progress, unlocks, looks), shows the stars earned.
// Sets ctx.saves.data["mode"] ("solo" or "doubles") for the race scenes.
// Events in: ui.clicked.
// @param slot: String = profile

val mountains = listOf(
    Triple("bluebird", "Bluebird", "Bluebird Bowl"),
    Triple("greyrock", "Greyrock", "Greyrock Gulch"))
val buttons = listOf("BluebirdButton", "GreyrockButton")
val labels = listOf("BluebirdLabel", "GreyrockLabel")
val stars = mapOf("bronze" to 1, "silver" to 2, "gold" to 3)

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)

fun progress(ctx: ScriptContext, id: String) = (ctx.saves.data["progress"] as? Map<*, *>)?.get(id) as? Map<*, *>

@Suppress("UNCHECKED_CAST")
fun unlocked(ctx: ScriptContext) = (ctx.saves.data["unlocked"] as? List<String>) ?: listOf("bluebird")

fun formatTime(ms: Long): String {
    val cs = ms / 10
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

fun showMain(ctx: ScriptContext) {
    ui(ctx, "MountainPanel")?.visible = false
    ui(ctx, "MainPanel")?.visible = true
    ui(ctx, "CupButton")?.focus()
}

fun showMountains(ctx: ScriptContext, doubles: Boolean) {
    ctx.saves.data["mode"] = if (doubles) "doubles" else "solo"
    text(ctx, "MountainTitle")?.key = if (doubles) "menu.doubles_title" else "menu.cup"
    val open = unlocked(ctx)
    var lockShown = false
    for ((i, m) in mountains.withIndex()) {
        val p = progress(ctx, m.first)
        val isOpen = m.first in open
        val info = when {
            !isOpen -> "(locked)"
            p?.get("bestMs") is Number -> {
                val medal = p["medal"]?.toString() ?: "none"
                "-  best " + formatTime((p["bestMs"] as Number).toLong()) + if (medal != "none") "  $medal" else ""
            }
            else -> ""
        }
        text(ctx, labels[i])?.args = listOf(info)
        ui(ctx, buttons[i])?.interactable = isOpen
        if (!isOpen && !lockShown) {
            lockShown = true
            text(ctx, "LockText")?.let { it.args = listOf(mountains[i - 1].third, m.third); it.visible = true }
        }
    }
    if (!lockShown) text(ctx, "LockText")?.visible = false
    ui(ctx, "MainPanel")?.visible = false
    ui(ctx, "MountainPanel")?.visible = true
    ui(ctx, "BluebirdButton")?.focus()
    text(ctx, "MessageText")?.visible = false
}

onCreate { ctx ->
    ctx.saves.data["result"] = null
    val slot = ctx.properties["slot"] ?: "profile"
    if (ctx.saves.data["progress"] == null && ctx.saves.exists(slot)) {
        if (ctx.saves.load(slot)) ctx.log.info("Title: profile loaded") else ctx.log.warn("Title: cannot load $slot")
    }
    val total = (ctx.saves.data["progress"] as? Map<*, *>)?.values?.sumOf {
        stars[(it as? Map<*, *>)?.get("medal")?.toString()] ?: 0
    } ?: 0
    text(ctx, "StarsText")?.args = listOf(total.toString())
    ctx.log.info("Title: unlocked ${unlocked(ctx)}, $total stars, ${ctx.input.playerCount} gamepads")
    showMain(ctx)
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "CupButton" -> showMountains(ctx, false)
            "DoublesButton" -> {
                val pads = ctx.input.playerCount
                if (pads < 2) {
                    text(ctx, "MessageText")?.let {
                        it.key = "menu.need_pads"
                        it.args = listOf(pads.toString())
                        it.visible = true
                    }
                } else showMountains(ctx, true)
            }
            "GarageButton" -> ctx.scene.load("Garage")
            "QuitButton" -> ctx.game.quit()
            "BackButton" -> showMain(ctx)
            else -> {
                val i = buttons.indexOf(click.entity.name)
                if (i >= 0 && mountains[i].first in unlocked(ctx)) {
                    ctx.log.info("Title: ${mountains[i].third} (${ctx.saves.data["mode"]})")
                    ctx.scene.load(mountains[i].second)
                }
            }
        }
    }
}
