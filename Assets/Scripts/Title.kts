// The home menu (CB-7), the scene the game starts in. Pages, one visible at a time:
//   Main (Play, Garage, Leaderboards, Options, Quit)
//     Play (Mountain Cup, Time Trial, Doubles, Last One Standing, Online, Tutorial, Back)
//       Online (host, join), Lobby (Online.kts drives both: it opens the lobby with menu.show; Back leaves the game)
//       Mountains (the five mountains of the chosen mode, Back)
//       Standing (Last One Standing alone, or a duo on two gamepads)
//       Tutorial (offered to a new profile before its first race: play it, skip it, Back)
//     Board (the online top 10, driven by Leaderboard.kts), Options, Controls (opened from Options, driven by Controls.kts)
//     Garage (a canvas of its own, driven by Garage.kts; a page of this scene since CB-17, so the music goes on)
// Every page focuses its first button; Back, Esc and gamepad B return one step, to the button that opened the page.
// Options is the engine's own pause menu (`PauseMenu`, restyled: its Resume row is Back), so Language, Frame rate and
// Display work and are saved as in a race. The entity is off while another page shows: Esc would open it.
// Workarounds: each time the entity goes on, the engine adds its Frame rate and Display rows again, so they are destroyed
// when the page closes; a pause menu shown by a script does not refresh its rows, so this script writes the Language
// label, and the volume row is this script's (ctx.game.masterVolume) in place of the engine's slider.
// Music and Effects (CB-17) are ctx.game.musicVolume, and effectsVolume with uiVolume (the menus' blips): the engine applies them and keeps them for the next run.
// A scene opens `leaveTime` after its button, while the music fades out, and once Riders.kts and GtLooks.kts have loaded every rider and sled (CB-44): who is that fast reads "Loading" (at most `loadTime`).
// Mountains: Bluebird Bowl opens once the tutorial is finished or skipped, every other one once the one before it was
// finished in the top 3 of a race (Progress.kts). Loads the save slot `slot` at start (progress, unlocks, looks, ghosts).
// Sets ctx.saves.data["mode"] ("solo", "timetrial", "doubles" or "standing") for the race scenes.
// Starts on the Lobby when an online race brought the players back, on Online when it was lost ("net.notice").
// Events in: ui.clicked, menu.show (Map page[, focus]), game.pause_requested (Android back). Events out: board.open, looks.changed (the profile was loaded),
// title.page (Map page/focus), music.leave (seconds), ahead.ask (answered by ahead.loaded), menu.locked (Doubles without two gamepads).
// @param slot: String = profile
// @param turnSpeed: Float = 20.0
// @param leaveTime: Float = 0.4
// @param loadTime: Float = 20.0
// @param startPage: String = Main

// page -> (its panel, its first button)
val pages = mapOf(
    "Main" to ("MainPanel" to "PlayButton"), "Play" to ("PlayPanel" to "CupButton"),
    "Mountains" to ("MountainPanel" to "BluebirdButton"), "Tutorial" to ("TutorialPanel" to "PlayTutorialButton"),
    "Board" to ("BoardPanel" to "NextBoardButton"), "Options" to ("PauseMenu" to "Resume"),
    "Garage" to ("GarageCanvas" to "PaintButton"),
    "Controls" to ("ControlsPanel" to "Bind_steer_left_1"),
    "Standing" to ("StandingPanel" to "StandingSoloButton"),
    "Online" to ("OnlinePanel" to "HostButton"), "Lobby" to ("LobbyPanel" to "LobbyLeaveButton"))
val parents = mapOf("Play" to "Main", "Standing" to "Play", "Online" to "Play", "Lobby" to "Online", "Mountains" to "Play", "Tutorial" to "Play", "Board" to "Main", "Garage" to "Main",
    "Options" to "Main", "Controls" to "Options")
val modeButtons = mapOf("solo" to "CupButton", "timetrial" to "TrialButton", "doubles" to "DoublesButton")
val languageNames = mapOf("en" to "English", "fr" to "Français")
val optionRows = setOf("Title", "Resume", "Language", "VolumeRow", "MusicRow", "EffectsRow", "ControlsButton")     // ours in the engine's menu
var page = "Main"
var shownLanguage = ""
var optionsIn = 0            // frames until the engine menu shows: it must be active for a frame first
var goTo = ""                // the scene to open once the music is out
var goIn = 0f
val missing = hashSetOf("riders", "sleds")          // what a race needs that is not loaded yet
var keyboardWasOpen = false  // the on-screen keyboard's B closes the keyboard, not the page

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

