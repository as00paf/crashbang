// TEST Menu: each page of the home menu (Test_Board: a copy of Title with a fake leaderboard). Whenever Title.kts opens a
// page, five frames later exactly that page's panel shows and its button has the focus; then it logs
//   TEST Menu: PASS page <page> focus <button>
// TEST Mix (CB-17): PASS music <n> effects <n>, whenever one of the two changes: the menu song is as loud as that asks, and Options shows it.
// TEST MenuSounds (CB-17): PASS <kind>, for every blip Sounds.kts plays.
// The scenarios menu-*.scenario.json press the buttons and list the lines they expect.
// Events in: title.page, sound.played.

val panels = mapOf("Main" to "MainPanel", "Play" to "PlayPanel", "Mountains" to "MountainPanel",
    "Tutorial" to "TutorialPanel", "Board" to "BoardPanel", "Options" to "PauseMenu", "Controls" to "ControlsPanel",
    "Online" to "OnlinePanel", "Standing" to "StandingPanel", "Garage" to "GarageCanvas", "Lobby" to "LobbyPanel")
var page = ""
var button = ""
var wait = 0
var mix = "100 100"
var mixIn = 0

fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)

onCreate { ctx ->
    ctx.events.on("sound.played") { m -> ctx.log.info("TEST MenuSounds: PASS ${(m as Map<*, *>)["kind"]}") }
    ctx.events.on("title.page") { m ->
        val map = m as? Map<*, *> ?: return@on
        page = map["page"].toString()
        button = map["focus"].toString()
        wait = 5
    }
}

fun percent(ctx: ScriptContext, name: String) = Math.round(((ctx.saves.data["volume.$name"] as? Number)?.toFloat() ?: 1f) * 100)

onUpdate { ctx, _ ->
    val now = "${percent(ctx, "music")} ${percent(ctx, "effects")}"
    if (now != mix) { mix = now; mixIn = 90 }                       // the song has faded in by then
    if (mixIn > 0 && --mixIn == 0) {
        val v = ctx.scene.find("menu")?.getComponent(ScriptAudioSource::class)?.volume ?: -1f
        val want = 0.8f * percent(ctx, "music") / 100f
        val shown = listOf("MusicText", "EffectsText").map { ctx.scene.find(it)?.getComponent(ScriptUiText::class)?.args?.firstOrNull() }
        val wrong = page == "Options" && shown != mix.split(" ")
        if (Math.abs(v - want) < 0.01f && !wrong) ctx.log.info("TEST Mix: PASS music ${percent(ctx, "music")} effects ${percent(ctx, "effects")}")
        else ctx.log.error("TEST Mix: FAIL $mix: the song plays at $v, not $want; Options shows $shown")
    }
    if (page.isEmpty()) {            // Title.kts opened its first page before this script existed
        page = "Main"
        button = "PlayButton"
        wait = 5
    }
    if (wait > 0 && --wait == 0) {
        if (page == "Mountains") ctx.saves.delete("menu_test")   // one `skate test` keeps the slots of earlier scenarios
        (ctx.saves.data["volume.expected"] as? Number)?.toInt()?.let { expected ->       // coming from VolumeTest.kts
            val volume = Math.round(ctx.game.masterVolume * 100)
            if (volume == expected) ctx.log.info("TEST Volume: PASS $volume restored")
            else ctx.log.error("TEST Volume: FAIL $volume, expected $expected")
            ctx.saves.data["volume.expected"] = null
            ctx.saves.delete("menu_test")
            ctx.game.masterVolume = 1f
        }
        val shown = panels.filter { ui(ctx, it.value)?.visible == true }.keys
        val focused = ui(ctx, button)?.focused == true
        if (shown == setOf(page) && focused) ctx.log.info("TEST Menu: PASS page $page focus $button")
        else ctx.log.error("TEST Menu: FAIL page $page: shown $shown, $button focused $focused")
    }
}
