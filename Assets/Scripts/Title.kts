// Title screen: Mountain Cup (one player against AI racers), Time Trial (alone, against your ghost), Doubles (pilot
// + gunner, one gamepad each), Tutorial (Bunny Hill), Garage, Quit; then the mountain list. Bluebird Bowl opens once
// the tutorial is finished or skipped (a new profile is offered the tutorial first); every other mountain once the
// one before it was finished in the top 3 of a race (Progress.kts). Each shows its best time and medal.
// Loads the save slot `slot` at start (progress, unlocks, looks, ghosts), shows the stars earned.
// Last One Standing opens its scene at once (mode "standing": the avalanche and the pack, no mountain to unlock).
// Sets ctx.saves.data["mode"] ("solo", "timetrial", "doubles" or "standing") for the race scenes.
// Leaderboards (CB-4): BoardPanel, driven by its own Leaderboard.kts; this script opens it (event board.open).
// Events in: ui.clicked. Events out: board.open.
// @param slot: String = profile

val mountains = listOf(
    Triple("bluebird", "Bluebird", "Bluebird Bowl"),
    Triple("greyrock", "Greyrock", "Greyrock Gulch"),
    Triple("yellowpine", "Yellowpine", "Yellowpine Pass"),
    Triple("frostbite", "Frostbite", "Frostbite Falls"),
    Triple("crashbang", "CrashBang", "Mount CrashBang"))
val buttons = mountains.map { it.second + "Button" }
val labels = mountains.map { it.second + "Label" }
val titles = mapOf("solo" to "menu.cup", "timetrial" to "menu.trial_title", "doubles" to "menu.doubles_title")
val stars = mapOf("bronze" to 1, "silver" to 2, "gold" to 3)
var pendingMode = "solo"

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)

fun progress(ctx: ScriptContext, id: String) = (ctx.saves.data["progress"] as? Map<*, *>)?.get(id) as? Map<*, *>

@Suppress("UNCHECKED_CAST")
fun unlocked(ctx: ScriptContext) = (ctx.saves.data["unlocked"] as? List<String>) ?: listOf()

fun formatTime(ms: Long): String {
    val cs = ms / 10
    return "%d:%02d.%02d".format(cs / 6000, (cs / 100) % 60, cs % 100)
}

fun panels(ctx: ScriptContext, shown: String) {
    for (p in listOf("MainPanel", "MountainPanel", "TutorialPanel", "BoardPanel")) ui(ctx, p)?.visible = p == shown
    text(ctx, "TitleText")?.visible = shown == "MainPanel"
    text(ctx, "MessageText")?.visible = false
}

fun showMain(ctx: ScriptContext) {
    panels(ctx, "MainPanel")
    ui(ctx, "CupButton")?.focus()
}

// A mode's mountain list; a new profile (Bluebird Bowl not open yet) is offered the tutorial first.
fun choose(ctx: ScriptContext, mode: String) {
    pendingMode = mode
    if ("bluebird" !in unlocked(ctx)) {
        panels(ctx, "TutorialPanel")
        ui(ctx, "PlayTutorialButton")?.focus()
    } else showMountains(ctx, mode)
}

fun showMountains(ctx: ScriptContext, mode: String) {
    ctx.saves.data["mode"] = mode
    text(ctx, "MountainTitle")?.key = titles[mode] ?: "menu.cup"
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
            text(ctx, "LockText")?.let {
                if (i == 0) { it.key = "menu.locked_tutorial"; it.args = listOf() }
                else { it.key = "menu.locked"; it.args = listOf(mountains[i - 1].third, m.third) }
                it.visible = true
            }
        }
    }
    if (!lockShown) text(ctx, "LockText")?.visible = false
    panels(ctx, "MountainPanel")
    ui(ctx, buttons[0])?.focus()
}

fun countStars(ctx: ScriptContext) = (ctx.saves.data["progress"] as? Map<*, *>)?.values?.sumOf {
    stars[(it as? Map<*, *>)?.get("medal")?.toString()] ?: 0
} ?: 0

onCreate { ctx ->
    ctx.saves.data["result"] = null
    val slot = ctx.properties["slot"] ?: "profile"
    if (ctx.saves.data["progress"] == null && ctx.saves.exists(slot)) {
        if (ctx.saves.load(slot)) ctx.log.info("Title: profile loaded") else ctx.log.warn("Title: cannot load $slot")
    }
    val total = countStars(ctx)
    text(ctx, "StarsText")?.args = listOf(total.toString())
    ctx.log.info("Title: unlocked ${unlocked(ctx)}, $total stars, ${ctx.input.playerCount} gamepads")
    showMain(ctx)
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "CupButton" -> choose(ctx, "solo")
            "TrialButton" -> choose(ctx, "timetrial")
            "DoublesButton" -> {
                val pads = ctx.input.playerCount
                if (pads < 2) {
                    text(ctx, "MessageText")?.let {
                        it.key = "menu.need_pads"
                        it.args = listOf(pads.toString())
                        it.visible = true
                    }
                } else choose(ctx, "doubles")
            }
            "StandingButton" -> {
                ctx.saves.data["mode"] = "standing"
                ctx.log.info("Title: Last One Standing")
                ctx.scene.load("LastStanding")
            }
            "TutorialButton", "PlayTutorialButton" -> {
                ctx.saves.data["mode"] = "solo"
                ctx.log.info("Title: tutorial")
                ctx.scene.load("BunnyHill")
            }
            "SkipTutorialButton" -> {
                val list = ArrayList(unlocked(ctx))
                if ("bluebird" !in list) list.add(0, "bluebird")
                ctx.saves.data["unlocked"] = list
                ctx.saves.data["tutorial"] = "skipped"
                if (!ctx.saves.save(ctx.properties["slot"] ?: "profile")) ctx.log.warn("Title: could not save")
                ctx.log.info("Title: tutorial skipped, unlocked $list")
                showMountains(ctx, pendingMode)
            }
            "BoardButton" -> {
                panels(ctx, "BoardPanel")
                ui(ctx, "NextBoardButton")?.focus()
                ctx.events.emit("board.open", mapOf<String, Any?>())
            }
            "GarageButton" -> ctx.scene.load("Garage")
            "QuitButton" -> ctx.game.quit()
            "BackButton", "BoardBackButton" -> showMain(ctx)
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