fun show(ctx: ScriptContext, name: String, focus: String? = null) {
    page = name
    for ((n, p) in pages) if (n != "Options") ui(ctx, p.first)?.visible = n == name
    if (name == "Options") {
        ctx.scene.find("PauseMenu")?.active = true
        optionsIn = 2
    } else {
        optionsIn = 0
        ui(ctx, "PauseMenu")?.visible = false
        ctx.scene.find("PauseMenu")?.let { menu ->
            menu.children.firstOrNull { it.name == "Panel" }?.children?.filter { it.name !in optionRows }?.forEach {
                ctx.scene.destroy(it)
            }
            menu.active = false
        }
    }
    text(ctx, "TitleText")?.visible = name == "Main" || name == "Play"
    text(ctx, "StarsText")?.visible = name != "Garage"       // it has its own
    text(ctx, "MessageText")?.visible = false
    val button = focus ?: pages.getValue(name).second
    if (name != "Options") ui(ctx, button)?.focus()        // the engine menu focuses its first row itself
    ctx.log.info("Title: page $name")
    ctx.events.emit("title.page", mapOf("page" to name, "focus" to button))
}

// One step back, to the button that opened the page. The first page has nowhere to go: Quit is a button.
fun back(ctx: ScriptContext) {
    val opener = when (page) {
        "Play" -> "PlayButton"
        "Mountains", "Tutorial" -> modeButtons[pendingMode]
        "Board" -> "BoardButton"
        "Options" -> "OptionsButton"
        "Online" -> "OnlineButton"
        "Standing" -> "StandingButton"
        else -> null
    }
    show(ctx, parents[page] ?: return, opener)
}

// Opens a scene once the music has faded out.
fun go(ctx: ScriptContext, scene: String) {
    if (goTo.isNotEmpty()) return
    goTo = scene
    goIn = ctx.properties["leaveTime"]?.toFloatOrNull() ?: 0.4f
    ctx.events.emit("music.leave", goIn)
    ctx.events.emit("ahead.ask", null)
}

fun showVolume(ctx: ScriptContext) {
    text(ctx, "VolumeText")?.args = listOf(Math.round(ctx.game.masterVolume * 100).toString())
    text(ctx, "MusicText")?.args = listOf(Math.round(ctx.game.musicVolume * 100).toString())
    text(ctx, "EffectsText")?.args = listOf(Math.round(ctx.game.effectsVolume * 100).toString())
}

fun setMix(ctx: ScriptContext, name: String, v: Float) {
    if (name == "music") ctx.game.musicVolume = v else { ctx.game.effectsVolume = v; ctx.game.uiVolume = v }
}

// Music or effects, ten percent a press.
fun changeMix(ctx: ScriptContext, name: String, by: Int) {
    val v = (Math.round((if (name == "music") ctx.game.musicVolume else ctx.game.effectsVolume) * 10) + by).coerceIn(0, 10) / 10f
    setMix(ctx, name, v)
    showVolume(ctx)
    ctx.log.info("Title: $name ${Math.round(v * 100)}")
}

fun changeVolume(ctx: ScriptContext, by: Int) {
    ctx.game.masterVolume = (Math.round(ctx.game.masterVolume * 10) + by).coerceIn(0, 10) / 10f
    ctx.saves.data["volume"] = ctx.game.masterVolume
    save(ctx)
    showVolume(ctx)
    ctx.log.info("Title: volume ${Math.round(ctx.game.masterVolume * 100)}")
}

fun number(ctx: ScriptContext, key: String) = (ctx.saves.data[key] as? Number)?.toFloat()
fun same(a: Float, b: Float) = Math.abs(a - b) < 0.005f

// The engine keeps the volume of a race's pause menu for the next run, but not one a script sets, so the profile keeps
// ours: "volume", and "volume.base" (the engine's own value when ours was set). A base that no longer matches means the
// pause menu's slider was used since: it wins. `session` is the volume this run last knew, null when the game starts.
fun restoreVolume(ctx: ScriptContext, session: Float?) {
    val now = ctx.game.masterVolume
    val saved = number(ctx, "volume")
    val base = number(ctx, "volume.base")
    if (session == null && saved != null && base != null && same(base, now)) {
        ctx.game.masterVolume = saved       // reads back as 1 without a sound device: keep `saved` in the profile
        return
    }
    if (session == null || base == null || !same(session, now)) ctx.saves.data["volume.base"] = now
    ctx.saves.data["volume"] = now
}

fun save(ctx: ScriptContext) {
    if (!ctx.saves.save(ctx.properties["slot"] ?: "profile")) ctx.log.warn("Title: could not save")
}

fun openEngineMenu(ctx: ScriptContext) {
    ui(ctx, "PauseMenu")?.visible = true
    showVolume(ctx)
    showLanguage(ctx)
}

fun showLanguage(ctx: ScriptContext) {
    shownLanguage = ctx.game.language
    ctx.scene.find("Language")?.getComponent(ScriptUiButton::class)?.let {
        it.labelKey = "options.language"
        it.labelArgs = listOf(languageNames[shownLanguage] ?: shownLanguage)
    }
}

// A mode's mountain list; a new profile (Bluebird Bowl not open yet) is offered the tutorial first.
fun choose(ctx: ScriptContext, mode: String) {
    pendingMode = mode
    if ("bluebird" !in unlocked(ctx)) {
        show(ctx, "Tutorial")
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
        val best = (p?.get("bestMs") as? Number)?.toLong()
        val medal = p?.get("medal")?.toString() ?: "none"
        text(ctx, labels[i])?.args = when {          // "@key" is that key's text in the player's language
            !isOpen -> listOf("@menu.locked_tag", "", "")
            best != null -> listOf("@menu.best", formatTime(best), if (medal == "none") "" else "@medal.$medal")
            else -> listOf("", "", "")
        }
        ui(ctx, buttons[i])?.interactable = isOpen
        if (!isOpen && !lockShown) {
            lockShown = true
            text(ctx, "LockText")?.let {
                if (i == 0) { it.key = "menu.locked_tutorial"; it.args = listOf() }
                else { it.key = "menu.locked"; it.args = listOf("@mountain.${mountains[i - 1].first}", "@mountain.${m.first}") }
                it.visible = true
            }
        }
    }
    if (!lockShown) text(ctx, "LockText")?.visible = false
    show(ctx, "Mountains")
}

// Two riders on one computer: a gamepad each, or a message.
fun twoPads(ctx: ScriptContext): Boolean {
    val pads = ctx.input.playerCount
    if (pads >= 2) return true
    text(ctx, "MessageText")?.let {
        it.key = "menu.need_pads"
        it.args = listOf(pads.toString())
        it.visible = true
    }
    ctx.events.emit("menu.locked", null)
    return false
}

fun standing(ctx: ScriptContext, duo: Boolean) {
    ctx.saves.data["mode"] = "standing"
    ctx.saves.data["duo"] = duo
    ctx.log.info("Title: Last One Standing${if (duo) ", duo" else ""}")
    go(ctx, "LastStanding")
}

fun countStars(ctx: ScriptContext) = (ctx.saves.data["progress"] as? Map<*, *>)?.values?.sumOf {
    stars[(it as? Map<*, *>)?.get("medal")?.toString()] ?: 0
} ?: 0

onCreate { ctx ->
    ctx.saves.data["result"] = null
    val slot = ctx.properties["slot"] ?: "profile"
    val sessionVolume = number(ctx, "volume")
    if (ctx.saves.data["progress"] == null && ctx.saves.exists(slot)) {
        if (ctx.saves.load(slot)) ctx.log.info("Title: profile loaded") else ctx.log.warn("Title: cannot load $slot")
        ctx.events.emit("looks.changed", "profile")         // GtLooks.kts may have dressed the GT before the profile was here
    }
    restoreVolume(ctx, sessionVolume)
    // A profile from before the engine kept these two: hand them over, once.
    val old = listOf("music", "effects").filter { n -> number(ctx, "volume.$n")?.let { setMix(ctx, n, it) } != null }
    if (old.isNotEmpty()) { for (n in old) ctx.saves.data["volume.$n"] = null; save(ctx) }
    val total = countStars(ctx)
    text(ctx, "StarsText")?.args = listOf(total.toString())
    ctx.log.info("Title: unlocked ${unlocked(ctx)}, $total stars, ${ctx.input.playerCount} gamepads")
    when {
        ctx.net.isOnline -> show(ctx, "Lobby", if (ctx.net.isHost) "LobbyModeButton" else "LobbyLeaveButton")
        ctx.saves.data["net.notice"] != null -> show(ctx, "Online")
        else -> show(ctx, ctx.properties["startPage"] ?: "Main")
    }
    ctx.events.on("menu.show") { m ->
        val map = m as? Map<*, *> ?: return@on
        show(ctx, map["page"].toString(), map["focus"]?.toString())
    }
    ctx.events.on("game.pause_requested") { r ->       // Android back; Esc and B come through ui.cancel
        if ((r as? Map<*, *>)?.get("source") == "back" || r.toString().contains("source=back")) back(ctx)
    }
    ctx.events.on("ahead.loaded") { who -> missing.remove(who.toString()) }
    ctx.events.on("ui.clicked") { click ->
        if (goTo.isNotEmpty()) return@on
        when ((click as ScriptUiClick).entity.name) {
            "PlayButton" -> show(ctx, "Play")
            "OptionsButton" -> show(ctx, "Options")
            "OnlineButton" -> show(ctx, "Online")
            "ControlsButton" -> show(ctx, "Controls")
            "VolumeDownButton" -> changeVolume(ctx, -1)
            "VolumeUpButton" -> changeVolume(ctx, 1)
            "MusicDownButton" -> changeMix(ctx, "music", -1)
            "MusicUpButton" -> changeMix(ctx, "music", 1)
            "EffectsDownButton" -> changeMix(ctx, "effects", -1)
            "EffectsUpButton" -> changeMix(ctx, "effects", 1)
            "CupButton" -> choose(ctx, "solo")
            "TrialButton" -> choose(ctx, "timetrial")
            "DoublesButton" -> if (twoPads(ctx)) choose(ctx, "doubles")
            "StandingButton" -> show(ctx, "Standing")
            "StandingSoloButton" -> standing(ctx, false)
            "StandingDuoButton" -> if (twoPads(ctx)) standing(ctx, true)
            "TutorialButton", "PlayTutorialButton" -> {
                ctx.saves.data["mode"] = "solo"
                ctx.log.info("Title: tutorial")
                go(ctx, "BunnyHill")
            }
            "SkipTutorialButton" -> {
                val list = ArrayList(unlocked(ctx))
                if ("bluebird" !in list) list.add(0, "bluebird")
                ctx.saves.data["unlocked"] = list
                ctx.saves.data["tutorial"] = "skipped"
                save(ctx)
                ctx.log.info("Title: tutorial skipped, unlocked $list")
                showMountains(ctx, pendingMode)
            }
            "BoardButton" -> {
                show(ctx, "Board")
                ctx.events.emit("board.open", mapOf<String, Any?>())
            }
            "GarageButton" -> show(ctx, "Garage")
            "QuitButton" -> ctx.game.quit()
            "PlayBackButton", "BackButton", "TutorialBackButton", "BoardBackButton", "ControlsBackButton",
            "OnlineBackButton", "StandingBackButton", "LobbyLeaveButton" -> back(ctx)
            else -> {
                val i = buttons.indexOf(click.entity.name)
                if (i >= 0 && mountains[i].first in unlocked(ctx)) {
                    ctx.log.info("Title: ${mountains[i].third} (${ctx.saves.data["mode"]})")
                    go(ctx, mountains[i].second)
                }
            }
        }
    }
}

onUpdate { ctx, dt ->
    if (goTo.isNotEmpty()) {
        goIn -= dt
        if (goIn <= 0f && (missing.isEmpty() || -goIn > (ctx.properties["loadTime"]?.toFloatOrNull() ?: 20f))) ctx.scene.load(goTo)
        else if (goIn <= 0f) text(ctx, "MessageText")?.let { it.key = "menu.loading"; it.args = listOf(); it.visible = true }
        return@onUpdate
    }
    if (page == "Garage") return@onUpdate                    // Garage.kts turns the GT and goes back
    ctx.scene.find("Player")?.let { it.transform.rotation.y += (ctx.properties["turnSpeed"]?.toFloatOrNull() ?: 20f) * dt }
    val keyboardOpen = listOf("NameInput", "CodeInput").any {
        ctx.scene.find(it)?.getComponent(ScriptUiTextInput::class)?.keyboardOpen == true }
    if (page == "Options") {
        if (optionsIn > 0) { if (--optionsIn == 0) openEngineMenu(ctx) }
        else if (ui(ctx, "PauseMenu")?.visible != true) back(ctx)       // its Back row, Esc or B closed it
        else if (ctx.game.language != shownLanguage) showLanguage(ctx)
    } else if (ctx.input.wasActionPressed("ui.cancel") && !ctx.controls.listening && !keyboardOpen && !keyboardWasOpen) back(ctx)
    keyboardWasOpen = keyboardOpen
}
